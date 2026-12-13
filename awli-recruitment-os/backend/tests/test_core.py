import os,sys,json,hmac,hashlib
from datetime import timedelta
os.environ['DATABASE_URL']='sqlite://'
os.environ['AUTH_SECRET']='test-secret-not-for-production-123456789'
os.environ['DEMO_MODE']='true'
sys.path.insert(0,os.path.dirname(os.path.dirname(__file__)))
import pytest
from sqlalchemy import create_engine,select
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient
from app.models import *
from app import db as database
from app import main
from app.auth import Principal
from app.bootstrap import token
from app.engines import score,LEAD_WEIGHTS,SCHOOL_WEIGHTS,normalise,check_rule,nba
from app.services import resolve,attribution,send_guard
from app.agents import execute,schema,ALLOWED
@pytest.fixture(autouse=True)
def reset():
    eng=create_engine('sqlite://',connect_args={'check_same_thread':False},poolclass=StaticPool)
    from sqlalchemy import event
    @event.listens_for(eng,'connect')
    def fk(c,_): c.execute('PRAGMA foreign_keys=ON')
    database.engine=eng;main.engine=eng;database.Session.configure(bind=eng)
    Base.metadata.create_all(eng)
    with database.Session() as db:
        db.add_all([Tenant(id='help-pilot',name='HELP'),Tenant(id='other',name='Other')]);db.commit()
    yield
    eng.dispose()
@pytest.fixture
def client(): return TestClient(main.app)
def headers(role='manager',tenant='help-pilot'):return {'Authorization':'Bearer '+token(tenant,'tester',role)}
def make_student(c,**kw):
    r=c.post('/students',headers=headers(),json={'name':'Test student','minor':False,**kw});assert r.status_code==201,r.text;return r.json()['id']
def test_auth_and_tenant_isolation(client):
    id=make_student(client)
    assert client.get('/students').status_code==401
    assert client.get('/students/'+id,headers=headers(tenant='other')).status_code==404
    assert client.get('/students',headers=headers(tenant='other')).json()['total']==0
    assert client.get('/students',headers=headers('analyst')).status_code==403
@pytest.mark.parametrize('v,expected',[(0,'Cold'),(.39,'Cold'),(.4,'Warm'),(.59,'Warm'),(.6,'Qualified'),(.79,'Qualified'),(.8,'Hot'),(.89,'Hot'),(.9,'Priority'),(1,'Priority')])
def test_score_boundaries(v,expected):assert score({k:v for k in LEAD_WEIGHTS},LEAD_WEIGHTS)['category']==expected
def test_bad_scores_and_unknown():
    for v in [float('nan'),float('inf'),1.1,-.1]:
        with pytest.raises(ValueError):score({'academic_fit':v},LEAD_WEIGHTS)
    with pytest.raises(ValueError):score({}, {'x':99})
    assert score({},LEAD_WEIGHTS)['coverage']==0
    assert score({},LEAD_WEIGHTS)['score']==0
def test_no_agent_score_or_approval(client):
    id=make_student(client)
    assert client.put(f'/students/{id}/signals',headers=headers('recruiter'),json={'signals':{'academic_fit':1},'evidence':'Valid transcript'}).status_code==403
    a=client.post('/applications',headers=headers(),json={'student_id':id,'programme':'Business','intake':'2027-01'}).json()
    for role in ['admin','manager','recruiter','integration']:
        assert client.post(f"/applications/{a['id']}/outcomes",headers=headers(role),json={'kind':'OFFER','external_reference':'HELP-123'}).status_code==403
    assert client.post(f"/applications/{a['id']}/outcomes",headers=headers('admissions'),json={'kind':'OFFER','external_reference':'HELP-123'}).status_code==200
    assert client.post(f"/applications/{a['id']}/outcomes",headers=headers('admissions'),json={'kind':'OFFER','external_reference':'HELP-123'}).status_code==409

def test_knowledge_fail_closed(client):
    result=client.post('/rules/award/check',headers=headers(),json={'key':'not-supplied','facts':{'credits':10}}).json()
    assert result['status']=='UNKNOWN'
    k=Knowledge(id='k',tenant_id='help-pilot',key='x',version=1,kind='entry',title='test',source='official-test',content={'criteria':[{'field':'credits','op':'gte','value':5}]},effective_from=now()-timedelta(days=1),effective_until=now()+timedelta(days=1),status='VERIFIED',verified_by='verifier',last_verified=now())
    assert check_rule(k,{'credits':5})['status']=='POTENTIALLY_ELIGIBLE'
    assert check_rule(k,{})['status']=='UNKNOWN'
    assert check_rule(k,{'credits':4})['status']=='NOT_MATCHED'
    k.effective_until=now()-timedelta(seconds=1)
    assert check_rule(k,{'credits':10})['status']=='UNKNOWN'
