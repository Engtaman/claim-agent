"""
Graph nodes. Each node = one step of the agent.
A node takes the current state and returns a dict with only the keys it updates.
"""

import json

from claim_agent.graph import rules
from claim_agent.graph.state import ClaimState
from claim_agent.llm import get_llm
from claim_agent.tools import his_client


def load_encounter(state: ClaimState) -> dict:
    encounter = his_client.get_encounter(state["encounter_id"])
    if encounter is None:
        return {"error": f"Encounter {state['encounter_id']} not found"}
    return {"encounter": encounter}


def check_eligibility(state: ClaimState) -> dict:
    enc = state["encounter"]
    eligibility = his_client.check_eligibility(enc["patient_id"], enc["date"])
    return {"eligibility": eligibility, "findings": rules.check_eligibility(eligibility)}


def load_plan_and_auth(state: ClaimState) -> dict:
    plan = his_client.get_plan(state["eligibility"]["plan_id"])
    pa_number = state["encounter"].get("prior_authorization_number")
    prior_auth = his_client.get_prior_authorization(pa_number) if pa_number else None
    return {"plan": plan, "prior_auth": prior_auth}


def validate_claim(state: ClaimState) -> dict:
    enc, plan = state["encounter"], state["plan"]
    findings = (
        list(state.get("findings", []))
        + rules.check_diagnoses(enc)
        + rules.check_exclusions(enc, plan)
        + rules.check_prior_authorization(enc, plan, state.get("prior_auth"))
        + rules.check_clinical_justification(enc, his_client.get_service_diagnosis_rules())
        + rules.check_annual_limit(enc, state["eligibility"])
    )
    return {"findings": findings}


def decide(state: ClaimState) -> dict:
    return {"status": rules.decide_status(state.get("findings", []), state["encounter"])}


EXPLAIN_PROMPT = """You are a hospital billing assistant reviewing an insurance claim BEFORE it is sent to the payer.
Write a short report for the billing officer (max 120 words, plain English):
1. One sentence: the overall status and why.
2. For each problem: what is wrong and exactly how to fix it.
3. If the status is "ready", say it can be submitted.
Use ONLY the facts below. Do not invent policies, amounts or codes.

Status: {status}
Encounter: {encounter}
Findings: {findings}
"""


def explain(state: ClaimState) -> dict:
    """The only step that uses the LLM: turn structured findings into a clear explanation."""
    enc = state["encounter"]
    compact_encounter = {
        "id": enc["id"], "date": enc["date"], "type": enc["type"],
        "diagnoses": [d["code"] for d in enc.get("diagnoses", [])],
        "services": [f"{s['code']} x{s['quantity']}" for s in enc["services"]],
        "total_amount": enc["total_amount"],
    }
    prompt = EXPLAIN_PROMPT.format(
        status=state["status"],
        encounter=json.dumps(compact_encounter),
        findings=json.dumps(state.get("findings", []), indent=1),
    )
    response = get_llm().invoke(prompt)
    return {"explanation": response.content.strip()}
