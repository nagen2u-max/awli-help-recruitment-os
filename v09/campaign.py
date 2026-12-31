# v0.9 staging campaign workspace (appended to main.py).
import base64
import re

DEMO_NOTICE_VERSION = 'DEMO-CAPTURE-V09'
DEMO_NOTICE = ('Synthetic AWLI staging registration only. Do not enter real names, phone numbers, '
               'student or guardian information. Use the fictional choices shown. Consent is simulated. '
               'No messages, admissions decisions or CRM transfers are made.')

def demo_staging():
    return os.getenv('AWLI_ENV') == 'staging' and os.getenv('DEMO_MODE') == 'true'

def capture_notice():
    if demo_staging():
        return DEMO_NOTICE_VERSION, DEMO_NOTICE
    return os.getenv('PRIVACY_NOTICE_VERSION'), os.getenv('PRIVACY_NOTICE_TEXT')

def valid_demo_capture(body, phone):
    return (bool(re.fullmatch(r'Demo Prospect [0-9]{2}', body.name))
            and bool(re.fullmatch(r'\+120255501[0-9]{2}', phone))
            and body.qualification in {'SPM', 'IGCSE', 'UEC', 'Other'}
            and body.programme_interest in {'Business', 'Psychology', 'Law', 'Computing', 'Undecided'}
            and not body.ai_processing)

def registration_qr(url):
    # Render locally as a data URI. No external QR service receives the ticket.
    from io import BytesIO
    import qrcode
    from qrcode.image.svg import SvgPathImage
    image = qrcode.make(url, image_factory=SvgPathImage, box_size=10, border=4,
                        error_correction=qrcode.constants.ERROR_CORRECT_M)
    buf = BytesIO()
    image.save(buf)
    return 'data:image/svg+xml;base64,' + base64.b64encode(buf.getvalue()).decode('ascii')

def require_demo_workspace(p):
    require(p, *WRITE)
    if not demo_staging():
        raise HTTPException(403, 'Synthetic staging workspace only')

def eligibility(db, p, s):
    if s.profile.get('synthetic') is not True:
        return 'NOT_MARKED_SYNTHETIC'
    if s.do_not_contact:
        return 'DO_NOT_CONTACT'
    if s.minor and not s.guardian_verified:
        return 'GUARDIAN_REVIEW'
    if not consent(db, p, s, 'marketing'):
        return 'MARKETING_PERMISSION_MISSING'
    return 'DRAFT_REVIEW'

def delivery_readiness(db, p, s):
    # This is only a preview: the existing send guard remains authoritative.
    conversations = db.scalars(select(Conversation).where(
        Conversation.tenant_id == p.tenant_id, Conversation.student_id == s.id,
        Conversation.channel == 'whatsapp')).all()
    if len(conversations) != 1:
        return 'NO_UNAMBIGUOUS_CONVERSATION'
    c = conversations[0]
    match = resolve(db, p, 'phone', c.external_id)
    if match.get('status') != 'MATCHED' or match.get('student_id') != s.id:
        return 'IDENTITY_REVIEW'
    if c.mode != 'HUMAN_ACTIVE' or c.owner_id != p.user_id:
        return 'HUMAN_OWNERSHIP_REQUIRED'
    if not c.last_inbound or not timedelta(0) <= now()-utc(c.last_inbound) < timedelta(hours=24):
        return 'SERVICE_WINDOW_CLOSED'
    return 'APPROVAL_REQUIRED_SENDING_DISABLED'

def campaign_members(db, p, c):
    programme = (c.segment.get('programme') or '').casefold()
    return [s for s in rows(db, Student, p.tenant_id)
            if not programme or programme in (s.profile.get('programme_interest') or '').casefold()]

@app.get('/campaign-studio/overview')
def campaign_studio_overview(p:P, db:D):
    require_demo_workspace(p)
    return {'campaigns': [record(c) for c in rows(db, Campaign, p.tenant_id)],
            'events': [{'id': e.id, 'name': e.name} for e in rows(db, Event, p.tenant_id)],
            'captures_pending': sum(c.status == 'PENDING' for c in rows(db, Capture, p.tenant_id)),
            'captures_resolved': sum(c.status == 'RESOLVED' for c in rows(db, Capture, p.tenant_id)),
            'live_sending': False, 'external_crm': False}

