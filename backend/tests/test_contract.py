import io,os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
from docx import Document
from app.auth import hash_password,verify_password,current_user
from app.agents import validate_analysis,parse_json
from app.retrieval import where
from main import app

class MemoryCollection:
    def __init__(self): self.rows=[]
    def insert_one(self,record): self.rows.append(dict(record))
    def find_one(self,query,**kwargs):
        return next((r.copy() for r in reversed(self.rows) if all(r.get(k)==v for k,v in query.items())),None)
    def update_one(self,query,update):
        for r in self.rows:
            if all(r.get(k)==v for k,v in query.items()): r.update(update["$set"]); return
    def delete_one(self,query):
        self.rows=[r for r in self.rows if not all(r.get(k)==v for k,v in query.items())]
class MemoryDB:
    def __init__(self):
        for name in ["documents","users","messages","analyses","drafts"]: setattr(self,name,MemoryCollection())

def docx(text):
    doc=Document();doc.add_paragraph(text);out=io.BytesIO();doc.save(out);return out.getvalue()

class ContractTests(unittest.TestCase):
    def setUp(self):
        self.db=MemoryDB()
        self.client=TestClient(app)
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.patches=[patch("main.database",return_value=self.db),patch("main.DATA_DIR",Path(self.temp.name)),
                      patch("main.retrieval.index",return_value=1),patch.dict(os.environ,{"JWT_SECRET":"random-secret-for-testing-only-12345678"})]
        for p in self.patches: p.start();self.addCleanup(p.stop)
        app.dependency_overrides[current_user]=lambda:"alice"
        self.addCleanup(app.dependency_overrides.clear)
    def upload(self,name="lease.docx"):
        resp=self.client.post("/documents/upload",files={"file":(name,docx("Rent shall be paid by the fifth day of each month."),"application/vnd.openxmlformats-officedocument.wordprocessingml.document")})
        self.assertEqual(resp.status_code,201,resp.text)
        return resp.json()["id"]
    def test_frontend_auth(self):
        resp=self.client.post("/auth/register",json={"name":"Alice","email":"alice@example.com","password":"Secure123!"})
        self.assertEqual(resp.status_code,201,resp.text)
        self.assertIn("access_token",resp.json())
        self.assertEqual(self.client.post("/auth/login",json={"email":"alice@example.com","password":"Secure123!"}).status_code,200)
    def test_protected(self):
        app.dependency_overrides.clear()
        self.assertEqual(self.client.post("/chat",data={"message":"Hi"}).status_code,401)
    def test_upload_analyze(self):
        id=self.upload()
        result={"summary":"Test summary","clauses":[{"title":"Rent","text":"Rent shall be paid","risk":"low","note":"Payment schedule"}]}
        with patch("main.agents.run",return_value=result) as run:
            res=self.client.post(f"/documents/{id}/analyze",json={"language":"English","model":"llama"})
            self.assertEqual(res.status_code,200,res.text)
            self.assertEqual(res.json(),result)
            self.assertEqual(run.call_args.kwargs["model"],"llama")
    def test_owner_isolation(self):
        id=self.upload()
        app.dependency_overrides[current_user]=lambda:"bob"
        self.assertEqual(self.client.post(f"/documents/{id}/analyze",json={"language":"English","model":"llama"}).status_code,422)
    def test_chat_with_attachment_and_followup(self):
        with patch("main.agents.run",return_value={"answer":"Answer","sources":["lease.docx — Paragraph group 1"]}) as run:
            res=self.client.post("/chat",data={"message":"What is rent?","history":"[]","model":"llama","language":"English","chat_id":"123"},files=[("files",("lease.docx",docx("Rent is INR 15000.")))])
            self.assertEqual(res.status_code,200,res.text)
            ids=res.json()["document_ids"]
            self.assertEqual(len(ids),1)
            res=self.client.post("/chat",data={"message":"Explain it","history":"[]","model":"llama","language":"English","chat_id":"123"})
            self.assertEqual(res.status_code,200,res.text)
            self.assertEqual(run.call_args.kwargs["ids"],ids)
    def test_compare(self):
        res=self.client.post("/documents/compare",files={"file_a":("a.docx",docx("Rent INR 15000.")),"file_b":("b.docx",docx("Rent INR 17000."))})
        self.assertEqual(res.status_code,200,res.text)
        self.assertEqual(res.json()["rows"],[["Rent INR 15000.","Rent INR 17000."]])
    def test_draft_contract(self):
        with patch("main.agents.run",return_value={"content":"Draft"}):
            res=self.client.post("/drafts",json={"type":"Rental agreement","fields":{"partyA":"A","partyB":"B","date":"2026-12-26","terms":"Monthly rent"},"model":"llama","language":"Telugu"})
            self.assertEqual(res.status_code,200,res.text)
            self.assertEqual(res.json()["content"],"Draft")
    def test_clause_verification(self):
        rows=[{"text":"Rent due monthly.","filename":"lease.pdf","location":"Page 1"}]
        result=validate_analysis({"summary":"Summary","clauses":[{"title":"Rent","text":"Rent due monthly.","risk":"low","note":"Verify"},{"title":"Fake","text":"Not in document","risk":"high","note":"Fake"}]},rows,"All chunks.")
        self.assertEqual(len(result["clauses"]),1)
        self.assertIn("Page 1",result["clauses"][0]["note"])
    def test_vector_filter(self):
        self.assertEqual(where("alice",["id"]),{"$and":[{"owner":"alice"},{"document_id":{"$in":["id"]}}]})
    def test_pdf(self):
        from app.extraction import extract
        import pymupdf
        pdf=pymupdf.open();p=pdf.new_page();p.insert_text((72,72),"This fictional tenant shall pay rent monthly.")
        self.assertEqual(extract("lease.pdf",pdf.tobytes())[0]["location"],"Page 1")

if __name__=="__main__": unittest.main()
