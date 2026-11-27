"""Live GitHub Bounty Radar & Honeypot Shield orchestration service."""

from __future__ import annotations
import time
from typing import Any, Dict, List, Optional
from agentguard.domain.heuristics import evaluate_issue_safety
from agentguard.domain.models import ScanStats
from agentguard.infrastructure.github_client import GitHubClient

ALLOWED_LANGUAGES = frozenset({"all", "any", "", "python", "typescript", "javascript", "go", "rust"})


class BountyScannerService:
    def __init__(self, github_client: Optional[GitHubClient] = None) -> None:
        self.github = github_client or GitHubClient()

    def scan_live_bounties(
        self,
        language: str = "all",
        include_traps: bool = True,
        limit: int = 24,
        force_refresh: bool = False,
    ) -> Dict[str, Any]:
        lang_clean = (language or "all").strip().lower()
        if lang_clean not in ALLOWED_LANGUAGES:
            lang_clean = "all"

        lang_filter = "" if lang_clean in ("all", "any", "") else f" language:{lang_clean}"
        queries = [
            f'is:issue is:open "algora-pbc" "bounty" no:assignee{lang_filter} sort:created-desc',
            f'is:issue is:open commenter:algora-pbc[bot] no:assignee{lang_filter} sort:updated-desc',
        ]

        seen_urls = set()
        evaluated_all: List[Dict[str, Any]] = []
        errors: List[str] = []

        for q in queries:
            try:
                data = self.github.search_issues(q, per_page=15, bypass_cache=force_refresh)
                for raw_item in data.get("items", []):
                    url = raw_item.get("html_url")
                    if not url or url in seen_urls:
                        continue
                    seen_urls.add(url)
                    evaluated_all.append(evaluate_issue_safety(raw_item).to_dict())
            except Exception as exc:
                errors.append(str(exc))

        stats = ScanStats(
            total_scanned=len(evaluated_all),
            verified_safe=sum(1 for i in evaluated_all if i["verdict"] == "VERIFIED_SAFE"),
            honeypots_blocked=sum(1 for i in evaluated_all if i["verdict"] == "BOT_TRAP_HONEYPOT"),
            high_competition=sum(1 for i in evaluated_all if i["verdict"] == "HIGH_COMPETITION"),
            unverified=sum(1 for i in evaluated_all if i["verdict"] == "UNVERIFIED_BOUNTY"),
            total_potential_usd=sum(
                i["reward_usd"] for i in evaluated_all if i["verdict"] != "BOT_TRAP_HONEYPOT"
            ),
        )

        filtered = (
            evaluated_all
            if include_traps
            else [i for i in evaluated_all if i["verdict"] != "BOT_TRAP_HONEYPOT"]
        )

        filtered.sort(
            key=lambda x: (
                0 if x["verdict"] == "VERIFIED_SAFE" else (1 if x["verdict"] != "BOT_TRAP_HONEYPOT" else 2),
                -x["reward_usd"],
                -x["trust_score"],
            )
        )

        return {
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "language_filter": lang_clean,
            "rate_limit_remaining": self.github.last_rate_remaining,
            "cache_stats": self.github.cache.stats(),
            "stats": stats.to_dict(),
            "items": filtered[: max(1, min(limit, 50))],
            "errors": errors,
        }
