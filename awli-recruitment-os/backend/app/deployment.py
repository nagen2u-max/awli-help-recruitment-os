"""Deterministic deployment gates. Never infer approval from an environment flag."""
import os
from urllib.parse import urlsplit
from sqlalchemy import text,inspect
from .models import Base

def configuration_errors(env=None):
    e=os.environ if env is None else env
    mode=e.get('AWLI_ENV','development');errors=[]
    if mode not in ['development','staging','production']:return ['Unknown AWLI_ENV']
    if mode=='production':errors.append('Production release is blocked: SSO, access scope and real-data privacy operations are not implemented')
    if mode in ['staging','production']:
        if not e.get('DATABASE_URL','').startswith('postgresql+psycopg://'):errors.append('Deployment requires PostgreSQL with the psycopg driver')
        if len(e.get('AUTH_SECRET',''))<48:errors.append('Deployment requires a private AUTH_SECRET of at least 48 characters')
        u=urlsplit(e.get('APP_ORIGIN',''))
        if u.scheme!='https' or not u.hostname or u.username or u.password or u.path not in ['', '/'] or u.query or u.fragment:errors.append('APP_ORIGIN must be an exact HTTPS origin without credentials, path, query or fragment')
        if e.get('APP_ORIGIN','').endswith('/'):errors.append('APP_ORIGIN must not end with a slash')
        if e.get('COOKIE_SECURE')!='true':errors.append('Deployment requires secure cookies')
    if mode=='staging':
        if e.get('DEMO_MODE')!='true':errors.append('This staging release supports synthetic data only')
        if e.get('AI_ENABLED','false')!='false' or e.get('WHATSAPP_SEND_ENABLED','false')!='false':errors.append('External AI and sending must remain disabled in staging')
    return errors

def database_checks(connection):
    connection.execute(text('SELECT 1'))
    missing=set(Base.metadata.tables)-set(inspect(connection).get_table_names())
    if missing:raise RuntimeError('Database schema is incomplete')
    if connection.dialect.name=='postgresql':
        versions=set(connection.execute(text('SELECT version FROM schema_migrations')).scalars())
        if versions!={1,2}:raise RuntimeError('Database migration version is incompatible')
        unsafe=connection.execute(text("SELECT rolsuper OR rolbypassrls OR rolcreatedb OR rolcreaterole FROM pg_roles WHERE rolname=current_user")).scalar_one()
        if unsafe:raise RuntimeError('Runtime database role is privileged')
        tables=connection.execute(text("SELECT c.relname,c.relrowsecurity,c.relforcerowsecurity,pg_get_userbyid(c.relowner)=current_user AS owned FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='public' AND c.relkind='r'")).all()
        scoped=set(Base.metadata.tables)
        for name,rls,forced,owned in tables:
            if name in scoped and (not rls or not forced or owned):raise RuntimeError('Runtime tenant isolation is not configured safely')
    return True
