from typing import Literal
import os,json,hmac,hashlib,time
from datetime import timedelta
from typing import Annotated
from fastapi import FastAPI,Depends,HTTPException,Request,Query
from fastapi.responses import PlainTextResponse,JSONResponse
from sqlalchemy import select,text,update,or_
from sqlalchemy.exc import IntegrityError
from . import schemas as S
from .models import *
from .db import Session,scope,rows,engine
from .auth import authenticate,Principal,require
from .services import *
from contextlib import asynccontextmanager
from .deployment import configuration_errors,database_checks
@asynccontextmanager
async def lifespan(app):
    errors=configuration_errors()
    if errors:raise RuntimeError('; '.join(errors))
    yield
app=FastAPI(lifespan=lifespan,title='AWLI Recruitment OS',version='0.5.0',description='Tenant-scoped recruitment operations. No admissions or award approval by AI.')
P=Annotated[Principal,Depends(authenticate)]
def database(p:P):
    with Session() as db:
        scope(db,p.tenant_id)
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback(); raise
D=Annotated[object,Depends(database)]
STAFF=('admin','manager','recruiter','admissions','privacy','verifier')
WRITE=('admin','manager','recruiter')
@app.exception_handler(IntegrityError)
async def conflict(request,exc): return JSONResponse(status_code=409,content={'detail':'Duplicate or conflicting record. Review and retry.'})
@app.exception_handler(ValueError)
async def invalid(request,exc): return JSONResponse(status_code=422,content={'detail':str(exc)})
@app.middleware('http')
async def headers(request,call_next):
    started=time.monotonic()
    response=await call_next(request)
    response.headers['Cache-Control']='no-store'
    response.headers['X-Content-Type-Options']='nosniff'
    response.headers['X-Request-ID']=uid()
    print(json.dumps({'method':request.method,'status':response.status_code,'duration_ms':round((time.monotonic()-started)*1000)}))
    return response
@app.get('/health')
def health():
    with engine.connect() as c: c.execute(text('SELECT 1'))
    return {'status':'ok','version':'0.5.0'}
@app.get('/live')
def live(): return {'status':'alive'}
@app.get('/ready')
def ready():
    try:
        if configuration_errors():raise RuntimeError('Configuration is not ready')
        with engine.connect() as connection:database_checks(connection)
    except Exception:
        return JSONResponse(status_code=503,content={'status':'not_ready'})
    return {'status':'ready','environment':os.getenv('AWLI_ENV','development')}
@app.get('/me')
def me(p:P): return {'user_id':p.user_id,'tenant_id':p.tenant_id,'role':p.role,'demo':os.getenv('DEMO_MODE')=='true'}
@app.get('/students')
def students(p:P,db:D,query:str='',programme:str='',qualification:str='',limit:int=Query(100,ge=1,le=200),offset:int=Query(0,ge=0)):
    require(p,*STAFF)
    data=[s for s in rows(db,Student,p.tenant_id) if query.lower() in s.name.lower() and programme.lower() in (s.profile.get('programme_interest') or '').lower() and qualification.lower() in (s.profile.get('qualification') or '').lower()]
    audit(db,p,'students.search',details={'result_count':min(len(data),limit)})
    return {'items':[student_view(db,p,s) for s in data[offset:offset+limit]],'total':len(data)}
@app.post('/students',status_code=201)
def create_student(body:S.StudentCreate,p:P,db:D):
    require(p,*WRITE)
    if body.school_id: must(db,School,p,body.school_id)
    data=body.model_dump(); profile={k:data.pop(k) for k in list(data) if k not in ['name','school_id','minor']}
    s=Student(**data,profile=profile,tenant_id=p.tenant_id,owner_id=p.user_id)
    db.add(s); db.flush(); audit(db,p,'student.created',s.id)
    db.add(Touchpoint(tenant_id=p.tenant_id,student_id=s.id,school_id=s.school_id,kind='lead_capture'))
    return student_view(db,p,s)
@app.get('/students/{id}')
def student(id:str,p:P,db:D):
    require(p,*STAFF); s=must(db,Student,p,id); audit(db,p,'student.read',id)
    return {**student_view(db,p,s),'consents':[record(c) for c in rows(db,Consent,p.tenant_id) if c.student_id==id],'applications':[record(a) for a in rows(db,Application,p.tenant_id) if a.student_id==id],'identities':[record(i) for i in rows(db,Identity,p.tenant_id) if i.student_id==id],'touchpoints':[record(t) for t in rows(db,Touchpoint,p.tenant_id) if t.student_id==id]}
@app.put('/students/{id}/signals')
def student_signals(id:str,body:S.Signals,p:P,db:D):
    require(p,'admin','manager'); s=must(db,Student,p,id)
    if set(body.signals)-set(LEAD_WEIGHTS): raise HTTPException(422,'Unknown signal')
    score(body.signals,LEAD_WEIGHTS); s.signals={**s.signals,**body.signals}; audit(db,p,'student.signals_updated',id,{'evidence':body.evidence,'signals':body.signals})
    return student_view(db,p,s)
