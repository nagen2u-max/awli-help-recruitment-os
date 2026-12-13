from __future__ import annotations
from datetime import datetime, timezone
from uuid import uuid4
from sqlalchemy import String, Text, Integer, Float, Boolean, DateTime, JSON, ForeignKeyConstraint, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

def now(): return datetime.now(timezone.utc)
def uid(): return str(uuid4())
class Base(DeclarativeBase): pass
class Record:
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    tenant_id: Mapped[str] = mapped_column(String(36), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    __table_args__ = (UniqueConstraint('tenant_id','id'),)
class Tenant(Base):
    __tablename__='tenants'
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
class School(Record, Base):
    __tablename__='schools'
    name: Mapped[str] = mapped_column(String(200))
    stage: Mapped[str] = mapped_column(String(30), default='DISCOVERED')
    owner_id: Mapped[str | None] = mapped_column(String(100))
    profile: Mapped[dict] = mapped_column(JSON, default=dict)
    signals: Mapped[dict] = mapped_column(JSON, default=dict)
    last_engagement: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
class Student(Record, Base):
    __tablename__='students'
    name: Mapped[str] = mapped_column(String(200))
    school_id: Mapped[str | None] = mapped_column(String(36))
    owner_id: Mapped[str | None] = mapped_column(String(100))
    stage: Mapped[str] = mapped_column(String(30), default='LEAD')
    profile: Mapped[dict] = mapped_column(JSON, default=dict)
    signals: Mapped[dict] = mapped_column(JSON, default=dict)
    minor: Mapped[bool] = mapped_column(Boolean, default=True)
    guardian_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    do_not_contact: Mapped[bool] = mapped_column(Boolean, default=False)
    retention_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    __table_args__=(UniqueConstraint('tenant_id','id'), ForeignKeyConstraint(['tenant_id','school_id'],['schools.tenant_id','schools.id']))
class Identity(Record,Base):
    __tablename__='identities'
    student_id: Mapped[str] = mapped_column(String(36))
    kind: Mapped[str] = mapped_column(String(30))
    value: Mapped[str] = mapped_column(String(300))
    verified: Mapped[bool] = mapped_column(Boolean, default=False)
    shared: Mapped[bool] = mapped_column(Boolean, default=False)
    __table_args__=(UniqueConstraint('tenant_id','kind','value','student_id'),ForeignKeyConstraint(['tenant_id','student_id'],['students.tenant_id','students.id']))
class Consent(Record,Base):
    __tablename__='consents'
    student_id: Mapped[str] = mapped_column(String(36))
    purpose: Mapped[str] = mapped_column(String(40))
    channel: Mapped[str] = mapped_column(String(30))
    granted: Mapped[bool] = mapped_column(Boolean)
    notice_version: Mapped[str] = mapped_column(String(80))
    evidence: Mapped[str] = mapped_column(Text)
    actor_id: Mapped[str] = mapped_column(String(100))
    __table_args__=(ForeignKeyConstraint(['tenant_id','student_id'],['students.tenant_id','students.id']),)
class Event(Record,Base):
    __tablename__='events'
    name: Mapped[str] = mapped_column(String(200))
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    cost: Mapped[float] = mapped_column(Float, default=0)
    profile: Mapped[dict] = mapped_column(JSON, default=dict)
class Participation(Record,Base):
    __tablename__='participations'
    student_id: Mapped[str] = mapped_column(String(36))
    event_id: Mapped[str] = mapped_column(String(36))
    attended: Mapped[bool] = mapped_column(Boolean, default=False)
    __table_args__=(UniqueConstraint('tenant_id','student_id','event_id'),ForeignKeyConstraint(['tenant_id','student_id'],['students.tenant_id','students.id']),ForeignKeyConstraint(['tenant_id','event_id'],['events.tenant_id','events.id']))
class SchoolEvent(Record,Base):
    __tablename__='school_events'
    school_id: Mapped[str] = mapped_column(String(36))
    event_id: Mapped[str] = mapped_column(String(36))
    status: Mapped[str] = mapped_column(String(30), default='INVITED')
    __table_args__=(UniqueConstraint('tenant_id','school_id','event_id'),ForeignKeyConstraint(['tenant_id','school_id'],['schools.tenant_id','schools.id']),ForeignKeyConstraint(['tenant_id','event_id'],['events.tenant_id','events.id']))
class Application(Record,Base):
    __tablename__='applications'
    student_id: Mapped[str] = mapped_column(String(36))
    programme: Mapped[str] = mapped_column(String(200))
    intake: Mapped[str] = mapped_column(String(40))
    status: Mapped[str] = mapped_column(String(30), default='DRAFT')
    missing_documents: Mapped[list] = mapped_column(JSON, default=list)
    crm_id: Mapped[str | None] = mapped_column(String(100))
    __table_args__=(UniqueConstraint('tenant_id','crm_id'),UniqueConstraint('tenant_id','id'),ForeignKeyConstraint(['tenant_id','student_id'],['students.tenant_id','students.id']))
class Outcome(Record,Base):
    __tablename__='outcomes'
    application_id: Mapped[str] = mapped_column(String(36))
    kind: Mapped[str] = mapped_column(String(30))
    external_reference: Mapped[str] = mapped_column(String(200))
    value: Mapped[float | None] = mapped_column(Float)
    __table_args__=(UniqueConstraint('tenant_id','application_id','kind'),ForeignKeyConstraint(['tenant_id','application_id'],['applications.tenant_id','applications.id']))
class Touchpoint(Record,Base):
    __tablename__='touchpoints'
    student_id: Mapped[str] = mapped_column(String(36))
    event_id: Mapped[str | None] = mapped_column(String(36))
    school_id: Mapped[str | None] = mapped_column(String(36))
    campaign_id: Mapped[str | None] = mapped_column(String(36))
    kind: Mapped[str] = mapped_column(String(50))
    __table_args__=(ForeignKeyConstraint(['tenant_id','student_id'],['students.tenant_id','students.id']),ForeignKeyConstraint(['tenant_id','event_id'],['events.tenant_id','events.id']),ForeignKeyConstraint(['tenant_id','school_id'],['schools.tenant_id','schools.id']),ForeignKeyConstraint(['tenant_id','campaign_id'],['campaigns.tenant_id','campaigns.id']))
class Task(Record,Base):
    __tablename__='tasks'
    student_id: Mapped[str | None] = mapped_column(String(36))
    school_id: Mapped[str | None] = mapped_column(String(36))
    title: Mapped[str] = mapped_column(String(300))
    reason: Mapped[str] = mapped_column(Text, default='')
    priority: Mapped[int] = mapped_column(Integer, default=50)
    deadline: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    owner_id: Mapped[str] = mapped_column(String(100))
    status: Mapped[str] = mapped_column(String(30), default='OPEN')
    dedupe_key: Mapped[str | None] = mapped_column(String(200))
    __table_args__=(UniqueConstraint('tenant_id','dedupe_key'),ForeignKeyConstraint(['tenant_id','student_id'],['students.tenant_id','students.id']),ForeignKeyConstraint(['tenant_id','school_id'],['schools.tenant_id','schools.id']))
class Knowledge(Record,Base):
    __tablename__='knowledge'
    key: Mapped[str] = mapped_column(String(100))
    version: Mapped[int] = mapped_column(Integer)
    kind: Mapped[str] = mapped_column(String(30))
    title: Mapped[str] = mapped_column(String(200))
    source: Mapped[str] = mapped_column(Text)
    content: Mapped[dict] = mapped_column(JSON)
    effective_from: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    effective_until: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    last_verified: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    verified_by: Mapped[str | None] = mapped_column(String(100))
    status: Mapped[str] = mapped_column(String(30), default='DRAFT')
    confidence: Mapped[float] = mapped_column(Float, default=0)
    __table_args__=(UniqueConstraint('tenant_id','key','version'),)
class Conversation(Record,Base):
    __tablename__='conversations'
    student_id: Mapped[str | None] = mapped_column(String(36))
    channel: Mapped[str] = mapped_column(String(30), default='whatsapp')
    external_id: Mapped[str] = mapped_column(String(100))
    mode: Mapped[str] = mapped_column(String(30), default='HUMAN_PENDING')
    owner_id: Mapped[str | None] = mapped_column(String(100))
    last_inbound: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    __table_args__=(UniqueConstraint('tenant_id','external_id'),UniqueConstraint('tenant_id','id'),ForeignKeyConstraint(['tenant_id','student_id'],['students.tenant_id','students.id']))
class Message(Record,Base):
    __tablename__='messages'
    conversation_id: Mapped[str] = mapped_column(String(36))
    direction: Mapped[str] = mapped_column(String(10))
    body: Mapped[str] = mapped_column(Text)
    external_id: Mapped[str | None] = mapped_column(String(150))
    status: Mapped[str] = mapped_column(String(30), default='RECEIVED')
    __table_args__=(UniqueConstraint('tenant_id','external_id'),ForeignKeyConstraint(['tenant_id','conversation_id'],['conversations.tenant_id','conversations.id']))
class Draft(Record,Base):
    __tablename__='drafts'
    student_id: Mapped[str] = mapped_column(String(36))
    body: Mapped[str] = mapped_column(Text)
    purpose: Mapped[str] = mapped_column(String(30), default='service')
    status: Mapped[str] = mapped_column(String(30), default='DRAFT')
    approved_by: Mapped[str | None] = mapped_column(String(100))
    template_name: Mapped[str | None] = mapped_column(String(100))
    __table_args__=(UniqueConstraint('tenant_id','id'),ForeignKeyConstraint(['tenant_id','student_id'],['students.tenant_id','students.id']))
class Outbox(Record,Base):
    __tablename__='outbox'
    draft_id: Mapped[str] = mapped_column(String(36))
    status: Mapped[str] = mapped_column(String(30), default='PENDING')
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    provider_id: Mapped[str | None] = mapped_column(String(150))
    __table_args__=(UniqueConstraint('tenant_id','draft_id'),ForeignKeyConstraint(['tenant_id','draft_id'],['drafts.tenant_id','drafts.id']))
class Campaign(Record,Base):
    __tablename__='campaigns'
    name: Mapped[str] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(30), default='DRAFT')
    segment: Mapped[dict] = mapped_column(JSON, default=dict)
    cadence_days: Mapped[int] = mapped_column(Integer, default=7)
