# Project Elevate

**Understand yourself. Heal with intention. Become stronger.**

Elevate is a mental wellbeing platform. It offers validated screening questionnaires, structured self-guided programmes,
a reflective AI companion grounded in a reviewed evidence library, mood tracking, journaling and honest progress
reporting. A deterministic crisis-safety layer sits underneath all of it.

> Elevate supports wellbeing. It is not a medical device, it doesn't diagnose, and it is not an emergency service.

## What's in the repository

| Path | What it is |
|---|---|
| `backend/` | FastAPI API: Python 3.12, SQLAlchemy 2, Alembic, PostgreSQL, Redis |
| `frontend/` | Next.js 16 web app (React 19, TypeScript, Tailwind 4, Recharts). It also builds as a static bundle for the native apps |
| `docs/` | Security, safety, deployment, API and clinical evidence documentation |
| `DEVELOPMENT_LOG.md` | Decisions, status, open questions and the App Store path |
| `docker-compose.yml` | Postgres, Redis, migrations, API and web in one stack |

## Quick start (Docker)

```bash
cp .env.example .env          # defaults run with the labelled dev mocks for AI and payments
docker compose up --build
# web: http://localhost:3000   API docs: http://localhost:8000/api/docs
docker compose run --rm api python -m app.cli create-admin you@example.com --role admin
```

## Quick start (local)

Requirements: Python 3.12, Node 22, PostgreSQL 16 and Redis 7 (Redis is optional in development).

```bash
# database
createuser -P elevate            # password: elevate
createdb -O elevate elevate && createdb -O elevate elevate_test

# backend
cd backend
python -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
alembic upgrade head
python -m app.cli seed
uvicorn app.main:app --reload --port 8000

# frontend (second terminal)
cd frontend
npm ci
npm run dev                      # http://localhost:3000, proxies /api to :8000
```

### Development mocks

Leaving `LLM_PROVIDER=mock` and `PAYMENTS_PROVIDER=mock` gives you a working app with no API keys:

- The **mock AI** returns canned reflective replies. The companion shows a "Development mode" label.
- **Mock payments** use a test checkout page labelled "no real money moves". It runs the same webhook processor as Stripe.

Production refuses to start with either mock enabled.

To use the real services, set `LLM_PROVIDER=anthropic` and `ANTHROPIC_API_KEY`, and `PAYMENTS_PROVIDER=stripe` with the
Stripe keys and price IDs (see `.env.example` and `docs/DEPLOYMENT.md`).

## Tests

```bash
cd backend && pytest                 # 121 tests: scoring, safety, auth, authorisation, payments, privacy...
cd frontend && npm run lint && npm test
# end to end (API and web running, with mocks):
cd frontend && npx playwright test   # desktop and mobile viewports; PW_CHROME_PATH=/path/to/chrome to use a local Chrome
```

## Operations

```bash
python -m app.cli seed                                   # idempotent evidence-library seed
python -m app.cli create-admin email --role clinical_admin
python -m app.cli purge                                  # retention: expired tokens, old safety events (run daily)
python -m scripts.gen_evidence_register > ../docs/CLINICAL_EVIDENCE_REGISTER.md
```

## Documentation

- [DEVELOPMENT_LOG.md](DEVELOPMENT_LOG.md): status, decisions, open items, mobile and App Store plan
- [docs/SAFETY.md](docs/SAFETY.md): crisis layer, AI guardrails, escalation
- [docs/SECURITY.md](docs/SECURITY.md): threat model, controls, PDPL and GDPR mapping
- [docs/CLINICAL_EVIDENCE_REGISTER.md](docs/CLINICAL_EVIDENCE_REGISTER.md): instruments, interventions, sources, sign-off status
- [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md): production setup, Stripe, secrets, monitoring
- [docs/API.md](docs/API.md): API overview. The full OpenAPI spec is served at `/api/docs` and stored in `docs/openapi.json`
