"""Offline replay: feeds recorded outputs back and fails closed on any mismatch."""
from .trace import TraceError, input_id, load_trace


class ReplayMismatch(TraceError):
    pass


class RecordedError(Exception):
    """Re-raised during replay when the original step failed."""

    def __init__(self, code):
        super().__init__(code)
        self.code = code


class Replay:
    def __init__(self, filename, allow):
        trace = load_trace(filename)
        if not trace.get("replayable", False):
            raise ReplayMismatch("Trace was marked non-replayable when recorded")
        self.events = trace["events"]
        self.allow = allow
        self.index = 0
        self.counts = {}

    def call(self, kind, name, inputs):
        if self.index >= len(self.events):
            raise ReplayMismatch(f"Trace exhausted: unexpected extra step {name!r}")
        expected = self.events[self.index]
        kept = {k: inputs[k] for k in self.allow.get(name, []) if k in inputs}
        occurrence = self.counts.get(name, 0)
        observed = {"step": name, "occurrence": occurrence, "type": kind, "input_id": input_id(kept)}
        for field, value in observed.items():
            if expected.get(field) != value:
                raise ReplayMismatch(
                    f"Mismatch at event {self.index}: {field} expected "
                    f"{expected.get(field)!r}, observed {value!r}")
        self.counts[name] = occurrence + 1
        self.index += 1
        if "error_code" in expected:
            raise RecordedError(expected["error_code"])
        if "output" not in expected:
            raise ReplayMismatch(f"Event {self.index - 1} has no replayable output")
        return expected["output"]

    def finish(self):
        if self.index != len(self.events):
            raise ReplayMismatch(f"{len(self.events) - self.index} recorded event(s) were not used")
