"""Explicit synthetic seed. Never invoked by the API or production startup."""
import os, argparse, secrets, jwt
from sqlalchemy import select
from datetime import timedelta
from .models import *
from .db import engine,Session,scope
from .engines import LEAD_WEIGHTS,SCHOOL_WEIGHTS

def seed():
    if os.getenv('DEMO_MODE')!='true': raise RuntimeError('Set DEMO_MODE=true only for a synthetic sandbox')
    Base.metadata.create_all(engine)
    with Session() as db:
        tenant='help-pilot';scope(db,tenant)
        if db.get(Tenant,tenant):
            # Preserve IDs and linked synthetic records when changing the demo pilot.
            school=db.get(School,'school-pilot') or db.get(School,'school-sri-ayesha')
            if school and school.tenant_id==tenant and school.profile.get('synthetic') is True and school.name in ['Sri Ayesha · pilot placeholder','St. Marion International School · pilot placeholder']:
                school.name='Sri Bestari Private School · pilot placeholder'
                school.profile={**school.profile,'relationship_note':'User-selected pilot. School identity, HELP relationship and contact permission require verification.'}
                for campaign in db.scalars(select(Campaign).where(Campaign.tenant_id==tenant,Campaign.name.in_(['Sri Ayesha counselling follow-up · draft','St. Marion International School counselling follow-up · draft']))):
                    campaign.name='Sri Bestari Private School counselling follow-up · draft'
                db.add(Audit(tenant_id=tenant,actor_id='seed',action='pilot.synthetic_school_changed',entity_id=school.id,details={'pilot':'Sri Bestari Private School','reason':'User requested pilot replacement; synthetic records only'}))
                db.commit()
            return
        db.add(Tenant(id=tenant,name='HELP University — synthetic pilot'));db.flush()
        s=School(id='school-pilot',tenant_id=tenant,name='Sri Bestari Private School · pilot placeholder',stage='QUALIFIED',owner_id='nagen',profile={'type':'Unverified','curriculum':'Unverified — confirm with school','location':'Unverified','relationship_note':'User-selected pilot. School identity, HELP relationship and contact permission require verification.','synthetic':True},signals={k:.7 for k in SCHOOL_WEIGHTS},last_engagement=now()-timedelta(days=40));db.add(s);db.flush()
        event=Event(id='event-law-demo',tenant_id=tenant,name='Law Olympiad · synthetic funnel',starts_at=now()-timedelta(days=10),cost=2500,profile={'synthetic':True});db.add(event);db.flush()
        for i,(name,interest,v) in enumerate([('Demo prospect 01','Business',.93),('Demo prospect 02','Psychology',.86),('Demo prospect 03','Law',.74),('Demo prospect 04','Computing',.64),('Demo prospect 05','Business',.49),('Demo prospect 06','Psychology',.24)]):
            st=Student(id=f'student-demo-{i+1}',tenant_id=tenant,name=name,school_id=s.id,owner_id='nagen',minor=False,profile={'qualification':'Form 5' if i%2==0 else 'IGCSE','programme_interest':interest,'preferred_intake':'2027-01','scholarship_interest':i%2==0,'source':'synthetic event capture','synthetic':True},signals={k:v for k in LEAD_WEIGHTS});db.add(st);db.flush()
            for purpose in ['service','marketing','ai_processing']: db.add(Consent(tenant_id=tenant,student_id=st.id,purpose=purpose,channel='all',granted=True,notice_version='DEMO-NOT-REAL-CONSENT',evidence='Synthetic test fixture only',actor_id='seed'))
            db.add(Touchpoint(tenant_id=tenant,student_id=st.id,school_id=s.id,event_id=event.id,kind='event_registration',created_at=now()-timedelta(days=10)))
            db.add(Participation(tenant_id=tenant,student_id=st.id,event_id=event.id,attended=i<4))
            if i==2: db.add(Application(id='application-demo-1',tenant_id=tenant,student_id=st.id,programme='Law',intake='2027-01',missing_documents=['Final academic transcript']))
        db.add(Knowledge(tenant_id=tenant,key='HELP-entry-placeholder',version=1,kind='entry',title='HELP entry requirements — awaiting verified source',source='demo: no official document supplied',content={'note':'Do not use for eligibility. Supply current HELP rules for authorised review.'},effective_from=now(),effective_until=now()+timedelta(days=90)))
        db.add(Campaign(tenant_id=tenant,name='Sri Bestari Private School counselling follow-up · draft',segment={'programme':'Business'},cadence_days=7))
        db.add(Audit(tenant_id=tenant,actor_id='seed',action='demo.initialised',details={'synthetic':True}));db.commit()
def token(tenant,user,role):
    secret=os.environ['AUTH_SECRET']
    if len(secret)<32: raise ValueError('Use a 32+ character AUTH_SECRET')
    return jwt.encode({'sub':user,'tenant_id':tenant,'role':role,'iat':now(),'exp':now()+timedelta(hours=1),'iss':'awli','aud':'awli-api'},secret,algorithm='HS256')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=['seed','token']);p.add_argument('--tenant',default='help-pilot');p.add_argument('--user',default='nagen');p.add_argument('--role',default='manager');a=p.parse_args()
    if a.action=='seed':seed();print('Synthetic demo seeded')
    else: print(token(a.tenant,a.user,a.role))
