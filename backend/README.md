# LegalEase AI backend — matched to Claude's uploaded frontend

This backend matches the actual routes and fields in the uploaded `legalease/src/services/api.js`. The existing UI does not need redesign. It uses FastAPI, MongoDB, ChromaDB, Sentence Transformers, LangChain, LangGraph, Ollama/Llama or Gemini, PyMuPDF, python-docx and Tesseract. It is a development/student starter, not a production legal service.

## 1. Folder layout

Extract this archive so that the contents are inside a **backend** folder:

    LegalEase-AI/
      frontend/       (your extracted legalease folder; do not delete its source)
        package.json
        src/
      backend/
        main.py
        requirements.txt
        .env.example
        app/
        tests/
        sample_documents/
        frontend_updates/

Your existing frontend folder can also remain named legalease; the two servers run independently.

## 2. Install backend on Windows

Open a PowerShell terminal in backend:

    py -3.12 -m venv venv
    .\venv\Scripts\Activate.ps1
    python -m pip install --upgrade pip
    pip install -r requirements.txt
    Copy-Item .env.example .env
    python -c "import secrets; print(secrets.token_urlsafe(48))"

Copy the generated random string into JWT_SECRET in .env. Recommended: Python 3.12 rather than Python 3.14 because it is widely supported by the ML libraries. Install Python 3.12 separately if `py -3.12` is unavailable.

### MongoDB

Use your existing MongoDB Atlas cluster. Create a database user, permit your current IP in Network Access, copy your Drivers connection URI, and paste it into .env. Percent-encode special characters in your password.

    MONGODB_URI=mongodb+srv://USERNAME:ENCODED_PASSWORD@YOUR_CLUSTER.mongodb.net/?retryWrites=true&w=majority
    MONGODB_DB=legalease

Or run a local MongoDB service and keep mongodb://localhost:27017. MongoDB creates collections on use. Never share or commit .env.

### Llama mode (recommended for initial testing)

    ollama pull llama3.2
    ollama list

Keep Ollama running. Default OLLAMA_MODEL=llama3.2, OLLAMA_BASE_URL=http://localhost:11434. Important: the uploaded frontend defaults to Gemini, so switch to Llama in Settings before using the chatbot, analysis or drafting unless you configure Gemini.

### Gemini mode

Create an API key at https://aistudio.google.com/apikey and set GOOGLE_API_KEY and GEMINI_MODEL in .env. Select a model identifier actually available to your account. Gemini receives selected document excerpts, recent conversation and draft details, so only use it with permission to transmit that content. Local Ollama avoids external LLM transfer. No model is silently substituted.

### OCR

Install Tesseract OCR separately from Python. Confirm `tesseract --version`. If it is not on PATH, set TESSERACT_CMD=C:/Program Files/Tesseract-OCR/tesseract.exe (if installed there). Default OCR language eng. Install language packs and set OCR_LANG=eng+hin+tel if needed. The embedding model downloads on first index operation. Models/credentials are not bundled.

## 3. Start backend and frontend

Backend terminal:

    uvicorn main:app --reload --host 127.0.0.1 --port 8000

Open http://localhost:8000/docs to test FastAPI.

Frontend terminal, inside your actual legalease folder (where package.json exists):

    npm install
    Copy-Item .env.example .env
    npm run dev

Frontend .env should be:

    VITE_API_URL=http://localhost:8000

Open http://localhost:5173. Do NOT put /api at the end of this URL: your existing frontend has no /api prefix. If Vite selects another port, allow that exact origin in backend CORS_ORIGINS and restart FastAPI.

## 4. Test in the browser

1. Click Sign in / Create an account. Register using email, name and an 8+ character password. This creates a JWT session. Real document, chat and drafting routes require sign-in even though the frontend allows anonymous navigation.
2. Settings → Preferred model → Llama (unless Gemini configured).
3. Upload a fictional PDF in sample_documents; upload extracts text and indexes it. Choose Analyze document.
4. Open AI Chatbot and attach sample_rental_A.pdf. Ask "What is the notice period? Cite the document."
5. Compare sample_rental_A.pdf against sample_rental_B.pdf. The comparison is a deterministic extracted-text diff, not an AI legal significance judgment.
6. Drafting → enter the parties, date and terms → Generate draft.
7. Try Hindi/Telugu responses. OCR language settings are separate.
8. Try a question after uploading an attachment: apply the two optional frontend updates below to keep attachments across messages in the same conversation.

If demo labels appear, confirm backend is running and VITE_API_URL is correct. The original frontend substitutes demo responses for network failures and 404/405/501 responses. For a real test, do not count a demo response as success. An authenticated user will receive 401 if sign-in is missing/expired.

