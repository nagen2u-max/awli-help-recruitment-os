from datetime import datetime,timezone,timedelta
from sqlalchemy import select
from fastapi import HTTPException
from .models import *
from .db import get,rows
from .engines import *
def audit(db,p,action,entity=None,details=None): db.add(Audit(tenant_id=p.tenant_id,actor_id=p.user_id,action=action,entity_id=entity,details=details or {}))
def must(db,model,p,id):
    obj=get(db,model,p.tenant_id,id)
    if obj is None: raise HTTPException(404,'Record not found')
    return obj
def consent(db,p,s,purpose='service',channel='whatsapp'):
    if s.do_not_contact or (s.minor and not s.guardian_verified): return False
    entries=db.scalars(select(Consent).where(Consent.tenant_id==p.tenant_id,Consent.student_id==s.id,Consent.purpose==purpose,Consent.channel.in_([channel,'all'])).order_by(Consent.created_at.desc(),Consent.id.desc())).all()
    return bool(entries and all(e.granted for e in entries if e.created_at == entries[0].created_at))
def weights(db,p,kind):
    configs=[c for c in rows(db,Config,p.tenant_id) if c.key==kind+'_weights']
    c=max(configs,key=lambda x:x.version) if configs else None
    return (c.value,c.version) if c else (LEAD_WEIGHTS if kind=='lead' else SCHOOL_WEIGHTS,1)
def lead(db,p,s):
    w,v=weights(db,p,'lead'); return score(s.signals,w,v)
def school_score(db,p,s):
    w,v=weights(db,p,'school'); return score(s.signals,w,v)
def recommendation(db,p,s):
    apps=db.scalars(select(Application).where(Application.tenant_id==p.tenant_id,Application.student_id==s.id)).all()
    rec=nba(s,lead(db,p,s),apps,consent(db,p,s,channel='phone') or consent(db,p,s))
    if rec['recommended_action']=='Call student today' and not consent(db,p,s,channel='phone'):
        rec['recommended_action']='Offer counselling on WhatsApp';rec['reason']='High intent; permission is recorded for WhatsApp, not phone calls'
    if rec['recommended_action']=='Nurture lead' and not consent(db,p,s,'marketing'):
        rec['recommended_action']='Review nurture permission';rec['reason']='Marketing permission is missing; do not start a nurture sequence';rec['priority']=20
    return stable_recommendation(db,p,'student',s,rec)
def school_nba(db,p,s):
    sc=school_score(db,p,s)
    days=(now()-utc(s.last_engagement)).days if s.last_engagement else 999
    action='Verify school profile' if s.stage=='DISCOVERED' else 'Contact school counsellor' if days>=30 else 'Arrange principal meeting' if sc['score']>=70 else 'Plan next school activity'
    proposed={'recommended_action':action,'reason':f"{s.stage.title()} relationship; {'no recorded engagement' if days==999 else str(days)+' days since engagement'}",'priority':80 if days>=30 and sc['score']>=60 else 55,'deadline':(now()+timedelta(days=2)).isoformat(),'confidence':sc['coverage'],'supporting_signals':[f"school_score={sc['score']}",f'days_since_engagement={days}'],'rule_version':1}
    return stable_recommendation(db,p,'school',s,proposed)
def record(obj): return {c.name:getattr(obj,c.name) for c in obj.__table__.columns if c.name!='tenant_id'}
def student_view(db,p,s): return {**record(s),'lead_score':lead(db,p,s),'next_best_action':recommendation(db,p,s)}
def school_view(db,p,s): return {**record(s),'school_score':school_score(db,p,s),'next_best_action':school_nba(db,p,s)}
def effective_knowledge(db,p,key):
    candidates=[k for k in rows(db,Knowledge,p.tenant_id) if k.key==key and k.status=='VERIFIED' and utc(k.effective_from)<=now()<utc(k.effective_until)]
    return max(candidates,key=lambda k:k.version) if candidates else None
def resolve(db,p,kind,value):
    kind='phone' if kind=='whatsapp' else kind
    value=normalise(kind,value)
    candidates=db.scalars(select(Identity).where(Identity.tenant_id==p.tenant_id,Identity.kind==kind,Identity.value==value)).all()
    unique={i.student_id for i in candidates}
    if len(unique)==1 and all(i.verified and not i.shared for i in candidates): return {'status':'MATCHED','student_id':next(iter(unique))}
    return {'status':'REVIEW' if candidates else 'NEW','candidate_ids':sorted(unique),'reason':'Shared, unverified or conflicting identifiers require human review' if candidates else 'No matching verified identity'}
