# ADR 0001: Split the system into .NET core services and a Python agent

- **Status:** Accepted
- **Date:** 2026-11-28

## Context

We are building an AI agent that prepares insurance claims from hospital data.
In real organizations, core systems (HIS, ERP, banking) usually run on .NET or Java,
while most AI tooling (LangGraph, RAG libraries, evaluation tools) is Python-first.

## Decision

- **.NET 8** for the mock HIS API and the MCP server — they represent the existing enterprise system.
- **Python 3.12 + LangGraph** for the agent, RAG, guardrails and evals.
- **MCP (Model Context Protocol)** as the contract between the agent and the HIS,
  so any agent framework can reuse the same tools.
- **Vue 3** for the human approval UI.

## Consequences

- Mirrors how AI is integrated into real enterprise systems.
- The agent never talks to the database directly; it only uses approved tools (least privilege).
- Two languages to maintain, and the MCP contract must be versioned carefully.
