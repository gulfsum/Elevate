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

## EUNOIA 3.0: cognitive simplification and the calm colour system (Dec 10)

### Audit: the 20 problems we fixed (most important first)
1. Everything was dark forest green; heavy and low-energy. Light is now the default, dark is optional.
2. Home had 7 blocks and was 2.3 screens long; the check-in, programme, thought, activity, comfort card and extras all competed.
3. Home's programme card repeated itself ("Your programme", "Today's next step", "Today's session").
4. Program opened with a big heading and an overview card, then a second "next session" card repeating week and progress.
5. Every programme week was listed; there was no compact summary of earlier weeks.
6. The programme library had no search or categories.
7. Companion led with a long heading and four large starter buttons; the message field sat below them.
8. Previous conversations were a full list on the Companion screen.
9. Journal showed 13 tap targets before the first entry (prompt card with 3 actions, 3 tabs, search, 4 filters).
10. The journal editor put six prompts and ten tags above and below the writing area.
11. Progress looked like a dashboard: three stat tiles, a grid, bars and milestones at once.
12. The red "Get help now" pill on every screen read as an alarm.
13. The More menu was one flat list of 11 items.
14. Secondary screens (Wrapped, Letters, Library, Comfort List) had no clear way back and lit no tab.
15. The greeting was 36px and wrapped to two lines.
16. Uppercase tracked labels on almost every card added noise and are harder to read.
17. The check-in asked again even after you'd checked in, and always offered the tag follow-up.
18. 117 hard-coded colours; charts and the thought card only worked on dark backgrounds.
19. Two different "primary" button styles (cream pills and dark buttons).
20. Onboarding was 7 steps, asked for your name again, and asked privacy choices before you had seen any feature.

### What changed
- Design tokens in `globals.css` (`--color-background`, `--color-surface`, `--color-primary`, `--color-text-primary`, … plus programme, reflection and editorial surfaces). Older token names point at them, so every screen follows. Dark mode overrides the same names under `html[data-theme="dark"]`. Appearance (Light / Dark / Match my device) lives in Settings and More; light is the default; stored per device.
- Sage-teal #789B91 measures 2.6:1 on ivory, so it's used for brand accents only; text, links and buttons use a deeper sage-teal (#46675E, 5.4:1). `tests/contrast.test.ts` checks 70 token pairings in both themes.
- Component kit in `ui.tsx`: one primary/secondary/quiet button style, Card tones, PageHeader, SectionHeading, Disclosure, Sheet (bottom sheet), ProgressBar, EmptyState, ErrorState, quiet Loading.
- Home: compact greeting, check-in (folds to one line once done), one programme next-step card with one button, one idea (Try this / Save for later / Another idea), the daily thought (save, share), and up to three "For you" links only when relevant. Saved ideas now appear in My Comfort List (they were saved but never shown).
- Program: one card with programme, progress and today's session; this week's sessions; a one-line summary of finished weeks; "See all weeks" and settings folded away; library separate, searchable and grouped.
- Companion: "What's on your mind?", the message field first, starters as small chips, past chats in a sheet, AI consent asked in context the first time.
- Journal: one "Write an entry" button, one optional prompt, Recent / Calendar / Saved, search behind a button; the editor puts writing first with prompts and tags folded away.
- Progress: programme, check-ins, milestones, monthly letters, Wrapped; numbers and charts under "More detail".
- Onboarding: 4 short screens then Home. Only age range and the "not an emergency service" acknowledgement are required. Name comes from sign-up. Country is guessed from the time zone and editable in Settings.
- Secondary screens light their parent tab and show a back link. Animations shortened; reduced motion respected everywhere.

### Tests run
- Usability journeys A–H (`frontend/demo/usability/journeys.cjs`), light and dark, phone size: 38 of 38 checks pass. axe-core WCAG 2.2 AA: 0 violations on 18 screen scans. Automated, not participant results.
- vitest 87 passed (contrast, check-in, appearance, sheet, programme card). pytest 204 passed. `tsc` clean, `next build` OK.

### Not done / open
- No real participants yet, so the 90% targets in the brief are unmeasured. A 5-person moderated test is the next step.
- Theme choice is stored on the device, not the account.

## EUNOIA 4.0: The Real Healing Journey (Dec 10)

