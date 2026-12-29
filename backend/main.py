import json,logging,re
from pathlib import Path
from typing import Annotated,Literal
from uuid import uuid4
from fastapi import FastAPI,Depends,File,Form,UploadFile,HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse,FileResponse
from pydantic import BaseModel,Field
from app.config import env,DATA_DIR,MAX_UPLOAD
from app.db import database,now,public
from app.auth import current_user,hash_password,verify_password,make_token
from app.extraction import extract
from app import retrieval,agents
from app.comparison import compare

app=FastAPI(title="LegalEase AI — frontend compatible API",version="2.0.0")
app.add_middleware(CORSMiddleware,allow_origins=[x.strip() for x in env("CORS_ORIGINS","http://localhost:5173,http://127.0.0.1:5173").split(",")],
    allow_methods=["*"],allow_headers=["*"],allow_credentials=False)

@app.exception_handler(Exception)
async def dependency_error(request,exc):
    logging.getLogger("legalease").error("Request %s failed: %s",request.url.path,type(exc).__name__)
    return JSONResponse(status_code=503,content={"detail":"Backend dependency failed. Check MongoDB, model settings, OCR and server logs."})

Model=Literal["gemini","llama"]
Language=Literal["English","Hindi","Telugu"]
class Login(BaseModel):
    email:str=Field(min_length=3,max_length=254)
    password:str=Field(min_length=8,max_length=128)
class Register(Login):
    name:str=Field(min_length=1,max_length=100)
class Analyze(BaseModel):
    language:Language="English"
    model:Model="gemini"
class Draft(Analyze):
    type:Literal["Rental agreement","Non-disclosure agreement","Employment agreement","Legal notice"]
    fields:dict[str,str]
class Rename(BaseModel):
    name:str=Field(min_length=1,max_length=200)

@app.get("/")
@app.get("/health")
def health():
    return {"status":"running","service":"LegalEase AI","note":"Liveness only"}

@app.post("/auth/register",status_code=201)
def register(body:Register):
    email=body.email.lower().strip()
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+",email):
        raise HTTPException(422,"Enter a valid email.")
    user={"id":str(uuid4()),"email":email,"name":body.name.strip(),"password_hash":hash_password(body.password),"created_at":now()}
    token=make_token(user["id"])
    try:
        database().users.insert_one(user)
    except Exception as exc:
        from pymongo.errors import DuplicateKeyError
        if isinstance(exc,DuplicateKeyError): raise HTTPException(409,"Email already registered.")
        raise
    return {"access_token":token,"token_type":"bearer","user":public(user)}

@app.post("/auth/login")
def login(body:Login):
    user=database().users.find_one({"email":body.email.lower().strip()})
    if not user or not verify_password(body.password,user["password_hash"]):
        raise HTTPException(401,"Incorrect email or password.")
    return {"access_token":make_token(user["id"]),"token_type":"bearer","user":public(user)}

@app.get("/auth/me")
def me(owner=Depends(current_user)):
    user=database().users.find_one({"id":owner})
    if not user: raise HTTPException(401,"Account not found.")
    return public(user)

def owned(owner,id):
    doc=database().documents.find_one({"owner":owner,"id":id,"status":"ready"})
    # The provided frontend uses 404 as a demo-data trigger; avoid real data-looking demo on stale IDs.
    if not doc: raise HTTPException(422,"Document not found for this account. Upload a new document.")
    return doc

def read_file(file):
    name=Path((file.filename or "document").replace("\\","/")).name[:200]
    data=file.file.read(MAX_UPLOAD+1)
    if len(data)>MAX_UPLOAD: raise HTTPException(413,"Maximum file size is 20 MB.")
    if not data: raise HTTPException(422,"Empty file.")
    try: sections=extract(name,data)
    except ValueError as exc: raise HTTPException(422,str(exc))
    except Exception: raise HTTPException(422,"Cannot extract document text. Check the file and Tesseract installation for scans.")
    return name,data,sections

def save_file(owner,file):
    name,data,sections=read_file(file)
    id=str(uuid4()); folder=DATA_DIR/"uploads"/owner
    folder.mkdir(parents=True,exist_ok=True)
    path=folder/(id+Path(name).suffix.lower())
    doc={"id":id,"owner":owner,"name":name,"date":now()[:10],"created_at":now(),"status":"processing",
         "path":str(path),"size":len(data),"sections":len(sections),"analysed":False}
    db=database(); db.documents.insert_one(doc)
    try:
        path.write_bytes(data)
        n=retrieval.index(doc,sections)
        db.documents.update_one({"owner":owner,"id":id},{"$set":{"status":"ready","chunks":n}})
    except Exception:
        try: retrieval.remove(owner,id)
        except Exception: pass
        path.unlink(missing_ok=True)
        db.documents.delete_one({"owner":owner,"id":id})
        raise HTTPException(503,"Indexing failed. Check Sentence Transformers and ChromaDB.")
    return public(owned(owner,id))

@app.post("/documents/upload",status_code=201)
def upload(file:UploadFile=File(...),owner=Depends(current_user)):
    return save_file(owner,file)

@app.get("/documents")
def list_documents(owner=Depends(current_user)):
    return {"documents":[public(d) for d in database().documents.find({"owner":owner,"status":"ready"}).sort("created_at",-1)]}

