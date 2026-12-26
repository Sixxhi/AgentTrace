import pytest

from agenttrace.root_cause import (
    ddmin,
    find_cause,
    demo_reply,
    explain_demo,
    DEMO_MEMORIES,
    ANGRY,
    REFUND,
)


def test_single_cause():
    items = ["a", "b", "c", "d"]

    result = ddmin(items, lambda subset: "c" in subset)

    assert result == ["c"]


def test_multiple_causes():
    items = ["a", "b", "c", "d"]

    def fails(subset):
        return "a" in subset and "c" in subset

    result = ddmin(items, fails)

    assert set(result) == {"a", "c"}


def test_no_failure():
    with pytest.raises(ValueError):
        ddmin(["a", "b"], lambda subset: False)


def test_empty_subset_failure():
    result = ddmin(["a", "b"], lambda subset: True)

    assert result == []


def test_empty_input():
    assert ddmin([], lambda subset: True) == []


def test_duplicate_memories():
    items = ["a", "b", "a", "c"]

    result = ddmin(
        items,
        lambda subset: subset.count("a") >= 2
    )

    assert result == ["a", "a"]


def test_demo_failure():
    memories = [
        item for item in DEMO_MEMORIES
        if item != REFUND
    ]

    assert "another refund" in demo_reply(memories)


def test_demo_safe_response():
    assert "another refund" not in demo_reply(DEMO_MEMORIES)


def test_find_cause():
    memories = [
        item for item in DEMO_MEMORIES
        if item != REFUND
    ]

    result = find_cause(memories, demo_reply)

    assert result["cause"] == [ANGRY]
    assert result["executions"] > 0
    assert result["method"] == "controlled re-execution"


def test_explanation():
    result = explain_demo()

    assert "controlled re-execution" in result
    assert ANGRY in result
    assert "Executions:" in result