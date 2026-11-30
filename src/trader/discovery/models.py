"""Typed data for one discovery cycle.  Everything read from the web is untrusted data."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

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


AnalysisKind = Literal[
    "overview",
    "by_session",
    "by_hour",
    "by_weekday",
    "by_month",
    "by_year",
    "by_trend_regime",
    "by_volatility_regime",
    "walk_forward_stability",
    "cost_stress",
    "parameter_sensitivity",
    "exit_reasons",
    "holding_time",
    "streaks_and_drawdown",
    "monte_carlo",
    "concentration",
]


class TradePlan(BaseModel):
    """How the agent would trade a strategy on paper; advice for the owner, never an order."""

    summary: str = Field(default="", max_length=700)
    trade_when: list[str] = Field(default_factory=list, max_length=6)
    stay_out_when: list[str] = Field(default_factory=list, max_length=6)
    risk_notes: list[str] = Field(default_factory=list, max_length=5)
    confidence: Literal["low", "medium", "high"] = "low"
    paper_ready: bool = False


class Decision(BaseModel):
    """The agent's own choice of its next move.  The code only checks it and carries it out."""

    thought: str = Field(default="", max_length=900)
    action: Literal["study", "modify", "merge", "portfolio", "research", "conclude", "finish"]
    target: str = Field(default="", max_length=80)  # a strategy name or hash prefix from the state
    other: str = Field(default="", max_length=80)  # a second strategy, for merge and portfolio
    analyses: list[AnalysisKind] = Field(default_factory=list, max_length=8)
    specs: list[str] = Field(default_factory=list, max_length=4)  # StrategySpec JSON text
    queries: list[str] = Field(default_factory=list, max_length=3)  # for research
    plan: TradePlan | None = None  # for conclude
    wishlist: str = Field(default="", max_length=400)  # a tool or data the agent wishes it had


class VariantResult(BaseModel):
    name: str
    origin: str
    verdict: str
    reason: str = ""
    oos_pf: float | None = None
    holdout_pf: float | None = None
    trades: int | None = None


class StudyRecord(BaseModel):
    """Everything the agent measured and concluded about one strategy."""

    spec_hash: str
    name: str
    instrument: str
    timeframe_minutes: int
    verdict: str
    measured: dict[str, Any] = Field(default_factory=dict)
    reasoning: list[str] = Field(default_factory=list)
    plan: TradePlan = Field(default_factory=TradePlan)
    variants: list[VariantResult] = Field(default_factory=list)
    variant_hashes: list[str] = Field(default_factory=list, exclude=True)
    portfolios: list[dict[str, Any]] = Field(default_factory=list)
