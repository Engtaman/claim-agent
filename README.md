# Claim Agent

AI agent that prepares and validates healthcare insurance claims, built with **LangGraph**, a **.NET 8 MCP server**, **RAG** and **FHIR**, with **human approval**, **guardrails** and **Langfuse** tracing.

> Personal learning and portfolio project. All patient, insurance and policy data in this repository is **synthetic**.

## What it does

Given a patient encounter, the agent:

1. Loads the encounter (diagnoses, procedures, medications) from a hospital system (HIS).
2. Checks the patient's insurance eligibility.
3. Retrieves the relevant payer policies (RAG) â€” prior authorization, coverage, limits.
4. Validates the claim and explains any issues before submission.
5. Builds a **FHIR R4 Claim**.
6. **Pauses for human approval.**
7. Submits the approved claim and logs every step.

## Architecture

```
 approval-ui (Vue 3)                 Langfuse (tracing)
        â”‚                                    â–²
        â–¼                                    â”‚
 agent (Python Â· LangGraph Â· FastAPI) â”€â”€â”€â”€â”€â”€â”€â”˜â”€â”€â–º RAG: payer policies (Chroma)
        â”‚  tool calls over MCP
        â–¼
 mcp-server (.NET 8) â”€â”€â–º his-mock-api (.NET 8 Â· synthetic data)
```

| Folder | Tech | Purpose |
|---|---|---|
| `his-mock-api/` | .NET 8 Minimal API | Mock hospital system: patients, encounters, coverage |
| `mcp-server/` | .NET 8 | Exposes HIS capabilities as MCP tools |
| `agent/` | Python 3.12, LangGraph, FastAPI | The claim preparation agent |
| `approval-ui/` | Vue 3 + TypeScript | Human approval queue |
| `data/` | â€” | Synthetic encounters and payer policies |
| `docs/` | â€” | Architecture decision records (ADRs) and diagrams |

## Tech stack

- **LLM:** Ollama (`qwen2.5:7b`) locally, swappable to OpenAI / Anthropic via config
- **Embeddings:** `nomic-embed-text`
- **Agent orchestration:** LangGraph
- **Tool protocol:** Model Context Protocol (MCP)
- **Vector store:** Chroma
- **Observability:** Langfuse (self-hosted)
- **Standards:** HL7 FHIR R4

## Roadmap

- [x] Phase 0 â€” Project setup
- [ ] Phase 1 â€” Mock HIS API (.NET)
- [ ] Phase 2 â€” First LangGraph agent
- [ ] Phase 3 â€” MCP server (.NET)
- [ ] Phase 4 â€” RAG on payer policies
- [ ] Phase 5 â€” Human-in-the-loop, FHIR Claim, approval UI
- [ ] Phase 6 â€” Langfuse observability
- [ ] Phase 7 â€” Guardrails (PII, prompt injection, least privilege)
- [ ] Phase 8 â€” Evals (golden dataset, LLM-as-judge)
- [ ] Phase 9 â€” Docs, demo video

## Getting started

Prerequisites: .NET 8 SDK, Python 3.12.

```powershell
# 1) Generate the synthetic data
python data/scripts/generate_synthetic.py

# 2) Run the mock HIS API  ->  http://localhost:5101/swagger
cd his-mock-api/HisMockApi
dotnet run
```

## License

MIT


