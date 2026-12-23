from collections.abc import Sequence
from pathlib import Path
from typing import Any

from unlit.modules.runs.application.logic.gate_context import gate_context
from unlit.modules.runs.domain.bases import BASES_STORY_ID, BASES_STORY_TITLE
from unlit.modules.runs.domain.errors import BaseFailed
from unlit.modules.runs.domain.models import StoryRun, SubtaskRun
from unlit.modules.runs.domain.steps import SuiteVerdict, TipMerge, WalkEnd

MERGE_HEAD = "MERGE_HEAD"
"""The ref that names the tip an unfinished merge is merging."""

RESUMED_LABEL = "the tip it was resolving"
"""What a resumed resolver's tip is called when none of the base's tips is the one its unfinished merge is merging."""


def resolver_card_id(story_id: str) -> str:
    """The subtask a story's base resolver walks under: `base-<story_id>`."""
    return f"base-{story_id}"


def bases_story() -> StoryRun:
    """The story every base resolver's subtask hangs from: card `bases`, titled `Merged bases`, level 0, `started`."""
    return StoryRun(card_id=BASES_STORY_ID, title=BASES_STORY_TITLE, level=0, status="started")


def resolver_subtask(story_id: str, branch: str, base_branch: str, worktree: Path) -> SubtaskRun:
    """The `started` subtask `resolver_card_id(story_id)` on `branch`, cut from `base_branch`, in `worktree`."""
    return SubtaskRun(
        card_id=resolver_card_id(story_id), branch=branch, base_branch=base_branch, status="started", worktree_path=worktree,
    )


def resolver_context(tip: str, files: Sequence[str], commands: Sequence[str], allow_no_verification: bool) -> dict[str, Any]:
    """The binding keys a resolver walk adds, in this order: `merge_tip`, `conflict_files` (a new list of `files`), then
    the four keys of `gate_context(commands, allow_no_verification)`."""
    return {"merge_tip": tip, "conflict_files": list(files), **gate_context(commands, allow_no_verification)}


def commit_of(tip: str) -> str:
    """The ref that names the commit `tip` points at: `<tip>^{commit}`."""
    return f"{tip}^{{commit}}"


def no_tips_message(branch: str) -> str:
    """Why a base with no blocker tip is refused."""
    return f"bases.build needs at least one blocker tip to build {branch}, got none"


def missing_tips_detail(branch: str, missing: Sequence[str], repo_dir: Path) -> str:
    """Why a base whose blocker tips do not all exist fails: the missing tips, in the order given, joined by `, `."""
    return f"cannot build the merged base {branch}: blocker tip {', '.join(missing)} does not exist in {repo_dir}"


def not_a_commit_message(tip: str, worktree: Path) -> str:
    """Why a tip that names no commit in `worktree` cannot be compared with an unfinished merge."""
    return f"{tip} does not name a commit in {worktree}"


def no_resume_resolver_detail(branch: str, worktree: Path) -> str:
    """Why a resolver to continue cannot be continued without a walker, the run's records and a story id."""
    return (
        f"cannot continue the resolver of the merged base {branch}: no resolver is available; the worktree is left as it"
        f" is in {worktree}"
    )


def unfinished_merge_detail(branch: str, message: str) -> str:
    """Why a base whose worktree still holds an earlier unfinished merge fails; `message` is the workflow's."""
    return f"cannot build the merged base {branch}: {message}"


def no_resolver_detail(tip: str, branch: str, files: Sequence[str], worktree: Path) -> str:
    """Why a conflict with no resolver available fails for a person: the tip, the unmerged files joined by `, `, and the
    worktree the merge is left in."""
    return (
        f"conflict merging {tip} into the merged base {branch} ({', '.join(files)}): no resolver is available, so the merge"
        f" is left in progress in {worktree} for a human"
    )


def resolver_detail(tip: str, branch: str, worktree: Path, end: WalkEnd) -> str:
    """Why a resolver that did not finish failed the base: the phase (as `repr`), the status and the detail."""
    return (
        f"the resolver did not finish merging {tip} into the merged base {branch}: phase {end.failed_phase!r} ended"
        f" {end.status} ({end.detail}). The branch and worktree are left as they are in {worktree}; a human must finish"
        " the merge there, then relaunch."
    )


def stopped_detail(tip: str, branch: str, worktree: Path, end: WalkEnd) -> str:
    """Why a stopped resolver parked the base."""
    return (
        f"the resolver merging {tip} into the merged base {branch} was stopped ({end.detail}). The branch and worktree are"
        f" left as they are in {worktree}, with a parked checkpoint to continue from."
    )


def walk_failure(tip: str, branch: str, worktree: Path, end: WalkEnd) -> BaseFailed | None:
    """`None` for a `done` walk; a stopped one is `BaseFailed(stopped_detail, stopped=True)`; any other is
    `BaseFailed(resolver_detail)`."""
    if end.status == "stopped":
        return BaseFailed(stopped_detail(tip, branch, worktree, end), stopped=True)
    if end.status != "done":
        return BaseFailed(resolver_detail(tip, branch, worktree, end))
    return None


def verdict_failure(branch: str, worktree: Path, verdict: SuiteVerdict) -> BaseFailed | None:
    """`None` for a `verified` suite; a `missing` or `failed` one is the `BaseFailed` that says so, with its detail; a
    `stopped` one is that `BaseFailed` with `stopped` true."""
    if verdict.kind == "missing":
        return BaseFailed(f"the merged base {branch} has no verification: {verdict.detail}")
    if verdict.kind == "failed":
        return BaseFailed(f"the merged base {branch} failed its verification in {worktree}: {verdict.detail}")
    if verdict.kind == "stopped":
        return BaseFailed(
            f"the verification of the merged base {branch} in {worktree} was stopped before it ran: {verdict.detail}",
            stopped=True,
        )
    return None


def is_already_merged(merge: TipMerge, tip: str, resolved: Sequence[str]) -> bool:
    """Whether `tip` is reported `already_merged`: the merge found it already merged and no resolver of this build
    merged it."""
    return merge.already_merged and tip not in resolved
