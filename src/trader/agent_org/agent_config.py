"""Validated, non-broker configuration for the shadow agent organization.

This loader is intentionally separate from trading configuration.  Agent
configuration describes scheduling and read-only capabilities only; it cannot
grant an LLM access to broker operations or mutable risk/gate files.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


_BROKER_TERMS = {
    "broker",
    "capital.com",
    "order",
    "position",
    "execution",
    "trade",
    "session",
    "credential",
    "secret",
    "token",
}
_PROTECTED_FILES = {
    "config/risk.yaml",
    "config/risk_ceilings.yaml",
    "config/strategy_lab.yaml",
    "config/gates.yaml",
    "config/gate.yaml",
}


def _contains_term(value: str, terms: set[str]) -> bool:
    normalized = value.casefold().replace("\\", "/")
    return any(term in normalized for term in terms)


class AgentTools(BaseModel):
    """Explicit capabilities for an LLM-side worker.

    Reads are data-only.  Writes and network operations are rejected when they
    look like broker, execution, credential, risk, or gate access.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    read: tuple[str, ...] = ()
    write: tuple[str, ...] = ()
    network: tuple[str, ...] = ()

    @field_validator("read", "write", "network")
    @classmethod
    def no_secrets_or_broker_access(cls, values: tuple[str, ...], info: Any) -> tuple[str, ...]:
        for value in values:
            if _contains_term(value, _BROKER_TERMS):
                raise ValueError(f"LLM-side tools cannot access broker or secrets: {value}")
            if info.field_name == "write" and (
                value.casefold().replace("\\", "/") in _PROTECTED_FILES
                or _contains_term(value, {"risk", "gate", "strategy_lab"})
            ):
                raise ValueError(f"LLM-side tools cannot write protected config: {value}")
        return values


class AgentConfig(BaseModel):
    """One bounded agent profile; no broker credentials or mutable controls."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    name: str = Field(min_length=1, pattern=r"^[a-z][a-z0-9_-]*$")
    model_chain: tuple[str, ...] = ()
    calls_per_day: int = Field(default=0, ge=0)
    tokens_per_day: int = Field(default=0, ge=0)
    tools: AgentTools = Field(default_factory=AgentTools)
    timeout_ms: int = Field(default=400, gt=0, le=120_000)
    concurrency: int = Field(default=1, ge=1, le=32)
    priority: str = "normal"

    @field_validator("priority")
    @classmethod
    def valid_priority(cls, value: str) -> str:
        if value not in {"urgent", "normal"}:
            raise ValueError("priority must be urgent or normal")
        return value

    @field_validator("model_chain")
    @classmethod
    def no_secret_model_names(cls, values: tuple[str, ...]) -> tuple[str, ...]:
        if any(_contains_term(value, {"key=", "token=", "secret", "password"}) for value in values):
            raise ValueError("model_chain must not contain credentials")
        return values


class AgentsConfig(BaseModel):
    """Root schema for ``config/agents.yaml``."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    agents: tuple[AgentConfig, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def unique_names(self) -> "AgentsConfig":
        names = [agent.name for agent in self.agents]
        if len(names) != len(set(names)):
            raise ValueError("agent names must be unique")
        return self


def load_agents_config(path: str | Path = "config/agents.yaml") -> AgentsConfig:
    """Load and validate a YAML agent profile without executing any content."""

    config_path = Path(path)
    with config_path.open("r", encoding="utf-8") as handle:
        raw = yaml.safe_load(handle)
    if not isinstance(raw, dict):
        raise ValueError("agents config must be a YAML mapping")
    return AgentsConfig.model_validate(raw)
