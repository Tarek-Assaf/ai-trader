"""T-320 option-4 paper-only fixtures: seven fail-closed failure cases."""

from trader.execution.t320_option4_fixture import (
    FixtureOutcome,
    Option4FixtureLeg,
    Option4FixtureRunner,
)


def legs(**overrides: Option4FixtureLeg) -> tuple[Option4FixtureLeg, ...]:
    defaults = [Option4FixtureLeg(f"leg-{number}") for number in range(1, 4)]
    for name, leg in overrides.items():
        defaults[int(name.removeprefix("leg_")) - 1] = leg
    return tuple(defaults)


def test_option4_defaults_off_and_never_opens():
    result = Option4FixtureRunner().run(legs())
    assert result.path == "staged"
    assert result.paused is True
    assert result.opened == ()
    assert result.reason == "option4 fixture is disabled"


def test_option4_partial_fill_fails_closed():
    result = Option4FixtureRunner(enabled=True).run(
        legs(leg_2=Option4FixtureLeg("leg-2", FixtureOutcome.PARTIAL))
    )
    assert result.accepted is False
    assert result.paused is False
    assert result.failed == ("leg-2",)
    assert "open_failure_fail_closed" in result.events


def test_option4_one_leg_rejection_fails_closed():
    result = Option4FixtureRunner(enabled=True).run(
        legs(leg_3=Option4FixtureLeg("leg-3", FixtureOutcome.REJECTED))
    )
    assert result.accepted is False
    assert result.failed == ("leg-3",)
    assert result.confirmed == ()


def test_option4_ambiguous_transport_pauses_without_retry():
    result = Option4FixtureRunner(enabled=True).run(
        legs(leg_1=Option4FixtureLeg("leg-1", FixtureOutcome.AMBIGUOUS))
    )
    assert result.paused is True
    assert result.ambiguous == ("leg-1",)
    assert "open_failure_fail_closed" in result.events


def test_option4_duplicate_client_id_pauses_before_open():
    result = Option4FixtureRunner(enabled=True).run(
        (
            Option4FixtureLeg("same"),
            Option4FixtureLeg("same"),
            Option4FixtureLeg("leg-3"),
        )
    )
    assert result.paused is True
    assert result.reason == "duplicate client order id"
    assert result.events == ("fail_closed_before_open",)


def test_option4_lease_loss_pauses_before_open():
    result = Option4FixtureRunner(enabled=True).run(legs(), lease_ok=False)
    assert result.paused is True
    assert result.reason == "lease loss"
    assert result.opened == ()


def test_option4_guardian_mismatch_pauses_before_open():
    result = Option4FixtureRunner(enabled=True).run(legs(), guardian_ok=False)
    assert result.paused is True
    assert result.reason == "Guardian mismatch"
    assert result.opened == ()


def test_option4_post_submit_reconciliation_failure_pauses():
    result = Option4FixtureRunner(enabled=True).run(legs(), post_submit_reconcile_ok=False)
    assert result.paused is True
    assert result.accepted is False
    assert result.confirmed == ("leg-1", "leg-2", "leg-3")
    assert result.reason == "post-submit reconciliation failure"
