import json

import pytest

from agenttrace import LiveContext, Recorder, Replay, ReplayMismatch
from agenttrace.example import ALLOW, providers, support_agent

SECRET = "SECRET-TEST-MARKER-123"


def record(tmp_path, order_id="A100", variant="baseline", provs=None, name="run.json"):
    rec = Recorder(LiveContext(provs or providers()), ALLOW, "test")
    result = support_agent(rec, order_id, "Where is my order?", variant=variant)
    path = tmp_path / name
    rec.save(path)
    return path, result


def test_success_and_failure_fixtures(tmp_path):
    ok, ok_result = record(tmp_path, "A100", name="ok.json")
    bad, bad_result = record(tmp_path, "Z999", "wrong_status", name="bad.json")
    assert ok_result["status"] == "found"
    assert bad_result["status"] == "found"  # the recorded bug
    ok_steps = [e["step"] for e in json.loads(ok.read_text())["events"]]
    assert ok_steps == ["lookup_order", "draft_reply"]


def test_wrapping_preserves_return_value():
    live = LiveContext(providers())
    rec = Recorder(LiveContext(providers()), ALLOW, "t")
    assert support_agent(live, "A100", "q") == support_agent(rec, "A100", "q")


def test_secret_never_persisted(tmp_path):
    def leaky_lookup(order_id, **other_fields):
        raise RuntimeError(f"auth failed for {SECRET}")
    provs = providers()
    provs["lookup_order"] = leaky_lookup
    rec = Recorder(LiveContext(provs), ALLOW, "t")
    with pytest.raises(RuntimeError):
        rec.call("tool", "lookup_order", {"order_id": "A100", "auth_token": SECRET,
                                           "nested": {"token": SECRET}})
    path = tmp_path / "s.json"
    rec.save(path)
    text = path.read_text()
    assert SECRET not in text
    assert "RuntimeError" in text


def test_unsupported_output_marks_non_replayable(tmp_path):
    provs = providers()
    provs["lookup_order"] = lambda order_id, auth_token=None: {"state": object()}
    rec = Recorder(LiveContext(provs), ALLOW, "t")
    rec.call("tool", "lookup_order", {"order_id": "A100"})
    path = tmp_path / "n.json"
    rec.save(path)
    with pytest.raises(ReplayMismatch):
        Replay(path, ALLOW)
