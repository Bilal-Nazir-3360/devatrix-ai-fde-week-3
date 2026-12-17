# tools.py - mock business service with 3 fixed tools
# Every tool validates its input and always returns a dict with "ok".

import json
import os
import re

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")

ORDER_ID_PATTERN = re.compile(r"ORD-\d{4}")
PRODUCT_ID_PATTERN = re.compile(r"PRD-\d{3}")
ISSUE_TYPES = ["late_delivery", "wrong_item", "damaged_item", "cancel_request", "other"]


def load_json(filename):
    path = os.path.join(DATA_DIR, filename)
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


# ---------- validation helpers ----------

def validate_order_id(order_id):
    """Returns (clean_id, error). One of them is always None."""
    if not isinstance(order_id, str):
        return None, "order_id must be a string"
    cleaned = order_id.strip().upper()
    if not ORDER_ID_PATTERN.fullmatch(cleaned):
        return None, "order_id must look like ORD-1234"
    return cleaned, None


def validate_product_id(product_id):
    if not isinstance(product_id, str):
        return None, "product_id must be a string"
    cleaned = product_id.strip().upper()
    if not PRODUCT_ID_PATTERN.fullmatch(cleaned):
        return None, "product_id must look like PRD-123"
    return cleaned, None


# ---------- the 3 tools ----------

def check_order(order_id):
    clean_id, error = validate_order_id(order_id)
    if error:
        return {"ok": False, "error": error}

    for order in load_json("orders.json"):
        if order["order_id"] == clean_id:
            return {
                "ok": True,
                "order_id": order["order_id"],
                "status": order["status"],
                "product_id": order["product_id"],
                "quantity": order["quantity"],
                "order_date": order["order_date"],
            }
    return {"ok": False, "error": f"Order {clean_id} not found"}


def check_stock(product_id):
    clean_id, error = validate_product_id(product_id)
    if error:
        return {"ok": False, "error": error}

    for product in load_json("products.json"):
        if product["product_id"] == clean_id:
            return {
                "ok": True,
                "product_id": product["product_id"],
                "name": product["name"],
                "stock_quantity": product["stock_quantity"],
                "in_stock": product["stock_quantity"] > 0,
            }
    return {"ok": False, "error": f"Product {clean_id} not found"}


def draft_ticket(order_id, issue_type, message):
    """Builds a ticket draft only. It does NOT save anything."""
    clean_id, error = validate_order_id(order_id)
    if error:
        return {"ok": False, "error": error}

    if not isinstance(issue_type, str) or issue_type not in ISSUE_TYPES:
        return {"ok": False, "error": "issue_type must be one of: " + ", ".join(ISSUE_TYPES)}

    if not isinstance(message, str):
        return {"ok": False, "error": "message must be a string"}
    message = message.strip()
    if len(message) < 5 or len(message) > 300:
        return {"ok": False, "error": "message must be 5 to 300 characters"}

    # the order must really exist
    order_result = check_order(clean_id)
    if not order_result["ok"]:
        return order_result

    draft = {
        "order_id": clean_id,
        "issue_type": issue_type,
        "message": message,
        "state": "DRAFT - not saved",
    }
    return {"ok": True, "draft": draft}


# The fixed tool list. Nothing outside this dict can ever be called.
TOOL_FUNCTIONS = {
    "check_order": check_order,
    "check_stock": check_stock,
    "draft_ticket": draft_ticket,
}


if __name__ == "__main__":
    print(check_order("ORD-1002"))
    print(check_order("ord-1002"))
    print(check_order("ORD-9999"))
    print(check_order("hello"))
    print(check_order("ORD-1; DROP TABLE"))
    print(check_order(123))
    print(check_stock("PRD-003"))
    print(check_stock("PRD-999"))
    print(draft_ticket("ORD-1002", "late_delivery", "Order has not arrived yet"))
    print(draft_ticket("ORD-1002", "refund_me_now", "Please refund"))
    print(draft_ticket("ORD-9999", "other", "Does this order exist?"))
