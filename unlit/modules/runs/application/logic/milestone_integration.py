from collections.abc import Sequence
from pathlib import Path

from unlit.modules.runs.domain.integration import CHECK_CARD_ID, INTEGRATE_STORY_ID, INTEGRATE_STORY_TITLE
from unlit.modules.runs.domain.models import Status, StoryRun, SubtaskRun
from unlit.modules.runs.domain.steps import SuiteVerdict, WalkEnd


def integrate_story(branch: str, status: Status = "started") -> StoryRun:
    """The story every integrate resolver's subtask hangs from: card `integrate`, titled `Integrate`, level 0, its tip
    `branch`, in `status`."""
    return StoryRun(card_id=INTEGRATE_STORY_ID, title=INTEGRATE_STORY_TITLE, level=0, status=status, tip_branch=branch)


def integrate_subtask(story_id: str, branch: str, base_branch: str, worktree: Path) -> SubtaskRun:
    """The `started` subtask a resolver walks for the conflicting story `story_id`: card `story_id`, on `branch`, cut from
    `base_branch`, in `worktree`."""
    return SubtaskRun(card_id=story_id, branch=branch, base_branch=base_branch, status="started", worktree_path=worktree)


def missing_story_tips_detail(branch: str, missing: Sequence[str], repo_dir: Path) -> str:
    """Why an integration whose story tips do not all exist escalates: the missing tips, in the order given, joined by
    `, `."""
    return f"cannot integrate into {branch}: story tip {', '.join(missing)} does not exist in {repo_dir}"


def integrate_resolver_detail(tip: str, branch: str, worktree: Path, end: WalkEnd) -> str:
    """Why a resolver that did not finish merging `tip` into `branch` escalated: the phase (as `repr`), the status and
    the detail, and that a person finishes the merge in `worktree`, then relaunches."""
    return (
        f"the resolver did not finish merging {tip} into {branch}: phase {end.failed_phase!r} ended {end.status}"
        f" ({end.detail}). The branch and worktree are left as they are in {worktree}; a human must finish the merge"
        " there, then relaunch."
    )


def check_subtask(branch: str, base_branch: str, worktree: Path) -> SubtaskRun:
    """The `started` subtask the fixer walks when the check of the integrated branch reports findings: card `check`, on
    `branch`, cut from `base_branch`, in `worktree`."""
    return SubtaskRun(card_id=CHECK_CARD_ID, branch=branch, base_branch=base_branch, status="started", worktree_path=worktree)


def check_broken_detail(worktree: Path, message: str) -> str:
    """Why a check of the integrated branch that could not run escalated: the worktree it was to run in and the
    checker's `message`."""
    return f"the check of the integrated branch could not run in {worktree}: {message}"


def check_repair_detail(branch: str, worktree: Path, end: WalkEnd) -> str:
    """Why a fixer that did not clear the check of `branch` escalated: the phase (as `repr`), the status and the detail
    (as `str`; a missing phase or detail is written `None`), and that a person fixes what the check reports in
    `worktree` and commits it, then resumes the run."""
    return (
        f"the fixer did not clear the check of {branch}: phase {end.failed_phase!r} ended {end.status} ({end.detail})."
        f" The branch and worktree are left as they are in {worktree}; a human must fix what the check reports there"
        " and commit the fix, then resume the run."
    )


def final_verification_failure(worktree: Path, verdict: SuiteVerdict) -> str | None:
    """`None` for a `verified` suite; a `missing` one is the verdict's detail alone; a `failed` one says the integrated
    branch failed its final verification in `worktree`, and a `stopped` one that the verification was stopped before it
    ran, each with the verdict's detail."""
    if verdict.kind == "missing":
        return verdict.detail
    if verdict.kind == "failed":
        return f"the integrated branch failed its final verification in {worktree}: {verdict.detail}"
    if verdict.kind == "stopped":
        return f"the final verification of the integrated branch in {worktree} was stopped before it ran: {verdict.detail}"
    return None
