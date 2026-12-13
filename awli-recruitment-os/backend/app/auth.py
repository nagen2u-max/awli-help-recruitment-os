import os
from dataclasses import dataclass
import jwt
from fastapi import Header, HTTPException
@dataclass
class Principal:
    tenant_id: str
    user_id: str
    role: str
ROLES={'admin','manager','recruiter','verifier','admissions','privacy','analyst','integration'}
def authenticate(authorization: str=Header(default='')):
    secret=os.getenv('AUTH_SECRET','')
    if len(secret)<32: raise HTTPException(503,'AUTH_SECRET must contain at least 32 characters')
    try:
        scheme,token=authorization.split(' ',1)
        if scheme!='Bearer': raise ValueError()
        c=jwt.decode(token,secret,algorithms=['HS256'],audience='awli-api',issuer='awli',options={'require':['exp','sub','tenant_id','role','iat']})
        if c['role'] not in ROLES: raise ValueError()
        return Principal(c['tenant_id'],c['sub'],c['role'])
    except Exception: raise HTTPException(401,'Valid access token required')
def require(p,*roles):
    if p.role not in roles: raise HTTPException(403,'Permission denied')