@app.post('/students/{id}/identities')
def add_identity(id:str,body:S.IdentityInput,p:P,db:D):
    require(p,*WRITE); must(db,Student,p,id)
    if body.verified: require(p,'admin','manager')
    kind='phone' if body.kind=='whatsapp' else body.kind
    item=Identity(tenant_id=p.tenant_id,student_id=id,kind=kind,value=normalise(kind,body.value),verified=body.verified,shared=body.shared)
    db.add(item);db.flush();audit(db,p,'identity.attached',id,{'kind':kind,'verified':body.verified});return {'id':item.id}
@app.post('/identity/resolve')
def identity_resolve(body:S.IdentityInput,p:P,db:D):
    require(p,*WRITE,'integration');return resolve(db,p,body.kind,body.value)
@app.post('/students/{id}/consents')
def add_consent(id:str,body:S.ConsentInput,p:P,db:D):
    require(p,*WRITE,'privacy');must(db,Student,p,id)
    item=Consent(**body.model_dump(),tenant_id=p.tenant_id,student_id=id,actor_id=p.user_id)
    db.add(item);db.flush();audit(db,p,'consent.recorded',id,{'purpose':body.purpose,'granted':body.granted});return record(item)
@app.post('/students/{id}/guardian-verification')
def guardian(id:str,body:S.Guardian,p:P,db:D):
    require(p,'manager','privacy');s=must(db,Student,p,id);s.guardian_verified=True;audit(db,p,'guardian.verified',id,{'evidence':body.evidence});return {'verified':True}
@app.post('/students/{id}/suppress')
def suppress(id:str,p:P,db:D):
    require(p,*WRITE,'privacy');s=must(db,Student,p,id);s.do_not_contact=True
    for d in rows(db,Draft,p.tenant_id):
        if d.student_id==id and d.status!='SENT': d.status='CANCELLED'
    audit(db,p,'student.suppressed',id);return {'suppressed':True}
@app.get('/schools')
def schools(p:P,db:D):
    require(p,*STAFF);return {'items':[school_view(db,p,s) for s in rows(db,School,p.tenant_id)]}
@app.post('/schools',status_code=201)
def create_school(body:S.SchoolCreate,p:P,db:D):
    require(p,*WRITE);s=School(name=body.name,profile=body.model_dump(exclude={'name'}),tenant_id=p.tenant_id,owner_id=p.user_id);db.add(s);db.flush();audit(db,p,'school.created',s.id);return school_view(db,p,s)
@app.get('/schools/{id}')
def school(id:str,p:P,db:D):
    require(p,*STAFF);s=must(db,School,p,id);ss=[x for x in rows(db,Student,p.tenant_id) if x.school_id==id];return {**school_view(db,p,s),'students':[student_view(db,p,x) for x in ss]}
@app.put('/schools/{id}/signals')
def set_school_signals(id:str,body:S.Signals,p:P,db:D):
    require(p,'admin','manager');s=must(db,School,p,id)
    if set(body.signals)-set(SCHOOL_WEIGHTS): raise HTTPException(422,'Unknown signal')
    score(body.signals,SCHOOL_WEIGHTS);s.signals={**s.signals,**body.signals};audit(db,p,'school.signals_updated',id,{'evidence':body.evidence});return school_view(db,p,s)
@app.post('/schools/{id}/engage')
def engage_school(id:str,body:S.SchoolEngagement,p:P,db:D):
    require(p,*WRITE);s=must(db,School,p,id)
    if body.stage: s.stage=body.stage
    s.last_engagement=now();audit(db,p,'school.engagement_recorded',id,{'stage':s.stage,'evidence':body.evidence})
    return school_view(db,p,s)
@app.get('/priorities')
def priorities(p:P,db:D):
    require(p,*STAFF)
    items=[{'entity_type':'student','entity_id':s.id,'name':s.name,**recommendation(db,p,s)} for s in rows(db,Student,p.tenant_id)]
    items +=[{'entity_type':'school','entity_id':s.id,'name':s.name,**school_nba(db,p,s)} for s in rows(db,School,p.tenant_id)]
    return {'items':sorted(items,key=lambda x:(-x['priority'],x['deadline'],x['entity_id']))}
@app.get('/brief')
def brief(p:P,db:D):
    require(p,*STAFF);ss=rows(db,Student,p.tenant_id);pr=priorities(p,db)['items']
    return {'generated_at':now(),'hot_leads':sum(lead(db,p,s)['score']>=80 for s in ss),'call_today':sum(x['priority']>0 and x['recommended_action']=='Call student today' for x in pr),'study_award_interest':sum(bool(s.profile.get('scholarship_interest')) for s in ss),'incomplete_applications':sum(bool(a.missing_documents) and a.status not in ['REJECTED','WITHDRAWN','ENROLLED','OFFER'] for a in rows(db,Application,p.tenant_id)),'school_followups':sum(x['entity_type']=='school' and x['priority']>0 for x in pr),'priorities':pr[:10],'summary':'Resolve application blockers first, then contact high-intent prospects and overdue schools.','summary_mode':'deterministic'}
