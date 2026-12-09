# API overview

Base path `/api`. Interactive docs: `/api/docs` (Swagger). Full spec: [openapi.json](openapi.json)
(regenerate with `python -c "import json; from app.main import app; print(json.dumps(app.openapi(), indent=1))"`).

The API is client-agnostic: the web app, and later the iOS and Android apps, use the same endpoints.

## Authentication

| Client | How |
|---|---|
| Web | `POST /auth/login` sets httpOnly cookies. Send `x-elevate-csrf: 1` on every POST, PUT, PATCH and DELETE |
| Mobile and other clients | Send `x-elevate-client: mobile` to login, register and refresh to receive `access_token` and `refresh_token` in the body. Then send `Authorization: Bearer <access>`. Refresh with `POST /auth/refresh {"refresh_token": ...}`. Refresh tokens rotate; store the new one every time |

Errors: `{"detail": "..."}` with 400 (validation), 401 (sign in), 402 (plan upgrade needed), 403 (forbidden or consent
missing), 404, 409 (state conflict), 429 (rate limited).

## Endpoint groups (78 operations)

| Group | Purpose | Key endpoints |
|---|---|---|
| `auth` | Accounts and sessions | `register`, `login`, `refresh`, `logout`, `me`, `change-password` |
| `users` | Profile, onboarding, consent, privacy | `POST /users/onboarding`, `PATCH /users/me`, `POST /users/consents`, `GET /users/me/export`, `POST /users/me/delete` |
| `safety` | Crisis resources (public), self-report | `GET /safety/resources?country=AE`, `POST /safety/self-report` |
| `assessments` | Instruments and reflective modules, one question at a time | `GET /assessments/catalog`, `POST /assessments/sessions`, `.../answer`, `.../back`, `.../safety-check`, `.../complete`, `GET /assessments/results` |
| `companion` | AI companion conversations | `GET /companion/status`, `GET/POST /companion/conversations`, `POST /companion/conversations/{id}/messages`, feedback |
| `programmes` | Recommendations, plans, daily activities, goals | `recommendations`, `preview`, `POST /programmes` (start), `current`, `current/today`, `{id}/complete`, `{id}/adjust`, `goals/all` |
| `mood` | Daily check-ins | `POST /mood`, `GET /mood`, `GET /mood/today` |
| `journal` | Encrypted journal with guided prompts | `GET/POST /journal`, `GET/PUT/DELETE /journal/{id}`, `GET /journal/prompts` |
| `progress` | Measured data kept separate from interpretation | `overview`, `weekly-report` (Premium), `monthly-report` (Elite) |
| `library` | Approved interventions and articles | `GET /library/interventions`, `GET /library/articles/{slug}` |
| `subscriptions` | Plans and billing | `plans`, `me`, `checkout`, `change`, `cancel`, `resume`, `billing-history` |
| `payments` | Provider webhooks | `POST /payments/webhooks/stripe`; dev only: `mock/complete`, `mock/simulate` |
| `admin` | Metrics, governance, library review, audit | `admin` and `clinical_admin` roles only. No endpoint returns journal, conversation or answer content |

Every response that can contain a safety event includes a `safety` object (`level`, `message`, `resources`) that the
client must render.
