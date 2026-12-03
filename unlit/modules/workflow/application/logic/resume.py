"""The refusal of the context keys a walk's caller may not supply, and the texts of a resume's checks."""

from collections.abc import Mapping
from pathlib import Path

from unlit.modules.workflow.domain.checkpoint import SavedCheckpoint
from unlit.modules.workflow.domain.errors import EngineError
from unlit.modules.workflow.domain.gate_verdict import RESERVED_CONTEXT_KEYS


def reserved_keys_error(extra: Mapping[str, object]) -> EngineError | None:
    """The `EngineError` refusing the keys of `extra` that are `RESERVED_CONTEXT_KEYS`, or `None` when it holds none.

    Its text is `extra_context supplies <keys>, which the engine owns (reserved: <all>)`: `<keys>` the offending keys,
    sorted, each `repr`'d, joined by `", "`; `<all>` every reserved key in its declared order, joined by `", "`. It names
    no phase. Never raises.
    """
    reserved = sorted(set(extra) & set(RESERVED_CONTEXT_KEYS))
    if not reserved:
        return None
    return EngineError(
        f"extra_context supplies {', '.join(repr(key) for key in reserved)}, which the engine owns "
        f"(reserved: {', '.join(RESERVED_CONTEXT_KEYS)})"
    )


def mismatch_message(saved: SavedCheckpoint, workflow_name: str, digest: str) -> str:
    """The text refusing to resume `saved` under the workflow `workflow_name` whose digest is `digest`."""
    return (
        f"checkpoint {saved.card_id}#{saved.seq} was saved under digest {saved.checkpoint.digest}, "
        f"but workflow {workflow_name!r} has digest {digest}"
    )


def checkpoint_label(saved: SavedCheckpoint) -> str:
    """How a resume's warnings name `saved`: `checkpoint #<seq> of run <run_id>`."""
    return f"checkpoint #{saved.seq} of run {saved.run_id}"


def worktree_readded(label: str, path: Path, branch: str, phase: str | None) -> str:
    """The warning that the missing worktree `path` was added again for `branch` and the resume goes on at `phase`, or
    that nothing is left to run when `phase` is `None`."""
    ending = "nothing is left to run" if phase is None else f"resuming at '{phase}'"
    return f"{label}: worktree {path} was missing and was added again for branch '{branch}'; {ending}"


def worktree_branch_gone(label: str, path: Path, branch: str) -> str:
    """The warning that the resume was declined: the worktree `path` is missing and `branch` is gone."""
    return (
        f"{label} was not resumed (worktree {path} is missing and branch '{branch}' no longer exists); "
        "starting from the first phase"
    )


def worktree_unrecoverable(label: str, path: Path, error: Exception) -> str:
    """The warning that the resume was declined: the worktree `path` is missing and adding it again raised `error`,
    named as `<class>: <text>`."""
    return (
        f"{label} was not resumed (worktree {path} is missing and could not be added again: "
        f"{type(error).__name__}: {error}); starting from the first phase"
    )