class Audit(Record,Base):
    __tablename__='audit_logs'
    actor_id: Mapped[str] = mapped_column(String(100))
    action: Mapped[str] = mapped_column(String(100))
    entity_id: Mapped[str | None] = mapped_column(String(100))
    details: Mapped[dict] = mapped_column(JSON, default=dict)
class Trace(Record,Base):
    __tablename__='agent_traces'
    actor_id: Mapped[str] = mapped_column(String(100))
    agent: Mapped[str] = mapped_column(String(60))
    tool: Mapped[str] = mapped_column(String(100))
    status: Mapped[str] = mapped_column(String(30))
    duration_ms: Mapped[int] = mapped_column(Integer, default=0)
    details: Mapped[dict] = mapped_column(JSON, default=dict)
class Config(Record,Base):
    __tablename__='configurations'
    key: Mapped[str] = mapped_column(String(100))
    version: Mapped[int] = mapped_column(Integer)
    value: Mapped[dict] = mapped_column(JSON)
    __table_args__=(UniqueConstraint('tenant_id','key','version'),)
class Capture(Record,Base):
    __tablename__='captures'
    event_id: Mapped[str] = mapped_column(String(36))
    name: Mapped[str] = mapped_column(String(200))
    phone: Mapped[str] = mapped_column(String(30))
    profile: Mapped[dict] = mapped_column(JSON)
    minor: Mapped[bool] = mapped_column(Boolean, default=True)
    marketing: Mapped[bool] = mapped_column(Boolean, default=False)
    ai_processing: Mapped[bool] = mapped_column(Boolean, default=False)
    notice_version: Mapped[str] = mapped_column(String(80))
    status: Mapped[str] = mapped_column(String(30), default='PENDING')
    student_id: Mapped[str | None] = mapped_column(String(36))
    __table_args__=(UniqueConstraint('tenant_id','event_id','phone','name'),ForeignKeyConstraint(['tenant_id','event_id'],['events.tenant_id','events.id']),ForeignKeyConstraint(['tenant_id','student_id'],['students.tenant_id','students.id']))

class RecommendationState(Record, Base):
    __tablename__ = 'recommendation_states'
    scope_key: Mapped[str] = mapped_column(String(100))
    student_id: Mapped[str | None] = mapped_column(String(36))
    school_id: Mapped[str | None] = mapped_column(String(36))
    fingerprint: Mapped[str] = mapped_column(String(64))
    generation: Mapped[int] = mapped_column(Integer, default=1)
    payload: Mapped[dict] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(String(30), default='ACTIVE')
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    __table_args__ = (
        UniqueConstraint('tenant_id', 'scope_key'),
        ForeignKeyConstraint(['tenant_id','student_id'], ['students.tenant_id','students.id']),
        ForeignKeyConstraint(['tenant_id','school_id'], ['schools.tenant_id','schools.id']),
    )
