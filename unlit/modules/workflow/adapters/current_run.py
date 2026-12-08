"""The running subtask's `RunDeps`, reachable by the compiled tools and the checkpoint hooks."""

from contextvars import ContextVar

from unlit.modules.workflow.domain.run_state import RunDeps

current_run: ContextVar[RunDeps] = ContextVar("current_run")
"""The running subtask's `RunDeps`: unset until a caller sets it, and seen by every task started after the set."""
