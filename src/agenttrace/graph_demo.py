"""Demonstrate LangGraph recording and offline replay."""

from .langgraph_adapter import Boundary, compile_support_graph
from .recorder import Recorder
from .replay import Replay


ALLOW = {
    "lookup_order": ["order_id"],
    "draft_reply": ["question", "order_state"],
}


class DemoContext:
    def call(self, kind, name, inputs):
        if name == "lookup_order":
            if inputs["order_id"] == "A100":
                return {"state": "shipped"}
            return None

        if name == "draft_reply":
            return f"Your order is {inputs['order_state']}."

        raise ValueError(f"Unknown step: {name}")


def run_graph_demo(filename="graph_trace.json"):
    inputs = {
        "order_id": "A100",
        "question": "Where is my order?",
    }

    recorder = Recorder(
        DemoContext(), ALLOW, "graph_demo"
    )

    graph = compile_support_graph(Boundary(recorder))
    original = graph.invoke(inputs)

    recorder.save(filename)

    replay = Replay(filename, ALLOW)
    replay_graph = compile_support_graph(Boundary(replay))

    reproduced = replay_graph.invoke(inputs)
    replay.finish()

    if original != reproduced:
        raise RuntimeError("Graph replay results differ")

    print("Recorded result:", original["reply"])
    print("Replay result:", reproduced["reply"])
    print("Trace saved:", filename)
    print("Offline replay: PASS")

    return reproduced