"""Reusable pytest fixtures for AgentTrace."""

import pytest

from .recorder import Recorder
from .replay import Replay
from .trace import load_trace


@pytest.fixture
def agenttrace_recorder():
    """Create a recorder for an agent execution."""

    def create(ctx, allow, fixture_id="pytest_run"):
        return Recorder(ctx, allow, fixture_id)

    return create


@pytest.fixture
def agenttrace_replay():
    """Create an offline replay context."""

    def create(filename, allow):
        return Replay(filename, allow)

    return create


@pytest.fixture
def agenttrace_load():
    """Load a saved JSON trace."""
    return load_trace