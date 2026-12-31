"""Isolated synthetic smoke check, no external network or persistent database."""
import os
os.environ.update(AWLI_ENV='staging', DEMO_MODE='true', DATABASE_URL='sqlite:///:memory:',
                  APP_ORIGIN='https://example.invalid', AUTH_SECRET='local-build-test-only-'+'x'*48)
from app.main import (
    campaign_studio_overview, campaign_audience, campaign_save_draft, CampaignDraftReview,
    crm_preview, capture_link, capture_info, public_capture, review_capture, valid_demo_capture,
    registration_qr, S, Principal, Session
)
from app.bootstrap import seed
from app.models import Student, Capture
from sqlalchemy import select
from fastapi import HTTPException
import base64, xml.etree.ElementTree as ET
from urllib.parse import parse_qs, urlparse

seed()
p=Principal('help-pilot','nagen','manager')
with Session() as db:
    overview=campaign_studio_overview(p,db)
    assert overview['live_sending'] is False and overview['external_crm'] is False
    campaign_id=overview['campaigns'][0]['id']
    audience=campaign_audience(campaign_id,p,db)
    assert audience['counts']['DRAFT_REVIEW']==2
    assert all(x['delivery']=='NO_UNAMBIGUOUS_CONVERSATION' for x in audience['items'])
    student_id=audience['items'][0]['id']
    body=CampaignDraftReview(student_id=student_id,body='Fictional demonstration follow-up message.')
    draft=campaign_save_draft(campaign_id,body,p,db)
    repeat=campaign_save_draft(campaign_id,body,p,db)
    assert draft['created'] and repeat['id']==draft['id'] and not repeat['created'] and not repeat['sent']
    student=db.get(Student,student_id);student.do_not_contact=True;db.flush()
    assert campaign_audience(campaign_id,p,db)['counts']['DO_NOT_CONTACT']==1
    try:
        campaign_save_draft(campaign_id,body,p,db)
        raise AssertionError('Suppressed recipient was allowed')
    except HTTPException as e:
        assert e.status_code==409
    mapping=crm_preview(p,db)
    assert mapping['total']==1 and mapping['mode']=='DRY_RUN' and mapping['external_transfer'] is False
    assert mapping['items'][0]['operation']=='REVIEW_CREATE'
    link=capture_link('event-law-demo',p,db,'event')
    assert link['expires_in_days']==7 and link['demo']
    qr=link['qr_data_uri']; assert qr.startswith('data:image/svg+xml;base64,')
    root=ET.fromstring(base64.b64decode(qr.split(',',1)[1]))
    assert root.tag.endswith('svg') and any(x.tag.endswith('path') for x in root.iter())
    ticket=parse_qs(urlparse(link['path']).query)['ticket'][0]
    db.commit()
assert capture_info(ticket)['demo'] is True
form=S.CaptureInput(name='Demo Prospect 01',phone='+12025550101',qualification='SPM',
                    programme_interest='Business',minor=True,service=True,marketing=True)
assert valid_demo_capture(form,'+12025550101')
assert not valid_demo_capture(form.model_copy(update={'name':'Actual Person'}),'+12025550101')
try:
    public_capture(form.model_copy(update={'name':'Actual Person'}),ticket)
    raise AssertionError('Non-demo name accepted')
except HTTPException as e:
    assert e.status_code==422
assert public_capture(form,ticket)['status']=='RECEIVED'
assert public_capture(form,ticket)['status']=='RECEIVED'
with Session() as db:
    captures=db.scalars(select(Capture)).all()
    assert len(captures)==1 and captures[0].profile['synthetic'] is True
    pending=crm_preview(p,db)['pipeline']
    assert pending==dict(registrations=1,pending=1,students=0,without_application=0,applicants=0)
    result=review_capture(captures[0].id,S.CaptureReview(evidence='Synthetic fixture identity review'),p,db)
    assert result['status']=='RESOLVED'
    s=db.get(Student,result['student_id']); assert s.profile['synthetic'] is True and s.minor and not s.guardian_verified
    updated=campaign_audience(campaign_id,p,db)
    assert updated['counts']['GUARDIAN_REVIEW']==1
    from app.main import create_application
    assert crm_preview(p,db)['pipeline']==dict(registrations=1,pending=0,students=1,without_application=1,applicants=0)
    for programme in ('Business','Psychology'):
        application=create_application(S.ApplicationCreate(student_id=s.id,programme=programme,intake='Demo 2027'),p,db)
        preview=crm_preview(p,db)
        assert preview['pipeline']==dict(registrations=1,pending=0,students=1,without_application=0,applicants=1)
        assert any(i['awli_application_id']==application['id'] and i['awli_student_id']==s.id
                   and i['operation']=='REVIEW_CREATE' and not i['external_transfer'] for i in preview['items'])
    assert preview['total']==3 and not preview['external_transfer']
    db.rollback()
print('v0.9 isolated campaign, capture, QR and CRM checks passed')