def send_guard(db,p,d):
    s=must(db,Student,p,d.student_id)
    if d.status!='APPROVED': raise HTTPException(409,'Draft must be human approved')
    if not consent(db,p,s,d.purpose): raise HTTPException(409,'Communication permission or minor safeguard blocks sending')
    candidates=db.scalars(select(Conversation).where(Conversation.tenant_id==p.tenant_id,Conversation.student_id==s.id,Conversation.channel=='whatsapp')).all()
    if len(candidates)!=1: raise HTTPException(409,'One unambiguous WhatsApp conversation is required')
    c=candidates[0]
    match=resolve(db,p,'phone',c.external_id)
    if match.get('status')!='MATCHED' or match.get('student_id')!=s.id:
        raise HTTPException(409,'Recipient identity must be verified and nonshared before sending')
    if c.mode!='HUMAN_ACTIVE' or not c.owner_id: raise HTTPException(409,'An active human conversation owner is required')
    if d.approved_by!=c.owner_id: raise HTTPException(409,'The current conversation owner must approve the draft')
    if p.role!='integration' and p.user_id!=c.owner_id: raise HTTPException(403,'Only the conversation owner may queue this reply')
    if not c.last_inbound or not timedelta(0)<=now()-utc(c.last_inbound)<timedelta(hours=24):
        raise HTTPException(409,'Service window closed or invalid; approved-template sending is not enabled in V1')
    return c

def attribution(db,p):
    outcomes=[o for o in rows(db,Outcome,p.tenant_id) if o.kind=='ENROLMENT']
    apps={a.id:a for a in rows(db,Application,p.tenant_id)}
    touches=rows(db,Touchpoint,p.tenant_id)
    events={e.id:{'id':e.id,'name':e.name,'cost':e.cost,'first_touch_enrolments':0,'assisted_enrolments':0,'attributed_value':0,'value_known':0} for e in rows(db,Event,p.tenant_id)}
    schools={s.id:{'id':s.id,'name':s.name,'first_touch_enrolments':0,'assisted_enrolments':0} for s in rows(db,School,p.tenant_id)}
    unattributed=0
    for o in outcomes:
        a=apps[o.application_id]
        eligible=sorted([t for t in touches if t.student_id==a.student_id and utc(o.created_at)-timedelta(days=180)<=utc(t.created_at)<=utc(o.created_at)],key=lambda t:(t.created_at,t.id))
        first=eligible[0] if eligible else None
        if not first: unattributed+=1
        for collection,field in [(events,'event_id'),(schools,'school_id')]:
            ids={getattr(t,field) for t in eligible if getattr(t,field) in collection}
            for id in ids: collection[id]['assisted_enrolments']+=1
            id=getattr(first,field,None)
            if id in collection:
                collection[id]['first_touch_enrolments']+=1
                if field=='event_id' and o.value is not None:
                    collection[id]['attributed_value']+=o.value; collection[id]['value_known']+=1
    for e in events.values():
        e['cost_per_enrolment']=e['cost']/e['first_touch_enrolments'] if e['first_touch_enrolments'] else None
        e['roi']=((e['attributed_value']-e['cost'])/e['cost']) if e['cost'] and e['value_known']==e['first_touch_enrolments'] and e['value_known'] else None
    return {'model':'first-touch-v1','window_days':180,'enrolments':len(outcomes),'unattributed':unattributed,'events':list(events.values()),'schools':list(schools.values()),'note':'Assisted counts overlap and must not be added. ROI requires all attributed financial values.'}

