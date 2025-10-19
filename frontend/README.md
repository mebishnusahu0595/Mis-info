Frontend (minimal)

This is a minimal black-and-white responsive UI to call backend endpoints for quick testing.

Recommended (single origin) — backend serves the UI and API (preferred):

```bash
# from repo root, activate your venv first
source .venv/bin/activate
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
# open http://127.0.0.1:8000/ in your browser
```

Alternative — simple static server + backend on another port:

```bash
# serve static files (frontend folder) on port 8080
python3 -m http.server 8080 --directory frontend
# run backend separately (same machine)
source .venv/bin/activate
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
# open http://127.0.0.1:8080/ and set `base` in frontend/app.js to http://127.0.0.1:8000 if needed
```

Notes:
- The repo now expects the backend to serve static assets under `/static` and the root `/` will return `index.html` when using the backend-only mode.
- If you run the static server approach, make sure `frontend/index.html` references `/static/app.js` and `/static/styles.css` (it does by default). If you move files, update paths accordingly.
- Do not commit any `.env` with secrets; use `.env` locally and add it to `.gitignore`.
