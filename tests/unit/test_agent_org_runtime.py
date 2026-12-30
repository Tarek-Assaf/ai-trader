from trader.agent_org.runtime import HEARTBEAT_NAME


def test_shadow_heartbeat_contract():
    assert HEARTBEAT_NAME == "agent_org_heartbeat.json"
