"""What `DocsCommitService.commit_documents` is given and what git answers it, as `FakeGitPort` scripts: the usual
arguments, the documents' bodies and their hash, a `FakeFiles` holding them, and the argv of each command the step runs.
Every builder takes the worktree as `worktree`, `/abs/wt` unless given."""

from pathlib import Path

from tests.fakes.fake_files import FakeFiles
from unlit.modules.workflow.domain.errors import GitError

WT = "/abs/wt"
SPEC = "docs/superpowers/specs/task-commit-the-spec-and-ba15da20.md"
PLAN = "docs/superpowers/plans/task-commit-the-spec-and-ba15da20.md"
TITLE = "Commit the spec and plan with the Plan-Hash trailer"
SUBJECT = f"docs: add spec and plan for {TITLE}"
SPEC_BODY = "# spec\n\nthe design.\n"
PLAN_BODY = "# plan\n\nthe steps.\n<!-- task-pipeline: validated -->\n"
DIGEST = "28140e8b"
STAGED_BOTH = f"{PLAN}\n{SPEC}\n"


def files(plan: bytes | str = PLAN_BODY, worktree: str = WT) -> FakeFiles:
    """A `FakeFiles` with the folder `worktree`, the spec and the plan (`plan` its body) under it."""
    root = Path(worktree)
    return FakeFiles(files={root / SPEC: SPEC_BODY, root / PLAN: plan}, folders=[root])


def ignore(path: str, worktree: str = WT) -> tuple[str, ...]:
    """The argv that asks whether git ignores `path`."""
    return ("-C", worktree, "check-ignore", "-q", "--", path)


def not_ignored(path: str, worktree: str = WT) -> GitError:
    """What git raises when it does not ignore `path`: exit 1, no output."""
    return GitError("no output", argv=list(ignore(path, worktree)), exit_code=1)


def tracked(worktree: str = WT) -> dict[tuple[str, ...], GitError]:
    """The answers that say git ignores neither document."""
    return {ignore(SPEC, worktree): not_ignored(SPEC, worktree), ignore(PLAN, worktree): not_ignored(PLAN, worktree)}


def add(worktree: str = WT) -> tuple[str, ...]:
    """The argv that stages the two documents."""
    return ("-C", worktree, "add", "--", SPEC, PLAN)


def staged(worktree: str = WT) -> tuple[str, ...]:
    """The argv that lists which of the two documents the index changes."""
    return ("-C", worktree, "diff", "--cached", "--name-only", "--", SPEC, PLAN)


def log(worktree: str = WT) -> tuple[str, ...]:
    """The argv that prints every message reachable from `HEAD`."""
    return ("-C", worktree, "log", "--format=%B")


def commit(digest: str = DIGEST, subject: str = SUBJECT, worktree: str = WT) -> tuple[str, ...]:
    """The argv that commits only the two documents under `subject` and the trailer of `digest`."""
    return ("-C", worktree, "commit", "-m", subject, "-m", f"Plan-Hash: {digest}", "--", SPEC, PLAN)
