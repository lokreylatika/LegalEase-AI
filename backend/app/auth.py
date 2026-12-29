import base64,hashlib,hmac,secrets
from datetime import datetime,timedelta,timezone
import jwt
from fastapi import HTTPException,Depends
from fastapi.security import HTTPBearer,HTTPAuthorizationCredentials
from .config import env
bearer=HTTPBearer(auto_error=False)
def hash_password(p):
    salt=secrets.token_bytes(16)
    key=hashlib.scrypt(p.encode(),salt=salt,n=2**14,r=8,p=1)
    return base64.b64encode(salt+key).decode()
def verify_password(p,stored):
    raw=base64.b64decode(stored)
    key=hashlib.scrypt(p.encode(),salt=raw[:16],n=2**14,r=8,p=1)
    return hmac.compare_digest(raw[16:],key)
def secret():
    value=env("JWT_SECRET")
    if len(value)<32:
        raise HTTPException(503,"Configure JWT_SECRET with at least 32 random characters.")
    return value
def make_token(owner):
    return jwt.encode({"sub":owner,"exp":datetime.now(timezone.utc)+timedelta(hours=12)},secret(),algorithm="HS256")
def current_user(c:HTTPAuthorizationCredentials=Depends(bearer)):
    if not c: raise HTTPException(401,"Please sign in first using the Sign in page.")
    try: return jwt.decode(c.credentials,secret(),algorithms=["HS256"],options={"require":["sub","exp"]})["sub"]
    except jwt.InvalidTokenError: raise HTTPException(401,"Session expired or invalid. Please sign in again.")