## 5. Exact API contract (no /api prefix)

Every route except login/register and liveness requires Authorization: Bearer <access_token>.

| Method | Path | Request | Response consumed by original frontend |
|---|---|---|---|
| POST | /auth/register | JSON name,email,password | access_token, user |
| POST | /auth/login | JSON email,password | access_token, user |
| POST | /documents/upload | multipart file | id, name, date, analysed |
| POST | /documents/{id}/analyze | JSON language,model | summary, clauses [{title,text,risk,note}] |
| POST | /chat | multipart message, repeated files, history (JSON string), model, language | answer, sources (strings), optional chat_id, document_ids |
| POST | /documents/compare | multipart file_a,file_b | rows [[original,revised]] |
| POST | /drafts | JSON type,fields,language,model | content |

Additional authenticated APIs: GET /auth/me, GET /documents (documents array), GET /documents/{id}/file, PATCH /documents/{id} (name), DELETE /documents/{id}, GET /history (messages array), DELETE /history/{chat_id}, GET /dashboard. Your uploaded frontend does not invoke these yet; they are available for later UI integration.

### Optional frontend fixes (recommended)

Copy these two files from backend/frontend_updates into the corresponding files of your original frontend, overwriting the existing copies after backing them up:

- src/services/api.js
- src/pages/Chat.jsx

They keep the visual design and all API paths intact. They add chat_id (so the backend can retrieve the same conversation's attachment IDs), allow up to five minutes for slow AI/first-index operations, and avoid substituting demo output for a signed-in user's failed network request. Without these files, the original frontend still calls the implemented routes, but it does not send any conversation identifier or retained attachment IDs on follow-ups. You can attach the file again instead.

The supplied frontend keeps library metadata, chat bubbles and preferences in localStorage. It does not call backend document list/rename/delete or history APIs. Those UI actions remain browser-local until integrated; records are separately stored in MongoDB by this backend. Do not share a browser profile between users for confidential documents. Clear the frontend site's local storage before changing accounts. Backend JWT checks prevent access to another user's indexed documents; locally cached UI data are not protected by the server.

## 6. Swagger test example

Register at POST /auth/register, copy access_token, click Authorize and enter the token without a Bearer prefix. Upload a sample at POST /documents/upload; copy the id. Use POST /documents/{id}/analyze with JSON:

    {"language":"English","model":"llama"}

POST /chat body type is multipart/form-data:
- message: What is the notice period?
- files: choose a sample PDF (repeat this field for multiple attachments)
- history: []
- model: llama
- language: English
- chat_id: test-conversation-1 (optional)

Then ask a follow-up with the same chat_id and no files. Alternatively send document_ids as repeated form fields. Sources are retrieved excerpt references, not guarantees of correctness. The model is configured to cite numbered sources; out-of-range citation numbers are removed.

## 7. Design and limitations

- PDF and Word (paragraph-group locations, not actual rendered page numbers), image/scan OCR, 20 MB file cap, 100 PDF page cap, 300,000 character cap.
- RAG indexing, retrieval filtered by account and document IDs, LangGraph analysis/Q&A/drafting agent paths. Analysis outputs the exact clause card schema expected by the original UI. It filters out quotations not found in extracted evidence. Claims, severity assessment and summaries still need human review. Long analyses are explicitly partial.
- Comparison uses a text diff rather than invented changes. Chat citations point to retrieved material; claim-level entailment is not automatically proven. General legal questions use model knowledge, not a bundled up-to-date Indian legislation corpus.
- Local original uploads and Chroma data under data/, MongoDB stores metadata/results/history. Deleting a document via the backend removes its original, index and analysis; related stored chat may retain excerpts until deleted. Preview in original frontend is session-only.
- No AWS resources provisioned; for deployment, use an encrypted persistent volume on EC2, a reverse proxy with HTTPS, secure environment variables, restricted Atlas access, backups, rate limiting and malware scanning. Optional S3 storage adapter not implemented. API runs on local development machine by default.
- JWT sessions have a 12-hour lifetime. Password reset, logout revocation, refresh tokens, permission auditing and production controls are not included. Network and model errors are surfaced; no fake AI responses are fabricated by the backend.

## 8. Checks

Run `python -m unittest discover -s tests -v` from backend. The included tests exercise the actual request/response shapes and auth, file extraction, clause quotation filtering and retrieval owner filters. They use mocked database, embedding indexing and model output, so live MongoDB, ChromaDB, LangGraph and LLM operations require end-to-end testing locally after setup.
