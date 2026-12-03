"""tidy-context for Hermes: token saving. When a chat grows long it gives one tip to compact it on purpose
(/compress <focus>); /tidy-context switches lists Hermes' own saving switches. An optional handover file is
offered only when the topic changes; it is a safeguard, not a saving.

register(ctx) wires three hooks (pre_llm_call, post_api_request, post_compaction), one tool
(tidy_context_finish, optional handover) and one slash command (/tidy-context). The plugin never sends anything anywhere.
"""

from __future__ import annotations

import logging

from .adapter import COMMAND, TOOL_NAME, TOOL_SCHEMA, TOOLSET, HermesAdapter
from .tidy_context_core.version import BUILD, __version__

logger = logging.getLogger(__name__)

__all__ = ["register", "__version__", "BUILD"]


def register(ctx) -> None:
    adapter = HermesAdapter(ctx)
    ctx.register_hook("pre_llm_call", adapter.on_pre_llm_call)
    ctx.register_hook("post_api_request", adapter.on_post_api_request)
    ctx.register_hook("post_compaction", adapter.on_post_compaction)
    ctx.register_tool(
        name=TOOL_NAME,
        toolset=TOOLSET,
        schema=TOOL_SCHEMA,
        handler=adapter.handle_finish,
        check_fn=adapter.is_available,
        description=TOOL_SCHEMA["description"],
    )
    try:
        ctx.register_command(
            COMMAND, adapter.handle_command,
            description="tidy-context: status, Hermes saving switches, newest handover file",
            args_hint="[status|latest|switches]",
        )
    except Exception as exc:  # an older Hermes without plugin commands: hooks and tool still work
        adapter.log("command_unsupported", reason=repr(exc))
    adapter.log("loaded", build=BUILD, mode=adapter.settings().mode)
    logger.info("%s loaded (mode=%s)", BUILD, adapter.settings().mode)
