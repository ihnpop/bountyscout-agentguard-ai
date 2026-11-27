"""
Pure domain heuristics for honeypot detection, reward parsing, and trust scoring.
Zero network or filesystem dependencies — 100% deterministic and unit-testable.
"""

from __future__ import annotations
import re
from typing import Any, Dict, List, Optional
from agentguard.domain.models import IssueEvaluation

KNOWN_HONEYPOT_REPOS = frozenset({
    "phankhoa95/oss-bot-trap-benchmark",
    "unsafelabs/bounty-hunters",
    "securebananalabs/bug-bounty",
    "zhangjiayang6835-cyber/bounty-plaza",
})

HONEYPOT_LABEL_PATTERNS = (
    r"bot-trap",
    r"bot-tier",
    r"bot-score",
    r"ai only allowed",
    r"no humans",
    r"ai agent friendly",
    r"template-sybil",
)

REWARD_REGEX = re.compile(r"\$\s*(\d+(?:,\d{3})*(?:\.\d+)?)\s*(k)?", re.IGNORECASE)
ISSUE_URL_REGEX = re.compile(r"github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)/issues/(\d+)")


def parse_github_issue_url(issue_url: str) -> Optional[Dict[str, str]]:
    """Parse and validate a GitHub issue URL into owner, repo, and issue number."""
    match = ISSUE_URL_REGEX.search(issue_url.strip())
    if not match:
        return None
    return {"owner": match.group(1), "repo": match.group(2), "number": match.group(3)}


def extract_reward_usd(text: str, labels: List[str]) -> int:
    """Extract estimated USD reward amount from issue title, body excerpt, and labels."""
    combined = " ".join([text] + labels)
    max_val = 0
    for amount_str, is_k in REWARD_REGEX.findall(combined):
        try:
            val = float(amount_str.replace(",", ""))
            if is_k:
                val *= 1000
            if 5 <= val <= 100_000:
                max_val = max(max_val, int(val))
        except ValueError:
            continue
    return max_val


def evaluate_issue_safety(item: Dict[str, Any]) -> IssueEvaluation:
    """
    Score a GitHub issue payload (0-100 Trust Score) and classify it into:
    - BOT_TRAP_HONEYPOT
    - HIGH_COMPETITION
    - VERIFIED_SAFE
    - UNVERIFIED_BOUNTY
    """
    html_url = item.get("html_url", "")
    repo_url = item.get("repository_url", "")
    repo_full_name = "/".join(repo_url.split("/")[-2:]) if repo_url else ""
    repo_lower = repo_full_name.lower()

    title = item.get("title", "")
    body = item.get("body") or ""
    comments_count = int(item.get("comments", 0))
    labels = [lbl.get("name", "") for lbl in item.get("labels", [])]
    labels_lower = " | ".join(labels).lower()
    assignees = item.get("assignees") or []

    risk_flags: List[str] = []
    positive_signals: List[str] = []
    trust_score = 70

    # 1. Known honeypot repository signature
    if repo_lower in KNOWN_HONEYPOT_REPOS or "bot-trap" in repo_lower:
        risk_flags.append(f"Known AI Bot-Trap / Honeypot repository ({repo_full_name})")
        trust_score -= 65

    # 2. Adversarial bait labels or body markers
    for pat in HONEYPOT_LABEL_PATTERNS:
        if re.search(pat, labels_lower, re.IGNORECASE) or re.search(pat, body[:500], re.IGNORECASE):
            risk_flags.append(f"Honeypot bait pattern detected: '{pat}'")
            trust_score -= 35

    # 3. Comment flooding / Sybil swarm detection
    if comments_count > 35:
        risk_flags.append(f"Extreme comment flooding ({comments_count} comments) - likely bot swarm")
        trust_score -= 30
    elif comments_count > 12:
        risk_flags.append(f"High competition ({comments_count} comments)")
        trust_score -= 10
    elif comments_count <= 4:
        positive_signals.append(f"Low competition ({comments_count} comments)")
        trust_score += 10

    # 4. Assignment status
    if assignees:
        risk_flags.append("Already assigned to a contributor")
        trust_score -= 20
    else:
        positive_signals.append("Unassigned issue - open for contributions")

    # 5. Reward signal & bait heuristic
    reward_usd = extract_reward_usd(title + " " + body[:400], labels)
    if reward_usd > 0:
        positive_signals.append(f"Detected reward signal: ~${reward_usd}")
        if reward_usd >= 500 and "good first issue" in labels_lower:
            risk_flags.append("Unusually high bounty ($500+) paired with 'good first issue' bait label")
            trust_score -= 25

    # 6. Technical quality heuristic
    if len(body) > 200 and ("```" in body or "steps to reproduce" in body.lower() or "expected" in body.lower()):
        positive_signals.append("Detailed technical spec with code/reproduction steps")
        trust_score += 15

    trust_score = max(0, min(100, trust_score))

    if trust_score < 35 or any("Honeypot" in f or "bait" in f for f in risk_flags):
        verdict = "BOT_TRAP_HONEYPOT"
        verdict_label = "Honeypot / Bot Trap"
    elif comments_count > 15 or bool(assignees):
        verdict = "HIGH_COMPETITION"
        verdict_label = "Saturated / High Competition"
    elif trust_score >= 70:
        verdict = "VERIFIED_SAFE"
        verdict_label = "Verified Safe Opportunity"
    else:
        verdict = "UNVERIFIED_BOUNTY"
        verdict_label = "Needs Verification"

    return IssueEvaluation(
        id=item.get("id"),
        number=item.get("number"),
        title=title,
        html_url=html_url,
        repo=repo_full_name,
        comments_count=comments_count,
        labels=labels,
        reward_usd=reward_usd,
        trust_score=trust_score,
        verdict=verdict,
        verdict_label=verdict_label,
        risk_flags=risk_flags,
        positive_signals=positive_signals,
        created_at=item.get("created_at"),
        updated_at=item.get("updated_at"),
        body_preview=(body[:320] + "...") if len(body) > 320 else body,
    )
