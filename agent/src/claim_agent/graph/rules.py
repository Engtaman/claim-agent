"""
Deterministic claim checks.

Design choice: hard rules (eligibility, exclusions, prior auth, limits) are plain code,
NOT the LLM. They must be exact, testable and explainable. The LLM is used later
to explain the findings and to handle fuzzy policy text (RAG).
"""

from collections import defaultdict
from datetime import date

from claim_agent.graph.state import Finding


def _f(severity: str, type_: str, message: str, line=None, code=None) -> Finding:
    return {"line": line, "code": code, "severity": severity, "type": type_, "message": message}


def check_eligibility(eligibility: dict | None) -> list[Finding]:
    if not eligibility or not eligibility.get("eligible"):
        reason = (eligibility or {}).get("reason", "No eligibility information")
        return [_f("error", "not_eligible", reason)]
    return []


def check_diagnoses(encounter: dict) -> list[Finding]:
    if not encounter.get("diagnoses"):
        return [_f("error", "missing_diagnosis", "The encounter has no diagnosis (ICD-10) code.")]
    return []


def check_exclusions(encounter: dict, plan: dict) -> list[Finding]:
    excluded = set(plan["excluded_categories"])
    return [
        _f("error", "excluded_service",
           f"{s['description']} ({s['category']}) is excluded from the {plan['name']} plan.",
           s["line"], s["code"])
        for s in encounter["services"] if s["category"] in excluded
    ]


def check_prior_authorization(encounter: dict, plan: dict, prior_auth: dict | None) -> list[Finding]:
    """Every service in a prior-auth category must be covered by an approved, valid authorization."""
    needs_auth = [s for s in encounter["services"] if s["category"] in plan["prior_auth_categories"]]
    if not needs_auth:
        return []

    if prior_auth is None:
        return [_f("error", "missing_prior_auth",
                   f"{s['description']} requires prior authorization under the {plan['name']} plan, "
                   "but no authorization number is attached.", s["line"], s["code"])
                for s in needs_auth]

    if prior_auth["status"] == "pended":
        return [_f("error", "prior_auth_pending",
                   f"Prior authorization {prior_auth['number']} is still pending payer review.")]
    if prior_auth["status"] == "rejected":
        note = prior_auth.get("payer_note") or "no reason given"
        return [_f("error", "prior_auth_rejected",
                   f"Prior authorization {prior_auth['number']} was rejected by the payer: {note}.")]

    findings: list[Finding] = []
    visit = date.fromisoformat(encounter["date"])
    if not (date.fromisoformat(prior_auth["valid_from"]) <= visit <= date.fromisoformat(prior_auth["valid_to"])):
        findings.append(_f("error", "prior_auth_expired",
                           f"Service date {visit} is outside the authorization validity "
                           f"({prior_auth['valid_from']} to {prior_auth['valid_to']})."))

    approved = {a["code"]: a["quantity"] for a in prior_auth["approved_services"]}
    billed = defaultdict(int)                       # total quantity per service code
    for s in needs_auth:
        billed[s["code"]] += s["quantity"]
    for code, qty in billed.items():
        if code not in approved:
            findings.append(_f("error", "service_not_in_prior_auth",
                               f"{code} is not included in authorization {prior_auth['number']}.", code=code))
        elif qty > approved[code]:
            findings.append(_f("error", "prior_auth_quantity_exceeded",
                               f"{code}: billed quantity {qty} exceeds approved quantity {approved[code]}.",
                               code=code))
    return findings


def check_clinical_justification(encounter: dict, rules: dict[str, list[str]]) -> list[Finding]:
    """A service listed in the rules must be justified by at least one of its allowed diagnoses."""
    dx_codes = {d["code"] for d in encounter.get("diagnoses", [])}
    findings: list[Finding] = []
    for s in encounter["services"]:
        allowed = rules.get(s["code"])
        if allowed and dx_codes and not dx_codes.intersection(allowed):
            findings.append(_f("warning", "not_clinically_justified",
                               f"{s['description']} is not justified by the encounter diagnoses "
                               f"({', '.join(sorted(dx_codes))}). Expected one of: {', '.join(allowed)}.",
                               s["line"], s["code"]))
    return findings


def check_annual_limit(encounter: dict, eligibility: dict) -> list[Finding]:
    """The payer's share of this claim must fit in the remaining annual limit."""
    payer_share = encounter["total_amount"] * (100 - eligibility["copay_percent"]) / 100
    remaining = eligibility["remaining_limit"]
    if payer_share > remaining:
        return [_f("error", "exceeds_annual_limit",
                   f"Payer share {payer_share:,.0f} EGP exceeds the remaining annual limit "
                   f"{remaining:,.0f} EGP.")]
    return []


# Order matters: the first matching type decides the overall status.
STATUS_PRIORITY = [
    ("not_eligible", {"not_eligible"}),
    ("not_covered", {"prior_auth_rejected"}),
    ("needs_prior_auth", {"missing_prior_auth", "prior_auth_pending", "prior_auth_expired",
                          "service_not_in_prior_auth", "prior_auth_quantity_exceeded"}),
    ("needs_review", {"missing_diagnosis", "not_clinically_justified"}),
    ("exceeds_limit", {"exceeds_annual_limit"}),
]


def decide_status(findings: list[Finding], encounter: dict) -> str:
    types = {f["type"] for f in findings}
    for status, triggers in STATUS_PRIORITY:
        if types & triggers:
            return status
    excluded_lines = {f["line"] for f in findings if f["type"] == "excluded_service"}
    if excluded_lines:
        all_lines = {s["line"] for s in encounter["services"]}
        return "not_covered" if excluded_lines == all_lines else "partially_covered"
    return "ready"