@app.post("/documents/compare")
def comparison(file_a:UploadFile=File(...),file_b:UploadFile=File(...),owner=Depends(current_user)):
    name_a,_,a=read_file(file_a)
    name_b,_,b=read_file(file_b)
    rows=compare(a,b)
    if len(rows)>4000: raise HTTPException(422,"Too many comparison rows; split your documents.")
    return {"rows":rows,"original":name_a,"revised":name_b,"method":"Extracted-text comparison; layout and OCR differences may appear."}

@app.post("/documents/{id}/analyze")
def analyze(id:str,body:Analyze,owner=Depends(current_user)):
    owned(owner,id)
    result=agents.run(task="analysis",owner=owner,ids=[id],model=body.model,language=body.language)
    db=database()
    db.documents.update_one({"owner":owner,"id":id},{"$set":{"analysed":True}})
    db.analyses.insert_one({"owner":owner,"document_id":id,"created_at":now(),**result})
    return result

@app.get("/documents/{id}/file")
def get_file(id:str,owner=Depends(current_user)):
    doc=owned(owner,id)
    path=Path(doc["path"])
    if not path.is_file(): raise HTTPException(422,"Original document is unavailable.")
    return FileResponse(path,filename=doc["name"])

@app.patch("/documents/{id}")
def rename(id:str,body:Rename,owner=Depends(current_user)):
    owned(owner,id)
    database().documents.update_one({"owner":owner,"id":id},{"$set":{"name":body.name.strip()}})
    return public(owned(owner,id))

@app.delete("/documents/{id}")
def delete(id:str,owner=Depends(current_user)):
    doc=owned(owner,id)
    retrieval.remove(owner,id)
    Path(doc["path"]).unlink(missing_ok=True)
    db=database()
    db.documents.delete_one({"owner":owner,"id":id})
    db.analyses.delete_many({"owner":owner,"document_id":id})
    return {"deleted":True}

@app.post("/chat")
def chat(message:Annotated[str,Form(min_length=1,max_length=5000)],
         files:Annotated[list[UploadFile]|None,File()]=None,
         history:Annotated[str,Form(max_length=100000)]="[]",
         model:Annotated[Model,Form()]="gemini",
         language:Annotated[Language,Form()]="English",
         chat_id:Annotated[str|None,Form(max_length=100)]=None,
         document_ids:Annotated[list[str]|None,Form()]=None,
         owner=Depends(current_user)):
    try: prior=json.loads(history)
    except json.JSONDecodeError: raise HTTPException(422,"Invalid history JSON.")
    if not isinstance(prior,list): raise HTTPException(422,"History must be an array.")
    clean=[{"role":m["role"],"content":m["content"][:3000]} for m in prior[-8:] if isinstance(m,dict)
           and m.get("role") in {"user","assistant"} and isinstance(m.get("content"),str)]
    if len(files or [])>5 or len(document_ids or [])>5: raise HTTPException(422,"At most five attached documents.")
    db=database()
    ids=list(dict.fromkeys(document_ids or []))
    if chat_id and not ids:
        last=db.messages.find_one({"owner":owner,"chat_id":chat_id},sort=[("created_at",-1)])
        if last: ids=list(last.get("document_ids",[]))
    for id in ids: owned(owner,id)
    if len(ids)+len(files or [])>5: raise HTTPException(422,"At most five documents per conversation. Start a new chat.")
    for file in files or []:
        ids.append(save_file(owner,file)["id"])
    result=agents.run(task="chat",owner=owner,ids=ids,model=model,language=language,question=message,history=clean)
    cid=chat_id or str(uuid4())
    db.messages.insert_one({"owner":owner,"chat_id":cid,"created_at":now(),"question":message,"document_ids":ids,**result})
    return {**result,"chat_id":cid,"document_ids":ids}

@app.post("/drafts")
def draft(body:Draft,owner=Depends(current_user)):
    if not {"partyA","partyB","date","terms"}.issubset(body.fields): raise HTTPException(422,"Fill in the required draft fields.")
    if sum(map(len,body.fields.values()))>10000: raise HTTPException(422,"Draft fields too long.")
    result=agents.run(task="draft",owner=owner,ids=[],model=body.model,language=body.language,
        question=body.type+"\n"+json.dumps(body.fields,ensure_ascii=False))
    database().drafts.insert_one({"owner":owner,"created_at":now(),"type":body.type,**result})
    return result

@app.get("/history")
def history(owner=Depends(current_user)):
    return {"messages":[public(m) for m in database().messages.find({"owner":owner}).sort("created_at",-1).limit(100)]}

@app.delete("/history/{chat_id}")
def delete_history(chat_id:str,owner=Depends(current_user)):
    return {"deleted":database().messages.delete_many({"owner":owner,"chat_id":chat_id}).deleted_count}

@app.get("/dashboard")
def dashboard(owner=Depends(current_user)):
    db=database()
    return {"documents":db.documents.count_documents({"owner":owner,"status":"ready"}),
            "analysed":db.documents.count_documents({"owner":owner,"analysed":True}),
            "conversations":len(db.messages.distinct("chat_id",{"owner":owner}))}
