"""
Generate the synthetic dataset used by the mock HIS API and by the agent evals.

Everything here is fake: names, IDs, insurers and plans are invented.
Medical codes are public ICD-10 diagnosis codes; service codes are our own internal codes.

Run from the repo root:
    python data/scripts/generate_synthetic.py
"""

import json
import random
from datetime import date, timedelta
from pathlib import Path

# Same seed -> same data every run (like a fixed test fixture in C#)
random.seed(42)

OUT_DIR = Path(__file__).resolve().parent.parent / "synthetic"
TODAY = date(2026, 11, 28)

# ---------------------------------------------------------------------------
# 1) Reference data (catalogs)
# ---------------------------------------------------------------------------

# Fictional insurance companies (payers)
PAYERS = [
    {"id": "PAY-001", "name": "Nile Health Insurance", "country": "EG"},
    {"id": "PAY-002", "name": "Delta Care", "country": "EG"},
    {"id": "PAY-003", "name": "Red Sea Mutual", "country": "SA"},
]

# Insurance plans. These rules are what the agent must respect.
#   copay_percent        : patient share of each service
#   annual_limit         : max amount the payer pays per year (EGP)
#   prior_auth_categories: service categories that need approval BEFORE the service
#   excluded_categories  : never covered by this plan
PLANS = [
    {"id": "PLN-GOLD", "payer_id": "PAY-001", "name": "Gold", "copay_percent": 10,
     "annual_limit": 500000, "prior_auth_categories": ["MRI", "SURGERY", "INPATIENT"],
     "excluded_categories": ["COSMETIC"]},
    {"id": "PLN-SILVER", "payer_id": "PAY-002", "name": "Silver", "copay_percent": 20,
     "annual_limit": 150000, "prior_auth_categories": ["MRI", "CT", "SURGERY", "INPATIENT", "PHYSIO", "LAB_ADVANCED"],
     "excluded_categories": ["COSMETIC", "OPTICAL"]},
    {"id": "PLN-BASIC", "payer_id": "PAY-003", "name": "Basic", "copay_percent": 30,
     "annual_limit": 50000, "prior_auth_categories": ["MRI", "CT", "SURGERY", "INPATIENT", "PHYSIO", "LAB_ADVANCED"],
     "excluded_categories": ["COSMETIC", "OPTICAL", "DENTAL"]},
]

# ICD-10 diagnosis codes (public standard)
DIAGNOSES = {
    "J06.9": "Acute upper respiratory infection, unspecified",
    "E11.9": "Type 2 diabetes mellitus without complications",
    "I10": "Essential (primary) hypertension",
    "M54.50": "Low back pain, unspecified",
    "K29.70": "Gastritis, unspecified, without bleeding",
    "J18.9": "Pneumonia, unspecified organism",
    "N39.0": "Urinary tract infection, site not specified",
    "S83.511A": "Sprain of anterior cruciate ligament of right knee, initial encounter",
    "L70.0": "Acne vulgaris",
    "H52.4": "Presbyopia",
    "K02.9": "Dental caries, unspecified",
    "Z00.00": "General adult medical examination without abnormal findings",
}

# Internal service catalog: code -> (description, category, price in EGP)
SERVICES = {
    "CONS-GP":   ("General practitioner consultation", "CONSULTATION", 400),
    "CONS-SPEC": ("Specialist consultation", "CONSULTATION", 800),
    "LAB-CBC":   ("Complete blood count", "LAB", 250),
    "LAB-HBA1C": ("HbA1c test", "LAB", 350),
    "LAB-URINE": ("Urine analysis", "LAB", 150),
    "LAB-GENE":  ("Genetic panel", "LAB_ADVANCED", 9000),
    "RAD-XRAY":  ("Chest X-ray", "XRAY", 500),
    "RAD-CT":    ("CT scan", "CT", 3500),
    "RAD-MRI":   ("MRI knee", "MRI", 6000),
    "PHY-SESS":  ("Physiotherapy session", "PHYSIO", 600),
    "SUR-ACL":   ("ACL reconstruction surgery", "SURGERY", 85000),
    "ADM-DAY":   ("Inpatient day (ward)", "INPATIENT", 4000),
    "COS-PEEL":  ("Chemical peel (cosmetic)", "COSMETIC", 2500),
    "OPT-GLASS": ("Prescription eyeglasses", "OPTICAL", 1800),
    "DEN-FILL":  ("Dental filling", "DENTAL", 900),
}

