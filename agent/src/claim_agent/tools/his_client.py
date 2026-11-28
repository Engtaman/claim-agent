"""
Thin HTTP client for the mock HIS API (.NET, port 5101).

These functions are the agent's "hands": the only way it can read hospital data.
In Phase 3 they will be served through the MCP server instead of direct HTTP.
"""

import httpx

from claim_agent.config import settings

_client = httpx.Client(base_url=settings.his_api_url, timeout=10.0)


def _get(path: str, **params) -> dict | list | None:
    """GET a resource. Returns None on 404 so the agent can reason about 'not found'."""
    response = _client.get(path, params={k: v for k, v in params.items() if v is not None})
    if response.status_code == 404:
        return None
    response.raise_for_status()          # any other error -> exception
    return response.json()


def get_encounter(encounter_id: str) -> dict | None:
    return _get(f"/encounters/{encounter_id}")


def check_eligibility(patient_id: str, service_date: str) -> dict | None:
    return _get(f"/patients/{patient_id}/eligibility", serviceDate=service_date)


def get_plan(plan_id: str) -> dict | None:
    return _get(f"/insurance/plans/{plan_id}")


def get_prior_authorization(number: str) -> dict | None:
    return _get(f"/insurance/prior-authorizations/{number}")


def get_service_diagnosis_rules() -> dict:
    return _get("/catalog/service-diagnosis-rules") or {}