@app.get('/tasks')
def tasks(p:P,db:D):
    require(p,*STAFF);return {'items':[record(t) for t in rows(db,Task,p.tenant_id)]}
@app.post('/tasks',status_code=201)
def create_task(body:S.TaskCreate,p:P,db:D):
    require(p,*WRITE)
    if body.student_id: must(db,Student,p,body.student_id)
    if body.school_id: must(db,School,p,body.school_id)
    t=Task(**body.model_dump(),tenant_id=p.tenant_id,owner_id=p.user_id);db.add(t);db.flush();audit(db,p,'task.created',t.id);return record(t)
@app.post('/priorities/{kind}/{id}/accept')
def accept_priority(kind:str,id:str,p:P,db:D):
    require(p,*WRITE)
    if kind not in ['student','school']: raise HTTPException(422,'Invalid entity type')
    s=must(db,Student if kind=='student' else School,p,id);rec=recommendation(db,p,s) if kind=='student' else school_nba(db,p,s)
    if rec.get('task_id'): return record(must(db,Task,p,rec['task_id']))
    if rec['priority']==0: raise HTTPException(409,'No action recommended')
    key=f"nba:{rec['recommendation_id']}:{rec['generation']}"
    existing=db.scalar(select(Task).where(Task.tenant_id==p.tenant_id,Task.dedupe_key==key))
    if existing: return record(existing)
    t=Task(tenant_id=p.tenant_id,student_id=id if kind=='student' else None,school_id=id if kind=='school' else None,title=rec['recommended_action'],reason=rec['reason'],priority=rec['priority'],deadline=datetime.fromisoformat(rec['deadline']),owner_id=p.user_id,dedupe_key=key)
    db.add(t);db.flush();audit(db,p,'priority.accepted',id);return record(t)
@app.patch('/tasks/{id}')
def task_status(id:str,body:S.StatusUpdate,p:P,db:D):
    require(p,*WRITE);t=must(db,Task,p,id);t.status=body.status;complete_recommendation(db,p,t);audit(db,p,'task.status_changed',id,{'status':body.status});return record(t)
@app.get('/events')
def events(p:P,db:D):
    require(p,*STAFF);parts=rows(db,Participation,p.tenant_id)
    return {'items':[{**record(e),'registrations':sum(x.event_id==e.id for x in parts),'attendance':sum(x.event_id==e.id and x.attended for x in parts)} for e in rows(db,Event,p.tenant_id)]}
@app.post('/events',status_code=201)
def create_event(body:S.EventCreate,p:P,db:D):
    require(p,*WRITE);e=Event(**body.model_dump(),tenant_id=p.tenant_id);db.add(e);db.flush();audit(db,p,'event.created',e.id);return record(e)
@app.post('/events/{id}/participants')
def participant(id:str,body:S.ParticipationInput,p:P,db:D):
    require(p,*WRITE);must(db,Event,p,id);s=must(db,Student,p,body.student_id)
    e=db.scalar(select(Participation).where(Participation.tenant_id==p.tenant_id,Participation.student_id==s.id,Participation.event_id==id))
    if not e:
        e=Participation(tenant_id=p.tenant_id,event_id=id,student_id=s.id);db.add(e)
        db.add(Touchpoint(tenant_id=p.tenant_id,student_id=s.id,event_id=id,school_id=s.school_id,kind='event_registration'))
    e.attended=body.attended;db.flush();audit(db,p,'event.participation',id);return record(e)
@app.get('/applications')
def applications(p:P,db:D):
    require(p,*STAFF);return {'items':[record(a) for a in rows(db,Application,p.tenant_id)]}
@app.post('/applications',status_code=201)
def create_application(body:S.ApplicationCreate,p:P,db:D):
    require(p,*WRITE);s=must(db,Student,p,body.student_id);a=Application(**body.model_dump(),tenant_id=p.tenant_id);db.add(a);db.flush();reconcile_student_stage(db,p,s);audit(db,p,'application.created',a.id);return record(a)
@app.post('/applications/{id}/outcomes')
def record_outcome(id:str,body:S.OutcomeInput,p:P,db:D):
    require(p,'admissions');a=must(db,Application,p,id)
    o=Outcome(**body.model_dump(),application_id=id,tenant_id=p.tenant_id);db.add(o)
    s=must(db,Student,p,a.student_id);a.status='ENROLLED' if body.kind=='ENROLMENT' or a.status=='ENROLLED' else 'OFFER'
    db.flush();reconcile_student_stage(db,p,s);audit(db,p,'official_outcome.recorded',id,{'reference':body.external_reference,'kind':body.kind});return record(o)
@app.get('/knowledge')
def knowledge(p:P,db:D):
    require(p,*STAFF);return {'items':[record(k) for k in rows(db,Knowledge,p.tenant_id)]}