Plan: `docs/EUNOIA_4_0_PLAN.md`. Safety: `docs/SAFETY_ESCALATION.md`. Outcomes: `docs/OUTCOMES_FRAMEWORK.md`.

Built:
- Evidence registry (`backend/app/modules/evidence`): 23 sources and 27 techniques. Every citation is marked "to be verified by a clinician"; none were invented. Content governance table `content_items` with approve, withdraw, request changes and restore (clinical_admin only approves; every action is audited). With `CONTENT_REQUIRE_APPROVAL` on (the default in production and staging), unapproved pathways cannot be started and withdrawn sessions return 410.
- Six 6-week pathways A–F on the existing programme engine, each week a core session in the EUNOIA Session Method (Understand, Recognize, Learn, Practice, Apply, Reflect, Carry Forward) with a 5-minute version, a Life Outside the Screen activity and a skippable weekly review. Pathway D is stabilisation only and never asks about events. All content is labelled "Draft, pending clinical review".
- Rule-based adaptive engine (continue, shorter version, welcome back, alternative, pause). It never intensifies anything and uses no AI.
- My Inner Map (encrypted entries, count-based patterns after 5 entries, own observations), I Need a Moment (7 flows, public, urgent help on every screen), Audio companion (7 scripts, device voice, text always visible), Support Circle (EUNOIA never sends anything), My plan for staying well, weekly reflections, opt-in outcomes schedule.
- Free tier: Moment, Inner Map, plan, Support Circle, audio and week 1 of any pathway. Crisis help stays free.
- Legacy programmes keep working for existing users; the 7 old focuses are no longer offered to new starts.

Checks: backend 249 tests pass (45 new); frontend 94 tests pass, tsc clean, next build OK; Alembic upgrade/downgrade/upgrade clean. Automated phone-size journeys (`frontend/demo/usability/journeys.cjs`, 390x844): 60 of 60 checks pass in light and dark, and axe finds no WCAG 2.2 AA violations on 18 screens in each mode. These are automated checks, not results from real participants.

Before launch: clinical review and approval of every pathway, verification of every citation, confirmation of UAE numbers, and real-user testing.

## EUNOIA 4.1: First-run onboarding, Arabic, gentle reminders and widget (Dec 15)

