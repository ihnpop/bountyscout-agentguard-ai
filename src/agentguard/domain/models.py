"""Typed domain data models for BountyScout & AgentGuard AI."""

from __future__ import annotations
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional


@dataclass(frozen=True)
class IssueEvaluation:
    id: Optional[int]
    number: Optional[int]
    title: str
    html_url: str
    repo: str
    comments_count: int
    labels: List[str]
    reward_usd: int
    trust_score: int
    verdict: str
    verdict_label: str
    risk_flags: List[str] = field(default_factory=list)
    positive_signals: List[str] = field(default_factory=list)
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    body_preview: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class ScanStats:
    total_scanned: int
    verified_safe: int
    honeypots_blocked: int
    high_competition: int
    unverified: int
    total_potential_usd: int

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
