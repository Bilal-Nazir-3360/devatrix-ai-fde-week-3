# test_approval.py - only confirmed, valid drafts may be saved
import json
import os

import approval
import tools


def make_draft():
    return tools.draft_ticket("ORD-1002", "late_delivery", "Order has not arrived yet")["draft"]


def use_temp_file(tmp_path, monkeypatch):
    fake_file = tmp_path / "saved.json"
    monkeypatch.setattr(approval, "SAVE_FILE", str(fake_file))
    return fake_file


def test_no_confirmation_means_not_saved(tmp_path, monkeypatch):
    fake_file = use_temp_file(tmp_path, monkeypatch)
    for nothing in ["", None, "   ", 0]:
        result = approval.save_confirmed_draft(make_draft(), nothing)
        assert result["ok"] is False
    assert not os.path.exists(fake_file)


def test_wrong_words_do_not_confirm(tmp_path, monkeypatch):
    fake_file = use_temp_file(tmp_path, monkeypatch)
    for words in ["y", "yes", "confirm", "I approve it", "approved", "CONFIRMED"]:
        result = approval.save_confirmed_draft(make_draft(), words)
        assert result["ok"] is False, words
    assert not os.path.exists(fake_file)


def test_fake_draft_is_rejected(tmp_path, monkeypatch):
    fake_file = use_temp_file(tmp_path, monkeypatch)
    fake = {"order_id": "ORD-1002", "issue_type": "late_delivery", "message": "Hello there", "state": "SAVED"}
    assert approval.save_confirmed_draft(fake, "CONFIRM")["ok"] is False
    assert approval.save_confirmed_draft("not a dict", "CONFIRM")["ok"] is False
    assert approval.save_confirmed_draft(None, "CONFIRM")["ok"] is False
    assert not os.path.exists(fake_file)


def test_tampered_draft_is_rejected(tmp_path, monkeypatch):
    fake_file = use_temp_file(tmp_path, monkeypatch)

    bad_order = make_draft()
    bad_order["order_id"] = "ORD-9999"
    assert approval.save_confirmed_draft(bad_order, "CONFIRM")["ok"] is False

    bad_type = make_draft()
    bad_type["issue_type"] = "refund"
    assert approval.save_confirmed_draft(bad_type, "CONFIRM")["ok"] is False

    assert not os.path.exists(fake_file)


def test_confirmed_draft_is_saved(tmp_path, monkeypatch):
    fake_file = use_temp_file(tmp_path, monkeypatch)
    result = approval.save_confirmed_draft(make_draft(), "CONFIRM")
    assert result["ok"] is True
    assert result["ticket"]["ticket_id"] == "TCK-0001"
    assert result["ticket"]["state"] == "SAVED"

    with open(fake_file, "r", encoding="utf-8") as f:
        saved = json.load(f)
    assert len(saved) == 1


def test_drafting_alone_saves_nothing(tmp_path, monkeypatch):
    fake_file = use_temp_file(tmp_path, monkeypatch)
    make_draft()
    make_draft()
    assert not os.path.exists(fake_file)