@app.post('/knowledge',status_code=201)
def add_knowledge(body:S.KnowledgeCreate,p:P,db:D):
    require(p,'admin','verifier')
    if utc(body.effective_until)<=utc(body.effective_from): raise HTTPException(422,'Invalid effective dates')
    k=Knowledge(**body.model_dump(),tenant_id=p.tenant_id);db.add(k);db.flush();audit(db,p,'knowledge.drafted',k.id);return record(k)
@app.post('/knowledge/{id}/verify')
def verify_knowledge(id:str,p:P,db:D):
    require(p,'verifier');k=must(db,Knowledge,p,id)
    if k.source.startswith('demo:'): raise HTTPException(409,'Synthetic rules cannot be verified')
    if utc(k.effective_until)<=now(): raise HTTPException(409,'Rule is expired')
    others=[x for x in rows(db,Knowledge,p.tenant_id) if x.key==k.key and x.id!=k.id and x.status=='VERIFIED' and utc(x.effective_from)<utc(k.effective_until) and utc(k.effective_from)<utc(x.effective_until)]
    if others: raise HTTPException(409,'Overlapping verified version must be retired first')
    k.status='VERIFIED';k.verified_by=p.user_id;k.last_verified=now();k.confidence=1;audit(db,p,'knowledge.verified',id);return record(k)
@app.post('/knowledge/{id}/retire')
def retire_knowledge(id:str,p:P,db:D):
    require(p,'verifier');k=must(db,Knowledge,p,id);k.status='RETIRED';audit(db,p,'knowledge.retired',id);return record(k)
@app.post('/rules/{kind}/check')
def rules(kind:str,body:S.RuleFacts,p:P,db:D):
    require(p,*STAFF)
    if kind not in ['entry','award']: raise HTTPException(422,'Rule kind must be entry or award')
    k=effective_knowledge(db,p,body.key)
    if k and k.kind!=kind: raise HTTPException(422,'Rule kind mismatch')
    return check_rule(k,body.facts)
@app.put('/config/scoring/{kind}')
def config_scoring(kind:str,body:S.Weights,p:P,db:D):
    require(p,'manager')
    if kind not in ['lead','school']: raise HTTPException(422,'Unknown scoring kind')
    if set(body.weights)!=set(LEAD_WEIGHTS if kind=='lead' else SCHOOL_WEIGHTS): raise HTTPException(422,'All scoring dimensions required')
    score({},body.weights);_,v=weights(db,p,kind);c=Config(tenant_id=p.tenant_id,key=kind+'_weights',version=v+1,value=body.weights);db.add(c);audit(db,p,'scoring.configured',details={'kind':kind,'version':v+1});return {'version':v+1}
@app.get('/conversations')
def conversations(p:P,db:D):
    require(p,*WRITE,'privacy');return {'items':[record(c) for c in rows(db,Conversation,p.tenant_id)]}
@app.get('/conversations/{id}/messages')
def messages(id:str,p:P,db:D):
    require(p,*WRITE,'privacy');must(db,Conversation,p,id);audit(db,p,'conversation.read',id);return {'items':[record(m) for m in rows(db,Message,p.tenant_id) if m.conversation_id==id]}
@app.post('/conversations/{id}/handoff')
def handoff(id:str,body:S.Handoff,p:P,db:D):
    require(p,*WRITE);c=must(db,Conversation,p,id)
    if body.mode=='AI_ACTIVE': raise HTTPException(409,'Autonomous student replies are disabled in V1. AI may draft for a human.')
    if c.mode=='OPTED_OUT': raise HTTPException(409,'This conversation has opted out')
    match=resolve(db,p,'phone',c.external_id)
    if match.get('status')!='MATCHED' or (c.student_id and c.student_id!=match.get('student_id')): raise HTTPException(409,'Resolve and verify the conversation identity first')
    changed=db.execute(update(Conversation).where(Conversation.tenant_id==p.tenant_id,Conversation.id==id,or_(Conversation.owner_id.is_(None),Conversation.owner_id==p.user_id)).values(mode=body.mode,owner_id=p.user_id,student_id=match['student_id']))
    if changed.rowcount!=1: raise HTTPException(409,'Conversation is already owned by another recruiter')
    db.refresh(c);audit(db,p,'conversation.takeover',id);return record(c)
@app.get('/drafts')
def drafts(p:P,db:D):
    require(p,*WRITE);return {'items':[record(d) for d in rows(db,Draft,p.tenant_id)]}
@app.post('/drafts')
def draft(body:S.DraftInput,p:P,db:D):
    require(p,*WRITE);must(db,Student,p,body.student_id);d=Draft(**body.model_dump(),tenant_id=p.tenant_id);db.add(d);db.flush();audit(db,p,'message.drafted',d.id);return record(d)