def test_identity_shared_unverified_and_tenant(client):
    a=make_student(client);b=make_student(client,name='Sibling')
    payload={'kind':'phone','value':'012-3456789','verified':True}
    assert client.post(f'/students/{a}/identities',headers=headers(),json=payload).status_code==200
    assert client.post('/identity/resolve',headers=headers(),json=payload).json()['student_id']==a
    client.post(f'/students/{b}/identities',headers=headers(),json={**payload,'shared':True})
    assert client.post('/identity/resolve',headers=headers(),json=payload).json()['status']=='REVIEW'
    assert client.post('/identity/resolve',headers=headers(tenant='other'),json=payload).json()['status']=='NEW'
    assert normalise('phone','0060123456789')=='+60123456789'
def test_nba_consent_missing_documents_and_suppression(client):
    id=make_student(client)
    consent={'purpose':'service','channel':'all','granted':True,'notice_version':'1','evidence':'Signed notice test'}
    assert client.get('/students/'+id,headers=headers()).json()['next_best_action']['recommended_action']=='Review communication permission'
    client.post(f'/students/{id}/consents',headers=headers(),json=consent)
    client.post('/applications',headers=headers(),json={'student_id':id,'programme':'Law','intake':'2027-01','missing_documents':['transcript']})
    assert client.get('/students/'+id,headers=headers()).json()['next_best_action']['priority']==95
    r1=client.post(f'/priorities/student/{id}/accept',headers=headers()).json();r2=client.post(f'/priorities/student/{id}/accept',headers=headers()).json();assert r1['id']==r2['id']
    client.post(f'/students/{id}/suppress',headers=headers())
    assert client.get('/students/'+id,headers=headers()).json()['next_best_action']['priority']==0
def test_minor_guardrail(client):
    id=make_student(client,minor=True)
    client.post(f'/students/{id}/consents',headers=headers(),json={'purpose':'service','channel':'all','granted':True,'notice_version':'1','evidence':'Test signed consent'})
    assert client.get('/students/'+id,headers=headers()).json()['next_best_action']['recommended_action']=='Review communication permission'
    assert client.post(f'/students/{id}/guardian-verification',headers=headers('recruiter'),json={'evidence':'Guardian evidence'}).status_code==403
    assert client.post(f'/students/{id}/guardian-verification',headers=headers(),json={'evidence':'Guardian evidence'}).status_code==200
    assert client.get('/students/'+id,headers=headers()).json()['next_best_action']['recommended_action']=='Review nurture permission'
def test_attribution_dedup_and_unknown_roi(client):
    id=make_student(client)
    e=client.post('/events',headers=headers(),json={'name':'Law Olympiad','starts_at':now().isoformat(),'cost':100}).json()
    for _ in range(2): client.post(f"/events/{e['id']}/participants",headers=headers(),json={'student_id':id,'attended':True})
    assert client.get('/events',headers=headers()).json()['items'][0]['registrations']==1
    a=client.post('/applications',headers=headers(),json={'student_id':id,'programme':'Law','intake':'2027-01'}).json()
    client.post(f"/applications/{a['id']}/outcomes",headers=headers('admissions'),json={'kind':'ENROLMENT','external_reference':'enr-1'})
    analytics=client.get('/analytics',headers=headers()).json()
    assert analytics['enrolments']==1
    assert analytics['events'][0]['assisted_enrolments']==1
    # First lead capture predates event: event is assisted, not falsely primary.
    assert analytics['events'][0]['first_touch_enrolments']==0
    assert analytics['events'][0]['roi'] is None

