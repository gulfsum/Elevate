# Launching EUNOIA: invite-only beta, then the stores

The plan is to put EUNOIA in front of a small invited group (50 to 200 people), watch how they use it, and then open it
on the App Store and Google Play. There is no clinical or legal review step. The app is presented as a self-guided
wellness app, not therapy, and the crisis safety layer stays on.

Everything in the code is ready. What is left needs your own accounts, so it is listed here as short steps.

---

## 1. Your accounts and keys

Do these in order. Each one says what to copy back into hosting (Render) or the app build.

| # | Account | What to do | What it gives you |
|---|---------|------------|-------------------|
| 1 | **Domain and email** | Buy a domain (e.g. `eunoia.app` or `eunoia.ae`). Create `support@` and `privacy@` mailboxes. | `NEXT_PUBLIC_SUPPORT_EMAIL`, the store support URL |
| 2 | **Render** (render.com) | Sign up, connect GitHub, New > Blueprint, pick `gulfsum/Elevate`. It reads `render.yaml` and creates the database, Redis, API, website and nightly clean-up job. Pick a paid Postgres plan so backups are kept (point-in-time recovery). | Your live web address |
| 3 | **Anthropic** (console.anthropic.com) | Create an API key and set a monthly spend limit. | `ANTHROPIC_API_KEY` |
| 4 | **Sentry** (sentry.io, optional but advised) | Create a Python project. | `SENTRY_DSN` |
| 5 | **Apple Developer** (developer.apple.com, USD 99/year) | Enrol as an organisation (needs the trade licence and a D-U-N-S number, free from Apple's lookup page; allow about a week). | TestFlight and the App Store |
| 6 | **Google Play Console** (USD 25 once) | Register as an organisation (also uses the D-U-N-S number). Organisation accounts skip the "12 testers for 14 days" rule that personal accounts must pass. | Internal testing and Google Play |
| 7 | **RevenueCat** (free to start) | Only needed when you start charging. Add the iOS and Android apps, create products `eunoia_premium_monthly`, `eunoia_premium_annual`, `eunoia_elite_monthly`, `eunoia_elite_annual` in both stores and attach them. Add a webhook to `https://<api>/api/payments/webhooks/revenuecat` with an Authorization value you choose. | `NEXT_PUBLIC_REVENUECAT_IOS_KEY`, `NEXT_PUBLIC_REVENUECAT_ANDROID_KEY`, `REVENUECAT_WEBHOOK_AUTH` |

### Values to paste into Render (Blueprint asks for them)

| Name | Value |
|------|-------|
| `FIELD_ENCRYPTION_KEYS` | Run `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`. **Keep a copy somewhere safe outside Render**: without it, encrypted journal entries can't be read. |
| `APP_BASE_URL` | `https://<your-domain>` |
| `API_CORS_ORIGINS` | `https://<your-domain>,capacitor://localhost,https://localhost` (the last two are the phone apps) |
| `ANTHROPIC_API_KEY` | from step 3 |
| `BETA_INVITE_CODES` | One or more codes, comma-separated, e.g. `CALM2027,FRIENDS27`. Use a different code per group so you can see where people came from. Leave empty to open sign-up to everyone. |
| `SENTRY_DSN` | from step 4, or leave empty |
| `NEXT_PUBLIC_SUPPORT_EMAIL` | `support@<your-domain>` |
| `REVENUECAT_WEBHOOK_AUTH` | leave empty until you charge |

Already set for the beta in `render.yaml`: Premium free for everyone (`BETA_PREMIUM=true`), no purchases
(`PAYMENTS_PROVIDER=none`), Twin off (`FEATURE_TWIN=false`), wellness content shown without an approval step
(`CONTENT_REQUIRE_APPROVAL=false`).

After the first deploy, open the Render shell for `eunoia-api` and make yourself an admin:
`python -m app.cli create-admin you@<your-domain> --role admin`. The admin console's **Beta** tab then shows sign-ups,
who comes back, the most-used features, and every piece of feedback.

### Before the first real tester

- [ ] Confirm the UAE crisis numbers in `backend/app/modules/safety/resources.py` (currently 999, 998 and 800 HOPE / 800 4673).
- [ ] Confirm prices (currently AED 49 Premium and AED 99 Elite per month) before you switch purchases on.

---

## 2. Phone apps: build and upload (needs a Mac for iPhone)

The iOS and Android projects are in `frontend/ios` and `frontend/android`. CI builds both on every push.

**iPhone (TestFlight)**
1. On a Mac with Xcode 26: `cd frontend && npm ci && NEXT_PUBLIC_API_URL=https://<api-domain> npm run build:static && npx cap sync ios && npx cap open ios`.
2. In Xcode, select the **App** target, Signing & Capabilities, choose your team. Do the same for **EunoiaWidget**.
   Keep the App Group `group.com.elevateproject.eunoia` on both.
3. In App Store Connect, create the app with bundle id `com.elevateproject.eunoia`.
4. Product > Archive > Distribute App > App Store Connect. The build appears in TestFlight in about 15 minutes.

**Android (internal testing)**
1. `npx cap sync android && npx cap open android`.
2. Build > Generate Signed App Bundle, create an upload key (store it and its password safely).
3. In Play Console, create the app, then Testing > Internal testing > upload the `.aab`.

If you'd rather not touch Xcode, a build service such as Codemagic or Ionic Appflow can sign and upload from GitHub
using your Apple and Google accounts.

---

## 3. The invite-only beta (50 to 200 people)

**Week 0: set up**
- Make one invite code per group (friends, a community, a workplace). The invite link is
  `https://<your-domain>/register?invite=CODE`, which fills the code in.
- TestFlight: add testers by email (up to 100 internal, or a public link for up to 10,000 external testers after
  Apple's short beta review). Play: add tester emails or a Google Group to internal testing (up to 100).
- People on the website's waitlist appear in Admin > Beta > Waitlist, with a CSV download.

**Weeks 1 to 4: run it**
- Start with about 50 people. Add the next group once a week passes with no serious problems.
- The feedback button (top of every screen) lands in Admin > Beta > Feedback. Read it daily and mark each one done.
- Watch three numbers in Admin > Beta: how many finish onboarding, how many finish a first session, and how many come
  back after a week. These say more than total sign-ups.
- Usage statistics are only event names and screens, never what people write. People can turn them off in Settings.

**What to look for before opening to everyone**
- Most people finish onboarding and a first session without asking for help.
- People come back in week two.
- No crash spikes in Sentry, and no feedback that the crisis help was hard to find.

---

## 4. Store submission checklist

Listing text, keywords, privacy answers and age-rating answers are in `docs/STORE_LISTING.md`, ready to paste.
Screenshots are in `docs/store/` (iPhone 6.9" at 1290x2796, Android phone at 1080x2160), in English and Arabic.

**Both stores**
- [ ] App name "EUNOIA", subtitle and description from STORE_LISTING.md, in English and Arabic
- [ ] Privacy policy URL: `https://<your-domain>/legal/privacy`
- [ ] Terms URL: `https://<your-domain>/legal/terms`
- [ ] Support URL or email
- [ ] A review account for the store reviewers (make one with an invite code and put it in the review notes)
- [ ] Review notes: the text in STORE_LISTING.md ("Notes for the reviewer")
- [ ] Screenshots uploaded
- [ ] Category: Health & Fitness

**App Store only**
- [ ] App Privacy answers (STORE_LISTING.md)
- [ ] Age rating questionnaire (STORE_LISTING.md) gives 18+
- [ ] iPhone only for now (iPad is turned off in the project, so no iPad screenshots are needed)
- [ ] When you start charging: subscriptions created in a group, with the auto-renew text already in the app

**Google Play only**
- [ ] Data safety form (STORE_LISTING.md)
- [ ] Health apps declaration: "Health and fitness > Mental and behavioural health", not a medical device
- [ ] Content rating questionnaire, target audience 18+
- [ ] Ads: none

**Things already handled in the app** (reviewers check these)
- Account deletion from inside the app (Settings > Delete account)
- Privacy policy and terms inside the app, in English and Arabic
- Crisis help reachable from every screen
- Restore purchases and "manage subscription" on the plan screen
- No tracking across other apps, so no tracking prompt is needed