Built:
- **First run (about a minute).** Five short screens: welcome (language, age range, not-an-emergency note), how are you feeling right now (one tap), what would you like help with (up to three), how much time + would a gentle reminder help, and "here's your starting point". It saves the profile, activity interests, daily minutes and reminder choice, logs the first check-in, and starts the suggested pathway (shorter sessions if the person has about 5 minutes or isn't feeling great). Home then meets the feeling (daily line, a gentle card on hard days pointing to Need a moment and the companion), shows "Set up for you" (focus, minutes, reminder time, Change) for the first days, and offers the shorter version of core sessions when the person said about 5 minutes. Pure logic in `frontend/src/lib/personal.ts`.
- **Arabic.** Language switch in onboarding, the sign-in screens, Settings and More > Appearance. Whole app right to left (Tailwind logical utilities, mirrored arrows), IBM Plex Sans Arabic + Noto Naskh Arabic, Western digits. App text: `frontend/src/locales/ar.ts` (English source string is the key; a test fails if any app string lacks Arabic). Server text: `LocaleMiddleware` (`backend/app/core/i18n.py`) translates EUNOIA-written content on an allowlist of endpoints by exact match and `{placeholder}` patterns from `backend/app/i18n/` and never touches what people wrote. Translated: check-in replies, activities, all six pathways' names and descriptions, every Pathway A session (all 6 weeks, full and short), Need a moment flows, crisis resources, reminder copy, journal prompts, plans, Your Soundtrack. 45 original Arabic Daily Thoughts (Gulf and wider Arab imagery). Safety detector recognises Arabic (MSA and common Gulf, Levantine and Egyptian phrasing) with Arabic normalisation and negation. The companion replies in the person's language.
- **Gentle reminders.** More > Reminders & widget: evening check-in (default 8:30 PM), optional morning Daily Thought, quiet weekends, a preview of how it looks. Seven rotating lines that never mention feelings, streaks or missed days. On the phone they are local notifications (`@capacitor/local-notifications`, 14 days ahead, refreshed on each app open; tap opens Home with the check-in ready). In a browser the choice is saved and applies in the app.
- **Daily Thought widget.** The app passes only today's thought, source, local date and language to the widget. Native code is in `frontend/mobile/` (iOS WidgetKit small + medium and a Capacitor plugin with an App Group; Android AppWidget + plugin) with setup steps in `frontend/mobile/README.md`. Both mirror for Arabic and show "Open EUNOIA for today's thought" instead of a stale one. **Not compiled yet**: needs Xcode / Android Studio.
- Preview: the mock API applies the same Arabic dictionaries as the server (exported by `record_demo_fixtures`), so the clickable preview works fully in Arabic. A new person in the preview no longer sees the sample person's Comfort List.

Checks: backend 265 tests pass (16 new in `tests/test_i18n.py`, including every Pathway A session fully Arabic); frontend 107 tests pass (13 new in `tests/i18n.test.ts`), tsc clean, `next build` static export OK. Journeys at 390x844: `journeys-41.cjs` (first-time user in English and Arabic: onboarding, Home, first session, every tab, reminders, widget, switching language) 77 of 77 checks pass; `journeys.cjs` (returning user, light and dark) 50 of 50; axe finds no WCAG 2.2 AA violations on 14 screens in each language. Automated checks, not real participants.

Not done yet / before launch:
- Arabic for Pathways B–F session content and audio scripts (their names, descriptions and weekly titles are Arabic; sessions show in English with Arabic around them), check-up questionnaires (need officially validated Arabic versions of PHQ-9/GAD-7 etc.), library articles, Twin.
- Native-speaker editorial review of all Arabic, and bilingual clinical review of the clinical wording and the Arabic safety patterns.
- Build and test the native widget and notifications on real devices; real bundle id and App Group.

## Launch readiness: invite-only beta, hosting, phone apps, store kit (Dec 15)

Aser decided to launch without a clinical or legal review and learn from real users. The app is framed as self-guided
wellness, not therapy; the crisis safety layer stays on. Step-by-step launch guide: `docs/LAUNCH.md`.

- **Arabic everywhere a tester will go.** Pathways B to F (every week, full and short versions), the 7 audio scripts and
  the reflective check-ups (`backend/app/i18n/ar_content_bf.py`). Server error messages show in Arabic too. Validated
  screenings (PHQ-9 and others) stay in English with a note until officially validated Arabic versions are added.
- **Wellness labels.** "Draft, pending clinical review" became "Wellness guide by EUNOIA" with a plain not-therapy note.
  Production runs with `CONTENT_REQUIRE_APPROVAL=false`.
- **Invite-only beta.** `BETA_INVITE_CODES` (invite links fill the code in), `BETA_PREMIUM` (everyone gets Premium free),
  `PAYMENTS_PROVIDER=none`. Website waitlist for people without a code. Sign-up limit raised to 20 an hour per network.
- **Feedback and usage statistics.** Feedback button on every screen (encrypted, admins only). Usage statistics are an
  allowlist of event names and screens, never content, and can be turned off in Settings. Admin > Beta shows testers,
  the onboarding-to-week-two funnel, features, screens, feedback and the waitlist (CSV).
- **Store purchases.** RevenueCat for Apple and Google (`/api/payments/webhooks/revenuecat`), restore and manage links,
  auto-renew text. Off during the beta.
- **Hosting.** `render.yaml` Blueprint: Postgres 16 with backups, Redis, API, web, nightly purge. Sentry without personal data.
- **Phone apps.** Native iOS and Android projects committed, with the Daily Thought widget wired in, secure token
  storage, splash and status bar. iPhone only for now. CI builds both on every push.
- **Store kit.** `docs/STORE_LISTING.md` (EN and AR text, keywords, age rating, App Privacy, Data safety, reviewer notes)
  and `docs/store/` screenshots. Plain privacy policy and terms in both languages.
- **Fixes found by testing as a new user:** Arabic pages briefly rendered English and React redrew them (hydration
  mismatch); the feedback sheet opened inside the header on phones; mood labels at the end of a session were English in
  Arabic; admins were sent through onboarding before reaching the console.
- **Tests:** `frontend/demo/usability/journeys-launch.cjs` runs the real stack: invite sign-up, onboarding, a full first
  session of every pathway B to F (Arabic for C to F and B), feedback, plan screen, Twin hidden, legal pages, the
  statistics switch and the admin dashboard.

Still to confirm with Aser: prices (AED 49 / 99) and the UAE crisis numbers (999, 998, 800 HOPE).
