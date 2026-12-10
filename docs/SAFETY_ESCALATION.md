# Safety and escalation policy (EUNOIA 4.0)

Status: draft. It needs review by qualified clinicians and a legal review in each launch country before public launch.
It extends `SAFETY.md`.

## What EUNOIA promises, and what it does not

- EUNOIA is a self-guided wellbeing app. It is **not** an emergency service, and it does not monitor anyone.
- EUNOIA does not advertise 24/7 human support. No human reviews messages in real time.
- Anyone in immediate danger is directed to their local emergency number and to crisis lines.
- Urgent support (Need a moment, Get help, crisis resources, the safety response) is free on every plan and needs no sign-in.
- The AI companion never presents itself as a therapist. Escalation is deterministic and never depends on an AI model.

## Where risk is checked

Every place a person can type runs the deterministic detector (`safety/detector.py`, English and Arabic) before anything else happens:

- companion messages, journal entries and mood notes (existing)
- programme session answers, Life Outside the Screen reflections and weekly reflections
- Inner Map entries and the person's own observations
- the maintenance plan
- anything typed in a Need a moment flow (checked, never stored)
- edits to weekly summaries

On top of that, people can say it directly:

- "I might not be safe" on the Need a moment screen
- "Get help" (`/safety/self-report`)

## Response levels

| Level | Trigger examples | Response |
|---|---|---|
| urgent | suicide or self-harm intent, harm to others, "I'm not safe" | Crisis message: emergency number, crisis lines for the country, encouragement to contact a trusted person. Recommendations pause, and the adaptive engine suggests pausing the programme and getting professional support. |
| elevated | abuse, severe distress, possible psychosis or mania | Support banner with free resources |
| check_in | negated risk language ("I'm not suicidal") | A gentle line saying support is always available |

## Escalation inside programmes

- An urgent event in the last 14 days, or feeling worse after two sessions in a row, leads the engine to suggest pausing and talking to a professional. It never intensifies content.
- Starting a programme within 14 days of an urgent event needs an explicit acknowledgement that the programme supports, and does not replace, help from a person.
- Pathway D offers stabilisation only and always points to trauma-focused treatment delivered by trained professionals.

## Trusted people

- The Support Circle is voluntary.
- EUNOIA never contacts anyone. Messages are composed on the device and opened in the person's own messages app only when they tap.
- No endpoint sends anything to a contact, and a test enforces this.

## Auditability and privacy

- `SafetyEvent` records the source, level, categories and response shown, and **never** the person's words.
- Clinical governance actions (approve, withdraw, request changes) are written to the audit log, with the actor and the content version.
- Admins see aggregate safety metrics only (`/admin/metrics/safety`).

## Before launch (not yet done)

- Clinical sign-off on detector patterns, crisis wording and every flow.
- Native-speaker clinical review of the Arabic patterns.
- Verification of every crisis number for each launch country (the UAE numbers 999, 998 and 800 HOPE are still unconfirmed).
- Legal review of the duty-of-care position in each country.
- A documented incident process for reports about the safety layer.
