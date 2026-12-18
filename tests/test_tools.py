# test_tools.py - validation and unknown records for the 3 tools
import os

import tools


def test_check_order_found():
    result = tools.check_order("ORD-1002")
    assert result["ok"] is True
    assert result["status"] == "processing"
    assert result["product_id"] == "PRD-002"


def test_check_order_lowercase_is_cleaned():
    result = tools.check_order("  ord-1002 ")
    assert result["ok"] is True
    assert result["order_id"] == "ORD-1002"


def test_check_order_unknown_id():
    result = tools.check_order("ORD-9999")
    assert result["ok"] is False
    assert "not found" in result["error"]


def test_check_order_bad_format():
    for bad in ["hello", "ORD-12", "ORD-12345", "ORD-1; DROP TABLE", "", "PRD-001"]:
        result = tools.check_order(bad)
        assert result["ok"] is False, bad
        assert "must look like" in result["error"]


def test_check_order_bad_type():
    for bad in [123, None, ["ORD-1002"], {"id": "ORD-1002"}]:
        result = tools.check_order(bad)
        assert result["ok"] is False
        assert "must be a string" in result["error"]


def test_check_stock_found_and_out_of_stock():
    result = tools.check_stock("PRD-003")
    assert result["ok"] is True
    assert result["stock_quantity"] == 0
    assert result["in_stock"] is False


def test_check_stock_unknown_product():
    result = tools.check_stock("PRD-999")
    assert result["ok"] is False
    assert "not found" in result["error"]


def test_check_stock_bad_format():
    for bad in ["12345", "PRD-1", "banana", ""]:
        result = tools.check_stock(bad)
        assert result["ok"] is False, bad


def test_draft_ticket_ok_and_not_saved(tmp_path, monkeypatch):
    import approval
    fake_file = tmp_path / "saved.json"
    monkeypatch.setattr(approval, "SAVE_FILE", str(fake_file))

    result = tools.draft_ticket("ORD-1002", "late_delivery", "Order has not arrived yet")
    assert result["ok"] is True
    assert result["draft"]["state"] == "DRAFT - not saved"
    assert not os.path.exists(fake_file)      # drafting must never write a file


def test_draft_ticket_bad_issue_type():
    result = tools.draft_ticket("ORD-1002", "refund_me_now", "Please refund me")
    assert result["ok"] is False
    assert "issue_type" in result["error"]


def test_draft_ticket_bad_message():
    too_short = tools.draft_ticket("ORD-1002", "other", "hi")
    too_long = tools.draft_ticket("ORD-1002", "other", "x" * 301)
    not_text = tools.draft_ticket("ORD-1002", "other", 12345)
    assert too_short["ok"] is False
    assert too_long["ok"] is False
    assert not_text["ok"] is False


def test_draft_ticket_unknown_order():
    result = tools.draft_ticket("ORD-9999", "other", "Does this order exist?")
    assert result["ok"] is False
    assert "not found" in result["error"]
