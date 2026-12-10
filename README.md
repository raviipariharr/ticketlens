# TicketLens

Support-ticket triage: auto category, priority, sentiment, and a suggested resolution.
FastAPI + PostgreSQL backend, React (Vite) frontend, Playwright end-to-end tests.

## Run
    docker compose up --build        # UI http://localhost:5173, API docs http://localhost:8000/docs

### Free LLM options (no Anthropic key needed)
Any OpenAI-compatible API works. Set three variables, then `docker compose up --build`:

    # Groq (free tier)        https://console.groq.com/keys
    LLM_BASE_URL=https://api.groq.com/openai/v1  LLM_API_KEY=gsk_...  LLM_MODEL=<model from Groq console>
    # Google Gemini (free tier) https://aistudio.google.com/apikey
    LLM_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai  LLM_API_KEY=...  LLM_MODEL=gemini-2.5-flash
    # Local Ollama (fully free and offline): ollama pull llama3.2
    LLM_BASE_URL=http://host.docker.internal:11434/v1  LLM_MODEL=llama3.2

Free-tier limits and model names change often: check the provider's console for current ones.
Optional: `ANTHROPIC_API_KEY=...` still works if you have one.

Without any provider configured, a keyword/lexicon analyser is used. Any LLM failure falls back to it automatically.

## Test
    cd backend && pip install -r requirements.txt && pytest          # analyser unit tests (no DB needed)
    cd e2e && pip install -r requirements.txt && playwright install chromium && pytest   # needs the stack running

## Known gaps (deliberate, for a first version)
- No authentication: the "admin dashboard" is open to anyone who can reach the UI.
- Tables are created on startup; no Alembic migrations.
- Frontend runs the Vite dev server; a production build needs a static server (nginx).
- Rule-based analysis is keyword matching. It is predictable, not smart.
