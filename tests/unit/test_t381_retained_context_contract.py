"""T-381 additive retained market-context contract tests.

These tests are observational only. They do not call a broker, alter sizing,
or exercise a live/demo execution path.
"""

from trader.reports.market_context import build_market_context, enrich_market_context


def test_missing_context_sections_are_explicit_and_json_safe() -> None:
    context = build_market_context(
        {},
        captured_at="2026-12-27T06:30:00+00:00",
        source="unavailable",
        timeframe="3m",
        alert_id="alert-1",
        direction="BUY",
    )

    assert context["captured_at"] == "2026-12-27T06:30:00+00:00"
    assert context["source"] == "unavailable"
    assert context["timeframe"] == "3m"
    assert context["alert_id"] == "alert-1"
    assert context["direction"] == "BUY"
    assert set(context["missing_fields"]) == {
        "volume",
        "spread_slippage",
        "session",
        "news",
        "indicator_state",
        "exit_cost_model",
    }
    for name in context["missing_fields"]:
        section = context[name]
        assert section["value"] is None
        assert section["missing_reason"] == f"{name}_not_provided"


def test_known_sections_are_allow_listed_and_missingness_is_recomputed() -> None:
    context = build_market_context(
        {
            "volume": {
                "volume": 123,
                "relative_volume": 1.2,
                "secret_should_not_survive": "redacted",
            },
            "spread_slippage": {"bid": 100, "ask": 101},
        },
        captured_at="2026-12-27T06:30:00+00:00",
        source="alert_payload",
        timeframe="3m",
    )
    enriched = enrich_market_context(
        context,
        session={"market_open": True, "epic": "US100"},
        volume={"bar_closed": True, "provider": "broker"},
    )

    assert enriched["volume"]["volume"] == 123
    assert enriched["volume"]["bar_closed"] is True
    assert "secret_should_not_survive" not in enriched["volume"]
    assert enriched["spread_slippage"]["bid"] == 100
    assert enriched["session"]["market_open"] is True
    assert enriched["session"]["epic"] == "US100"
    assert set(enriched["missing_fields"]) == {"news", "indicator_state", "exit_cost_model"}
