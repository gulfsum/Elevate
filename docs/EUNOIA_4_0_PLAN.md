# EUNOIA 4.0 — The Real Healing Journey: implementation plan

Status: plan written 10 Dec 2026 after inspecting the 3.0 codebase. All therapeutic content created in 4.0 is
**draft, pending qualified clinical review**. Nothing here claims to treat or cure any condition.

## 1. What exists today (inspected)

| Area | Today | Gap against the 4.0 brief |
|---|---|---|
| Programmes | `programmes/content.py`: 7 focus areas × 8 weekly *themes*, each a one-line lesson + 3 exercises from a shared pool of 32. `generator.py` repeats the same three day shapes every week. | Content is thin and repetitive (same reflection pattern, same exercise reused across focuses). No session method, no objectives per session, no references per session, no review metadata. |
| Session player | `sessions.steps()` turns a day into screens (intro, learn, practice, question, reflection, complete); progress saved per (week, day). | Works well and is tested; reuse it. Needs step types for the 7-part method, a short version, and life-outside-the-screen. |
| Evidence | `knowledge_base`: 15 interventions, 16 real sources seeded `unverified`, admin verify workflow. | No per-technique registry with population, contraindications, version, review date; no distinction between evidence-supported and EUNOIA-created techniques. |
| Governance | `ProgrammeTemplateStatus` (on/off + approved per focus), clinical_admin role, audit log. | Not per content item; no version, language, audience, withdraw-and-revise. |
| Safety | Deterministic detector (EN + AR) runs before any AI, crisis response, country resources, `SafetyEvent` without text. | Not yet run on any new 4.0 text fields; no "I need a moment" flows; escalation policy not written down. |
| Plans | Programmes need Premium (free = 0 weeks). Safety never gated. | Need a free taste of pathways; urgent help stays free. |

## 2. Decisions

1. **Pathways reuse the programme engine.** Six new focus keys (`finding_yourself`, `finding_calm`,
   `finding_way_back`, `understanding_past`, `letting_go`, `better_connections`). Same `UserProgramme`,
   journey, session player, save-and-resume and Home card, so nothing in the five tabs breaks. The seven
   older focus areas stay in code so existing users keep their programmes and progress, but they are no
   longer offered for new starts.
2. **Six weeks per pathway, three sessions a week:**
   - Day 1, core session in the EUNOIA Session Method:
     Understand → Recognize → Learn → Practice → Apply → Reflect → Carry Forward.
   - Day 2, Life Outside the Screen: one optional real-world activity, a short re-practice and an optional reflection.
   - Day 3, weekly reflection: learned, helped, difficult, changes, next, led by one question specific to that week.
   - Week 6 builds the personal maintenance plan.
   - 36 fully written core sessions, no placeholders.
   - The plan JSON stores only session ids and the content version. Text is read from the content files, so a revision or withdrawal applies everywhere.
3. **Short version of every core session** (about 5 minutes: the technique and practice only). The adaptive engine can *offer* it. It never adds or intensifies content.
4. **Evidence registry** (`app/modules/evidence/registry.py`). For every technique it records:
   - approach, purpose, target population, supporting sources (real citations only), limitations, contraindications
   - an `origin` of `evidence_supported` | `evidence_informed` | `eunoia_created`
   - version, clinical review status, last review date (None until a clinician reviews it)

   Citations are entered `unverified` until a person checks them.
5. **Content governance** (`content_items` table): content id, programme, kind, version, references, reviewer, approval status (`draft`, `pending_clinical_review`, `approved`, `withdrawn`), review date, language, audience, notes.
   - Synced from code on startup.
   - Clinical admins approve or withdraw; every change is audited.
   - `CONTENT_REQUIRE_APPROVAL`: true in production (unapproved pathways cannot be started), false in dev and the preview, where everything shows a "Draft, pending clinical review" label.
   - Withdrawn content is never served.
6. **Pathway D (Understanding Your Past)**:
   - Stabilisation and education only: safety, grounding, the window of tolerance, avoidance explained, sleep, self-compassion and the professional treatment pathway.
   - No memory retrieval, exposure, trauma narrative, EMDR or TF-CBT. Sessions never ask what happened.
   - A test asserts that no Pathway D text asks the user to describe, recall or write about the event.
