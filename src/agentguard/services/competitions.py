"""Curated catalog of active AI Agent, MCP, and ML prize competitions."""

from __future__ import annotations
from typing import Dict, List

ACTIVE_COMPETITIONS: List[Dict[str, str]] = [
    {
        "name": "Zyrelyx Global AI Hackathon",
        "platform": "Devpost",
        "prize_pool": "$15,000",
        "deadline": "2026-12-07",
        "category": "AI Agents & Autonomous SaaS",
        "fit_score": "98%",
        "status": "Open",
        "url": "https://devpost.com/hackathons?search=Zyrelyx",
        "action": "Submit BountyScout & AgentGuard AI repo + 90s demo video",
    },
    {
        "name": "Kiroween 2026 (AWS & Kiro)",
        "platform": "Devpost",
        "prize_pool": "$100,000",
        "deadline": "2026-12-04",
        "category": "Agentic Apps, MCP Servers & Specs",
        "fit_score": "92%",
        "status": "Open",
        "url": "https://kiroween.devpost.com",
        "action": "Open project in Kiro IDE, showcase MCP server & submit",
    },
    {
        "name": "AGENT STACK 48 - AI Agents & Tools",
        "platform": "Lablab.ai",
        "prize_pool": "$5,000 - $15,000",
        "deadline": "2026-12-13",
        "category": "AI Agents, MCP Servers, SDKs & Toolkits",
        "fit_score": "96%",
        "status": "Upcoming",
        "url": "https://lablab.ai/event",
        "action": "Register solo/team on Lablab.ai and submit MCP + AgentGuard toolkit",
    },
    {
        "name": "Google - Gemma 4 Developer Agent Competition",
        "platform": "Kaggle",
        "prize_pool": "$75,000",
        "deadline": "Active 2026/2027",
        "category": "Autonomous Software Engineering Agents",
        "fit_score": "88%",
        "status": "Active",
        "url": "https://www.kaggle.com/competitions",
        "action": "Connect Kaggle API key and submit coding agent benchmark",
    },
    {
        "name": "Google - Agent Harness on Physical-Engineering",
        "platform": "Kaggle",
        "prize_pool": "$400,000",
        "deadline": "Active 2026/2027",
        "category": "Autonomous Engineering Agent Harnesses",
        "fit_score": "85%",
        "status": "Active",
        "url": "https://www.kaggle.com/competitions",
        "action": "Build multi-step verification harness notebook on Kaggle",
    },
]


def list_competitions() -> List[Dict[str, str]]:
    return ACTIVE_COMPETITIONS
