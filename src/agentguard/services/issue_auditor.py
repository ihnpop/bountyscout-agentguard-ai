"""Multi-Agent Deep-Dive Issue Auditor (Planner -> Coder -> Verifier blueprint generator)."""

from __future__ import annotations
import re
from typing import Any, Dict, Optional
from agentguard.domain.heuristics import evaluate_issue_safety, parse_github_issue_url
from agentguard.infrastructure.github_client import GitHubClient


class IssueAuditorService:
    def __init__(self, github_client: Optional[GitHubClient] = None) -> None:
        self.github = github_client or GitHubClient()

    def audit_issue(self, issue_url: str) -> Dict[str, Any]:
        parsed = parse_github_issue_url(issue_url)
        if not parsed:
            raise ValueError(
                "Invalid GitHub issue URL. Expected format: https://github.com/owner/repo/issues/123"
            )

        owner, repo, number = parsed["owner"], parsed["repo"], parsed["number"]
        issue_data = self.github.get_issue(owner, repo, number)
        repo_data = self.github.get_repo(owner, repo)
        comments_data = self.github.get_issue_comments(owner, repo, number, per_page=30)

        eval_dict = evaluate_issue_safety(issue_data).to_dict()

        stars = int(repo_data.get("stargazers_count", 0))
        forks = int(repo_data.get("forks_count", 0))
        primary_lang = repo_data.get("language") or "Unknown"

        if stars >= 500:
            eval_dict["positive_signals"].append(
                f"Established repository ({stars:,} stars, {forks:,} forks)"
            )
            eval_dict["trust_score"] = min(100, eval_dict["trust_score"] + 15)
        elif stars < 10:
            eval_dict["risk_flags"].append(
                f"Low-star repository ({stars} stars) - verify maintainer authenticity"
            )
            eval_dict["trust_score"] = max(0, eval_dict["trust_score"] - 15)

        algora_verified = False
        competing_claims = []
        for comment in comments_data:
            user_login = comment.get("user", {}).get("login", "")
            c_body = comment.get("body", "")
            if user_login == "algora-pbc[bot]":
                algora_verified = True
            lower_body = c_body.lower()
            if any(k in lower_body for k in ("/attempt", "/claim", "submitted a pull request", "pr #")):
                competing_claims.append({
                    "user": user_login,
                    "excerpt": c_body[:160].replace("\n", " "),
                })

        if algora_verified and eval_dict["verdict"] != "BOT_TRAP_HONEYPOT":
            eval_dict["positive_signals"].append("Official algora-pbc[bot] escrow thread detected")

        body_text = issue_data.get("body") or ""
        referenced_files = list(
            dict.fromkeys(
                re.findall(r"[\w\-./]+\.(?:py|ts|tsx|js|jsx|go|rs|sol|md|json)", body_text)
            )
        )[:8]
        code_identifiers = list(
            dict.fromkeys(re.findall(r"`([A-Za-z_][A-Za-z0-9_().:\-]{2,45})`", body_text))
        )[:10]

        blueprint = {
            "agent_planner": {
                "summary": f"Analyze and resolve '{issue_data.get('title')}' in {owner}/{repo} ({primary_lang}).",
                "referenced_files": referenced_files
                or ["Inspect repository root and module matching issue title"],
                "target_identifiers": code_identifiers
                or ["Identify target symbol from issue description or stack trace"],
                "competition_status": f"{len(competing_claims)} existing claim/PR mentions detected in comments.",
            },
            "agent_coder_steps": [
                f"1. Clone repo: git clone https://github.com/{owner}/{repo}.git && git checkout -b fix/issue-{number}",
                f"2. Locate targets: {', '.join(referenced_files) if referenced_files else 'Search codebase for keywords in issue title'}.",
                "3. Write a minimal failing unit test reproducing the reported issue before touching production code.",
                "4. Implement surgical fix matching project linting, typing, and style rules.",
            ],
            "agent_verifier_checklist": [
                "Run full local test suite to verify zero regressions.",
                "Confirm the new test fails on base branch and passes on fix branch.",
                f"Open Pull Request with 'Fixes #{number}' (and '/claim #{number}' if Algora bounty is active).",
            ],
            "pr_template": (
                f"## Summary\n"
                f"Resolves #{number}\n\n"
                f"### Root Cause / Motivation\n"
                f"Addresses `{issue_data.get('title')}` as reported in #{number}.\n\n"
                f"### Changes Made\n"
                f"- Updated logic in {', '.join(referenced_files) if referenced_files else 'target module'}\n"
                f"- Added automated regression tests\n\n"
                f"### Verification\n"
                f"- [x] Local test suite passes\n"
                f"- [x] Verified edge cases and backward compatibility\n"
            ),
        }

        return {
            "issue": eval_dict,
            "repository": {
                "full_name": f"{owner}/{repo}",
                "stars": stars,
                "forks": forks,
                "language": primary_lang,
                "description": repo_data.get("description") or "",
            },
            "algora_bot_verified": algora_verified,
            "competing_claims_count": len(competing_claims),
            "competing_claims": competing_claims[:5],
            "blueprint": blueprint,
        }
