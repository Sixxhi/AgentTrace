import pytest

from agenttrace.trace import TraceError, check_sensitive
from agenttrace.recorder import LiveContext, Recorder


@pytest.mark.parametrize("key", [
    "password",
    "api_key",
    "auth_token",
    "access_token",
    "Authorization",
    "private_key",
    "client-secret",
])
def test_sensitive_keys(key):
    with pytest.raises(TraceError):
        check_sensitive({key: "test-value"})


def test_nested_sensitive_data():
    with pytest.raises(TraceError):
        check_sensitive({
            "results": [
                {"access_token": "test-value"}
            ]
        })


def test_safe_data():
    check_sensitive({
        "order_id": "A100",
        "status": "found",
        "items": ["book", "pen"]
    })


def test_sensitive_output_not_recorded():
    ctx = LiveContext({
        "lookup": lambda: {
            "access_token": "TEST-PRIVATE-VALUE"
        }
    })

    recorder = Recorder(ctx, {"lookup": []}, "security")

    result = recorder.call("tool", "lookup", {})

    assert result["access_token"] == "TEST-PRIVATE-VALUE"
    assert recorder.replayable is False
    assert recorder.events[0]["output_unavailable"] is True
    assert "output" not in recorder.events[0]


def test_sensitive_input_rejected():
    ctx = LiveContext({
        "lookup": lambda token: "success"
    })

    recorder = Recorder(
        ctx, {"lookup": ["token"]}, "security"
    )

    with pytest.raises(TraceError):
        recorder.call(
            "tool", "lookup", {"token": "test-value"}
        )

    assert recorder.events == []