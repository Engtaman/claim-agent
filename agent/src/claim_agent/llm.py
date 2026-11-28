"""
LLM factory. Swap providers with LLM_PROVIDER in .env without touching the agent code
(same idea as programming against an interface in C#).
"""

from functools import lru_cache

from claim_agent.config import settings


@lru_cache                      # create the client once and reuse it (like a singleton)
def get_llm():
    if settings.llm_provider == "ollama":
        from langchain_ollama import ChatOllama
        return ChatOllama(model=settings.llm_model, base_url=settings.ollama_base_url, temperature=0)
    raise ValueError(f"LLM provider '{settings.llm_provider}' is not configured yet")