def stable_recommendation(db, p, kind, entity, proposed):
    """Persist the first due date and a seven-day cooldown for completed work."""
    import hashlib, json
    scope_key = f'{kind}:{entity.id}'
    signals = [v for v in proposed['supporting_signals'] if not str(v).startswith('days_since_engagement=')]
    fingerprint = hashlib.sha256(json.dumps([proposed['recommended_action'], signals], sort_keys=True).encode()).hexdigest()
    from sqlalchemy.dialects.sqlite import insert as sqlite_insert
    from sqlalchemy.dialects.postgresql import insert as pg_insert
    insert = pg_insert if db.bind.dialect.name == 'postgresql' else sqlite_insert
    db.execute(insert(RecommendationState).values(
        id=uid(), tenant_id=p.tenant_id, scope_key=scope_key,
        student_id=entity.id if kind=='student' else None,
        school_id=entity.id if kind=='school' else None,
        fingerprint=fingerprint, generation=1, payload=proposed, status='ACTIVE', created_at=now()
    ).on_conflict_do_nothing(index_elements=['tenant_id','scope_key']))
    state = db.scalar(select(RecommendationState).where(
        RecommendationState.tenant_id==p.tenant_id, RecommendationState.scope_key==scope_key
    ).with_for_update())
    if state.fingerprint != fingerprint or (state.completed_at and now()-utc(state.completed_at)>=timedelta(days=7)):
        state.fingerprint=fingerprint; state.generation+=1; state.payload=proposed
        state.status='ACTIVE'; state.completed_at=None
    if state.status=='ACTIVE':
        state.payload={**proposed, 'deadline':state.payload['deadline']}
    payload = dict(state.payload)
    task_key=f'nba:{state.id}:{state.generation}'
    task=db.scalar(select(Task).where(Task.tenant_id==p.tenant_id,Task.dedupe_key==task_key))
    payload.update(recommendation_id=state.id, generation=state.generation, status=state.status,
                   task_id=task.id if task else None)
    if task and task.status=='OPEN':
        payload['deadline']=utc(task.deadline).isoformat()
    if state.status!='ACTIVE':
        payload.update(priority=0, reason='Follow-up completed or cancelled; this recommendation is paused for seven days.')
    return payload


def complete_recommendation(db,p,task):
    if not task.dedupe_key or not task.dedupe_key.startswith('nba:'): return
    _, id, generation=task.dedupe_key.split(':')
    state=get(db,RecommendationState,p.tenant_id,id)
    if state and state.generation==int(generation):
        state.status='ACTIVE' if task.status=='OPEN' else 'DONE'
        state.completed_at=None if task.status=='OPEN' else now()


def reconcile_student_stage(db,p,student):
    apps=db.scalars(select(Application).where(Application.tenant_id==p.tenant_id,Application.student_id==student.id)).all()
    ids=[a.id for a in apps]
    kinds=set(db.scalars(select(Outcome.kind).where(Outcome.tenant_id==p.tenant_id,Outcome.application_id.in_(ids))).all()) if ids else set()
    if 'ENROLMENT' in kinds or student.stage=='ENROLLED': student.stage='ENROLLED'
    elif 'OFFER' in kinds or student.stage=='OFFER': student.stage='OFFER'
    elif any(a.status not in ['WITHDRAWN','REJECTED'] for a in apps):student.stage='APPLICATION'

def event_funnel(db,p,event):
    """Unique-student observed progression after registration, not causal attribution."""
    parts=db.scalars(select(Participation).where(Participation.tenant_id==p.tenant_id,Participation.event_id==event.id)).all()
    registered={x.student_id:utc(x.created_at) for x in parts}
    touches=[t for t in rows(db,Touchpoint,p.tenant_id) if t.event_id==event.id and t.student_id in registered and utc(t.created_at)>=registered[t.student_id]]
    followed={t.student_id for t in touches if t.kind in ['event_followup','event_counselling']}
    counselled={t.student_id for t in touches if t.kind=='event_counselling'}
    apps={a.id:a for a in rows(db,Application,p.tenant_id) if a.student_id in registered and utc(a.created_at)>=registered[a.student_id]}
    outcomes=[o for o in rows(db,Outcome,p.tenant_id) if o.application_id in apps and utc(o.created_at)>=registered[apps[o.application_id].student_id]]
    schools=[x for x in rows(db,SchoolEvent,p.tenant_id) if x.event_id==event.id]
    return {'registered_students':len(parts),'campus_link_registrations':len({t.student_id for t in touches if t.kind=='campus_capture'}),'attended_students':sum(x.attended for x in parts),
        'followed_up_students':len(followed),'counselled_students':len(counselled),
        'students_with_applications':len({a.student_id for a in apps.values()}),
        'students_with_offers':len({apps[o.application_id].student_id for o in outcomes if o.kind=='OFFER'}),
        'students_enrolled':len({apps[o.application_id].student_id for o in outcomes if o.kind=='ENROLMENT'}),
        'school_invitation_records':len(schools),'confirmed_schools':sum(x.status=='CONFIRMED' for x in schools),'participating_schools':sum(x.status=='PARTICIPATED' for x in schools),
        'awaiting_followup_ids':sorted(set(registered)-followed),
        'measurement':'Unique students with activity recorded after event registration; applications created before registration are excluded. These are observed cohort counts, not attributed enrolments.'}
