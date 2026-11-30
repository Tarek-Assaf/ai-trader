"""Typed data for one discovery cycle.  Everything read from the web is untrusted data."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ResearchDocument(BaseModel):
    model_config = ConfigDict(frozen=True)

    source: str
    url: str
    title: str = Field(max_length=300)
    summary: str = Field(max_length=2500)
    retrieved_at: datetime


class QueryPlan(BaseModel):
    """What the planner wants to read next; every field is validated before use."""

    queries: list[str] = Field(default_factory=list, max_length=6)
    urls: list[str] = Field(default_factory=list, max_length=3)
    reasoning: str = Field(default="", max_length=600)


class HypothesisDraft(BaseModel):
    name: str = Field(max_length=80)
    rationale: str = Field(max_length=700)
    source_urls: list[str] = Field(default_factory=list, max_length=4)
    specs: list[str] = Field(default_factory=list, max_length=4)  # StrategySpec JSON text


class HypothesisBatch(BaseModel):
    hypotheses: list[HypothesisDraft] = Field(default_factory=list, max_length=6)


class Refinement(BaseModel):
    lesson: str = Field(default="", max_length=500)
    specs: list[str] = Field(default_factory=list, max_length=6)  # StrategySpec JSON text


class Candidate(BaseModel):
    """One concrete strategy under test, with where it came from."""

    model_config = ConfigDict(frozen=True)

    spec_hash: str
    spec: dict[str, Any]
    instrument: str
    timeframe_minutes: int
    origin: str  # "research", "refinement" or "mutation"
    name: str
    rationale: str = ""
    source_urls: tuple[str, ...] = ()
    parent_hash: str | None = None


class Outcome(BaseModel):
    """What the lab said about a candidate."""

    model_config = ConfigDict(frozen=True)

    spec_hash: str
    verdict: str  # "passed_gate1", "rejected", "error" or "not_tested"
    reason: str = ""
    metrics: dict[str, Any] = Field(default_factory=dict)
