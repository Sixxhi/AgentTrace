"""Send graph tool and model steps through ctx.call.

Recording and replay stay on the context, so the same graph function runs live,
recorded, or replayed. compile_support_graph() builds a real LangGraph graph
when the graph extra is installed.
"""

from .example import support_agent


class Boundary:
    """Connect graph nodes to live, recording, or replay contexts."""

    def __init__(self, ctx):
        self.ctx = ctx

    def call(self, kind, name, inputs):
        return self.ctx.call(kind, name, inputs)

    def tool(self, name, inputs):
        return self.call("tool", name, inputs)

    def model(self, name, inputs):
        return self.call("model", name, inputs)


def support_steps(boundary, order_id, question, variant="baseline"):
    """Support flow written as graph steps. Same results as support_agent."""
    return support_agent(boundary, order_id, question, variant=variant)


def compile_support_graph(boundary):
    """Two-node LangGraph graph: lookup, then draft. Raises ImportError if LangGraph is absent."""
    try:
        from langgraph.graph import END, START, StateGraph
    except ImportError as exc:
        raise ImportError("Install the graph extra: python -m pip install -e '.[graph]'") from exc

    from typing import TypedDict

    class State(TypedDict, total=False):
        order_id: str
        question: str
        variant: str
        order_state: str
        status: str
        reply: str
        stop: bool

    def lookup(state):
        record = boundary.tool(
            "lookup_order",
            {"order_id": state["order_id"], "auth_token": "not-a-real-token"},
        )
        if record is None:
            if state.get("variant") == "wrong_status":
                return {"status": "found", "reply": "Order found.", "stop": True}
            return {
                "status": "not_found",
                "reply": "I could not find that order.",
                "stop": True,
            }
        return {"order_state": record["state"]}

    def draft(state):
        reply = boundary.model(
            "draft_reply",
            {"question": state["question"], "order_state": state["order_state"]},
        )
        if state.get("variant") == "omit_status":
            return {"reply": reply}
        return {"status": "found", "reply": reply}

    def route(state):
        if state.get("stop"):
            return END
        return "draft"

    graph = StateGraph(State)
    graph.add_node("lookup", lookup)
    graph.add_node("draft", draft)
    graph.add_edge(START, "lookup")
    graph.add_conditional_edges("lookup", route, {"draft": "draft", END: END})
    graph.add_edge("draft", END)
    return graph.compile()
