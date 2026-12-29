from functools import lru_cache
from .config import DATA_DIR,env
@lru_cache
def embeddings():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(env("EMBEDDING_MODEL","sentence-transformers/all-MiniLM-L6-v2"))
@lru_cache
def collection():
    import chromadb
    DATA_DIR.mkdir(parents=True,exist_ok=True)
    return chromadb.PersistentClient(path=str(DATA_DIR/"chroma")).get_or_create_collection("legal_chunks",metadata={"hnsw:space":"cosine"})
def where(owner,ids):
    return {"$and":[{"owner":owner},{"document_id":{"$in":ids}}]}
def index(doc,sections):
    from langchain_text_splitters import RecursiveCharacterTextSplitter
    splitter=RecursiveCharacterTextSplitter(chunk_size=1000,chunk_overlap=150)
    rows=[]
    for section in sections:
        for text in splitter.split_text(section["text"]):
            rows.append({"id":f"{doc['id']}:{len(rows)+1}","text":text,"owner":doc["owner"],
                         "document_id":doc["id"],"filename":doc["name"],"location":section["location"]})
    for i in range(0,len(rows),32):
        batch=rows[i:i+32]; texts=[r["text"] for r in batch]
        collection().upsert(ids=[r["id"] for r in batch],documents=texts,
          metadatas=[{k:v for k,v in r.items() if k not in {"id","text"}} for r in batch],
          embeddings=embeddings().encode(texts,normalize_embeddings=True).tolist())
    return len(rows)
def retrieve(owner,ids,query,k=8):
    if not ids: return []
    r=collection().query(query_embeddings=embeddings().encode([query],normalize_embeddings=True).tolist(),
      where=where(owner,ids),n_results=k,include=["documents","metadatas","distances"])
    return [{"id":i,"text":t,**m,"distance":d} for i,t,m,d in zip(r["ids"][0],r["documents"][0],r["metadatas"][0],r["distances"][0])]
def all_chunks(owner,ids):
    if not ids: return []
    r=collection().get(where=where(owner,ids),include=["documents","metadatas"])
    rows=[{"id":i,"text":t,**m} for i,t,m in zip(r["ids"],r["documents"],r["metadatas"])]
    return sorted(rows,key=lambda x:(ids.index(x["document_id"]),int(x["id"].rsplit(":",1)[-1])))
def remove(owner,id):
    collection().delete(where=where(owner,[id]))
