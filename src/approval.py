# approval.py - the separate human approval step
# Only a draft + the exact word CONFIRM can be saved. The model never calls this.

import json
import os
from datetime import datetime

from tools import DATA_DIR, draft_ticket

SAVE_FILE = os.path.join(DATA_DIR, "saved_tickets.json")
CONFIRM_WORD = "CONFIRM"


def load_saved():
    if not os.path.exists(SAVE_FILE):
        return []
    with open(SAVE_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_confirmed_draft(draft, confirmation):
    # 1. the human must type the exact word
    if not isinstance(confirmation, str) or confirmation.strip() != CONFIRM_WORD:
        return {"ok": False, "error": "Not confirmed. Ticket was NOT saved."}

    # 2. it must be a real draft made by the draft_ticket tool
    if not isinstance(draft, dict) or draft.get("state") != "DRAFT - not saved":
        return {"ok": False, "error": "Not a valid draft. Ticket was NOT saved."}

    # 3. check the draft again, in case someone changed it
    checked = draft_ticket(draft.get("order_id"), draft.get("issue_type"), draft.get("message"))
    if not checked["ok"]:
        return {"ok": False, "error": "Draft failed re-check: " + checked["error"]}
    clean = checked["draft"]

    # 4. save it (local demo file only)
    saved = load_saved()
    ticket = {
        "ticket_id": f"TCK-{len(saved) + 1:04d}",
        "order_id": clean["order_id"],
        "issue_type": clean["issue_type"],
        "message": clean["message"],
        "state": "SAVED",
        "saved_at": datetime.now().isoformat(timespec="seconds"),
    }
    saved.append(ticket)
    with open(SAVE_FILE, "w", encoding="utf-8") as f:
        json.dump(saved, f, indent=2)

    return {"ok": True, "ticket": ticket}
