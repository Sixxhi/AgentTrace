import pytest

from agenttrace.replay import ReplayMismatch


ALLOW = {
    "lookup": ["key"],
}


class FakeContext:
    def call(self, kind, name, inputs):
        return inputs["key"] == "present"


def test_recorder_fixture(agenttrace_recorder):
    recorder = agenttrace_recorder(FakeContext(), ALLOW)

    result = recorder.call(
        "tool", "lookup", {"key": "present"}
    )

    assert result is True
    assert len(recorder.events) == 1


def test_load_fixture(agenttrace_recorder, agenttrace_load, tmp_path):
    recorder = agenttrace_recorder(FakeContext(), ALLOW)

    recorder.call("tool", "lookup", {"key": "present"})

    path = tmp_path / "trace.json"
    recorder.save(path)

    trace = agenttrace_load(path)

    assert trace["schema_version"] == 1
    assert len(trace["events"]) == 1


def test_replay_fixture(
    agenttrace_recorder, agenttrace_replay, tmp_path
):
    recorder = agenttrace_recorder(FakeContext(), ALLOW)

    original = recorder.call(
        "tool", "lookup", {"key": "present"}
    )

    path = tmp_path / "trace.json"
    recorder.save(path)

    replay = agenttrace_replay(path, ALLOW)

    reproduced = replay.call(
        "tool", "lookup", {"key": "present"}
    )

    replay.finish()

    assert original == reproduced


def test_replay_mismatch(
    agenttrace_recorder, agenttrace_replay, tmp_path
):
    recorder = agenttrace_recorder(FakeContext(), ALLOW)

    recorder.call("tool", "lookup", {"key": "present"})

    path = tmp_path / "trace.json"
    recorder.save(path)

    replay = agenttrace_replay(path, ALLOW)

    with pytest.raises(ReplayMismatch):
        replay.call(
            "tool", "lookup", {"key": "missing"}
        )
        