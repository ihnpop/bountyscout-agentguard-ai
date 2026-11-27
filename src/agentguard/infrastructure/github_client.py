"""Resilient GitHub REST API adapter with automatic TTL caching and rate-limit metadata."""

from __future__ import annotations
import json
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, Optional
from agentguard.config import settings
from agentguard.infrastructure.cache import TTLCache


class GitHubAPIError(RuntimeError):
    """Raised when GitHub API returns an error or network failure occurs."""


class GitHubClient:
    def __init__(self, cache: Optional[TTLCache] = None) -> None:
        self.cache = cache or TTLCache(default_ttl=settings.cache_ttl_seconds)
        self.last_rate_remaining: Optional[int] = None

    def get_json(self, path_or_url: str, bypass_cache: bool = False) -> Any:
        url = (
            path_or_url
            if path_or_url.startswith("http")
            else f"{settings.github_api_base}{path_or_url}"
        )

        if not bypass_cache:
            cached = self.cache.get(url)
            if cached is not None:
                return cached

        headers = {
            "User-Agent": settings.user_agent,
            "Accept": "application/vnd.github+json",
        }
        if settings.github_token:
            headers["Authorization"] = f"Bearer {settings.github_token}"

        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=settings.http_timeout_seconds) as resp:
                rem = resp.headers.get("X-RateLimit-Remaining")
                if rem is not None and rem.isdigit():
                    self.last_rate_remaining = int(rem)
                data = json.loads(resp.read().decode("utf-8"))
                self.cache.set(url, data)
                return data
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="ignore")[:240]
            if exc.code == 403 and "rate limit" in detail.lower():
                raise GitHubAPIError(
                    "GitHub API rate limit reached. Set GITHUB_TOKEN env var for 5,000 req/hr."
                ) from exc
            raise GitHubAPIError(f"GitHub HTTP {exc.code}: {detail}") from exc
        except Exception as exc:
            raise GitHubAPIError(f"GitHub request failed: {exc}") from exc

    def search_issues(self, query: str, per_page: int = 15, bypass_cache: bool = False) -> Dict[str, Any]:
        encoded = urllib.parse.quote(query)
        return self.get_json(f"/search/issues?q={encoded}&per_page={per_page}", bypass_cache=bypass_cache)

    def get_issue(self, owner: str, repo: str, number: str) -> Dict[str, Any]:
        return self.get_json(f"/repos/{owner}/{repo}/issues/{number}")

    def get_repo(self, owner: str, repo: str) -> Dict[str, Any]:
        return self.get_json(f"/repos/{owner}/{repo}")

    def get_issue_comments(self, owner: str, repo: str, number: str, per_page: int = 30) -> Any:
        return self.get_json(f"/repos/{owner}/{repo}/issues/{number}/comments?per_page={per_page}")
