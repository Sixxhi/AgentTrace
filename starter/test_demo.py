import pytest
from agent import run_agent
from demo import evaluate
from replay import Replay, ReplayMismatch
from trace_store import Recorder


@pytest.fixture
def recorded(tmp_path):
    path = tmp_path / "failure.json"
    recorder = Recorder(lambda name, key: False)
    assert run_agent(recorder, "missing", True) == {"status": "found"}
    recorder.save(path)
    return path


def test_reproduces_failure(recorded):
    for _ in range(2):
        provider = Replay(recorded)
        assert run_agent(provider, "missing", True) == {"status": "found"}
        provider.finish()


def test_rejects_changed_input(recorded):
    with pytest.raises(ReplayMismatch):
        run_agent(Replay(recorded), "present", True)


def test_rejects_unconsumed_events(recorded):
    with pytest.raises(ReplayMismatch):
        Replay(recorded).finish()


def test_no_arbitrary_payload():
    recorder = Recorder(lambda *_: pytest.fail("Unexpected provider call"))
    with pytest.raises(ValueError):
        recorder("lookup", "do-not-store-this")
    assert recorder.events == []


def test_evaluation():
    assert evaluate(False) == 0
    assert evaluate(True) == 1