@app.post('/drafts/{id}/approve')
def approve_draft(id:str,p:P,db:D):
    require(p,'manager','recruiter');d=must(db,Draft,p,id)
    if d.status!='DRAFT': raise HTTPException(409,'Only a draft can be approved')
    d.status='APPROVED';d.approved_by=p.user_id;audit(db,p,'message.approved',id);return record(d)
@app.post('/drafts/{id}/queue')
def queue_draft(id:str,p:P,db:D):
    require(p,'manager','recruiter');d=must(db,Draft,p,id);send_guard(db,p,d)
    existing=db.scalar(select(Outbox).where(Outbox.tenant_id==p.tenant_id,Outbox.draft_id==id))
    if existing: return {'id':existing.id,'status':existing.status,'live_sending_enabled':os.getenv('WHATSAPP_SEND_ENABLED')=='true'}
    out=Outbox(tenant_id=p.tenant_id,draft_id=id);db.add(out);db.flush();audit(db,p,'message.queued',id);return {'id':out.id,'status':'PENDING','live_sending_enabled':os.getenv('WHATSAPP_SEND_ENABLED')=='true'}
@app.get('/campaigns')
def campaigns(p:P,db:D):
    require(p,*WRITE);return {'items':[record(c) for c in rows(db,Campaign,p.tenant_id)]}
@app.post('/campaigns')
def campaign(body:S.CampaignCreate,p:P,db:D):
    require(p,*WRITE);c=Campaign(tenant_id=p.tenant_id,name=body.name,segment={'programme':body.programme},cadence_days=body.cadence_days);db.add(c);db.flush();audit(db,p,'campaign.created',c.id);return record(c)
@app.post('/campaigns/{id}/preview')
def campaign_preview(id:str,p:P,db:D):
    require(p,*WRITE);c=must(db,Campaign,p,id)
    candidates=[s for s in rows(db,Student,p.tenant_id) if not c.segment.get('programme') or c.segment['programme'].casefold() in (s.profile.get('programme_interest') or '').casefold()]
    return {'eligible_student_ids':[s.id for s in candidates if consent(db,p,s,'marketing')],'suppressed':sum(not consent(db,p,s,'marketing') for s in candidates),'status':'PREVIEW_ONLY','cadence_days':c.cadence_days}
@app.get('/analytics')
def analytics(p:P,db:D):
    require(p,'admin','manager','analyst');return attribution(db,p)
@app.get('/audit')
def audits(p:P,db:D):
    require(p,'admin','manager','privacy');return {'items':[record(a) for a in sorted(rows(db,Audit,p.tenant_id),key=lambda x:x.created_at,reverse=True)[:200]]}
@app.get('/traces')
def traces(p:P,db:D):
    require(p,'admin','manager');return {'items':[record(t) for t in rows(db,Trace,p.tenant_id)][-200:]}
@app.post('/integrations/crm/applications')
def crm_import(body:S.CRMImport,p:P,db:D):
    require(p,'integration');must(db,Student,p,body.student_id)
    a=db.scalar(select(Application).where(Application.tenant_id==p.tenant_id,Application.crm_id==body.external_id))
    if a and a.student_id!=body.student_id: raise HTTPException(409,'CRM identity conflict')
    if not a:
        a=Application(tenant_id=p.tenant_id,student_id=body.student_id,crm_id=body.external_id,programme=body.programme,intake=body.intake);db.add(a)
    if a.status not in ['OFFER','ENROLLED']: a.status=body.status
    a.missing_documents=body.missing_documents;db.flush();reconcile_student_stage(db,p,must(db,Student,p,a.student_id));audit(db,p,'crm.application_synced',a.id);return record(a)
@app.post('/command')
def command(body:S.Command,p:P,db:D):
    require(p,*WRITE)
    if body.use_ai:
        from .agents import run_director
        return run_director(db,p,body.query)
    q=body.query.casefold()
    if any(x in q for x in ['priorit','today','brief']): return {'mode':'deterministic','result':brief(p,db)}
    if 'school' in q and any(word in q for word in ['enrolment','enrollment']):
        require(p,'admin','manager'); data=attribution(db,p)
        return {'mode':'deterministic','result':{'items':sorted(data['schools'],key=lambda x:(-x['first_touch_enrolments'],x['name']))},'interpretation':'Ranked by recorded first-touch enrolments; assisted counts overlap.'}
    if 'school' in q: return {'mode':'deterministic','result':schools(p,db)}
    if 'law olympiad' in q:
        events=[e for e in rows(db,Event,p.tenant_id) if 'law olympiad' in e.name.casefold()]
        ids={sid for e in events for sid in event_funnel(db,p,e)['awaiting_followup_ids']}
        return {'mode':'deterministic','result':{'items':[student_view(db,p,s) for s in rows(db,Student,p.tenant_id) if s.id in ids]},'interpretation':'Participants missing explicitly recorded follow-up for at least one Law Olympiad event. Unrelated completed tasks do not count; review history and permission before outreach.'}
    programme=next((x for x in ['Business','Psychology','Law','Computing'] if x.lower() in q),'')
    qualification='Form 5' if 'form 5' in q else ''
    if programme or qualification:
        data=students(p,db,programme=programme,qualification=qualification,limit=100,offset=0)['items']
        if 'intent' in q: data=[s for s in data if s['lead_score']['score']>=80]
        if any(x in q.replace('’', chr(39)) for x in ["haven't applied",'not applied','yet to apply']):
            applied={a.student_id for a in rows(db,Application,p.tenant_id)};data=[s for s in data if s['id'] not in applied]
        return {'mode':'deterministic','result':{'items':data}}
    return {'mode':'deterministic','result':{'message':'Try: Prepare today’s recruitment priorities; Show Form 5 Business students; Show high-intent Psychology prospects who have not applied; Which schools should I visit?'}}

