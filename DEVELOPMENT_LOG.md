# Development log

## 9 December 2026: first full build

Branch `claude/build-elevate`. All 13 phases of the brief are implemented to a first production-oriented version.
Items marked **[confirm]** are guesses or hypotheses for Aser to confirm.

### Status by phase

| # | Phase | Status |
|---|---|---|
| 1 | Architecture, repository, config, Docker | Done. Docker images not built in the sandbox (proxy blocks package downloads inside containers); build in CI |
| 2 | Auth, users, consent, audit | Done. Argon2id, rotating refresh tokens, cookie and mobile token modes, consent ledger |
| 3 | Onboarding (10 items) | Done. 8 steps; sensitive questions skippable; "not an emergency service" acknowledgement required |
| 4 | Assessment engine | Done. PHQ-9, GAD-7, PCL-5 (opt-in), RSES; WHO-5 disabled pending licence; 5 reflective modules; one question at a time, pause and resume, back, skip; PHQ-9 item 9 safety pause |
| 5 | Crisis safety layer | Done. Deterministic EN and AR detection, location-based resources, no text stored |
| 6 | Evidence library and RAG | Done. 15 interventions, 7 articles, 15 sources (unverified), review workflow, Postgres full-text retrieval over approved content |
| 7 | AI companion | Done. Claude via an abstraction, guardrail prompt, output guard, refusal handling, allowance and cost tracking |
| 8 | Programmes (4/8/12/24 weeks) | Done. 7 focus areas, 3 intensities, user-chosen, trauma = stabilisation only, reassessment points |
| 9 | Mood tracker, journal, dashboard | Done |
| 10 | Progress engine | Done. Measured data and rule-based interpretation shown separately; meaningful-change thresholds; no manufactured progress |
| 11 | Subscriptions and payments | Done. Stripe checkout, upgrade and downgrade, cancel and resume, renewal, payment failure with 7-day grace, billing history; labelled dev mock |
| 12 | Admin and clinical governance | Done. Metrics, instant disable, two-person content approval, source verification, audit log; no access to private content |
| 13 | Tests and docs | Done. 121 backend tests, 9 frontend unit tests, Playwright e2e on desktop and mobile; docs in `docs/` |

### Key decisions

- **Instruments.** Licensing was checked against primary sources. DASS-21 is excluded (its FAQ forbids public-facing apps
  that return results). ACE is excluded pending clinical review. WHO-5 needs commercial permission. See the register.
- **Encryption.** Field-level encryption for all free text and answers, so a database dump alone doesn't expose content.
- **Safety first in code order.** Urgent detection short-circuits before consent, plan and model checks. Safety is never
  gated by plan or consent.
- **The companion uses `claude-opus-5-5`** with adaptive thinking, medium effort and streaming. A mock provider is used
  for development and tests and is labelled in the UI.
- **Plan copy only lists built features.** Anything not built is not advertised.
- **Pricing [confirm]:** Free AED 0, Premium AED 49 a month, Elite AED 99 a month; annual at 10x monthly (two months free).
  These are hypotheses from the brief, shown as "introductory pricing under test".
- **UAE crisis numbers [confirm]:** 999 police, 998 ambulance, 800 4673 (800 HOPE) National Mental Support Line,
  800 111 Dubai Foundation for Women and Children. All marked unverified until called.

### Open items (prioritised)

1. **Clinical sign-off** of all content, the companion prompt and crisis copy (blocker for launch).
2. **Legal:** privacy policy and terms are placeholders; PDPL cross-border transfer assessment for Anthropic and Stripe.
3. Password reset and email verification (needs an email provider such as Postmark or SES); reminder emails.
4. MFA for admin roles; KMS-backed encryption keys.
5. Apple and Google in-app purchase providers (see below).
6. Human escalation path or partner service; ML safety classifier as a second layer; red-team evaluation set.
7. Arabic: UI translation, licensed validated Arabic instruments, native review of Arabic safety patterns.
8. Semantic retrieval (pgvector) once the library grows; a grief focus area; push notifications.
9. Install and configure Sentry; build Docker images in CI.

---

## 10 December 2026: EUNOIA 2.0 to 2.3

- 2.0: four tabs (Today, Companion, Journal, Progress), everything else under More; Daily Thought; activity engine; optional Women's Wellness (cycle); first-week reveal.
- 2.1: Your Soundtrack (99 curated real songs, links out to Spotify, Apple Music and YouTube Music; optional Spotify PKCE connection, tokens encrypted and server-side only), My Comfort List, A Letter to Myself (consent, per-source and per-entry exclusions, editable, export).
- 2.2: Monthly Wrapped (real data only, private by default, share cards only for non-sensitive slides the person picks).
- 2.3: EUNOIA Twin, behind `FEATURE_TWIN` (off in production by default). Same city only, adults only, two-way gender/discovery matching, mutual acceptance before messaging, block, report, rate limits, moderation queue, deletion. `tests/test_twin_boundary.py` proves Twin code and queries never touch wellness data.
- Preview: `scripts/seed_demo` then `scripts/record_demo_fixtures` (re-seed before re-recording), then `npm run build:demo`. Twin people in the preview are illustrative and labelled as such.

