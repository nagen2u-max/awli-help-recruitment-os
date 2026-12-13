"""Run once from a scheduler. Outbound sends are OFF by default."""
import os
import httpx
from sqlalchemy import select
from .models import Outbox,Draft,Message
from .db import Session,scope
from .auth import Principal
from .services import send_guard,must,audit
from fastapi import HTTPException

def run_once(tenant):
    if os.getenv('WHATSAPP_SEND_ENABLED')!='true': return {'status':'DISABLED'}
    token=os.environ['WHATSAPP_ACCESS_TOKEN'];phone=os.environ['WHATSAPP_PHONE_NUMBER_ID'];version=os.environ['META_GRAPH_VERSION']
    if not version.startswith('v') or not version[1:].replace('.','').isdigit(): raise ValueError('Invalid Graph API version')
    p=Principal(tenant,'outbox-worker','integration')
    # A SENDING row is never blindly retried: ambiguous provider failures need reconciliation.
    with Session() as db:
        scope(db,tenant)
        if db.bind.dialect.name != 'postgresql': raise RuntimeError('Live sending requires PostgreSQL row locking')
        o=db.scalar(select(Outbox).where(Outbox.tenant_id==tenant,Outbox.status=='PENDING').with_for_update(skip_locked=True))
        if not o: return {'status':'EMPTY'}
        d=must(db,Draft,p,o.draft_id)
        try: c=send_guard(db,p,d)
        except HTTPException:
            o.status='CANCELLED';audit(db,p,'outbox.blocked',o.id);db.commit();return {'status':'BLOCKED'}
        oid=o.id;o.status='SENDING';o.attempts+=1;db.commit()
    with Session() as db:
        scope(db,tenant);o=must(db,Outbox,p,oid);d=must(db,Draft,p,o.draft_id)
        try:
            # Check again immediately before dispatch so queued consent changes take effect.
            c=send_guard(db,p,d)
            r=httpx.post(f'https://graph.facebook.com/{version}/{phone}/messages',headers={'Authorization':'Bearer '+token},json={'messaging_product':'whatsapp','to':c.external_id,'type':'text','text':{'body':d.body}},timeout=15)
            r.raise_for_status();o.provider_id=r.json()['messages'][0]['id'];o.status='SENT';d.status='SENT';db.add(Message(tenant_id=tenant,conversation_id=c.id,external_id=o.provider_id,direction='OUT',body=d.body));audit(db,p,'outbox.sent',o.id)
        except HTTPException: o.status='CANCELLED'
        except Exception: o.status='RECONCILE';audit(db,p,'outbox.ambiguous',o.id)
        db.commit();return {'status':o.status}
if __name__=='__main__': print(run_once(os.environ['WHATSAPP_TENANT_ID']))
