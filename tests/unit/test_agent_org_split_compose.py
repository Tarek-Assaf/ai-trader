from pathlib import Path

import yaml


def test_split_compose_has_reserved_cpu_and_safe_defaults() -> None:
    path = Path(__file__).parents[2] / "docker" / "docker-compose.split.yml"
    compose = yaml.safe_load(path.read_text(encoding="utf-8"))
    services = compose["services"]
    assert {"ai-trader", "ai-agents", "ai-gates", "ai-lab", "postgres", "redis"} <= set(services)
    assert services["ai-trader"]["cpuset"] == "0-1"
    assert services["ai-agents"]["cpuset"] == "2-5"
    assert services["ai-lab"]["cpuset"] == "8-15"
    assert "ports" not in services["ai-gates"]
    for name in ("ai-trader", "ai-agents", "ai-lab"):
        env = services[name]["environment"]
        assert env["TRADING_MODE"] == "paper"
        assert env["LIVE_TRADING_ENABLED"] == "false"
    assert services["ai-trader"]["environment"]["BROKER_ENV"] == "demo"


def test_split_compose_keeps_agents_shadow_only() -> None:
    path = Path(__file__).parents[2] / "docker" / "docker-compose.split.yml"
    compose = yaml.safe_load(path.read_text(encoding="utf-8"))
    agents = compose["services"]["ai-agents"]
    assert agents["environment"]["AGENT_SHADOW_ONLY"] == "true"
    assert not any(key.startswith("CAPITAL_") for key in agents["environment"])
    assert not any(key.startswith("BROKER_") for key in agents["environment"])