@app.get('/campaign-studio/{id}/audience')
def campaign_audience(id:str, p:P, db:D):
    require_demo_workspace(p)
    c = must(db, Campaign, p, id)
    counts = {}
    results = []
    for s in campaign_members(db,p,c):
        status = eligibility(db,p,s)
        counts[status] = counts.get(status,0)+1
        if s.profile.get('synthetic') is True:
            results.append({'id':s.id,'name':s.name,'programme':s.profile.get('programme_interest'),
                            'status':status,'delivery':delivery_readiness(db,p,s) if status=='DRAFT_REVIEW' else 'BLOCKED'})
    audit(db,p,'campaign.audience_reviewed',id,{'counts':counts})
    return {'counts':counts,'items':results[:200],'total':sum(counts.values()),'shown':min(200,len(results)),
            'live_sending':False,'cadence_days':c.cadence_days}

class CampaignDraftReview(S.Input):
    student_id: str = S.Field(min_length=1, max_length=36)
    body: str = S.Field(min_length=10, max_length=4000)

@app.post('/campaign-studio/{id}/draft')
def campaign_save_draft(id:str, body:CampaignDraftReview, p:P, db:D):
    require_demo_workspace(p)
    c=must(db,Campaign,p,id)
    s=must(db,Student,p,body.student_id)
    if not any(member.id==s.id for member in campaign_members(db,p,c)) or eligibility(db,p,s)!='DRAFT_REVIEW':
        raise HTTPException(409,'Student is not eligible for this simulated campaign. Review consent and safeguards.')
    if engine.dialect.name=='postgresql':
        db.execute(text("SELECT pg_advisory_xact_lock(hashtext(:key)::bigint)"),
                   {'key':p.tenant_id+':campaign-draft:'+s.id})
    existing=db.scalar(select(Draft).where(Draft.tenant_id==p.tenant_id,Draft.student_id==s.id,
        Draft.purpose=='marketing',Draft.body==body.body,Draft.status=='DRAFT').limit(1))
    if existing:
        return {'id':existing.id,'status':'DRAFT','created':False,'sent':False}
    d=Draft(tenant_id=p.tenant_id,student_id=s.id,body=body.body,purpose='marketing')
    db.add(d);db.flush()
    audit(db,p,'campaign.draft_prepared',c.id,{'draft_id':d.id,'student_id':s.id})
    return {'id':d.id,'status':'DRAFT','created':True,'sent':False}

@app.get('/crm-preview')
def crm_preview(p:P, db:D):
    require_demo_workspace(p)
    require(p,'manager','admin')
    students={s.id:s for s in rows(db,Student,p.tenant_id) if s.profile.get('synthetic') is True}
    apps=rows(db,Application,p.tenant_id)
    items=[]
    for a in apps:
        if a.student_id not in students:
            continue
        items.append({'awli_application_id':a.id,'awli_student_id':a.student_id,
                      'student_name':students[a.student_id].name,'programme':a.programme,
                      'intake':a.intake,'application_status':a.status,
                      'documents_missing':len(a.missing_documents),
                      'crm_status':'REFERENCE_RECORDED' if a.crm_id else 'NO_CRM_REFERENCE',
                      'operation':'REVIEW_MAPPING' if a.crm_id else 'REVIEW_CREATE',
                      'external_transfer':False})
    # Count registrations separately from unique students and applications.
    registrations=[c for c in rows(db,Capture,p.tenant_id)
                   if (c.profile or {}).get('synthetic') is True]
    linked={c.student_id for c in registrations
            if c.status=='RESOLVED' and c.student_id in students}
    applicants=linked.intersection(a.student_id for a in apps)
    pipeline={
        'registrations':len(registrations),
        'pending':sum(c.status=='PENDING' for c in registrations),
        'students':len(linked),
        'without_application':len(linked-applicants),
        'applicants':len(applicants),
    }
    audit(db,p,'crm.mapping_previewed',details={'count':len(items)})
    return {'items':items[:200],'total':len(items),'excluded':len(apps)-len(items),
            'mode':'DRY_RUN','external_transfer':False,'pipeline':pipeline}
