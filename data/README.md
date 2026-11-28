# Synthetic data

All data here is **fake**. Names, IDs, insurers and plans are invented.
Diagnosis codes are public **ICD-10** codes; service codes are internal codes of this project.

Regenerate at any time (same seed â†’ same data):

```powershell
python data/scripts/generate_synthetic.py
```

## Files

| File | What it contains | Used by |
|---|---|---|
| `synthetic/payers.json` | 3 fictional insurance companies | HIS API |
| `synthetic/plans.json` | Gold / Silver / Basic plans: copay, annual limit, prior-auth and excluded categories | HIS API, agent rules |
| `synthetic/patients.json` | 20 patients | HIS API |
| `synthetic/coverages.json` | One insurance coverage per patient (2 are expired) | HIS API (eligibility) |
| `synthetic/encounters.json` | 25 visits with diagnoses and service lines | HIS API |
| `synthetic/prior_authorizations.json` | 9 payer prior-auth responses: approved / pended / rejected, approved services and quantities, validity dates | HIS API |
| `synthetic/catalog.json` | Service catalog, diagnosis list, serviceâ†’diagnosis rules | HIS API, agent |
| `../agent/evals/expected_outcomes.json` | The **answer key** for each encounter | Evals only â€” never shown to the agent |

## Data model

```
Payer 1â”€â”€* Plan 1â”€â”€* Coverage *â”€â”€1 Patient 1â”€â”€* Encounter
                                               â”œâ”€â”€ Diagnoses (ICD-10)
                                               â””â”€â”€ Services (code, category, price)
```

## Test scenarios

| Expected outcome | Encounters | What the agent must detect |
|---|---|---|
| `ready` | 7 | Clean claims, or prior auth present |
| `needs_prior_auth` | 8 | No authorization, expired authorization, quantity above approved, service not in authorization, authorization still pended |
| `not_eligible` | 2 | Expired coverage |
| `partially_covered` / `not_covered` | 4 | Cosmetic, optical, dental exclusions; prior auth rejected by payer |
| `needs_review` | 3 | Service not justified by diagnosis, or missing diagnosis |
| `exceeds_limit` | 1 | Claim exceeds the plan's annual limit |

