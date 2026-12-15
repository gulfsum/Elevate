# Outcomes framework (optional)

Status: draft for clinical and research review.

## Principles

- Taking part is **optional** and opt-in (`preferences.outcomes_opt_in`). Skipping never changes access.
- EUNOIA uses only validated instruments that are already licensed and governed in its check-ups:
  - PHQ-9 and GAD-7 (free to use)
  - Rosenberg Self-Esteem Scale (public domain)
- WHO-5 stays disabled until WHO grants commercial permission. DASS-21 is excluded under its licence terms.
- Results are information about change over time. They are **never** presented as a diagnosis.
- Engagement figures (sessions completed, streaks, minutes) are reported separately and are **never** presented as evidence that a pathway works.
- EUNOIA makes no efficacy claims. A claim would need a properly designed study (see below).

## Schedule

| Timepoint | When | Instrument by pathway |
|---|---|---|
| Baseline | start | A: Rosenberg SES · B: GAD-7 · C: PHQ-9 · E: GAD-7 |
| Interim | week 3 | same |
| Completion | week 6 | same |
| Follow-up | 3 months after completion (week 18) | same |

- Pathway D: no measure by default, because PCL-5 is intended for use by clinicians.
- Pathway F: no measure by default, because the loneliness scales still need a licence review.
- Implemented by `GET /api/programmes/current/outcomes`.

## Data

- Scores are stored with the existing assessment results (encrypted detail, owner-only, exportable, deletable).
- Any research use would require a separate, explicit research consent, ethics approval, a data-protection impact assessment and de-identified extracts.

## Pathway for academic evaluation

1. Pre-register the protocol: aims, primary outcome, sample size, analysis plan.
2. Obtain ethics committee approval in the study country. In the UAE that means an approved research ethics committee and DoH or DHA requirements, as applicable.
3. Design: a randomised comparison (pathway vs waitlist or an active control), with measures at baseline, 6 weeks and 3 months.
4. Use independent analysis, and report with CONSORT, including adverse events and drop-out.
5. Update the evidence registry only from published, peer-reviewed results.
