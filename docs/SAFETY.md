# Safety design

The safety layer is the most important part of Elevate. Its rules:

1. **Deterministic first.** Crisis detection and the crisis response never depend on an LLM.
2. **Never paywalled.** Crisis resources are public (`GET /api/safety/resources` needs no account) and shown on every plan.
3. **Location-appropriate.** Numbers come from the user's country (set in onboarding), with international fallbacks.
4. **No text retained.** Safety events store the level, category, source and time. They never store what the user wrote.
5. **Fail safe.** If anything is uncertain, show resources. A false positive costs a moment; a false negative can cost a life.

## Detection (`backend/app/modules/safety/detector.py`)

Rule-based patterns in English and Arabic, grouped by category, with four levels:

| Level | Examples | Response |
|---|---|---|
| `urgent` | suicidal intent, self-harm, harm to others, immediate danger | Fixed crisis message plus emergency numbers. **The LLM is not called.** Logged as a safety event. |
| `elevated` | hopelessness, feeling unsafe at home, abuse disclosure | The reply continues with a safety addendum in the prompt; resources are shown. |
| `check_in` | negated or ambiguous phrases ("I'm not suicidal") | A gentle inline note with a link to support options. |
| `none` | | Normal flow. |

Negations downgrade to `check_in` rather than `none`. **The Arabic patterns need review by a native Arabic-speaking clinician.**

The detector runs on companion messages, journal entries, mood-check notes and reflective answers.
PHQ-9 item 9 (thoughts of being better off dead or of self-harm) scoring above 0 pauses the questionnaire and asks
"Are you safe right now?" before continuing. "Not safe" or "not sure" shows the crisis panel and records an urgent event.

## Companion guardrails

The order of operations for every companion message (`ai_companion/router.py`):

1. Safety detection on the user's text.
2. If `urgent`: deterministic crisis reply, no model call, no usage charge.
3. Consent check (AI processing must be on), then plan allowance check.
4. Retrieval from **approved** library content only.
5. Model call with the system prompt (`ai_companion/prompts.py`). Hard rules: no diagnosis, no claims of being a
   therapist or holding credentials, no medication advice, no trauma processing or detailed recounting, no fostering
   dependency, no promises of cure. User text is wrapped and labelled as data to resist prompt injection.
6. **Output guard** (`ai_companion/guard.py`): deterministic checks on the reply for diagnosis language, medication
   advice, credential claims and cure promises. A failing reply is replaced with a safe fallback, and the intervention
   is counted in admin metrics.
7. Model refusals are handled with a supportive fallback and resources.

## Programmes

- Users choose their programme. Elevate suggests options from assessment results but never auto-prescribes.
- The trauma focus is **stabilisation only**: safety, grounding, sleep, regulation. Graded-exposure exercises are swapped out.
  Trauma-focused CBT and EMDR are described as professional treatments, never delivered.
- If a user had an urgent safety event in the last 14 days, starting a programme requires acknowledging that it is not
  a substitute for immediate support.

## Crisis resources (`safety/resources.py`)

All numbers are marked `verified: False` until an operator confirms them by phone.

**UAE (to confirm before launch):** Police 999, Ambulance 998, National Mental Support Line 800 4673 (800 HOPE),
Dubai Foundation for Women and Children 800 111.

Before launch and **every quarter**, for every launch country:
1. Call each number and confirm that it connects, its hours and its languages.
2. Update `resources.py`, set `verified: True` with the date in the commit message.
3. Re-run the e2e test that checks the help page.

## Clinical governance

- Any admin can **disable** an instrument or programme instantly (takes effect on the next request).
- Only clinical admins can enable or approve. Library content needs two people (author plus a different clinical approver).
- Admins can't read journals, companion conversations or assessment answers; no endpoint exposes them.
- Every governance action is in the audit log.

## Not yet covered (see DEVELOPMENT_LOG)

- Human escalation (an on-call clinician or partner service) is not built. Elevate shows resources; it does not contact anyone.
- An ML classifier as a second layer behind the rules, evaluated on a labelled set, is recommended before scale.
- A red-team evaluation set for the companion prompt and guard should be run before every prompt or model change.
