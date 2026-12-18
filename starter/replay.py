import json
from pathlib import Path
from trace_store import checked_request


class ReplayMismatch(ValueError):
    pass


class Replay:
    def __init__(self, filename):
        trace = json.loads(Path(filename).read_text(encoding="utf-8"))
        if not isinstance(trace, dict) or trace.get("schema_version") != 1:
            raise ReplayMismatch("Unsupported trace format")
        self.events = trace.get("events")
        if not isinstance(self.events, list):
            raise ReplayMismatch("Missing event list")
        self.index = 0

    def __call__(self, name, key):
        request = checked_request(name, key)
        if self.index >= len(self.events):
            raise ReplayMismatch("Trace exhausted")
        event = self.events[self.index]
        if (not isinstance(event, dict)
                or event.get("request") != request
                or type(event.get("found")) is not bool):
            raise ReplayMismatch(f"Mismatch at event {self.index}")
        self.index += 1
        return event["found"]

    def finish(self):
        if self.index != len(self.events):
            raise ReplayMismatch("Unread events remain")
