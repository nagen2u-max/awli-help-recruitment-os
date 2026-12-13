from datetime import datetime, timezone, timedelta
import math, re
LEAD_WEIGHTS={'academic_fit':20,'programme_interest':15,'behavioural_intent':20,'engagement':10,'intake_proximity':10,'school_relationship':5,'application_behaviour':20}
SCHOOL_WEIGHTS={'student_population':5,'graduating_population':10,'curriculum_fit':15,'historical_leads':5,'applications':10,'enrolments':10,'counsellor_relationship':15,'event_participation':5,'engagement_frequency':5,'accessibility':5,'conversion_performance':15}
def utc(d): return d.replace(tzinfo=timezone.utc) if d.tzinfo is None else d.astimezone(timezone.utc)
def score(signals,weights,version=1):
    if not weights or any(not math.isfinite(v) or v<0 for v in weights.values()) or abs(sum(weights.values())-100)>0.0001: raise ValueError('Non-negative weights must sum to 100')
    parts=[]
    for key,w in weights.items():
        v=signals.get(key)
        if v is not None and (isinstance(v,bool) or not isinstance(v,(float,int)) or not math.isfinite(v) or not 0<=v<=1): raise ValueError(f'{key} must be a number in [0,1]')
        parts.append({'signal':key,'value':v,'weight':w,'points':round((v or 0)*w,3),'known':v is not None})
    total=round(sum(x['points'] for x in parts))
    return {'score':total,'category':next(label for floor,label in [(90,'Priority'),(80,'Hot'),(60,'Qualified'),(40,'Warm'),(0,'Cold')] if total>=floor),'coverage':sum(x['weight'] for x in parts if x['known'])/100,'version':version,'breakdown':parts}
def nba(student,lead,apps,can_contact,now=None):
    now=now or datetime.now(timezone.utc)
    def result(action,reason,priority,hours,confidence,signals):
        return {'recommended_action':action,'reason':reason,'priority':priority,'deadline':(now+timedelta(hours=hours)).isoformat(),'confidence':confidence,'supporting_signals':signals,'rule_version':1}
    if student.do_not_contact: return result('Take no action','Contact suppression is active',0,168,1,['do_not_contact'])
    if student.stage in ['ENROLLED','CLOSED']: return result('Take no action','Recruitment lifecycle is complete',0,168,1,[student.stage])
    if not can_contact: return result('Review communication permission','Consent or minor safeguard requires human review',65,24,1,['permission_gate'])
    missing=[d for a in apps if a.status not in ['REJECTED','WITHDRAWN','ENROLLED'] for d in a.missing_documents]
    if missing: return result('Request missing application document','Application is incomplete',95,24,1,sorted(set(missing)))
    if lead['score']>=80: return result('Call student today','High intent and fit warrant personal counselling',90,8,lead['coverage'],[f"lead_score={lead['score']}"])
    if lead['score']>=60: return result('Invite student to campus','Qualified prospect is ready for a counselling visit',75,48,lead['coverage'],['qualified'])
    if lead['score']>=40: return result('Send programme information','Confirm interests using verified programme material',50,72,lead['coverage'],['warm'])
    return result('Nurture lead','Low or incomplete intent evidence; use approved cadence',25,168,lead['coverage'],['low_score'])
def normalise(kind,value):
    value=value.strip()
    if kind in ['phone','whatsapp']:
        value=re.sub(r'[\s()\-]','',value)
        if value.startswith('60') and re.fullmatch(r'60\d{8,11}',value): value='+'+value
        if value.startswith('00'): value='+'+value[2:]
        if value.startswith('0'): value='+60'+value[1:]
        if not re.fullmatch(r'\+[1-9]\d{7,14}',value): raise ValueError('Phone must be valid international E.164 format')
    elif kind=='email':
        value=value.casefold()
        if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',value): raise ValueError('Invalid email')
    elif kind!='crm': raise ValueError('Unsupported identity kind')
    return value

def check_rule(item,facts,now=None):
    now=now or datetime.now(timezone.utc)
    if not item or item.status!='VERIFIED' or not item.verified_by or not item.last_verified or not utc(item.effective_from)<=now<utc(item.effective_until):
        return {'status':'UNKNOWN','reason':'No effective verified rule. Refer to HELP.','human_approval_required':True}
    criteria=item.content.get('criteria') if isinstance(item.content,dict) else None
    def valid(c):
        if not isinstance(c,dict) or set(c)!={'field','op','value'} or not isinstance(c['field'],str): return False
        if c['op']=='gte': return isinstance(c['value'],(int,float)) and not isinstance(c['value'],bool) and math.isfinite(c['value'])
        if c['op']=='eq': return isinstance(c['value'],(str,int,float,bool)) and (not isinstance(c['value'],float) or math.isfinite(c['value']))
        if c['op']=='in': return isinstance(c['value'],list) and bool(c['value']) and all(isinstance(v,(str,int,float,bool)) and (not isinstance(v,float) or math.isfinite(v)) for v in c['value'])
        return False
    if not isinstance(criteria,list) or not criteria or not all(valid(c) for c in criteria) or not isinstance(facts,dict):
        return {'status':'UNKNOWN','reason':'Rule requires manual interpretation','human_approval_required':True}
    def compare(v, expected):
        numeric=lambda x:isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x)
        return (numeric(v) and numeric(expected)) or (type(v) is type(expected) and isinstance(v,(str,bool)))
    evidence=[]; unknown=False; failed=False
    for c in criteria:
        v=facts.get(c['field'])
        if v is None: unknown=True; passed=None
        else:
            try:
                choices=c['value'] if c['op']=='in' else [c['value']]
                if not any(compare(v,x) for x in choices): passed=None; unknown=True
                else: passed= v>=c['value'] if c['op']=='gte' else (compare(v,c['value']) and v==c['value']) if c['op']=='eq' else any(compare(v,x) and v==x for x in choices)
            except TypeError: passed=None; unknown=True
            failed=failed or passed is False
        evidence.append({'criterion':c,'supplied':v,'passed':passed})
    return {'status':'NOT_MATCHED' if failed else 'UNKNOWN' if unknown else 'POTENTIALLY_ELIGIBLE','human_approval_required':True,'evidence':evidence,'source':item.source,'knowledge_id':item.id,'version':item.version,'effective_until':item.effective_until.isoformat()}
