"""Trace contract (schema v1) and safe serialization helpers."""
import hashlib
import json
from pathlib import Path

SCHEMA_VERSION = 1
SAFE_TYPES = (str, int, float, bool, type(None))
SENSITIVE_KEYS = {
    "password",
    "secret",
    "api_key",
    "apikey",
    "auth_token",
    "access_token",
    "refresh_token",
    "authorization",
    "private_key",
    "token",
    "client_secret",
}


class TraceError(ValueError):
    """Raised when data cannot be stored or loaded safely."""


def check_safe(value, path="value"):
    """Allow only JSON-safe plain data: no objects, bytes or custom types."""
    if isinstance(value, SAFE_TYPES):
        return
    if isinstance(value, list):
        for i, item in enumerate(value):
            check_safe(item, f"{path}[{i}]")
        return
    if isinstance(value, dict):
        for k, v in value.items():
            if not isinstance(k, str):
                raise TraceError(f"{path} has a non-string key")
            check_safe(v, f"{path}.{k}")
        return
    raise TraceError(f"{path} has unsupported type {type(value).__name__}")


def input_id(inputs):
    """Stable fingerprint of the allowlisted inputs (not the raw inputs)."""
    blob = json.dumps(inputs, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:16]

def check_sensitive(value):
    """Reject common credential fields in nested data."""
    if isinstance(value, dict):
        for key, item in value.items():
            normalized = key.lower().replace("-", "_")

            if normalized in SENSITIVE_KEYS:
                raise TraceError(
                    "Sensitive field detected in trace data"
                )

            check_sensitive(item)

    elif isinstance(value, list):
        for item in value:
            check_sensitive(item)


def save_trace(trace, filename):
    check_safe(trace, "trace")
    Path(filename).write_text(json.dumps(trace, indent=2, sort_keys=True), encoding="utf-8")


def load_trace(filename):
    try:
        trace = json.loads(Path(filename).read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise TraceError(f"Malformed trace file: line {exc.lineno}") from None
    if not isinstance(trace, dict) or trace.get("schema_version") != SCHEMA_VERSION:
        raise TraceError("Unsupported trace format or schema version")
    if not isinstance(trace.get("events"), list):
        raise TraceError("Trace has no event list")
    return trace
