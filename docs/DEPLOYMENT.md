# Deployment guide

**For the beta launch, use Render:** `render.yaml` at the repository root is a Blueprint that creates everything
(Postgres 16 with daily backups and point-in-time recovery on paid plans, Redis, the API, the website and the nightly
purge job). Step-by-step, with the values to paste, is in `docs/LAUNCH.md`. The rest of this page is the general shape
if you later move to AWS, GCP or a UAE region.

## Recommended production shape

- **API:** the backend container behind a load balancer with TLS, at least 2 instances.
- **Web:** the frontend container (or Vercel), with `API_ORIGIN` pointing at the API's internal URL.
- **Database:** managed PostgreSQL 16 with encryption at rest, automated backups and point-in-time recovery.
  Hosting in the UAE or EU is advisable for PDPL and GDPR (see SECURITY.md).
- **Redis:** managed Redis for rate limiting. No persistence is needed.
- **Secrets:** a secrets manager (AWS Secrets Manager, GCP Secret Manager or similar), injected as environment variables.
- **Scheduler:** run `python -m app.cli purge` daily.

## Steps

1. **Secrets.** Generate `JWT_SECRET` and at least one `FIELD_ENCRYPTION_KEYS` key (commands in `.env.example`).
   Back up the encryption keys separately from the database: losing them means losing all encrypted data.
2. **Environment.** Set `ENVIRONMENT=production`, `COOKIE_SECURE=true`, `APP_BASE_URL`, `API_CORS_ORIGINS`.
3. **Migrate:** `alembic upgrade head` as a one-off job before each release.
4. **Seed:** `python -m app.cli seed`. In production, content is created as draft and unverified.
5. **Admins:** `python -m app.cli create-admin ops@... --role admin` and at least two `--role clinical_admin` accounts
   (the two-person rule needs two).
6. **Content:** the beta runs with `CONTENT_REQUIRE_APPROVAL=false`, so the wellness content is shown as written.
   Set it to `true` if you later want each item approved in the admin console before it is shown.

## Anthropic (AI companion)

- `LLM_PROVIDER=anthropic`, `ANTHROPIC_API_KEY`, `ANTHROPIC_MODEL=claude-opus-5-5`.
- Check the data-retention and zero-data-retention options for your account, and disclose the processor in the privacy policy.
- Set usage alerts in the Anthropic Console. Elevate counts tokens per user and enforces monthly message allowances per plan;
  the admin overview shows estimated monthly cost.

## Stripe (web payments)

1. Create products Premium and Elite, each with monthly and annual prices in AED, and put the price IDs in the
   `STRIPE_PRICE_*` variables.
2. Webhook endpoint: `https://<api>/api/payments/webhooks/stripe`. Events: `checkout.session.completed`,
   `customer.subscription.created`, `customer.subscription.updated`, `customer.subscription.deleted`, `invoice.paid`,
   `invoice.payment_failed`. Put the signing secret in `STRIPE_WEBHOOK_SECRET`.
3. Enable the Customer Portal if you want users to manage cards there.
4. Test with Stripe test mode and `stripe listen --forward-to localhost:8000/api/payments/webhooks/stripe`.

Native apps use Apple and Google in-app purchase through RevenueCat (webhook `/api/payments/webhooks/revenuecat`,
`PAYMENTS_PROVIDER` stays `stripe` for the web, or `none` while the beta keeps Premium free).

## Monitoring

- `GET /api/health` for load-balancer checks.
- JSON logs to your log platform. They contain no user content by design.
- Sentry: set `SENTRY_DSN`. It sends no request bodies, user details, query data or local variables.
- Alerts worth setting: 5xx rate, webhook failures, urgent safety-event spikes (admin metrics), AI error rate, AI cost per day.

## Docker images

`docker compose up --build` runs the full stack. The images weren't built in the development sandbox because its
network proxy blocks package downloads inside containers. Build them in CI before the first deploy.

## Release checklist

- [ ] `pytest`, `npm run lint`, `npm test`, `npx playwright test` green
- [ ] `alembic check` shows no pending model changes
- [ ] Crisis numbers verified this quarter (SAFETY.md)
- [ ] Any change to the companion prompt or model has passed the red-team set
- [ ] Privacy policy and terms dates updated if what the app collects changed (`frontend/src/content/legal.ts`)