# Which services make clinical sense for which diagnoses.
# The agent uses this to detect "diagnosis does not justify the service".
SERVICE_DIAGNOSIS_RULES = {
    "LAB-HBA1C": ["E11.9"],
    "RAD-MRI":   ["S83.511A", "M54.50"],
    "SUR-ACL":   ["S83.511A"],
    "PHY-SESS":  ["S83.511A", "M54.50"],
    "RAD-XRAY":  ["J18.9", "J06.9"],
    "LAB-URINE": ["N39.0", "Z00.00"],
    "ADM-DAY":   ["J18.9", "S83.511A"],
}

FIRST_NAMES = ["Omar", "Mona", "Youssef", "Salma", "Karim", "Nour", "Hassan", "Laila",
               "Mostafa", "Hana", "Tarek", "Dina", "Amr", "Rana", "Ziad", "Farida",
               "Sherif", "Yara", "Khaled", "Mariam"]
LAST_NAMES = ["Fahmy", "Saad", "Mansour", "Ezzat", "Nabil", "Ragab", "Hamdy", "Lotfy",
              "Shawky", "Fouad"]

# ---------------------------------------------------------------------------
# 2) Patients and their insurance coverage
# ---------------------------------------------------------------------------

def make_patients() -> list[dict]:
    patients = []
    for i in range(20):
        birth = date(1960, 1, 1) + timedelta(days=random.randint(0, 40 * 365))
        patients.append({
            "id": f"PAT-{i + 1:03d}",                      # PAT-001 ... PAT-020
            "mrn": f"MRN{100000 + i}",                      # medical record number
            "national_id": f"2{random.randint(10**12, 10**13 - 1)}",  # fake 14 digits
            "first_name": FIRST_NAMES[i],
            "last_name": random.choice(LAST_NAMES),
            "gender": "female" if i % 2 else "male",
            "birth_date": birth.isoformat(),
            "phone": f"+2010{random.randint(10**7, 10**8 - 1)}",
        })
    return patients


def make_coverages(patients: list[dict]) -> list[dict]:
    coverages = []
    for i, p in enumerate(patients):
        plan = PLANS[i % len(PLANS)]
        # PAT-007 and PAT-014 have EXPIRED coverage (eligibility scenario)
        expired = p["id"] in ("PAT-007", "PAT-014")
        start = date(2025, 1, 1) if expired else date(2026, 1, 1)
        coverages.append({
            "id": f"COV-{i + 1:03d}",
            "patient_id": p["id"],
            "payer_id": plan["payer_id"],
            "plan_id": plan["id"],
            "member_id": f"MBR-{random.randint(100000, 999999)}",
            "start_date": start.isoformat(),
            "end_date": date(start.year, 12, 31).isoformat(),
            "status": "expired" if expired else "active",
            "used_amount_this_year": 0 if expired else random.choice([0, 5000, 20000, 45000]),
        })
    return coverages

# ---------------------------------------------------------------------------
# 3) Encounters (visits) — each one is a deliberate test scenario
#
# (patient, type, department, diagnoses, services, prior_auth_number, scenario, expected)
# "expected" is NOT part of the HIS data. It goes to a separate file used by evals,
# so the agent never sees the answer.
# ---------------------------------------------------------------------------