7. **My Inner Map**: own table, all free text encrypted.
   - Entries link situation → thoughts → emotions → body → actions → what helped → a kinder response.
   - Patterns are shown only after 5 or more entries, and only when a value repeats at least twice.
   - Patterns are labelled "Something you might notice". They are counted by plain rules, never written by an AI.
   - Kept apart from the user's own observations. Everything can be edited and deleted.
   - Twin and matching never import it, and a test enforces this.
8. **I Need a Moment**:
   - Global entry: the header's "Get help" button becomes "Need a moment". The page opens with the emergency line one tap away, then asks "What would help you most right now?" with 7 options.
   - Each flow is deterministic, can be stopped at any point, has no forced body exercise (always an alternative) and asks no diagnostic question.
   - "I might not be safe" is always visible and goes straight to the safety protocol.
   - Free on every plan, no sign-in required for the flows.
9. **Adaptive engine** (`programmes/adaptive.py`): a pure function.
   - Inputs: session-length preference, completion, usefulness ratings, how-did-it-feel, mood check-ins, "slow down" requests, accessibility preferences, recent safety events.
   - Outputs one of: continue | offer short version | welcome back (no guilt) | offer an alternative technique of the same or lower intensity | suggest a pause plus professional support.
   - Cannot escalate. A test checks that every output is in that set.
10. **Weekly reflections**: stored separately; a private, editable summary built from the person's own words (no AI); skippable. Validated measures (PHQ-9, GAD-7, RSES) only through the existing check-ups, opt-in, never shown as a diagnosis.
11. **Support Circle**:
    - Contacts are optional and encrypted.
    - Message templates are filled in on the device and opened in the person's own messages app only when they tap.
    - The server never sends anything, and a test asserts there is no send endpoint.
    - Wording is clear that EUNOIA does not replace people.
12. **Maintenance plan**: one editable plan (skills, helpful exercises, difficult situations, early signs, coping, trusted people, professional support, future goals), prefilled from what the person marked helpful. The final week explicitly plans life *without* needing the app.
13. **Audio Companion**: seven scripts (grounding, morning, evening, self-compassion, mindfulness, difficult day, sleep). Each has text first and durations; "Listen" uses the device's own speech voices and languages. No recorded audio until voices are recorded and reviewed.
14. **Safety and escalation**:
    - Every new free-text field (Inner Map, reflections, session answers, support notes) runs through the detector, records a `SafetyEvent` without text, and returns the crisis response.
    - Two "worse" ratings in a row or an urgent event in the last 14 days → the engine suggests pausing and talking to a professional.
    - Policy written in `docs/SAFETY_ESCALATION.md`. No promise of monitoring or 24/7 human support.
15. **Outcomes framework** (`docs/OUTCOMES_FRAMEWORK.md` + an opt-in schedule endpoint): baseline, week 3, week 6, and follow-up at 3 months, using existing licensed instruments. Engagement is never reported as efficacy. Includes an academic-evaluation pathway.
16. **Plans**: Free gets week 1 of every pathway, plus everything safety-related: Moment, Support Circle, Maintenance plan, Inner Map and the audio scripts. Premium and Elite get the full pathways.

## 3. Placement in the five tabs (no new dashboard)

- **Home**: unchanged layout. The programme card shows the next pathway session; when the engine suggests something, the card says so in one line (e.g. "Shorter version available").
- **Program**: the library lists the six pathways; the journey screen shows the week, with Weekly reflections under "See all weeks"; the maintenance plan is linked when week 6 arrives.
- **Journal**: one quiet row, "My Inner Map".
- **Progress**: a "Weekly reflections" section (your summaries); the maintenance plan link.
- **More → Everyday**: Audio companion, Support Circle, My plan for staying well.
- **Header**: "Need a moment" replaces "Get help" (crisis numbers are on that screen, one tap).

## 4. Verification

- **pytest**: registry completeness (every session has a technique, objective, references, review metadata); no placeholder text; Pathway D forbidden-content scan; progression and save/resume; free vs premium gating; adaptive engine never escalates; weekly reflection CRUD; Inner Map privacy (owner-only, Twin never imports it, patterns threshold); Support Circle has no send path; safety triggers on all new text; governance withdraw hides content.
- **vitest**: Moment flow stop/skip, Inner Map pattern gating, weekly review.
- **Phone-size journeys** (Playwright, light and dark): choose a pathway → session → resume → weekly review → Inner Map → Need a moment → maintenance plan; axe scan on every new screen.