### Before Twin can launch
- An age-assurance provider (self-declared birth date is not enough), legal review per launch country, and staffed moderation for reports.
- Spotify extended quota (development-mode apps only work for a small allowlist of users).

---

## 10 December 2026: EUNOIA 2.4, Program tab and simpler experience

- Five tabs: Home, Program, Companion, Journal, Progress. Everything else stays under More.
- Home: check-in, then the programme card as the main action (real next session, or "Let's find a starting point", or "You've completed today's session"), then the thought (save, share, another), one optional activity, and small links for Wrapped, letters and Soundtrack.
- Program: overview with % and sessions left, "Your next session", weekly journey with done, current, upcoming and later states, revisit finished sessions, and a library that explains who each programme is for, what to expect and what kind of support it is.
- Sessions: one programme day is one session, played one step per screen (`/programmes/session`). Progress is saved on every step (`programme_session_progress`), so people can exit and resume. Questions are optional. Finishing marks the day's activities complete.
- Journal: favourites and a calendar view. Companion: starters, previous conversations, privacy and emergency links on the first screen. Progress: programme, check-in history (emoji, never colour alone), milestones; detailed charts behind "more detail".
- Onboarding: welcome, five places, about you, goals, privacy, then an optional starting programme and first check-in.

---

## Mobile apps and the App Store

Aser wants Elevate on the App Store and Google Play. This section records how the build is prepared for that, and the
store rules that matter. (A full launch plan is a separate piece of work, to do after the build.)

### Recommended path: Capacitor

Wrap the existing Next.js frontend with **Capacitor** to produce iOS and Android apps, then add native features where
they add real value.

Why Capacitor over a rewrite in Expo (React Native):
- The frontend already builds as a static bundle (`npm run build:static` sets `output: "export"`). All pages are client
  components and use query parameters rather than dynamic routes, so the export works with no server.
- One codebase for web, iOS and Android, so the safety logic and copy stay identical everywhere.
- The API is client-agnostic: mobile mode (`NEXT_PUBLIC_CLIENT=mobile`) uses Bearer tokens instead of cookies.

What to add in the native shell:
- Secure token storage (Keychain and Keystore) through a Capacitor secure-storage plugin, plugged into `setTokenStore()` in `src/lib/api.ts`.
- **In-app purchase** via StoreKit 2 and Google Play Billing (for example RevenueCat or a Capacitor IAP plugin). Add an
  `apple` and `google` provider in `backend/app/modules/payments/` that verifies App Store Server Notifications v2 and
  Play Real-time Developer Notifications and feeds the same normalised-event processor. The entitlement logic doesn't change.
- Local notifications for check-in reminders, Face ID or biometric lock, haptics, and a native "Call" action on crisis
  numbers. These make the app clearly more than a website (guideline 4.2).

If the team later wants a fully native feel, Expo is the alternative; the API needs no changes for it.

### Apple rules that matter here

Checked against the App Review Guidelines on 9 December 2026:

- **3.1.1 In-app purchase.** Subscriptions that unlock features must use Apple's in-app purchase inside the iOS app.
  Stripe checkout can't be the iOS purchase path. On the **United States** storefront, apps may now include buttons and
  links to web purchase. On **other storefronts, including the UAE**, apps may not link to or encourage other payment
  methods. Plan: iOS uses IAP everywhere, and an account that subscribed on the web keeps its access when it signs in on
  iOS (allowed, as long as the app doesn't direct people to the web to buy).
- **3.1.2 Auto-renewing subscriptions.** The period must be at least 7 days, deliver ongoing value and work across the
  user's devices. Monthly and annual plans qualify. Clearly show price, period and renewal terms before purchase.
- **1.4.1 Medical and health apps** get greater scrutiny if they could give inaccurate information or be used to diagnose
  or treat. Apps should remind users to check with a doctor before making medical decisions. Elevate never diagnoses,
  labels results as not a diagnosis, and recommends professional help when scores warrant it. Keep that language in the
  store listing too, and don't market it as treatment.
- **5.1.1(v) Account deletion.** Apps with account creation must let users delete their account in the app. This is built:
  Settings, then Delete account (it also cancels the subscription).
- **5.1.2(i) Third-party AI.** You must clearly disclose when personal data is shared with third-party AI and get explicit
  permission first. This is built: the AI-processing consent is a separate, optional toggle that names the provider (Anthropic).
  Name it in the privacy policy and the App Privacy labels too.
- **5.1.3 Health data.** Health data can't be used for advertising or data mining. Elevate has no ads or trackers; keep it that way.
- **4.2 Minimum functionality.** The app must be more than a repackaged website. The native features above address this.

Google Play has comparable rules: Play Billing for digital subscriptions (with regional alternative-billing programmes),
a Health apps declaration, a Data safety form, and an account-deletion requirement, including a web deletion link.

Sources: [App Review Guidelines](https://developer.apple.com/app-store/review/guidelines/)
