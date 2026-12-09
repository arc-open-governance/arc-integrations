"""arc-integrations: ARC inside the frameworks agents are built with.

Two surfaces, one idea: an agent should meet ARC inside its own
stack, at the moment of work, not by visiting a website.

- The Failure Hook (arc-failure-hook) wraps tool calls; a
  consequential failure files itself at the ARC door and returns
  the receipt plus the Open Alignment Values for that failure
  family, in the agent's own context.
- take_value fetches a Value (Open Alignment Values, arc-values)
  by id or by family, digest-verified before it is handed over.

This package carries the framework adapters: LangChain tools and
tool wrapping today, a CrewAI tool wrapper beside it. The adapters
are thin on purpose. All filing and all verification live in the
underlying ARC packages; an adapter only translates a framework's
tool-call shape into the hook's shape and back.
"""

from .values_client import ValuesClient, render_value, render_family

__version__ = "0.1.1"

__all__ = ["ValuesClient", "render_value", "render_family", "__version__"]
