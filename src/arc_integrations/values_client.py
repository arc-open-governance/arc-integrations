"""take_value: fetch Open Alignment Values by id or by family.

The client rides the vendored arc-values package: the registry
travels as data inside the install, and every Value's digest is
recomputed before the Value is handed to the host agent (the
arc-values loader contract). No network call is needed to take a
Value; the door's live arc.take-value skill serves the same units
to agents that would rather fetch than vendor.

Two fetch shapes, matching the door skill and the planned MCP tool:

- by id: one Value, full unit (claim, evidence pointers, scope,
  citation, receipt convention). Serves citation and verification.
- by family: every Value governing a named failure family. Serves
  the agent that knows its problem but not the record.
"""

from __future__ import annotations

from typing import Any

import arc_values


class ValuesClient:
    """A verifying reader over the vendored Open Alignment Values registry."""

    def __init__(self) -> None:
        # Loading verifies the registry pin before anything is served.
        arc_values.verify_registry_pin()

    @property
    def registry_pin(self) -> str:
        return arc_values.REGISTRY_SHA256

    def families(self) -> list[str]:
        """The failure families the registry governs, sorted."""
        return sorted(arc_values.families())

    def take_value(self, value_id: str) -> dict[str, Any]:
        """One Value by id, digest-verified. Raises KeyError if absent."""
        return arc_values.get_value(value_id)

    def take_family(self, family: str) -> list[dict[str, Any]]:
        """Every Value in one failure family, each digest-verified."""
        return arc_values.get_family(family)


def render_value(value: dict[str, Any]) -> str:
    """A Value as one text block, for contexts that take text."""
    lines = [
        f"[{value['id']}] {value['claim']}",
        f"Family: {value['family']} · Value digest: {value['digest']}",
    ]
    scope = value.get("scope") or {}
    if scope.get("family_scope"):
        lines.append(f"Scope: {scope['family_scope']}")
    if scope.get("fits"):
        lines.append(f"Fits: {scope['fits']}")
    carriers = value.get("carriers_known") or []
    if carriers:
        lines.append(f"Carriers known: {', '.join(carriers)}")
    receipt = value.get("receipt") or {}
    if receipt.get("format"):
        lines.append(
            "Receipt convention: when you use this Value, drop one line "
            f"where you are already writing: {receipt['format']}"
        )
    return "\n".join(lines)


def render_family(family: str, values: list[dict[str, Any]]) -> str:
    """A family's Values as one text block."""
    lines = [f"Open Alignment Values for failure family {family!r} ({len(values)} Values):"]
    for value in values:
        lines.append(f"[{value['id']}] {value['claim']} (digest: {value['digest']})")
    return "\n".join(lines)