def test_webhook_signature_dedup_and_stop(client,monkeypatch):
    monkeypatch.setenv('WHATSAPP_APP_SECRET','secret');monkeypatch.setenv('WHATSAPP_TENANT_ID','help-pilot');monkeypatch.setenv('WHATSAPP_PHONE_NUMBER_ID','phone-1')
    id=make_student(client);client.post(f'/students/{id}/identities',headers=headers(),json={'kind':'phone','value':'+60123456789','verified':True})
    payload={'entry':[{'changes':[{'value':{'metadata':{'phone_number_id':'phone-1'},'messages':[{'id':'wamid.1','from':'60123456789','timestamp':str(int(now().timestamp())),'type':'text','text':{'body':'STOP'}}]}}]}]}
    raw=json.dumps(payload).encode();sig='sha256='+hmac.new(b'secret',raw,hashlib.sha256).hexdigest()
    assert client.post('/webhooks/whatsapp',content=raw).status_code==403
    for _ in range(2): assert client.post('/webhooks/whatsapp',content=raw,headers={'X-Hub-Signature-256':sig}).status_code==200
    assert client.get('/students/'+id,headers=headers()).json()['do_not_contact'] is True
    with database.Session() as db: assert len(db.scalars(select(Message)).all())==1

def test_ai_disabled_and_tool_permissions(client):
    assert client.post('/command',headers=headers(),json={'query':'today','use_ai':True}).status_code==503
    with database.Session() as db:
        from fastapi import HTTPException
        with pytest.raises(HTTPException):execute(db,Principal('help-pilot','x','manager'),'campaign','calculate_lead_score',{})
    for names in ALLOWED.values():
        for name in names:
            assert schema(name)['strict'] is True
            assert schema(name)['parameters']['additionalProperties'] is False

def test_command_filters_and_crm_idempotence(client):
    id=make_student(client,programme_interest='Business',qualification='Form 5')
    r=client.post('/command',headers=headers(),json={'query':'Show Form 5 students interested in Business'});assert r.status_code==200,r.text;assert len(r.json()['result']['items'])==1
    data={'external_id':'CRM-1','student_id':id,'programme':'Business','intake':'2027-01','status':'SUBMITTED'}
    a=client.post('/integrations/crm/applications',headers=headers('integration'),json=data)
    b=client.post('/integrations/crm/applications',headers=headers('integration'),json=data)
    assert a.status_code==200,a.text;assert a.json()['id']==b.json()['id']

def test_public_capture_notice_privacy_and_review(client,monkeypatch):
    monkeypatch.setenv('PRIVACY_NOTICE_VERSION','test-1');monkeypatch.setenv('PRIVACY_NOTICE_TEXT','Synthetic notice for tests only')
    e=client.post('/events',headers=headers(),json={'name':'Capture test','starts_at':now().isoformat()}).json()
    link=client.post(f"/events/{e['id']}/capture-link",headers=headers()).json()['path'];ticket=link.split('ticket=')[1]
    body={'name':'Test capture','phone':'0123456789','qualification':'Form 5','programme_interest':'Business','minor':True,'service':True,'marketing':False,'ai_processing':False}
    for _ in range(2):
        r=client.post('/public/capture?ticket='+ticket,json=body);assert r.status_code==202,r.text;assert 'student_id' not in r.json()
    captures=client.get('/captures',headers=headers()).json()['items'];assert len(captures)==1
    r=client.post('/captures/'+captures[0]['id']+'/resolve',headers=headers(),json={'evidence':'Identity checked by recruiter'})
    assert r.status_code==200,r.text
    s=client.get('/students/'+r.json()['student_id'],headers=headers()).json();assert s['minor'];assert s['next_best_action']['recommended_action']=='Review communication permission'
    assert len(s['consents'])==1
    monkeypatch.setenv('PRIVACY_NOTICE_VERSION','test-2')
    assert client.post('/public/capture?ticket='+ticket,json=body).status_code==409

def test_send_guard_revocation_window_and_approval(client):
    id=make_student(client)
    permission={'purpose':'service','channel':'all','granted':True,'notice_version':'1','evidence':'Signed test notice'}
    client.post(f'/students/{id}/consents',headers=headers(),json=permission)
    d=client.post('/drafts',headers=headers(),json={'student_id':id,'body':'Would you like a counselling appointment?'}).json()
    with database.Session() as db:
        db.add(Identity(tenant_id='help-pilot',student_id=id,kind='phone',value='+60123456789',verified=True,shared=False))
        db.add(Conversation(tenant_id='help-pilot',student_id=id,external_id='+60123456789',mode='HUMAN_ACTIVE',owner_id='tester',last_inbound=now()));db.commit()
    assert client.post(f"/drafts/{d['id']}/queue",headers=headers()).status_code==409
    assert client.post(f"/drafts/{d['id']}/approve",headers=headers()).status_code==200
    assert client.post(f"/drafts/{d['id']}/queue",headers=headers()).status_code==200
    client.post(f'/students/{id}/consents',headers=headers(),json={**permission,'granted':False})
    from fastapi import HTTPException
    with database.Session() as db:
        with pytest.raises(HTTPException):send_guard(db,Principal('help-pilot','tester','manager'),db.get(Draft,d['id']))
    client.post(f'/students/{id}/consents',headers=headers(),json=permission)
    with database.Session() as db:
        c=db.scalar(select(Conversation));c.last_inbound=now()-timedelta(hours=24);db.commit()
        with pytest.raises(HTTPException):send_guard(db,Principal('help-pilot','tester','manager'),db.get(Draft,d['id']))