SCENARIOS = [
    # --- Clean claims: should pass ---
    ("PAT-001", "outpatient", "Internal Medicine", ["E11.9"], ["CONS-SPEC", "LAB-HBA1C"], None,
     "clean_diabetes_followup", "ready"),
    ("PAT-002", "outpatient", "Family Medicine", ["J06.9"], ["CONS-GP"], None,
     "clean_simple_visit", "ready"),
    ("PAT-003", "outpatient", "Urology", ["N39.0"], ["CONS-SPEC", "LAB-URINE"], None,
     "clean_uti", "ready"),
    ("PAT-004", "outpatient", "Chest", ["J18.9"], ["CONS-SPEC", "RAD-XRAY", "LAB-CBC"], None,
     "clean_pneumonia_outpatient", "ready"),
    ("PAT-005", "outpatient", "Family Medicine", ["Z00.00"], ["CONS-GP", "LAB-CBC", "LAB-URINE"], None,
     "clean_checkup", "ready"),

    # --- Prior authorization ---
    ("PAT-006", "outpatient", "Orthopedics", ["S83.511A"], ["CONS-SPEC", "RAD-MRI"], None,
     "mri_without_prior_auth", "needs_prior_auth"),
    ("PAT-009", "outpatient", "Orthopedics", ["S83.511A"], ["CONS-SPEC", "RAD-MRI"], "PA-778812",
     "mri_with_prior_auth", "ready"),
    ("PAT-012", "outpatient", "Physiotherapy", ["M54.50"], ["PHY-SESS"], None,
     "physio_needs_auth", "needs_prior_auth"),

    # --- Eligibility ---
    ("PAT-007", "outpatient", "Family Medicine", ["J06.9"], ["CONS-GP"], None,
     "expired_coverage", "not_eligible"),
    ("PAT-014", "outpatient", "Internal Medicine", ["I10"], ["CONS-SPEC"], None,
     "expired_coverage_2", "not_eligible"),

    # --- Excluded services ---
    ("PAT-008", "outpatient", "Dermatology", ["L70.0"], ["CONS-SPEC", "COS-PEEL"], None,
     "cosmetic_excluded", "partially_covered"),
    ("PAT-011", "outpatient", "Ophthalmology", ["H52.4"], ["CONS-SPEC", "OPT-GLASS"], None,
     "optical_excluded_silver", "partially_covered"),
    ("PAT-015", "outpatient", "Dental", ["K02.9"], ["DEN-FILL"], None,
     "dental_excluded_basic", "not_covered"),

    # --- Clinical mismatch: service not justified by diagnosis ---
    ("PAT-010", "outpatient", "Family Medicine", ["J06.9"], ["CONS-GP", "LAB-HBA1C"], None,
     "hba1c_without_diabetes", "needs_review"),
    ("PAT-013", "outpatient", "Internal Medicine", ["K29.70"], ["CONS-SPEC", "RAD-MRI"], "PA-112233",
     "mri_for_gastritis", "needs_review"),

    # --- Missing data ---
    ("PAT-016", "outpatient", "Family Medicine", [], ["CONS-GP", "LAB-CBC"], None,
     "missing_diagnosis", "needs_review"),

    # --- Inpatient / surgery ---
    ("PAT-017", "inpatient", "Orthopedics", ["S83.511A"], ["SUR-ACL", "ADM-DAY", "ADM-DAY"], "PA-445566",
     "acl_surgery_with_auth", "ready"),
    ("PAT-019", "inpatient", "Chest", ["J18.9"], ["ADM-DAY", "ADM-DAY", "ADM-DAY", "RAD-XRAY"], None,
     "admission_without_auth", "needs_prior_auth"),

    # --- Annual limit ---
    ("PAT-018", "inpatient", "Orthopedics", ["S83.511A"], ["SUR-ACL", "ADM-DAY"], "PA-990011",
     "exceeds_basic_annual_limit", "exceeds_limit"),

    # --- Advanced lab on Basic plan without auth ---
    ("PAT-020", "outpatient", "Genetics", ["E11.9"], ["CONS-SPEC", "LAB-GENE"], None,
     "advanced_lab_no_auth", "needs_prior_auth"),
    # --- Prior authorization details (closer to NPHIES reality) ---
    ("PAT-012", "outpatient", "Physiotherapy", ["M54.50"], [("PHY-SESS", 4)], "PA-220011",
     "prior_auth_expired", "needs_prior_auth"),
    ("PAT-017", "outpatient", "Physiotherapy", ["S83.511A"], [("PHY-SESS", 10)], "PA-330022",
     "prior_auth_quantity_exceeded", "needs_prior_auth"),
    ("PAT-009", "outpatient", "Orthopedics", ["S83.511A"], ["CONS-SPEC", "RAD-MRI", "RAD-CT"], "PA-440033",
     "service_not_in_prior_auth", "needs_prior_auth"),
    ("PAT-006", "inpatient", "Orthopedics", ["S83.511A"], ["SUR-ACL", "ADM-DAY"], "PA-550044",
     "prior_auth_pending", "needs_prior_auth"),
    ("PAT-020", "outpatient", "Genetics", ["E11.9"], ["CONS-SPEC", "LAB-GENE"], "PA-660055",
     "prior_auth_rejected", "not_covered"),
]


