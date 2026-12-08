# Test plan

| Layer | Where | What it covers |
|---|---|---|
| Unit | `backend/tests/test_analyzer.py` | Rule-based category, priority, sentiment |
| API | `backend/tests/test_api.py` | Create/get/patch/delete, input validation (422), 404s, filters, search, sort, pagination, stats |
| Database | `backend/tests/test_db.py` | Stored row matches response, no partial writes on rejected input, `updated_at`, delete isolation, SQL-injection strings stored as text |
| Error handling | `backend/tests/test_llm_fallback.py` | LLM timeout, HTTP error, non-JSON, invalid labels, score clamping, ticket creation survives provider outage |
| UI end to end | `e2e/test_e2e.py` (Playwright) | Create, search, filter, override, re-analyse, delete, empty state, dashboard, invalid input |

CI runs the backend suite against PostgreSQL and the e2e suite against the Docker stack.
The e2e suite assumes `ANTHROPIC_API_KEY` is unset (deterministic rules).

## Bugs found by these tests
| # | Bug | Cause | Fix |
|---|---|---|---|
| 1 | A title of only spaces was accepted and stored as an empty string | Length validated before trimming | `str_strip_whitespace=True` on `TicketIn` |
| 2 | Searching `%` or `_` returned every ticket | User input was passed into `ILIKE` unescaped | Escape `% _ \` and pass `escape="\\"` |

## Not covered
Accuracy of the analysis itself (needs a labelled evaluation set), load testing, authentication (none exists).