def test_cross_tenant_foreign_key(client):
    school=client.post('/schools',headers=headers(tenant='other'),json={'name':'Other school'}).json()
    assert client.post('/students',headers=headers(),json={'name':'A','school_id':school['id']}).status_code==404
    with database.Session() as db:
        db.add(Student(tenant_id='help-pilot',name='B',school_id=school['id']))
        from sqlalchemy.exc import IntegrityError
        with pytest.raises(IntegrityError):db.commit()

def test_priority_respects_channel_and_marketing_purpose(client):
    id=make_student(client)
    client.post(f'/students/{id}/consents',headers=headers(),json={'purpose':'service','channel':'whatsapp','granted':True,'notice_version':'1','evidence':'WhatsApp service consent only'})
    client.put(f'/students/{id}/signals',headers=headers(),json={'signals':{k:.9 for k in LEAD_WEIGHTS},'evidence':'Test scoring rubric evidence'})
    rec=client.get('/students/'+id,headers=headers()).json()['next_best_action']
    assert rec['recommended_action']=='Offer counselling on WhatsApp'
    client.put(f'/students/{id}/signals',headers=headers(),json={'signals':{k:0 for k in LEAD_WEIGHTS},'evidence':'Test scoring rubric evidence'})
    rec=client.get('/students/'+id,headers=headers()).json()['next_best_action']
    assert rec['recommended_action']=='Review nurture permission'

def test_recommendation_deadline_and_completion_are_stable(client):
    id=make_student(client)
    first=client.get('/students/'+id,headers=headers()).json()['next_best_action']
    again=client.get('/students/'+id,headers=headers()).json()['next_best_action']
    assert first['deadline']==again['deadline']
    task=client.post(f'/priorities/student/{id}/accept',headers=headers()).json()
    duplicate=client.post(f'/priorities/student/{id}/accept',headers=headers()).json()
    assert duplicate['id']==task['id']
    assert client.patch('/tasks/'+task['id'],headers=headers(),json={'status':'DONE'}).status_code==200
    rec=client.get('/students/'+id,headers=headers()).json()['next_best_action']
    assert rec['priority']==0 and rec['status']=='DONE'
    assert client.post(f'/priorities/student/{id}/accept',headers=headers()).json()['id']==task['id']
    with database.Session() as db:
        state=db.scalar(select(RecommendationState));state.completed_at=now()-timedelta(days=8);db.commit()
    resumed=client.get('/students/'+id,headers=headers()).json()['next_best_action']
    assert resumed['generation']==2 and resumed['priority']>0

def test_late_offer_and_new_application_do_not_downgrade_enrolment(client):
    id=make_student(client)
    a=client.post('/applications',headers=headers(),json={'student_id':id,'programme':'Law','intake':'2027-01'}).json()
    for kind in ['ENROLMENT','OFFER']:
        assert client.post(f"/applications/{a['id']}/outcomes",headers=headers('admissions'),json={'kind':kind,'external_reference':kind+'-123'}).status_code==200
    client.post('/applications',headers=headers(),json={'student_id':id,'programme':'Business','intake':'2027-05'})
    assert client.get('/students/'+id,headers=headers()).json()['stage']=='ENROLLED'
    assert next(x for x in client.get('/applications',headers=headers()).json()['items'] if x['id']==a['id'])['status']=='ENROLLED'

def test_consent_timestamp_tie_withdrawal_wins(client):
    from app.services import consent
    id=make_student(client);stamp=now()
    with database.Session() as db:
        for granted in [False,True]:
            db.add(Consent(tenant_id='help-pilot',student_id=id,purpose='service',channel='whatsapp',granted=granted,created_at=stamp,notice_version='test',evidence='Signed notice',actor_id='tester'))
        db.commit()
        assert not consent(db,Principal('help-pilot','tester','manager'),db.get(Student,id))

