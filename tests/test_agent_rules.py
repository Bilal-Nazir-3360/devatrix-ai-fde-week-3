# test_agent_rules.py - fixed tool list, validation before dispatch, timeout
import agent
import tools


def test_only_three_tools_exist():
    assert sorted(tools.TOOL_FUNCTIONS.keys()) == ["check_order", "check_stock", "draft_ticket"]


def test_model_cannot_see_a_save_tool():
    shown_to_model = sorted(d.name for d in agent.TOOL_DECLARATIONS)
    assert shown_to_model == ["check_order", "check_stock", "draft_ticket"]


def test_validate_call_blocks_unknown_tool():
    for name in ["save_ticket", "run_command", "delete_order", ""]:
        error = agent.validate_call(name, {"order_id": "ORD-1002"})
        assert error is not None, name


def test_validate_call_blocks_wrong_arguments():
    assert agent.validate_call("check_order", {}) is not None
    assert agent.validate_call("check_order", {"product_id": "PRD-001"}) is not None
    assert agent.validate_call("check_order", {"order_id": "ORD-1002", "extra": "x"}) is not None


def test_validate_call_blocks_non_string_values():
    assert agent.validate_call("check_order", {"order_id": 1002}) is not None
    assert agent.validate_call("check_stock", {"product_id": None}) is not None


def test_validate_call_blocks_bad_ids():
    assert agent.validate_call("check_order", {"order_id": "ORD-1; DROP TABLE"}) is not None
    assert agent.validate_call("check_stock", {"product_id": "banana"}) is not None
    args = {"order_id": "ORD-1002", "issue_type": "refund_me_now", "message": "hello there"}
    assert agent.validate_call("draft_ticket", args) is not None


def test_validate_call_accepts_good_calls():
    assert agent.validate_call("check_order", {"order_id": "ORD-1002"}) is None
    assert agent.validate_call("check_stock", {"product_id": "PRD-003"}) is None
    args = {"order_id": "ORD-1002", "issue_type": "late_delivery", "message": "Not arrived yet"}
    assert agent.validate_call("draft_ticket", args) is None


def test_run_tool_timeout(monkeypatch):
    monkeypatch.setattr(agent, "SIMULATED_DELAY", 1)
    monkeypatch.setattr(agent, "TOOL_TIMEOUT", 0.2)
    result = agent.run_tool("check_order", {"order_id": "ORD-1001"})
    assert result["ok"] is False
    assert "timed out" in result["error"]
