"""
Builds the LangGraph state machine:

  load_encounter ─(not found)──────────────────────────────► END
        │
  check_eligibility ─(not eligible)──► decide ─► explain ─► END
        │
  load_plan_and_auth ─► validate_claim ─► decide ─► explain ─► END
"""

from langgraph.graph import END, START, StateGraph

from claim_agent.graph import nodes
from claim_agent.graph.state import ClaimState


def _after_load(state: ClaimState) -> str:
    return "stop" if state.get("error") else "continue"


def _after_eligibility(state: ClaimState) -> str:
    return "not_eligible" if state.get("findings") else "eligible"


def build_graph(with_explanation: bool = True):
    g = StateGraph(ClaimState)

    g.add_node("load_encounter", nodes.load_encounter)
    g.add_node("check_eligibility", nodes.check_eligibility)
    g.add_node("load_plan_and_auth", nodes.load_plan_and_auth)
    g.add_node("validate_claim", nodes.validate_claim)
    g.add_node("decide", nodes.decide)

    g.add_edge(START, "load_encounter")
    g.add_conditional_edges("load_encounter", _after_load, {"stop": END, "continue": "check_eligibility"})
    g.add_conditional_edges("check_eligibility", _after_eligibility,
                            {"not_eligible": "decide", "eligible": "load_plan_and_auth"})
    g.add_edge("load_plan_and_auth", "validate_claim")
    g.add_edge("validate_claim", "decide")

    if with_explanation:                      # the LLM step can be switched off for fast runs
        g.add_node("explain", nodes.explain)
        g.add_edge("decide", "explain")
        g.add_edge("explain", END)
    else:
        g.add_edge("decide", END)

    return g.compile()
