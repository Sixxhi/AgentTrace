import pytest

pytest.importorskip("opentelemetry.sdk.trace")

from agenttrace.otel_export import collect_spans
from opentelemetry.trace import StatusCode


@pytest.fixture
def sample_trace():
    return {
        "schema_version": 1,
        "fixture_id": "otel_test",
        "events": [
            {
                "step": "lookup_order",
                "type": "tool",
                "occurrence": 0,
                "inputs": {"auth_token": "secret123"},
                "output": {"state": "shipped"},
                "meta": {"duration_ms": 2.5},
            },
            {
                "step": "draft_reply",
                "type": "model",
                "occurrence": 0,
                "output": "Order shipped.",
                "meta": {"duration_ms": 5.0},
            },
        ],
    }


def test_span_count(sample_trace):
    spans = collect_spans(sample_trace)
    assert len(spans) == 3


def test_span_names(sample_trace):
    spans = collect_spans(sample_trace)

    assert {span.name for span in spans} == {
        "agent.run",
        "lookup_order",
        "draft_reply",
    }


def test_parent_child_relationship(sample_trace):
    spans = collect_spans(sample_trace)

    root = next(s for s in spans if s.name == "agent.run")

    for span in spans:
        if span.name != "agent.run":
            assert span.parent.span_id == root.context.span_id
            assert span.context.trace_id == root.context.trace_id


def test_duration_attribute(sample_trace):
    spans = collect_spans(sample_trace)

    lookup = next(s for s in spans if s.name == "lookup_order")

    assert lookup.attributes["duration_ms"] == 2.5


def test_sensitive_data_not_exported(sample_trace):
    spans = collect_spans(sample_trace)

    for span in spans:
        attributes = str(span.attributes)

        assert "secret123" not in attributes
        assert "auth_token" not in attributes
        assert "inputs" not in span.attributes
        assert "output" not in span.attributes


def test_error_status(sample_trace):
    sample_trace["events"][0]["error_code"] = "TimeoutError"

    spans = collect_spans(sample_trace)

    lookup = next(s for s in spans if s.name == "lookup_order")

    assert lookup.status.status_code == StatusCode.ERROR


def test_empty_trace():
    spans = collect_spans({
        "schema_version": 1,
        "fixture_id": "empty",
        "events": [],
    })

    assert len(spans) == 1
    assert spans[0].name == "agent.run"
    assert spans[0].attributes["event_count"] == 0