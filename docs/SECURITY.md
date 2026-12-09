# Security and privacy

Elevate holds special-category health data. The design goal is that a database leak, a log leak or a curious admin
exposes as little as possible.

## Controls

| Area | Control | Where |
|---|---|---|
| Passwords | Argon2id; at least 10 characters with mixed case and a digit; login timing equalised for unknown emails | `core/security.py`, `auth/router.py` |
| Sessions | 15-minute JWT access token; 30-day refresh tokens stored only as hashes, rotated on every use; reuse of a rotated token revokes the whole family | `auth/router.py` |
| Web cookies | httpOnly, SameSite=Lax, Secure in production; refresh cookie scoped to `/api/auth` | `auth/router.py` |
| CSRF | Cookie-authenticated unsafe requests must send `x-elevate-csrf: 1` (a cross-site form can't set it); webhooks and Bearer requests are exempt | `main.py` |
| Mobile | `x-elevate-client: mobile` returns tokens in the body for Keychain/Keystore storage, then uses Bearer auth | `auth/router.py`, `frontend/src/lib/api.ts` |
| Encryption at rest | Field-level MultiFernet (AES-128-CBC + HMAC) for journal text, companion messages, mood notes, assessment answers, profile free text and goals; key rotation supported | `core/crypto.py` |
| Encryption in transit | TLS at the load balancer; HSTS and security headers | `main.py`, DEPLOYMENT.md |
| Authorisation | Roles `user`, `clinical_admin`, `admin`; every query is scoped to the current user; admins get aggregates only | `core/deps.py`, tests in `test_authorization.py` |
| Rate limiting | Redis fixed window on auth endpoints (register, login, refresh and others), companion messages, data export and account deletion | `core/ratelimit.py` |
| Logging | Structured JSON, metadata only (method, path template, status, duration, request ID); a redaction filter masks password, token, secret and content-like fields | `core/logging.py` |
| Audit | Append-only audit log for auth events, consent changes, exports, deletions, role changes and governance actions | `users/models.py` |
| Prompt injection | User content is delimited and labelled as untrusted data; retrieved content comes only from approved library entries; a deterministic output guard checks replies | `ai_companion/` |
| Payments | Webhooks verified by signature; idempotent processing (`processed_webhooks`); no card data touches Elevate | `payments/` |
| Secrets | Environment only; production refuses to start with default secrets, missing encryption keys or mock providers | `core/config.py` |

## Data subject rights

- **Export:** `GET /api/users/me/export` returns all the user's data as JSON, decrypted. It is audited.
- **Deletion:** `POST /api/users/me/delete` needs the password plus typing "DELETE". It cancels any subscription with the
  provider, then deletes the user and cascades to all their data. The deletion audit entry records that a deletion happened, with no user identifier.
  This is available in-app in Settings, as Apple guideline 5.1.1(v) requires.
- **Consent:** an append-only ledger. Terms and sensitive-data processing are required. AI processing, research and model
  training, and email reminders are optional and can be withdrawn at any time. Research is off by default.
- **Retention:** `python -m app.cli purge` (run daily) removes expired tokens and safety events older than
  `SAFETY_EVENT_RETENTION_DAYS`.

## UAE PDPL and GDPR mapping (for counsel to confirm)

| Requirement | How Elevate addresses it |
|---|---|
| Lawful basis for health data | Explicit consent captured at registration (`sensitive_data_processing`), versioned and timestamped |
| Purpose limitation | Research use is a separate opt-in consent, off by default |
| Data minimisation | Optional and skippable onboarding questions; safety events store no text; logs store no content |
| Access, portability | JSON export |
| Erasure | In-app deletion with cascade |
| Security of processing | Encryption at rest and in transit, RBAC, audit, rate limiting |
| Cross-border transfer | AI provider (Anthropic) and Stripe process data outside the UAE. This needs a transfer assessment and must be disclosed in the privacy policy. Consider UAE or EU hosting for the database |
| DPO, records of processing | Organisational, to do |
| Breach notification | Organisational runbook, to do |

UAE health-data specifics (for example Federal Law No. 2 of 2019 on ICT in health fields, and DHA/DOH rules) may
apply depending on how the product is classified. Legal review is required before launch.

## Known gaps

- No MFA yet (recommended for admin roles before launch).
- No email verification or password reset by email yet (needs an email provider).
- Field encryption uses application-held keys. Move them to a KMS (AWS KMS or GCP KMS envelope encryption) for production.
- No third-party penetration test yet.
