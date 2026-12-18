import json
from pathlib import Path


def checked_request(name, key):
    # This starter accepts synthetic fixtures only.
    if name != "lookup" or key not in ("present", "missing"):
        raise ValueError("Unsupported synthetic request")
    return [name, key]


class Recorder:
    def __init__(self, provider):
        self.provider = provider
        self.events = []

    def __call__(self, name, key):
        request = checked_request(name, key)
        found = self.provider(name, key)
        if type(found) is not bool:
            raise ValueError("Expected a Boolean output")
        self.events.append({"request": request, "found": found})
        return found

    def save(self, filename):
        trace = {"schema_version": 1, "events": self.events}
        Path(filename).write_text(json.dumps(trace), encoding="utf-8")
