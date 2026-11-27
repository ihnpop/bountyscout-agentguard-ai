"""Centralized runtime configuration loaded from environment variables."""

from __future__ import annotations
import os
from dataclasses import dataclass
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
WEB_DIR = PROJECT_ROOT / "web"


@dataclass(frozen=True)
class Settings:
    host: str = os.environ.get("AGENTGUARD_HOST", "127.0.0.1")
    port: int = int(os.environ.get("AGENTGUARD_PORT", "8050"))
    github_token: str | None = os.environ.get("GITHUB_TOKEN")
    github_api_base: str = "https://api.github.com"
    http_timeout_seconds: int = int(os.environ.get("AGENTGUARD_HTTP_TIMEOUT", "12"))
    cache_ttl_seconds: int = int(os.environ.get("AGENTGUARD_CACHE_TTL", "120"))
    user_agent: str = "BountyScout-AgentGuard-AI/2.0"


settings = Settings()
