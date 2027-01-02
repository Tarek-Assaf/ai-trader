from pathlib import Path

import yaml


def test_shadow_compose_has_no_broker_credentials_or_access():
    path = Path(__file__).parents[2] / "docker" / "docker-compose.agents.yml"
    compose = yaml.safe_load(path.read_text(encoding="utf-8"))
    service = compose["services"]["ai-agents"]
    environment = service["environment"]
    keys = set(environment)
    assert "ROLE" in keys and environment["ROLE"] == "agents"
    assert not any(key.startswith("CAPITAL_") for key in keys)
    assert not any(key.startswith("BROKER_") for key in keys)
    assert environment["LIVE_TRADING_ENABLED"] == "false"
    assert environment["AGENT_SHADOW_ONLY"] == "true"
    gate = compose["services"]["ai-gates"]
    assert "ports" not in gate
    assert set(gate["environment"]).issuperset(
        {"GEMINI_API_KEY", "GROQ_API_KEY", "OPENROUTER_API_KEY", "ANTHROPIC_API_KEY"}
    )
    assert not any(key.startswith("CAPITAL_") for key in gate["environment"])
