"""Find a small set of memories that still cause a failure.

This re-runs the agent. It does not delete events from a recorded trace.
Replay would return the old model answer, so removing a memory there cannot
change the outcome.
"""

from .recorder import LiveContext


DEMO_MEMORIES = [
    "order A100 shipped yesterday",
    "customer tone is angry",
    "a refund was already issued",
    "carrier is UPS",
]
ANGRY = "customer tone is angry"
REFUND = "a refund was already issued"


def chunks(items, groups):
    groups = max(1, min(groups, len(items)))
    size = (len(items) + groups - 1) // groups
    return [items[i:i + size] for i in range(0, len(items), size)]


def ddmin(items, fails):
    """Return a 1-minimal subset that reproduces a failure."""

    items = list(items)

    if not fails(items):
        raise ValueError(
            "The full set does not reproduce the failure"
        )

    if not items or fails([]):
        return []

    groups = 2

    while len(items) >= 2:
        parts = chunks(items, groups)
        reduced = False

        for part in parts:
            if fails(part):
                items = list(part)
                groups = 2
                reduced = True
                break

        if reduced:
            continue

        start = 0

        for part in parts:
            end = start + len(part)
            complement = items[:start] + items[end:]

            if fails(complement):
                items = complement
                groups = max(groups - 1, 2)
                reduced = True
                break

            start = end

        if reduced:
            continue

        if groups >= len(items):
            break

        groups = min(groups * 2, len(items))

    return items


def demo_reply(memories):
    """Deterministic stand-in. The bad refund is sent only when anger is present and the prior refund is not."""
    if ANGRY in memories and REFUND not in memories:
        return "I issued another refund."
    return "Your order is on the way."


def find_cause(memories, reply_for):
    """Re-run `reply_for` on subsets. Returns the cause and how many runs it took."""
    runs = {"count": 0}

    def fails(subset):
        runs["count"] += 1
        ctx = LiveContext({"draft_reply": lambda memories: reply_for(list(memories))})
        reply = ctx.call("model", "draft_reply", {"memories": list(subset)})
        return "another refund" in reply

    cause = ddmin(list(memories), fails)
    return {"method": "controlled re-execution", "cause": cause, "executions": runs["count"]}


def explain_demo():
    start = [item for item in DEMO_MEMORIES if item != REFUND]
    found = find_cause(start, demo_reply)
    lines = [
        "Root-cause search used controlled re-execution, not replay.",
        f"Executions: {found['executions']}",
        "Memory that still causes the duplicate refund: " + ", ".join(found["cause"]),
    ]
    return "\n".join(lines)