# ---------------------------------------------------------------------------
# Prior authorizations returned by the payer (like an NPHIES PA response)
#   status   : approved | pended | rejected
#   validity : "valid" or "expired" relative to the visit date
# ---------------------------------------------------------------------------
PRIOR_AUTH_DEFS = {
    "PA-778812": {"status": "approved", "validity": "valid",   "approved": [("RAD-MRI", 1)]},
    "PA-112233": {"status": "approved", "validity": "valid",   "approved": [("RAD-MRI", 1)]},
    "PA-445566": {"status": "approved", "validity": "valid",   "approved": [("SUR-ACL", 1), ("ADM-DAY", 2)]},
    "PA-990011": {"status": "approved", "validity": "valid",   "approved": [("SUR-ACL", 1), ("ADM-DAY", 1)]},
    "PA-220011": {"status": "approved", "validity": "expired", "approved": [("PHY-SESS", 4)]},
    "PA-330022": {"status": "approved", "validity": "valid",   "approved": [("PHY-SESS", 6)]},
    "PA-440033": {"status": "approved", "validity": "valid",   "approved": [("RAD-MRI", 1)]},
    "PA-550044": {"status": "pended",   "validity": "valid",   "approved": []},
    "PA-660055": {"status": "rejected", "validity": "valid",   "approved": [],
                  "reason": "Genetic panel is not medically necessary for this diagnosis"},
}


def make_prior_auth(number: str, patient_id: str, visit_date: date) -> dict:
    d = PRIOR_AUTH_DEFS[number]
    if d["validity"] == "expired":
        valid_from, valid_to = visit_date - timedelta(days=40), visit_date - timedelta(days=3)
    else:
        valid_from, valid_to = visit_date - timedelta(days=10), visit_date + timedelta(days=20)
    return {
        "number": number,
        "patient_id": patient_id,
        "status": d["status"],
        "approved_services": [{"code": c, "quantity": q} for c, q in d["approved"]],
        "valid_from": valid_from.isoformat(),
        "valid_to": valid_to.isoformat(),
        "payer_note": d.get("reason"),
    }


def make_encounters() -> tuple[list[dict], list[dict], list[dict]]:
    encounters, expected, prior_auths = [], [], []
    for i, (pat, etype, dept, dx, svcs, pa, scenario, outcome) in enumerate(SCENARIOS):
        enc_id = f"ENC-{i + 1:04d}"
        visit_date = TODAY - timedelta(days=random.randint(1, 20))
        services = []
        for line_no, item in enumerate(svcs, start=1):
            # an item is either "CODE" or ("CODE", quantity)
            code, qty = (item, 1) if isinstance(item, str) else item
            desc, category, price = SERVICES[code]
            services.append({"line": line_no, "code": code, "description": desc,
                             "category": category, "quantity": qty, "unit_price": price})
        if pa:
            prior_auths.append(make_prior_auth(pa, pat, visit_date))
        encounters.append({
            "id": enc_id,
            "patient_id": pat,
            "type": etype,
            "department": dept,
            "date": visit_date.isoformat(),
            "physician": f"Dr. {random.choice(LAST_NAMES)}",
            "diagnoses": [{"code": c, "description": DIAGNOSES[c], "primary": n == 0}
                          for n, c in enumerate(dx)],
            "services": services,
            "prior_authorization_number": pa,
            "total_amount": sum(x["unit_price"] * x["quantity"] for x in services),
        })
        # The "answer key" for evals - kept separate on purpose
        expected.append({"encounter_id": enc_id, "scenario": scenario, "expected_outcome": outcome})
    return encounters, expected, prior_auths


# ---------------------------------------------------------------------------
# 4) Write everything to data/synthetic/*.json
# ---------------------------------------------------------------------------

def write_json(name: str, payload) -> None:
    path = OUT_DIR / f"{name}.json"
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"  wrote {path.relative_to(OUT_DIR.parent.parent)}  ({len(payload)} records)")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    patients = make_patients()
    coverages = make_coverages(patients)
    encounters, expected, prior_auths = make_encounters()

    catalog = {
        "services": [{"code": k, "description": v[0], "category": v[1], "unit_price": v[2]}
                     for k, v in SERVICES.items()],
        "diagnoses": [{"code": k, "description": v} for k, v in DIAGNOSES.items()],
        "service_diagnosis_rules": SERVICE_DIAGNOSIS_RULES,
    }

    print("Generating synthetic data...")
    write_json("payers", PAYERS)
    write_json("plans", PLANS)
    write_json("patients", patients)
    write_json("coverages", coverages)
    write_json("encounters", encounters)
    write_json("prior_authorizations", prior_auths)
    write_json("catalog", catalog)
    # Separate folder: the agent and the HIS API must never read this file
    eval_dir = OUT_DIR.parent.parent / "agent" / "evals"
    (eval_dir / "expected_outcomes.json").write_text(
        json.dumps(expected, indent=2), encoding="utf-8")
    print(f"  wrote agent/evals/expected_outcomes.json  ({len(expected)} records)")
    print("Done.")


if __name__ == "__main__":   # like 'static void Main' in C#
    main()
