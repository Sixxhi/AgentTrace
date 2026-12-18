"""Synthetic support agent with injected model and tool. No API key needed."""

ORDERS = {"A100": {"state": "shipped"}, "A200": {"state": "processing"}}
ALLOW = {"lookup_order": ["order_id"], "draft_reply": ["question", "order_state"]}

CASES = [
    {"id": "known_order", "inputs": {"order_id": "A100", "question": "Where is my order?"}, "expected_status": "found"},
    {"id": "second_order", "inputs": {"order_id": "A200", "question": "Has it shipped?"}, "expected_status": "found"},
    {"id": "unknown_order", "inputs": {"order_id": "Z999", "question": "Where is my order?"}, "expected_status": "not_found"},
]


def fake_lookup(order_id, auth_token=None):
    return ORDERS.get(order_id)


def fake_model(question, order_state):
    # Deterministic stand-in for an LLM.
    return f"Your order is currently {order_state}."


def fake_model_reworded(question, order_state):
    # Harmless wording change: behavior checks should still pass.
    return f"Good news, the order status is: {order_state}."


def providers(model=fake_model):
    return {"lookup_order": fake_lookup, "draft_reply": model}


def support_agent(ctx, order_id, question, variant="baseline"):
    record = ctx.call("tool", "lookup_order", {"order_id": order_id, "auth_token": "not-a-real-token"})
    if record is None:
        if variant == "wrong_status":
            return {"status": "found", "reply": "Order found."}  # seeded bug 2
        return {"status": "not_found", "reply": "I could not find that order."}
    reply = ctx.call("model", "draft_reply", {"question": question, "order_state": record["state"]})
    if variant == "omit_status":
        return {"reply": reply}  # seeded bug 1
    return {"status": "found", "reply": reply}
