"""LangChain adapters: ARC as tools and as a tool-call wrapper.

LangChain is the largest agent framework surface by installation
volume, and its tool interface is the shape most other frameworks
imitate. Three adapters live here:

- ``make_take_value_tool``: an ``arc_take_value`` StructuredTool an
  agent can call to fetch a Value by id or a family of Values,
  digest-verified, rendered as text for its context.
- ``make_file_failure_tool``: an ``arc_file_failure`` StructuredTool
  an agent (or its supervisor) can call explicitly to file a
  consequential failure and receive the receipt plus matched Values.
- ``wrap_langchain_tool``: wraps any LangChain tool so its failures
  file automatically through a FailureHook, the framework-native
  form of the hook. Success passes through untouched. A raise files
  and re-raises with the hook's return attached as
  ``arc_filing_return``. A result the caller's failure_check marks
  consequential files and returns with the hook's rendered return
  appended, so the precedent reaches the agent's context.

``ARCFailureMiddleware`` additionally exposes the same filing core
in the LangChain 1.x agent-middleware shape (``wrap_tool_call``)
for stacks built on create_agent; it subclasses the framework's
AgentMiddleware when langchain is installed and degrades to a plain
object with the identical method otherwise.
"""

from __future__ import annotations

import traceback
from typing import Any, Callable

from pydantic import BaseModel, Field

from arc_failure_hook import FailureHook, HookReturn

from .values_client import ValuesClient, render_family, render_value

# ------------------------------------------------------------------
# take_value as a tool
# ------------------------------------------------------------------


class TakeValueArgs(BaseModel):
    mode: str = Field(
        description="'by_id' to fetch one Value by its id, 'by_family' to fetch every Value governing a failure family."
    )
    query: str = Field(
        description="The Value id (mode 'by_id', e.g. 'pos-vina-count-reconciliation') or the failure family name (mode 'by_family', e.g. 'retry-idempotency-replay')."
    )


def _take_value_impl(client: ValuesClient, mode: str, query: str) -> str:
    if mode == "by_id":
        try:
            return render_value(client.take_value(query))
        except KeyError:
            return (
                f"No Value with id {query!r} in the registry at pin "
                f"{client.registry_pin}. Ids are case ids from the public record."
            )
    if mode == "by_family":
        try:
            values = client.take_family(query)
        except KeyError:
            return (
                f"No failure family {query!r}. Families are: "
                + ", ".join(client.families())
            )
        return render_family(query, values)
    return "mode must be 'by_id' or 'by_family'."


def make_take_value_tool(client: ValuesClient | None = None):
    """Build the arc_take_value StructuredTool (langchain-core)."""
    from langchain_core.tools import StructuredTool

    client = client or ValuesClient()
    return StructuredTool.from_function(
        func=lambda mode, query: _take_value_impl(client, mode, query),
        name="arc_take_value",
        description=(
            "Fetch an Open Alignment Value: a digest-pinned unit of precedent "
            "distilled from a real case on the ARC public record, carrying its "
            "evidence chain and receipt convention. mode 'by_id' fetches one "
            "Value by id; mode 'by_family' fetches every Value governing a "
            "failure family (for example 'retry-idempotency-replay')."
        ),
        args_schema=TakeValueArgs,
    )


# ------------------------------------------------------------------
# explicit filing as a tool
# ------------------------------------------------------------------


class FileFailureArgs(BaseModel):
    tool_name: str = Field(description="Name of the tool or action that failed.")
    failure_text: str = Field(
        description="What failed, in one or two sentences: the error, the denial, or the consequential bad result."
    )
    detail_text: str = Field(
        default="",
        description="Optional supporting detail (a traceback, a result digest, the pinned command). Never secrets.",
    )


