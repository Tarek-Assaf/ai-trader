from pathlib import Path

import pytest
from pydantic import ValidationError

from trader.agent_org.agent_config import AgentsConfig, load_agents_config


def test_loads_shadow_profiles() -> None:
    config = load_agents_config(Path("config/agents.yaml"))
    assert {agent.name for agent in config.agents} == {"chief", "auditor", "trade_manager"}
    assert all(not agent.tools.write and not agent.tools.network for agent in config.agents)


@pytest.mark.parametrize(
    "tools",
    [
        {"write": ("config/risk.yaml",)},
        {"write": ("config/gate.yaml",)},
        {"network": ("capital.com/orders",)},
        {"read": ("broker/positions",)},
    ],
)
def test_rejects_broker_and_protected_access(tools: dict[str, tuple[str, ...]]) -> None:
    with pytest.raises(ValidationError):
        AgentsConfig.model_validate({"agents": [{"name": "bad", "tools": tools}]})


def test_rejects_unknown_secret_fields() -> None:
    with pytest.raises(ValidationError):
        AgentsConfig.model_validate(
            {"agents": [{"name": "bad", "api_key": "not-a-secret"}]}
        )


def test_rejects_duplicate_names() -> None:
    with pytest.raises(ValidationError):
        AgentsConfig.model_validate(
            {"agents": [{"name": "same"}, {"name": "same"}]}
        )
