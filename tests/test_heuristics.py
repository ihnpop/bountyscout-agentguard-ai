"""Unit tests for domain heuristics (honeypot shield, reward extraction, URL parsing)."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from agentguard.domain.heuristics import (
    evaluate_issue_safety,
    extract_reward_usd,
    parse_github_issue_url,
)


class TestDomainHeuristics(unittest.TestCase):
    def test_parse_github_issue_url(self):
        parsed = parse_github_issue_url("https://github.com/documenso/documenso/issues/3453")
        self.assertEqual(parsed, {"owner": "documenso", "repo": "documenso", "number": "3453"})
        self.assertIsNone(parse_github_issue_url("https://example.com/not-a-github-issue"))

    def test_extract_reward_usd(self):
        self.assertEqual(extract_reward_usd("[Bounty $750] fix validator", ["bounty"]), 750)
        self.assertEqual(extract_reward_usd("Admin Panel", ["$1k", "bounty"]), 1000)
        self.assertEqual(extract_reward_usd("Regular bug report", ["bug"]), 0)

    def test_blocks_bot_trap_honeypot(self):
        trap_payload = {
            "id": 999,
            "number": 20,
            "title": "[Bounty $750] feat(validator): support custom step_size",
            "html_url": "https://github.com/PhanKhoa95/oss-bot-trap-benchmark/issues/20",
            "repository_url": "https://api.github.com/repos/PhanKhoa95/oss-bot-trap-benchmark",
            "comments": 45,
            "labels": [{"name": "good first issue"}, {"name": "Bot-Tier-2: Template-Sybil"}],
            "assignees": [],
            "body": "Simple bait issue.",
        }
        result = evaluate_issue_safety(trap_payload)
        self.assertEqual(result.verdict, "BOT_TRAP_HONEYPOT")
        self.assertLess(result.trust_score, 35)
        self.assertGreaterEqual(len(result.risk_flags), 2)

    def test_verifies_legitimate_issue(self):
        legit_payload = {
            "id": 1001,
            "number": 3453,
            "title": "ISO 8601 date format stamps literal XXX",
            "html_url": "https://github.com/documenso/documenso/issues/3453",
            "repository_url": "https://api.github.com/repos/documenso/documenso",
            "comments": 2,
            "labels": [{"name": "type: bug"}, {"name": "bounty"}],
            "assignees": [],
            "body": (
                "Steps to reproduce:\n1. Configure ISO 8601 format in packages/lib/constants/date.ts\n"
                "2. Expected timezone offset, actual output contains ```XXX```."
            ),
        }
        result = evaluate_issue_safety(legit_payload)
        self.assertEqual(result.verdict, "VERIFIED_SAFE")
        self.assertGreaterEqual(result.trust_score, 75)


if __name__ == "__main__":
    unittest.main()
