# Claim Agent (Python · LangGraph)

## Setup

```powershell
cd agent
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
```

The mock HIS API must be running on http://localhost:5101 and Ollama must have `qwen2.5:7b`.

## Run

```powershell
cd agent
$env:PYTHONPATH = "src"

# Review one claim (rules + LLM explanation, ~1 min on CPU)
.\.venv\Scripts\python -m claim_agent.cli ENC-0006

# Rules only (instant)
.\.venv\Scripts\python -m claim_agent.cli ENC-0006 --no-llm

# Run all 25 scenarios and compare with the answer key
.\.venv\Scripts\python -m claim_agent.cli --all
```

## How it works

```
load_encounter ─► check_eligibility ─► load_plan_and_auth ─► validate_claim ─► decide ─► explain
                        │ not eligible                                            ▲
                        └─────────────────────────────────────────────────────────┘
```

| File | Role |
|---|---|
| `graph/state.py` | The state passed between nodes |
| `graph/nodes.py` | One function per step |
| `graph/rules.py` | Deterministic checks: eligibility, exclusions, prior auth, clinical justification, annual limit |
| `graph/build.py` | Wires the nodes into a LangGraph state machine |
| `tools/his_client.py` | HTTP calls to the HIS API (moves to MCP in Phase 3) |
| `llm.py` | LLM factory (Ollama now, swappable) |

**Design choice:** hard rules are plain code (exact and testable); the LLM only explains the findings.