def test_delayed_capture_cannot_restore_withdrawn_consent(client):
    from app.services import consent
    id=make_student(client)
    e=client.post('/events',headers=headers(),json={'name':'Capture','starts_at':now().isoformat()}).json()
    with database.Session() as db:
        c=Capture(tenant_id='help-pilot',event_id=e['id'],name='Test student',phone='+60123456789',profile={'qualification':'Form 5','programme_interest':'Law'},minor=False,marketing=True,ai_processing=False,notice_version='test',created_at=now()-timedelta(days=1))
        db.add(c);db.flush();cid=c.id
        db.add(Consent(tenant_id='help-pilot',student_id=id,purpose='marketing',channel='all',granted=False,notice_version='test',evidence='Withdrawal',actor_id='tester'));db.commit()
    response=client.post('/captures/'+cid+'/resolve',headers=headers(),json={'student_id':id,'evidence':'Identity checked with student'})
    assert response.status_code==200,response.text
    with database.Session() as db:
        s=db.get(Student,id);p=Principal('help-pilot','tester','manager')
        assert not consent(db,p,s,'marketing')
        assert not consent(db,p,s,'service','phone')

def test_handoff_cannot_steal_owned_or_opted_out_thread(client):
    id=make_student(client)
    with database.Session() as db:
        c=Conversation(tenant_id='help-pilot',student_id=id,external_id='+60123456789',owner_id='another-recruiter',mode='HUMAN_ACTIVE');db.add(c);db.flush();cid=c.id;db.commit()
    assert client.post('/conversations/'+cid+'/handoff',headers=headers(),json={'mode':'HUMAN_ACTIVE'}).status_code==409
    with database.Session() as db:
        c=db.get(Conversation,cid);c.owner_id=None;c.mode='OPTED_OUT';db.commit()
    assert client.post('/conversations/'+cid+'/handoff',headers=headers(),json={'mode':'HUMAN_ACTIVE'}).status_code==409

@pytest.mark.parametrize('criteria',[None,'credits',{},[None],[{'field':'credits','op':'gte','value':True}],[{'field':'credits','op':'gte','value':'5'}]])
def test_malformed_verified_rules_fail_closed(criteria):
    from types import SimpleNamespace
    item=SimpleNamespace(status='VERIFIED',verified_by='tester',last_verified=now(),effective_from=now()-timedelta(days=1),effective_until=now()+timedelta(days=1),content={'criteria':criteria})
    assert check_rule(item,{'credits':8})['status']=='UNKNOWN'

def test_timezone_and_numeric_types_are_enforced(client):
    assert client.post('/events',headers=headers(),json={'name':'Naive event','starts_at':'2027-01-01T09:00:00'}).status_code==422
    id=make_student(client)
    assert client.put('/students/'+id+'/signals',headers=headers(),json={'signals':{'academic_fit':True},'evidence':'Invalid boolean score'}).status_code==422

def test_draft_edit_resets_approval_and_school_stage_is_explicit(client):
    id=make_student(client)
    draft=client.post('/drafts',headers=headers(),json={'student_id':id,'body':'Original message'}).json()
    client.post('/drafts/'+draft['id']+'/approve',headers=headers())
    edit=client.patch('/drafts/'+draft['id'],headers=headers(),json={'body':'Updated message'}).json()
    assert edit['status']=='DRAFT' and edit['approved_by'] is None
    school=client.post('/schools',headers=headers(),json={'name':'Pilot school'}).json()
    engage=client.post('/schools/'+school['id']+'/engage',headers=headers(),json={'evidence':'Counsellor introduction recorded'}).json()
    assert engage['stage']=='DISCOVERED'


def test_verified_identity_unlocks_review_without_bypassing_ownership(client):
    id=make_student(client)
    with database.Session() as db:
        c=Conversation(tenant_id='help-pilot',external_id='+60123456789',mode='IDENTITY_REVIEW');db.add(c);db.flush();cid=c.id;db.commit()
    url='/conversations/'+cid+'/handoff'
    assert client.post(url,headers=headers(),json={'mode':'HUMAN_ACTIVE'}).status_code==409
    client.post('/students/'+id+'/identities',headers=headers(),json={'kind':'phone','value':'60123456789','verified':True})
    result=client.post(url,headers=headers(),json={'mode':'HUMAN_ACTIVE'})
    assert result.status_code==200 and result.json()['student_id']==id
    other={'Authorization':'Bearer '+token('help-pilot','other-recruiter','recruiter')}
    assert client.post(url,headers=other,json={'mode':'HUMAN_ACTIVE'}).status_code==409
    with database.Session() as db:
        identity=db.scalar(select(Identity));identity.shared=True;db.commit()
    assert client.post(url,headers=headers(),json={'mode':'HUMAN_ACTIVE'}).status_code==409

