"""Phase 3 identity boundary.
Development uses explicit X-Demo-* headers. Production must validate JWTs from an approved OIDC provider.
"""
from dataclasses import dataclass
from fastapi import Header, HTTPException
import os

ROLE_SCOPES={
 "MOSPI_ADMIN":{"national","imports","cases","governance"},
 "STATE_NODAL":{"state","imports","cases"},
 "DISTRICT_AUTHORITY":{"district","imports","cases"},
 "MP_VIEWER":{"constituency"},
 "IMPLEMENTING_AGENCY":{"assigned"},
 "DATA_STEWARD":{"imports"},
 "AUDITOR":{"national","cases","governance"},
}
@dataclass
class Principal:
 user_id:str
 role:str
 state:str|None=None
 district:str|None=None
 constituency:str|None=None

def principal(x_demo_role:str|None=Header(default=None),x_demo_user:str|None=Header(default=None),x_demo_state:str|None=Header(default=None),x_demo_district:str|None=Header(default=None)) -> Principal:
 # Replace this dev adapter with OIDC JWT signature, issuer, audience and claims validation in production.
 if os.getenv('APP_ENV','development')=='production' and not x_demo_role:
  raise HTTPException(401,'Approved OIDC bearer token required')
 role=x_demo_role or 'MOSPI_ADMIN'
 if role not in ROLE_SCOPES:raise HTTPException(403,'Unknown or unauthorised role')
 return Principal(x_demo_user or 'demo.mospi.admin',role,x_demo_state,x_demo_district)
def require(*roles):
 def check(p:Principal=__import__('fastapi').Depends(principal)):
  if p.role not in roles:raise HTTPException(403,'Your role is not permitted to perform this action')
  return p
 return check