@app.get('/webhooks/whatsapp')
def webhook_verify(request:Request):
    q=request.query_params; expected=os.getenv('WHATSAPP_VERIFY_TOKEN')
    if expected and q.get('hub.mode')=='subscribe' and hmac.compare_digest(q.get('hub.verify_token',''),expected): return PlainTextResponse(q.get('hub.challenge',''))
    raise HTTPException(403,'Verification failed')
@app.post('/webhooks/whatsapp')
async def webhook(request:Request):
    raw=await request.body()
    if len(raw)>1_000_000: raise HTTPException(413,'Payload too large')
    secret=os.getenv('WHATSAPP_APP_SECRET','');signature=request.headers.get('X-Hub-Signature-256','')
    if not secret or not hmac.compare_digest(signature,'sha256='+hmac.new(secret.encode(),raw,hashlib.sha256).hexdigest()): raise HTTPException(403,'Invalid signature')
    payload=json.loads(raw); tenant=os.getenv('WHATSAPP_TENANT_ID'); phone_id=os.getenv('WHATSAPP_PHONE_NUMBER_ID')
    if not tenant or not phone_id: raise HTTPException(503,'Webhook routing is not configured')
    p=Principal(tenant,'whatsapp-webhook','integration')
    with Session() as db:
        scope(db,tenant)
        for entry in payload.get('entry',[]):
            for change in entry.get('changes',[]):
                value=change.get('value',{})
                if value.get('metadata',{}).get('phone_number_id')!=phone_id: raise HTTPException(403,'Unexpected business number')
                for m in value.get('messages',[]):
                    if not m.get('id') or not m.get('from'): continue
                    if db.scalar(select(Message).where(Message.tenant_id==tenant,Message.external_id==m['id'])): continue
                    sender='+'+m['from'].lstrip('+'); resolved=resolve(db,p,'phone',sender)
                    c=db.scalar(select(Conversation).where(Conversation.tenant_id==tenant,Conversation.external_id==sender))
                    if not c:
                        c=Conversation(tenant_id=tenant,external_id=sender,student_id=resolved.get('student_id'));db.add(c);db.flush()
                    body=m.get('text',{}).get('body','[Unsupported media: human review required]')[:4000]
                    stamped=datetime.fromtimestamp(int(m.get('timestamp',0)),timezone.utc)
                    if stamped>now()+timedelta(minutes=5): raise HTTPException(422,'Future message timestamp')
                    if not c.last_inbound or stamped>utc(c.last_inbound): c.last_inbound=stamped
                    # Re-evaluate identity on every message; a newly discovered conflict locks the thread.
                    if resolved['status']!='MATCHED' or (c.student_id and c.student_id!=resolved.get('student_id')):
                        c.mode='OPTED_OUT' if c.mode=='OPTED_OUT' else 'IDENTITY_REVIEW';c.student_id=None
                    elif not c.student_id: c.student_id=resolved['student_id']
                    db.add(Message(tenant_id=tenant,conversation_id=c.id,direction='IN',body=body,external_id=m['id']))
                    if body.strip().casefold() in ['stop','unsubscribe','berhenti']:
                        c.mode='OPTED_OUT'
                        if c.student_id:
                            s=must(db,Student,p,c.student_id);s.do_not_contact=True
                        audit(db,p,'whatsapp.opt_out',c.id)
                    if c.student_id:
                        key='inbound:'+m['id']
                        db.add(Task(tenant_id=tenant,student_id=c.student_id,title='Review inbound WhatsApp message',reason='Human response or reviewed AI draft required',priority=85,deadline=now()+timedelta(hours=2),owner_id=c.owner_id or 'unassigned',dedupe_key=key))
                    audit(db,p,'whatsapp.inbound',c.id,{'type':m.get('type'),'identity_status':resolved['status']});db.flush()
                for status in value.get('statuses',[]):
                    o=db.scalar(select(Outbox).where(Outbox.tenant_id==tenant,Outbox.provider_id==status.get('id')))
                    if o:
                        state=status.get('status','').upper();ranks={'SENT':1,'DELIVERED':2,'READ':3}
                        if state in ranks and ranks.get(state,0)>ranks.get(o.status,0): o.status=state
                        elif state=='FAILED' and o.status not in ['DELIVERED','READ']: o.status='FAILED'
        db.commit()
    return {'received':True}

