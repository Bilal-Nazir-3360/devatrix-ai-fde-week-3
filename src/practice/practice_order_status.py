ORDERS = {
    "ORD-1001": {"status": "shipped", "product_id": "PRD-001"},
    "ORD-1002": {"status": "processing", "product_id": "PRD-002"},
    "ORD-1003": {"status": "delivered", "product_id": "PRD-003"},
}


def get_order_status(order_id):
    if not isinstance(order_id, str):
        return {"ok": False, "error": "order_id must be a string"}
    order_id = order_id.strip().upper()
    order = ORDERS.get(order_id)
    if order is None:
        return {"ok": False, "error": f"Order {order_id} not found"}
    return {"ok": True, "order_id": order_id, "status": order["status"]}


if __name__ == "__main__":
    print(get_order_status("ORD-1001"))
    print(get_order_status("ORD-9999"))
    print(get_order_status(123))
