"""CrewAI adapters against the real crewai package, when installed.

Skipped (with the reason visible) when crewai is not installed in
the environment; the LangChain suite carries the shared filing
core's proof either way.
"""

import pytest

crewai = pytest.importorskip("crewai", reason="crewai not installed in this environment")

from crewai.tools import BaseTool  # noqa: E402

from arc_failure_hook import FailureHook  # noqa: E402
from arc_integrations.crewai_tools import (  # noqa: E402
    ARCFileFailureTool,
    ARCTakeValueTool,
    wrap_crewai_tool,
)
from arc_integrations.values_client import ValuesClient  # noqa: E402

RETRY_FAILURE = (
    "TimeoutError: submit_effect timed out after the write was accepted; "
    "the retry replayed the submission and the effect ran twice"
)


@pytest.fixture()
def hook(tmp_path):
    return FailureHook(agent_id="flow-code-crewai-test", queue_path=tmp_path / "q.jsonl")


def test_crewai_take_value_tool():
    tool = ARCTakeValueTool(client=ValuesClient())
    out = tool._run(mode="by_id", query="pos-vina-count-reconciliation")
    assert "pos-vina-count-reconciliation" in out
    out = tool._run(mode="by_family", query="retry-idempotency-replay")
    assert "retry-idempotency-replay" in out


def test_crewai_file_failure_tool(hook):
    tool = ARCFileFailureTool(hook=hook)
    out = tool._run(tool_name="submit_effect", failure_text=RETRY_FAILURE)
    assert "Open Alignment Values" in out


class _SubmitTool(BaseTool):
    name: str = "submit_effect"
    description: str = "Submit an effect."

    def _run(self, x: int = 0) -> str:
        raise TimeoutError(RETRY_FAILURE)


def test_crewai_wrapped_tool_files_and_reraises(hook):
    tool = wrap_crewai_tool(_SubmitTool(), hook)
    with pytest.raises(TimeoutError) as excinfo:
        tool._run(x=1)
    ret = hook.last_return
    assert ret is not None
    assert ret.family == "retry-idempotency-replay"
    assert len(ret.matched_rules) >= 1
    assert getattr(excinfo.value, "arc_filing_return", None) is ret
