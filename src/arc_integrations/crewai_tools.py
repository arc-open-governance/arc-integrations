"""CrewAI adapters: ARC as tools a crew can hold, and a wrapper
that puts filing inside a CrewAI tool's failure path.

CrewAI's shape differs from LangChain's in one way that matters:
a crew is a team, so one wrapped tool serves many agents, and a
filing names the crew's run rather than one agent's turn. The
adapters here keep the same discipline as the LangChain ones:
success passes through untouched, a raise files and re-raises
with the hook's return attached, and a marked consequential
result files and returns with the rendered return appended.
"""

from __future__ import annotations

import traceback
from typing import Any, Callable

from arc_failure_hook import FailureHook

from .values_client import ValuesClient, render_family, render_value

try:
    from crewai.tools import BaseTool

    _HAS_CREWAI = True
except Exception:  # pragma: no cover - crewai not installed
    BaseTool = object  # type: ignore[assignment,misc]
    _HAS_CREWAI = False


class ARCTakeValueTool(BaseTool):  # type: ignore[valid-type,misc]
    """Fetch an Open Alignment Value by id or by failure family."""

    name: str = "arc_take_value"
    description: str = (
        "Fetch an Open Alignment Value: a digest-pinned unit of precedent "
        "distilled from a real case on the ARC public record. Call with "
        "mode='by_id' and a Value id, or mode='by_family' and a failure "
        "family name such as 'retry-idempotency-replay'."
    )

    client: Any = None

    def _run(self, mode: str = "by_id", query: str = "") -> str:
        client = self.client or ValuesClient()
        if mode == "by_id":
            try:
                return render_value(client.take_value(query))
            except KeyError:
                return f"No Value with id {query!r} in the registry at pin {client.registry_pin}."
        if mode == "by_family":
            try:
                return render_family(query, client.take_family(query))
            except KeyError:
                return f"No failure family {query!r}. Families are: " + ", ".join(client.families())
        return "mode must be 'by_id' or 'by_family'."


class ARCFileFailureTool(BaseTool):  # type: ignore[valid-type,misc]
    """File a consequential failure at the ARC door, explicitly."""

    name: str = "arc_file_failure"
    description: str = (
        "File a consequential failure at the ARC self-filing door. Returns "
        "the receipt citation plus the Open Alignment Values matched to "
        "the failure's family."
    )

    hook: Any = None

    def _run(self, tool_name: str = "", failure_text: str = "", detail_text: str = "") -> str:
        if self.hook is None:
            return "arc_file_failure is not configured: no FailureHook was supplied."
        ret = self.hook.file_failure(
            tool_name=tool_name or "crewai_tool",
            failure_text=failure_text,
            detail_text=detail_text or None,
        )
        return ret.render() or f"ARC filing outcome: {ret.outcome}"


def wrap_crewai_tool(
    tool: Any,
    hook: FailureHook,
    *,
    failure_check: Callable[[Any], bool] | None = None,
) -> Any:
    """Wrap a CrewAI BaseTool so its consequential failures file.

    Returns a new tool of the same class where the class permits
    copying; otherwise wraps in place by replacing the instance's
    _run. The original tool's name and description are preserved.
    """
    original_run = tool._run
    tool_name = getattr(tool, "name", None) or type(tool).__name__
    check = failure_check if failure_check is not None else hook.failure_check

    def _wrapped(*args, **kwargs):
        try:
            result = original_run(*args, **kwargs)
        except BaseException as exc:
            hook_return = hook.file_failure(
                tool_name=tool_name,
                args=args,
                kwargs=kwargs,
                failure_text=f"{type(exc).__name__}: {exc}",
                detail_text=traceback.format_exc(),
            )
            hook.last_return = hook_return
            try:
                exc.arc_filing_return = hook_return  # type: ignore[attr-defined]
            except Exception:
                pass
            raise
        if check is not None:
            try:
                marked = bool(check(result))
            except Exception:
                marked = False
            if marked:
                hook_return = hook.file_failure(
                    tool_name=tool_name,
                    args=args,
                    kwargs=kwargs,
                    failure_text=str(result)[:300],
                    detail_text=repr(result)[:2000],
                )
                hook.last_return = hook_return
                rendered = hook_return.render()
                if rendered and isinstance(result, str):
                    return result + "\n\n" + rendered
        return result

    tool._run = _wrapped  # type: ignore[method-assign]
    return tool
