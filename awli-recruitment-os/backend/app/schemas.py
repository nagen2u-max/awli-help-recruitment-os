from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field, ConfigDict, AwareDatetime, StrictFloat
class Input(BaseModel):
    model_config=ConfigDict(extra='forbid',allow_inf_nan=False,str_strip_whitespace=True)
class StudentCreate(Input):
    name:str=Field(min_length=1,max_length=200)
    school_id:str|None=None
    qualification:str|None=None
    programme_interest:str|None=None
    career_interest:str|None=None
    preferred_intake:str|None=None
    campus:str|None=None
    budget:float|None=Field(default=None,ge=0)
    scholarship_interest:bool=False
    source:str=Field(default='manual',max_length=100)
    minor:bool=True
class SchoolCreate(Input):
    name:str=Field(min_length=1,max_length=200)
    type:str='International/private'
    curriculum:str='Unverified'
    location:str='Unverified'
class Signals(Input):
    signals:dict[str,StrictFloat|None]
    evidence:str=Field(min_length=5,max_length=1000)
class ConsentInput(Input):
    purpose:Literal['service','marketing','ai_processing']
    channel:Literal['whatsapp','phone','email','all']
    granted:bool
    notice_version:str=Field(min_length=1,max_length=80)
    evidence:str=Field(min_length=5,max_length=1000)
class IdentityInput(Input):
    kind:Literal['phone','email','crm','whatsapp']
    value:str=Field(min_length=1,max_length=300)
    verified:bool=False
    shared:bool=False
class TaskCreate(Input):
    student_id:str|None=None
    school_id:str|None=None
    title:str=Field(min_length=1,max_length=300)
    reason:str=Field(default='',max_length=1000)
    priority:int=Field(default=50,ge=0,le=100)
    deadline:AwareDatetime
class EventCreate(Input):
    name:str=Field(min_length=1,max_length=200)
    starts_at:AwareDatetime
    cost:float=Field(default=0,ge=0)
class ParticipationInput(Input):
    student_id:str
    attended:bool=False
class ApplicationCreate(Input):
    student_id:str
    programme:str=Field(min_length=1,max_length=200)
    intake:str=Field(min_length=1,max_length=40)
    missing_documents:list[str]=Field(default_factory=list,max_length=30)
class OutcomeInput(Input):
    kind:Literal['OFFER','ENROLMENT']
    external_reference:str=Field(min_length=3,max_length=200)
    value:float|None=Field(default=None,ge=0)
class KnowledgeCreate(Input):
    key:str=Field(min_length=1,max_length=100)
    version:int=Field(ge=1)
    kind:Literal['programme','entry','award','fees','policy','intake']
    title:str=Field(min_length=1,max_length=200)
    source:str=Field(min_length=5,max_length=2000)
    content:dict
    effective_from:AwareDatetime
    effective_until:AwareDatetime
class DraftInput(Input):
    student_id:str
    body:str=Field(min_length=1,max_length=4000)
    purpose:Literal['service','marketing']='service'
class Command(Input):
    query:str=Field(min_length=1,max_length=2000)
    use_ai:bool=False
class CampaignCreate(Input):
    name:str=Field(min_length=1,max_length=200)
    programme:str|None=None
    cadence_days:int=Field(default=7,ge=7,le=90)
class RuleFacts(Input):
    key:str
    facts:dict
class ToolArgs(Input):
    student_id:str|None=None
    school_id:str|None=None
    query:str|None=Field(default=None,max_length=300)
    programme:str|None=Field(default=None,max_length=100)
    qualification:str|None=Field(default=None,max_length=100)
    key:str|None=None
    facts:dict|None=None
    field:Literal['programme_interest','career_interest','preferred_intake','campus','scholarship_interest']|None=None
    value:str|bool|None=None
    title:str|None=Field(default=None,max_length=300)
    body:str|None=Field(default=None,max_length=4000)
    deadline:AwareDatetime|None=None
class Weights(Input):
    weights:dict[str,StrictFloat]
class Guardian(Input):
    evidence:str=Field(min_length=10,max_length=1000)
class Handoff(Input):
    mode:Literal['HUMAN_ACTIVE','AI_ACTIVE']
class StatusUpdate(Input):
    status:Literal['OPEN','DONE','CANCELLED']
class CRMImport(Input):
    external_id:str=Field(min_length=1,max_length=100)
    student_id:str
    programme:str
    intake:str
    status:Literal['DRAFT','SUBMITTED','UNDER_REVIEW','WITHDRAWN','REJECTED']
    missing_documents:list[str]=Field(default_factory=list)
class CaptureInput(Input):
    name:str=Field(min_length=1,max_length=200)
    phone:str=Field(min_length=8,max_length=30)
    qualification:str=Field(max_length=100)
    programme_interest:str=Field(max_length=100)
    minor:bool=True
    service:Literal[True]
    marketing:bool=False
    ai_processing:bool=False
class CaptureReview(Input):
    student_id:str|None=None
    evidence:str=Field(min_length=10,max_length=1000)

class StudentEdit(Input):
    qualification: str | None = Field(default=None, max_length=100)
    programme_interest: str | None = Field(default=None, max_length=100)
    career_interest: str | None = Field(default=None, max_length=200)
    preferred_intake: str | None = Field(default=None, max_length=40)
    campus: str | None = Field(default=None, max_length=100)
    school_id: str | None = None
    evidence: str = Field(min_length=5,max_length=1000)

class SchoolEngagement(Input):
    stage: Literal['DISCOVERED','QUALIFIED','CONTACTED','ENGAGED','ACTIVE','STRATEGIC'] | None = None
    evidence: str = Field(min_length=5,max_length=1000)

class ApplicationEdit(Input):
    missing_documents: list[str] = Field(max_length=30)

class DraftEdit(Input):
    body: str = Field(min_length=1,max_length=4000)

class IdentityReview(Input):
    verified: bool
    shared: bool
    evidence: str = Field(min_length=5,max_length=1000)

class EventSchoolInput(Input):
    school_id: str
    status: Literal['INVITED','CONFIRMED','PARTICIPATED','DECLINED']
    evidence: str = Field(min_length=5,max_length=1000)

class EventFollowup(Input):
    student_id: str
    kind: Literal['event_followup','event_counselling'] = 'event_followup'
    evidence: str = Field(min_length=5,max_length=1000)
