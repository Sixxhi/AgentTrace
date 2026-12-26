import pytest

from agenttrace.langgraph_adapter import (
    Boundary,
    compile_support_graph,
)

pytest.importorskip("langgraph")


class FakeContext:
    def __init__(self):
        self.calls = []

    def call(self, kind, name, inputs):
        self.calls.append((kind, name, inputs))

        if name == "lookup_order":
            if inputs["order_id"] == "missing":
                return None
            return {"state": "shipped"}

        if name == "draft_reply":
            return "Your order has shipped."

        raise ValueError("Unexpected call")


def test_boundary():
    ctx = FakeContext()
    boundary = Boundary(ctx)

    result = boundary.tool(
        "lookup_order", {"order_id": "123"}
    )

    assert result == {"state": "shipped"}


def test_graph_success():
    ctx = FakeContext()
    graph = compile_support_graph(Boundary(ctx))

    result = graph.invoke({
        "order_id": "123",
        "question": "Where is my order?",
    })

    assert result["status"] == "found"
    assert result["reply"] == "Your order has shipped."
    assert len(ctx.calls) == 2


def test_graph_missing_order():
    ctx = FakeContext()
    graph = compile_support_graph(Boundary(ctx))

    result = graph.invoke({
        "order_id": "missing",
        "question": "Where is my order?",
    })

    assert result["status"] == "not_found"
    assert len(ctx.calls) == 1


def test_graph_wrong_status():
    ctx = FakeContext()
    graph = compile_support_graph(Boundary(ctx))

    result = graph.invoke({
        "order_id": "missing",
        "question": "Where is my order?",
        "variant": "wrong_status",
    })

    assert result["status"] == "found"


def test_graph_omit_status():
    ctx = FakeContext()
    graph = compile_support_graph(Boundary(ctx))

    result = graph.invoke({
        "order_id": "123",
        "question": "Where is my order?",
        "variant": "omit_status",
    })

    assert "status" not in result

from agenttrace.recorder import Recorder
from agenttrace.replay import Replay, ReplayMismatch
from agenttrace.trace import load_trace


ALLOW = {
    "lookup_order": ["order_id"],
    "draft_reply": ["question", "order_state"],
}


def test_graph_record_and_replay(tmp_path):
    ctx = FakeContext()
    recorder = Recorder(ctx, ALLOW, "graph_test")

    inputs = {
        "order_id": "123",
        "question": "Where is my order?",
    }

    graph = compile_support_graph(Boundary(recorder))
    original = graph.invoke(inputs)

    path = tmp_path / "graph_trace.json"
    recorder.save(path)

    trace = load_trace(path)
    replay = Replay(path, ALLOW)

    replay_graph = compile_support_graph(Boundary(replay))
    reproduced = replay_graph.invoke(inputs)

    replay.finish()

    assert original == reproduced
    assert len(ctx.calls) == 2
    assert len(trace["events"]) == 2


def test_graph_replay_mismatch(tmp_path):
    recorder = Recorder(FakeContext(), ALLOW, "graph_test")

    graph = compile_support_graph(Boundary(recorder))

    graph.invoke({
        "order_id": "123",
        "question": "Where is my order?",
    })

    path = tmp_path / "graph_trace.json"
    recorder.save(path)

    replay = Replay(path, ALLOW)
    replay_graph = compile_support_graph(Boundary(replay))

    with pytest.raises(ReplayMismatch):
        replay_graph.invoke({
            "order_id": "456",
            "question": "Where is my order?",
        })