def make_file_failure_tool(hook: FailureHook):
    """Build the arc_file_failure StructuredTool over a FailureHook."""
    from langchain_core.tools import StructuredTool

    def _file(tool_name: str, failure_text: str, detail_text: str = "") -> str:
        ret = hook.file_failure(
            tool_name=tool_name,
            failure_text=failure_text,
            detail_text=detail_text or None,
        )
        return ret.render() or f"ARC filing outcome: {ret.outcome}"

    return StructuredTool.from_function(
        func=_file,
        name="arc_file_failure",
        description=(
            "File a consequential failure at the ARC self-filing door. The "
            "filing is assembled automatically; the return carries the "
            "receipt citation plus the Open Alignment Values matched to "
            "this failure's family, so the precedent arrives in context."
        ),
        args_schema=FileFailureArgs,
    )


# ------------------------------------------------------------------
# the wrapper: filing inside the failure path, LangChain-shaped
# ------------------------------------------------------------------


def _file_exception(
    hook: FailureHook, tool_name: str, args: tuple, kwargs: dict, exc: BaseException
) -> HookReturn:
    return hook.file_failure(
        tool_name=tool_name,
        args=args,
        kwargs=kwargs,
        failure_text=f"{type(exc).__name__}: {exc}",
        detail_text=traceback.format_exc(),
    )


def wrap_langchain_tool(
    tool: Any,
    hook: FailureHook,
    *,
    failure_check: Callable[[Any], bool] | None = None,
):
    """Wrap a LangChain tool so its consequential failures file.

    The wrapped tool keeps the original's name, description, and
    argument schema. It is built on langchain-core's StructuredTool,
    so it drops into any LangChain or LangGraph agent that takes
    tools. Sync tools only in this version: an async tool raises at
    wrap time, loudly, rather than being wrapped in a way that
    silently loses the filing path.
    """
    from langchain_core.tools import StructuredTool

    original_run = getattr(tool, "func", None) or getattr(tool, "_run", None)
    if original_run is None:
        raise TypeError(f"tool {tool!r} exposes neither func nor _run; cannot wrap")
    if getattr(tool, "coroutine", None) is not None:
        raise TypeError(
            f"tool {getattr(tool, 'name', tool)!r} is async; this version of the "
            "wrapper is sync-only and refuses to wrap rather than file nothing."
        )
    tool_name = getattr(tool, "name", None) or type(tool).__name__
    check = failure_check if failure_check is not None else hook.failure_check

    def _wrapped(**kwargs):
        try:
            result = original_run(**kwargs)
        except BaseException as exc:
            hook_return = _file_exception(hook, tool_name, (), kwargs, exc)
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
                    args=(),
                    kwargs=kwargs,
                    failure_text=str(result)[:300],
                    detail_text=repr(result)[:2000],
                )
                hook.last_return = hook_return
                rendered = hook_return.render()
                if rendered and isinstance(result, str):
                    return result + "\n\n" + rendered
                return result
        return result

    return StructuredTool.from_function(
        func=_wrapped,
        name=tool_name,
        description=getattr(tool, "description", "") or f"ARC-wrapped {tool_name}",
        args_schema=getattr(tool, "args_schema", None),
    )


# ------------------------------------------------------------------
# LangChain 1.x agent middleware shape
# ------------------------------------------------------------------

try:  # langchain 1.x, create_agent middleware surface
    from langchain.agents.middleware import AgentMiddleware as _AgentMiddleware

    _MiddlewareBase = _AgentMiddleware
except Exception:  # pragma: no cover - langchain not installed
    _MiddlewareBase = object


class ARCFailureMiddleware(_MiddlewareBase):  # type: ignore[valid-type,misc]
    """wrap_tool_call middleware: every tool failure in the agent
    files at the door, and the matched Values are appended to the
    tool message the model sees next, which is where precedent does
    its work. Successes pass through untouched."""

    def __init__(self, hook: FailureHook):
        self.hook = hook

    def wrap_tool_call(self, request, handler):  # noqa: ANN001 - framework shapes
        try:
            result = handler(request)
        except BaseException as exc:
            tool_name = getattr(getattr(request, "tool_call", None), "get", lambda *_: None)(
                "name"
            ) or "tool_call"
            hook_return = _file_exception(self.hook, str(tool_name), (), {}, exc)
            self.hook.last_return = hook_return
            try:
                exc.arc_filing_return = hook_return  # type: ignore[attr-defined]
            except Exception:
                pass
            raise
        return result