@app.post('/events/{id}/capture-link')
def capture_link(id:str,p:P,db:D,channel:Literal["event","campus"]="event"):
    require(p,*WRITE);e=must(db,Event,p,id)
    notice=os.getenv('PRIVACY_NOTICE_VERSION')
    if not notice or not os.getenv('PRIVACY_NOTICE_TEXT'): raise HTTPException(503,'Approved privacy notice must be configured')
    import jwt
    t=jwt.encode({'sub':e.id,'tenant_id':p.tenant_id,'notice_version':notice,'channel':channel,'iss':'awli-capture','aud':'awli-capture','iat':now(),'exp':now()+timedelta(days=7)},os.environ['AUTH_SECRET'],algorithm='HS256')
    return {'path':'/capture?ticket='+t,'expires_in_days':7}
def capture_ticket(ticket):
    import jwt
    try:return jwt.decode(ticket,os.environ['AUTH_SECRET'],algorithms=['HS256'],issuer='awli-capture',audience='awli-capture',options={'require':['exp','sub','tenant_id','notice_version','iat']})
    except Exception:raise HTTPException(403,'Registration link has expired or is invalid')
@app.get('/public/capture')
def capture_info(ticket:str):
    c=capture_ticket(ticket)
    if c['notice_version']!=os.getenv('PRIVACY_NOTICE_VERSION'): raise HTTPException(409,'Notice changed. Request a fresh registration link.')
    with Session() as db:
        scope(db,c['tenant_id']);p=Principal(c['tenant_id'],'capture','integration');e=must(db,Event,p,c['sub'])
        return {'event':e.name,'notice':os.getenv('PRIVACY_NOTICE_TEXT',''),'notice_version':c['notice_version']}
@app.post('/public/capture',status_code=202)
def public_capture(body:S.CaptureInput,ticket:str):
    c=capture_ticket(ticket)
    if c['notice_version']!=os.getenv('PRIVACY_NOTICE_VERSION'):raise HTTPException(409,'Notice changed. Request a fresh registration link.')
    phone=normalise('phone',body.phone)
    with Session() as db:
        scope(db,c['tenant_id']);p=Principal(c['tenant_id'],'capture','integration');must(db,Event,p,c['sub'])
        existing=db.scalar(select(Capture).where(Capture.tenant_id==p.tenant_id,Capture.event_id==c['sub'],Capture.phone==phone,Capture.name==body.name))
        if not existing:
            db.add(Capture(tenant_id=p.tenant_id,event_id=c['sub'],name=body.name,phone=phone,profile={'qualification':body.qualification,'programme_interest':body.programme_interest,'capture_channel':c.get('channel','event')},minor=body.minor,marketing=body.marketing,ai_processing=body.ai_processing,notice_version=c['notice_version']));audit(db,p,'capture.received');db.commit()
    # No identity lookup result or lead ID is disclosed publicly.
    return {'status':'RECEIVED','message':'Thank you. A recruiter will review your registration. No admission or award decision has been made.'}
@app.get('/captures')
def captures(p:P,db:D):
    require(p,*WRITE);return {'items':[record(c) for c in rows(db,Capture,p.tenant_id)]}
@app.post('/captures/{id}/resolve')
def review_capture(id:str,body:S.CaptureReview,p:P,db:D):
    require(p,'manager','recruiter');c=must(db,Capture,p,id)
    if c.status=='RESOLVED':return {'student_id':c.student_id,'status':'RESOLVED'}
    r=resolve(db,p,'phone',c.phone)
    if body.student_id:
        s=must(db,Student,p,body.student_id)
        # A recruiter supplies evidence after identity confirmation; never use names alone.
    else:
        if r['status']!='NEW':raise HTTPException(409,'Existing identity candidates require explicit student selection after verification')
        s=Student(tenant_id=p.tenant_id,name=c.name,profile=c.profile,minor=c.minor,owner_id=p.user_id);db.add(s);db.flush()
        db.add(Identity(tenant_id=p.tenant_id,student_id=s.id,kind='phone',value=c.phone,verified=False))
    if c.minor and not s.minor: s.minor=True;s.guardian_verified=False
    part=db.scalar(select(Participation).where(Participation.tenant_id==p.tenant_id,Participation.student_id==s.id,Participation.event_id==c.event_id))
    if not part:db.add(Participation(tenant_id=p.tenant_id,student_id=s.id,event_id=c.event_id,created_at=c.created_at));db.add(Touchpoint(tenant_id=p.tenant_id,student_id=s.id,event_id=c.event_id,school_id=s.school_id,kind='campus_capture' if c.profile.get('capture_channel')=='campus' else 'qr_capture',created_at=c.created_at))
    # An unchecked optional box is not a withdrawal of a previous consent.
    for purpose,granted in [('service',True),('marketing',c.marketing),('ai_processing',c.ai_processing)]:
        if granted:db.add(Consent(tenant_id=p.tenant_id,student_id=s.id,purpose=purpose,channel='all' if purpose=='ai_processing' else 'whatsapp',granted=True,created_at=c.created_at,notice_version=c.notice_version,evidence='Capture '+c.id+'; identity review: '+body.evidence,actor_id=p.user_id))
    c.student_id=s.id;c.status='RESOLVED';audit(db,p,'capture.resolved',c.id,{'student_id':s.id});db.flush();return {'student_id':s.id,'status':'RESOLVED'}

