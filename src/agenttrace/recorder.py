"""Record model and tool calls at the boundary, without changing agent logic."""
import time
import uuid

from .trace import (
    SCHEMA_VERSION,
    TraceError,
    check_safe,
    check_sensitive,
    input_id,
    save_trace,
)


class LiveContext:
    """Calls real (or fake) providers. providers maps step name -> function."""

    def __init__(self, providers):
        self.providers = providers

    def call(self, kind, name, inputs):
        return self.providers[name](**inputs)


class Recorder:
    """Wraps a context. allow maps step name -> list of input fields safe to keep."""

    def __init__(self, inner, allow, fixture_id):
        self.inner = inner
        self.allow = allow
        self.fixture_id = fixture_id
        self.events = []
        self.counts = {}
        self.replayable = True

    def call(self, kind, name, inputs):
        if name not in self.allow:
            raise TraceError(f"No allowlist for step {name!r}")
        kept = {k: inputs[k] for k in self.allow[name] if k in inputs}
        check_safe(kept, f"{name}.inputs")
        check_sensitive(kept)
        occurrence = self.counts.get(name, 0)
        self.counts[name] = occurrence + 1
        event = {"step": name, "occurrence": occurrence, "type": kind,
                 "input_id": input_id(kept), "inputs": kept}
        start = time.perf_counter()
        try:
            output = self.inner.call(kind, name, inputs)
        except Exception as exc:
            # Store only the exception class, never its message (it may hold secrets).
            event["error_code"] = type(exc).__name__
            event["meta"] = {"duration_ms": round((time.perf_counter() - start) * 1000, 3)}
            self.events.append(event)
            raise
        try:
            check_safe(output, f"{name}.output")
            check_sensitive(output)
            event["output"] = output
        except TraceError:
            event["output_unavailable"] = True
            self.replayable = False
        event["meta"] = {"duration_ms": round((time.perf_counter() - start) * 1000, 3)}
        self.events.append(event)
        return output

    def to_trace(self):
        return {"schema_version": SCHEMA_VERSION, "run_id": uuid.uuid4().hex,
                "fixture_id": self.fixture_id, "replayable": self.replayable,
                "events": self.events}

    def save(self, filename):
        save_trace(self.to_trace(), filename)
