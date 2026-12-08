# TicketLens

Support-ticket triage: auto category, priority, sentiment, and a suggested resolution.
FastAPI + PostgreSQL backend, React (Vite) frontend, Playwright end-to-end tests.

## Run
    docker compose up --build        # UI http://localhost:5173, API docs http://localhost:8000/docs
    ANTHROPIC_API_KEY=sk-... docker compose up --build   # optional: Claude does the analysis

Without a key, a keyword/lexicon analyser is used. Any LLM failure falls back to it automatically.

## Test
    cd backend && pip install -r requirements.txt && pytest          # analyser unit tests (no DB needed)
    cd e2e && pip install -r requirements.txt && playwright install chromium && pytest   # needs the stack running

## Known gaps (deliberate, for a first version)
- No authentication: the "admin dashboard" is open to anyone who can reach the UI.
- Tables are created on startup; no Alembic migrations.
- Frontend runs the Vite dev server; a production build needs a static server (nginx).
- Rule-based analysis is keyword matching. It is predictable, not smart.
