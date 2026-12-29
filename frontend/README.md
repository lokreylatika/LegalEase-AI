# LegalEase AI frontend
Requires Node.js 18+ (20+ recommended).

    npm install
    cp .env.example .env     # Windows: copy .env.example .env
    npm run dev              # http://localhost:5173

`VITE_API_URL` sets the FastAPI address (default http://localhost:8000). Production build: `npm run build`.

## Structure
    index.html  package.json  vite.config.js  .env.example
    src/main.jsx (routes)  store.jsx (state)  index.css (theme)
    src/services/api.js  (all requests and demo data)
    src/components/  Layout.jsx  ui.jsx
    src/pages/  Dashboard Chat Upload Analysis Compare Draft Library Auth Settings

## Expected API (adjust in api.js)
| Route | Request | Response |
|---|---|---|
| POST /auth/login, /auth/register | JSON name?, email, password | {access_token} |
| POST /documents/upload | form: file | {id} |
| POST /documents/{id}/analyze | JSON language, model | {summary, clauses:[{title,text,risk: low/medium/high,note}]} |
| POST /chat | form: message, files[], history (JSON), model, language | {answer, sources:[string or {title}]} |
| POST /documents/compare | form: file_a, file_b | {rows:[[original, revised]]} |
| POST /drafts | JSON type, fields, language, model | {content} |

Demo data appears, with a label, when the server is unreachable or returns 404/405/501.

## Enable CORS in FastAPI
    from fastapi.middleware.cors import CORSMiddleware
    app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173"], allow_methods=["*"], allow_headers=["*"])

## Before real use
Pages are not login-protected; enforce authentication on the server. Library and chat history are stored in this browser only.
