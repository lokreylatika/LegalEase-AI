from functools import lru_cache
from datetime import datetime,timezone
from .config import env
def now():
    return datetime.now(timezone.utc).isoformat()
@lru_cache
def database():
    from pymongo import MongoClient
    import certifi
    uri=env("MONGODB_URI","mongodb://localhost:27017")
    options={"serverSelectionTimeoutMS":5000}
    if uri.startswith("mongodb+srv://"):
        options["tlsCAFile"]=certifi.where()
    db=MongoClient(uri,**options)[env("MONGODB_DB","legalease")]
    db.users.create_index("email",unique=True)
    db.documents.create_index([("owner",1),("id",1)],unique=True)
    db.messages.create_index([("owner",1),("chat_id",1),("created_at",1)])
    return db
def public(doc):
    return {k:v for k,v in doc.items() if k not in {"_id","owner","password_hash","path"}}
