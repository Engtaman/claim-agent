"""
The agent's state: the data that flows from one graph node to the next.

Each node receives the current state and returns ONLY the keys it changes;
LangGraph merges them. total=False means every key is optional.
"""

from typing import TypedDict


class Finding(TypedDict):
    line: int | None          # service line number, or None for claim-level issues
    code: str | None          # service code
    severity: str             # "error" | "warning"
    type: str                 # e.g. "missing_prior_auth", "excluded_service"
    message: str              # human-readable explanation


class ClaimState(TypedDict, total=False):
    encounter_id: str
    encounter: dict
    eligibility: dict
    plan: dict
    prior_auth: dict | None
    findings: list[Finding]
    status: str               # final outcome, e.g. "ready", "needs_prior_auth"
    explanation: str          # LLM-written summary for the billing officer
    error: str
