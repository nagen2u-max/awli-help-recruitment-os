import os
from sqlalchemy import create_engine, select, text, event
from sqlalchemy.orm import sessionmaker
from .models import Base
URL=os.getenv('DATABASE_URL','sqlite:///./awli.db')
engine=create_engine(URL, connect_args={'check_same_thread':False} if URL.startswith('sqlite') else {}, pool_pre_ping=True)
if URL.startswith('sqlite'):
    @event.listens_for(engine,'connect')
    def fk(conn,_): conn.execute('PRAGMA foreign_keys=ON')
Session=sessionmaker(engine, expire_on_commit=False)
def scope(db, tenant):
    if engine.dialect.name=='postgresql': db.execute(text("SELECT set_config('app.tenant_id', :tenant, true)"),{'tenant':tenant})
def rows(db, model, tenant): return db.scalars(select(model).where(model.tenant_id==tenant)).all()
def get(db, model, tenant, id):
    return db.scalar(select(model).where(model.tenant_id==tenant,model.id==id))
