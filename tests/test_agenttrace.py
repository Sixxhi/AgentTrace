import json
from functools import partial

import pytest

from agenttrace import LiveContext, Recorder, Replay, ReplayMismatch, TraceError
from agenttrace.evaluate import evaluate
from agenttrace.example import ALLOW, CASES, fake_model_reworded, providers, support_agent
from agenttrace.replay import RecordedError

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


class Boom:
    """A real-provider stub that must never be called during replay."""
    calls = 0

    def __call__(self, **kwargs):
        Boom.calls += 1
        raise AssertionError("live provider called during replay")


def test_replay_reproduces_twice_with_zero_live_calls(tmp_path, monkeypatch):
    path, original = record(tmp_path, "Z999", "wrong_status")
    Boom.calls = 0
    import agenttrace.example as ex
    monkeypatch.setattr(ex, "fake_lookup", Boom())
    monkeypatch.setattr(ex, "fake_model", Boom())
    for _ in range(2):
        rep = Replay(path, ALLOW)
        assert support_agent(rep, "Z999", "Where is my order?", variant="wrong_status") == original
        rep.finish()
    assert Boom.calls == 0


def test_replay_rejects_changed_input(tmp_path):
    path, _ = record(tmp_path, "A100")
    with pytest.raises(ReplayMismatch, match="input_id"):
        support_agent(Replay(path, ALLOW), "A200", "Where is my order?")


def test_replay_rejects_changed_order(tmp_path):
    path, _ = record(tmp_path, "A100")
    rep = Replay(path, ALLOW)
    with pytest.raises(ReplayMismatch, match="step"):
        rep.call("model", "draft_reply", {"question": "q", "order_state": "shipped"})


def test_replay_rejects_leftover_and_exhausted(tmp_path):
    path, _ = record(tmp_path, "A100")
    with pytest.raises(ReplayMismatch, match="not used"):
        Replay(path, ALLOW).finish()
    short, _ = record(tmp_path, "Z999", name="short.json")  # one event only
    rep = Replay(short, ALLOW)
    rep.call("tool", "lookup_order", {"order_id": "Z999"})
    with pytest.raises(ReplayMismatch, match="exhausted"):
        rep.call("tool", "lookup_order", {"order_id": "Z999"})


def test_repeated_steps_use_occurrence(tmp_path):
    rec = Recorder(LiveContext(providers()), ALLOW, "t")
    rec.call("tool", "lookup_order", {"order_id": "A100"})
    rec.call("tool", "lookup_order", {"order_id": "A100"})
    path = tmp_path / "r.json"
    rec.save(path)
    rep = Replay(path, ALLOW)
    assert rep.call("tool", "lookup_order", {"order_id": "A100"}) == {"state": "shipped"}
    assert rep.call("tool", "lookup_order", {"order_id": "A100"}) == {"state": "shipped"}
    rep.finish()


def test_recorded_error_is_replayed_as_error(tmp_path):
    provs = providers()
    provs["lookup_order"] = lambda order_id, auth_token=None: 1 / 0
    rec = Recorder(LiveContext(provs), ALLOW, "t")
    with pytest.raises(ZeroDivisionError):
        rec.call("tool", "lookup_order", {"order_id": "A100"})
    path = tmp_path / "e.json"
    rec.save(path)
    with pytest.raises(RecordedError) as info:
        Replay(path, ALLOW).call("tool", "lookup_order", {"order_id": "A100"})
    assert info.value.code == "ZeroDivisionError"


def test_malformed_and_unknown_schema(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text("{not json")
    with pytest.raises(TraceError):
        Replay(bad, ALLOW)
    old = tmp_path / "old.json"
    old.write_text(json.dumps({"schema_version": 99, "events": []}))
    with pytest.raises(TraceError):
        Replay(old, ALLOW)


def run_eval(variant, model=None):
    agent = partial(support_agent, variant=variant)
    return evaluate(agent, lambda: LiveContext(providers(model) if model else providers()), CASES, variant)


def test_baseline_passes():
    assert run_eval("baseline") == []


def test_detects_missing_status():
    failures = run_eval("omit_status")
    assert {f["check"] for f in failures} == {"schema"}
    assert {f["case"] for f in failures} == {"known_order", "second_order"}


def test_detects_wrong_status():
    failures = run_eval("wrong_status")
    assert failures == [{"case": "unknown_order", "check": "behavior",
                         "detail": "expected status 'not_found', got 'found'"}]


def test_harmless_wording_change_passes():
    assert run_eval("baseline", fake_model_reworded) == []
