"""
Central configuration, read from environment variables / the repo-root .env file.
Similar to IOptions<T> + appsettings.json in .NET.
"""

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

REPO_ROOT = Path(__file__).resolve().parents[3]   # .../ClaimAgent
load_dotenv(REPO_ROOT / ".env")                    # silently ignored if missing


@dataclass(frozen=True)          # frozen = immutable, like a C# record
class Settings:
    his_api_url: str = os.getenv("HIS_API_URL", "http://localhost:5101")
    llm_provider: str = os.getenv("LLM_PROVIDER", "ollama")
    llm_model: str = os.getenv("LLM_MODEL", "qwen2.5:7b")
    ollama_base_url: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")


settings = Settings()