@app.patch('/students/{id}')
def edit_student(id:str,body:S.StudentEdit,p:P,db:D):
    require(p,*WRITE);s=must(db,Student,p,id)
    values=body.model_dump(exclude_unset=True,exclude={'evidence'})
    if 'school_id' in values:
        school_id=values.pop('school_id')
        if school_id:must(db,School,p,school_id)
        s.school_id=school_id
    s.profile={**s.profile,**values};audit(db,p,'student.profile_updated',id,{'fields':list(values),'evidence':body.evidence})
    return student_view(db,p,s)

@app.patch('/identities/{id}')
def verify_identity(id:str,body:S.IdentityReview,p:P,db:D):
    require(p,'manager','admin');identity=must(db,Identity,p,id)
    identity.verified=body.verified;identity.shared=body.shared
    audit(db,p,'identity.reviewed',identity.student_id,{'evidence':body.evidence,'verified':body.verified,'shared':body.shared})
    return record(identity)

@app.patch('/applications/{id}/documents')
def application_documents(id:str,body:S.ApplicationEdit,p:P,db:D):
    require(p,*WRITE,'admissions');a=must(db,Application,p,id)
    a.missing_documents=[x.strip() for x in body.missing_documents if x.strip()]
    audit(db,p,'application.documents_updated',id,{'missing_count':len(a.missing_documents)})
    return record(a)

@app.patch('/drafts/{id}')
def edit_draft(id:str,body:S.DraftEdit,p:P,db:D):
    require(p,'manager','recruiter');d=must(db,Draft,p,id)
    if db.scalar(select(Outbox).where(Outbox.tenant_id==p.tenant_id,Outbox.draft_id==id)):raise HTTPException(409,'Queued drafts are immutable. Create a new draft.')
    if d.status in ['SENT','CANCELLED']:raise HTTPException(409,'Draft cannot be edited')
    d.body=body.body;d.status='DRAFT';d.approved_by=None
    audit(db,p,'draft.edited_approval_reset',id);return record(d)

@app.get('/events/{id}/participants')
def event_participants(id:str,p:P,db:D):
    require(p,*STAFF);must(db,Event,p,id)
    parts=db.scalars(select(Participation).where(Participation.tenant_id==p.tenant_id,Participation.event_id==id)).all()
    return {'items':[{**record(x),'student_name':must(db,Student,p,x.student_id).name} for x in parts]}

@app.get('/events/{id}')
def event_detail(id:str,p:P,db:D):
    require(p,*STAFF);e=must(db,Event,p,id)
    school_records=db.scalars(select(SchoolEvent).where(SchoolEvent.tenant_id==p.tenant_id,SchoolEvent.event_id==id)).all()
    return {**record(e),'funnel':event_funnel(db,p,e),'schools':[{**record(x),'school_name':must(db,School,p,x.school_id).name} for x in school_records]}

@app.post('/events/{id}/schools')
def event_school(id:str,body:S.EventSchoolInput,p:P,db:D):
    require(p,*WRITE);must(db,Event,p,id);must(db,School,p,body.school_id)
    link=db.scalar(select(SchoolEvent).where(SchoolEvent.tenant_id==p.tenant_id,SchoolEvent.event_id==id,SchoolEvent.school_id==body.school_id))
    if not link:
        link=SchoolEvent(tenant_id=p.tenant_id,event_id=id,school_id=body.school_id);db.add(link)
    link.status=body.status;db.flush();audit(db,p,'event.school_status',id,{'school_id':body.school_id,'status':body.status,'evidence':body.evidence})
    return record(link)

@app.post('/events/{id}/followups')
def event_followup(id:str,body:S.EventFollowup,p:P,db:D):
    require(p,*WRITE);must(db,Event,p,id);s=must(db,Student,p,body.student_id)
    part=db.scalar(select(Participation).where(Participation.tenant_id==p.tenant_id,Participation.event_id==id,Participation.student_id==s.id))
    if not part:raise HTTPException(409,'Register the student in this event before recording follow-up')
    t=Touchpoint(tenant_id=p.tenant_id,event_id=id,student_id=s.id,school_id=s.school_id,kind=body.kind);db.add(t);db.flush()
    audit(db,p,'event.followup_recorded',t.id,{'event_id':id,'student_id':s.id,'kind':body.kind,'evidence':body.evidence})
    return record(t)