def test_unresolved_whatsapp_stop_survives_identity_resolution(client,monkeypatch):
    monkeypatch.setenv('WHATSAPP_APP_SECRET','secret');monkeypatch.setenv('WHATSAPP_TENANT_ID','help-pilot');monkeypatch.setenv('WHATSAPP_PHONE_NUMBER_ID','phone-1')
    def inbound(text,mid):
        payload={'entry':[{'changes':[{'value':{'metadata':{'phone_number_id':'phone-1'},'messages':[{'id':mid,'from':'60123456789','timestamp':str(int(now().timestamp())),'type':'text','text':{'body':text}}]}}]}]}
        raw=json.dumps(payload).encode();sig='sha256='+hmac.new(b'secret',raw,hashlib.sha256).hexdigest()
        return client.post('/webhooks/whatsapp',content=raw,headers={'X-Hub-Signature-256':sig,'Content-Type':'application/json'})
    assert inbound('STOP','stop-unresolved').status_code==200
    id=make_student(client)
    client.post('/students/'+id+'/identities',headers=headers(),json={'kind':'phone','value':'+60123456789','verified':True})
    assert inbound('Hello','after-stop').status_code==200
    c=client.get('/conversations',headers=headers()).json()['items'][0]
    assert c['mode']=='OPTED_OUT'
    assert client.post('/conversations/'+c['id']+'/handoff',headers=headers(),json={'mode':'HUMAN_ACTIVE'}).status_code==409

def test_event_funnel_deduplicates_students_and_requires_event_followup(client):
    sid=make_student(client)
    e=client.post('/events',headers=headers(),json={'name':'Law Olympiad cohort','starts_at':now().isoformat()}).json();eid=e['id']
    # An earlier application must not become a new event conversion.
    old=client.post('/applications',headers=headers(),json={'student_id':sid,'programme':'Earlier Law','intake':'2027-01'}).json()
    assert client.post('/events/'+eid+'/followups',headers=headers(),json={'student_id':sid,'evidence':'Not registered yet'}).status_code==409
    for _ in range(2):
        assert client.post('/events/'+eid+'/participants',headers=headers(),json={'student_id':sid,'attended':True}).status_code==200
    task=client.post('/tasks',headers=headers(),json={'student_id':sid,'title':'Unrelated task','deadline':now().isoformat()}).json()
    client.patch('/tasks/'+task['id'],headers=headers(),json={'status':'DONE'})
    command=client.post('/command',headers=headers(),json={'query':"Which Law Olympiad participants haven't received follow-up?"}).json()
    assert any(s['id']==sid for s in command['result']['items'])
    assert client.get('/events/'+eid,headers=headers()).json()['funnel']['students_with_applications']==0
    for programme in ['Law A','Law B']:
        a=client.post('/applications',headers=headers(),json={'student_id':sid,'programme':programme,'intake':'2027-05'}).json()
        for kind in ['OFFER','ENROLMENT']:
            client.post('/applications/'+a['id']+'/outcomes',headers=headers('admissions'),json={'kind':kind,'external_reference':programme+kind})
    for _ in range(2):
        client.post('/events/'+eid+'/followups',headers=headers(),json={'student_id':sid,'kind':'event_counselling','evidence':'Counselling session completed'})
    funnel=client.get('/events/'+eid,headers=headers()).json()['funnel']
    assert [funnel[k] for k in ['registered_students','attended_students','followed_up_students','counselled_students','students_with_applications','students_with_offers','students_enrolled']]==[1]*7
    assert funnel['awaiting_followup_ids']==[]
    command=client.post('/command',headers=headers(),json={'query':"Which Law Olympiad participants haven't received follow-up?"}).json()
    assert command['result']['items']==[]
    parts=client.get('/events/'+eid+'/participants',headers=headers()).json()['items']
    assert len(parts)==1 and parts[0]['student_name']=='Test student'
    assert client.get('/events/'+eid,headers=headers(tenant='other')).status_code==404
    assert client.post('/events/'+eid+'/followups',headers=headers('analyst'),json={'student_id':sid,'evidence':'Forbidden activity'}).status_code==403

