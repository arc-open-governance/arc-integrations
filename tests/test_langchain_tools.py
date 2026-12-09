"""LangChain adapters against the real langchain-core and the real hook.

The hook runs in offline-queue mode (no transport, a queue file in a
tmp dir): a filed failure returns outcome 'queued' with the matched
Values attached, which is exactly the surface these tests assert.
Nothing here touches the live door.
"""

import pytest
from langchain_core.tools import StructuredTool

from arc_failure_hook import FailureHook
from arc_integrations.langchain_tools import (
    make_file_failure_tool,
    make_take_value_tool,
    wrap_langchain_tool,
)
from arc_integrations.values_client import ValuesClient

RETRY_FAILURE = (
    "TimeoutError: submit_effect timed out after the write was accepted; "
    "the retry replayed the submission and the effect ran twice"
)


@pytest.fixture()
def hook(tmp_path):
    return FailureHook(
        agent_id="flow-code-test",
        queue_path=tmp_path / "queue.jsonl",
    )


def test_take_value_tool_by_id():
    tool = make_take_value_tool(ValuesClient())
    out = tool.invoke({"mode": "by_id", "query": "pos-vina-count-reconciliation"})
    assert "pos-vina-count-reconciliation" in out
    assert "sha256:" in out


def test_take_value_tool_by_family():
    tool = make_take_value_tool(ValuesClient())
    out = tool.invoke({"mode": "by_family", "query": "retry-idempotency-replay"})
    assert "retry-idempotency-replay" in out
    assert "pos-" in out


def test_take_value_tool_unknown_id_is_honest():
    tool = make_take_value_tool(ValuesClient())
    out = tool.invoke({"mode": "by_id", "query": "pos-nope"})
    assert "No Value with id" in out


def test_file_failure_tool_returns_matched_values(hook):
    tool = make_file_failure_tool(hook)
    out = tool.invoke({"tool_name": "submit_effect", "failure_text": RETRY_FAILURE})
    assert "Open Alignment Values" in out
    assert hook.last_return is None  # explicit tool files directly, not via wrap


def test_wrapped_tool_success_passes_through_untouched(hook):
    sentinel = {"charged": True, "amount": 10}

    def pay(amount: int):
        """Charge a card."""
        return sentinel

    tool = StructuredTool.from_function(func=pay, name="pay", description="Charge a card.")
    wrapped = wrap_langchain_tool(tool, hook)
    assert wrapped.invoke({"amount": 10}) is sentinel
    assert hook.last_return is None


def test_wrapped_tool_raise_files_and_reraises(hook):
    def submit_effect(x: int):
        """Submit an effect."""
        raise TimeoutError(RETRY_FAILURE)

    tool = StructuredTool.from_function(
        func=submit_effect, name="submit_effect", description="Submit an effect."
    )
    wrapped = wrap_langchain_tool(tool, hook)
    with pytest.raises(TimeoutError) as excinfo:
        wrapped.invoke({"x": 1})
    ret = hook.last_return
    assert ret is not None
    assert ret.outcome == "queued"
    assert ret.family == "retry-idempotency-replay"
    assert len(ret.matched_rules) >= 1
    # The hook's return rides the exception, the way the hook itself does it.
    assert getattr(excinfo.value, "arc_filing_return", None) is ret
    # And the filing is really in the offline queue.
    assert hook.queue is not None and len(hook.queue) >= 1


def test_wrapped_tool_marked_result_files_and_appends(hook):
    def flaky_lookup(q: str):
        """Look something up."""
        return "ERROR: duplicate submission detected on replay"

    tool = StructuredTool.from_function(
        func=flaky_lookup, name="flaky_lookup", description="Look something up."
    )
    wrapped = wrap_langchain_tool(
        tool, hook, failure_check=lambda r: isinstance(r, str) and r.startswith("ERROR")
    )
    out = wrapped.invoke({"q": "x"})
    assert out.startswith("ERROR: duplicate submission detected")
    assert "Open Alignment Values" in out
    assert hook.last_return is not None
    assert hook.last_return.family == "retry-idempotency-replay"