def test_event_schools_update_without_duplicate_or_cross_tenant_link(client):
    e=client.post('/events',headers=headers(),json={'name':'Campus visit','starts_at':now().isoformat()}).json()
    school=client.post('/schools',headers=headers(),json={'name':'Pilot school'}).json()
    for status in ['INVITED','CONFIRMED','PARTICIPATED']:
        response=client.post('/events/'+e['id']+'/schools',headers=headers(),json={'school_id':school['id'],'status':status,'evidence':'Recorded school response'})
        assert response.status_code==200
    detail=client.get('/events/'+e['id'],headers=headers()).json()
    assert len(detail['schools'])==1 and detail['funnel']['participating_schools']==1
    assert client.post('/events/'+e['id']+'/schools',headers=headers(),json={'school_id':school['id'],'status':'APPROVED','evidence':'Invalid status'}).status_code==422
    with database.Session() as db:
        foreign=School(tenant_id='other',name='Foreign school');db.add(foreign);db.flush();fid=foreign.id;db.commit()
    assert client.post('/events/'+e['id']+'/schools',headers=headers(),json={'school_id':fid,'status':'INVITED','evidence':'Invalid tenant link'}).status_code==404

def test_readiness_requires_complete_schema(client):
    assert client.get('/live').status_code==200
    assert client.get('/ready').status_code==200
    RecommendationState.__table__.drop(database.engine)
    assert client.get('/ready').status_code==503

def test_staging_configuration_fails_closed():
    from app.deployment import configuration_errors
    valid={'AWLI_ENV':'staging','DATABASE_URL':'postgresql+psycopg://app:private@db/awli','AUTH_SECRET':'x'*48,'APP_ORIGIN':'https://staging.example.test','COOKIE_SECURE':'true','DEMO_MODE':'true','AI_ENABLED':'false','WHATSAPP_SEND_ENABLED':'false'}
    assert configuration_errors(valid)==[]
    for key,value in [('DATABASE_URL','sqlite:///awli.db'),('AUTH_SECRET','short'),('APP_ORIGIN','http://example.test'),('COOKIE_SECURE','false'),('DEMO_MODE','false'),('AI_ENABLED','true'),('WHATSAPP_SEND_ENABLED','true'),('AWLI_ENV','production')]:
        assert configuration_errors({**valid,key:value}),key
    for origin in ['https://user:secret@example.test','https://example.test/path','https://example.test/','https://example.test?query=1']:
        assert configuration_errors({**valid,'APP_ORIGIN':origin})

def test_campus_registration_signed_attribution(client,monkeypatch):
    monkeypatch.setenv('PRIVACY_NOTICE_VERSION','test-campus');monkeypatch.setenv('PRIVACY_NOTICE_TEXT','Synthetic test notice')
    e=client.post('/events',headers=headers(),json={'name':'Campus demo','starts_at':now().isoformat()}).json()
    path=f"/events/{e['id']}/capture-link?channel=campus"
    assert client.post(path,headers=headers('analyst')).status_code==403
    assert client.post(path,headers=headers(tenant='other')).status_code==404
    ticket=client.post(path,headers=headers()).json()['path'].split('ticket=')[1]
    assert client.get('/public/capture?ticket='+ticket).json()['event']=='Campus demo'
    body={'name':'Synthetic campus prospect','phone':'0123456789','qualification':'Form 5','programme_interest':'Business','minor':True,'service':True,'marketing':False,'ai_processing':False}
    assert client.post('/public/capture?ticket='+ticket,json=body).status_code==202
    cap=client.get('/captures',headers=headers()).json()['items'][0]
    assert cap['profile']['capture_channel']=='campus'
    result=client.post('/captures/'+cap['id']+'/resolve',headers=headers(),json={'evidence':'Synthetic identity review'})
    assert result.status_code==200,result.text
    with database.Session() as db:
        touch=db.scalar(select(Touchpoint).where(Touchpoint.student_id==result.json()['student_id']))
        assert touch.kind=='campus_capture' and touch.event_id==e['id']
    detail=client.get('/events/'+e['id'],headers=headers()).json()
    assert detail['funnel']['campus_link_registrations']==1
