from collections.abc import Collection, Sequence
from itertools import count
from pathlib import Path

from unlit.modules.runs.application.logic.build_history import HEADS, build_history
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.application.ports.workflow_steps import WorkflowSteps
from unlit.modules.runs.domain.build_history import BuildHistory
from unlit.modules.runs.domain.settings import DEFAULT_PLANS_DIR


class BuildReaderService:
    """What the services that judge an integration branch share: the builds of the cards as git shows them, and a free name to
    set a branch aside under. It writes nothing."""

    def __init__(self, steps: WorkflowSteps) -> None:
        self._steps = steps

    def read(
        self, repo_dir: Path, branch: str, prefix: str, *, base: str | None = None, tips: Sequence[str] = (),
    ) -> tuple[BuildHistory, dict[str, str]] | None:
        """In three git commands, the builds under `prefix` and the commits of `branch`, `tips` and every build that `base`,
        local or on `origin`, does not hold, with the commit of each ref read; `None` when git could not answer."""
        ref, bases = HEADS + branch, [] if base is None else [HEADS + base, f"refs/remotes/origin/{base}"]
        listing = self._steps.run_git(repo_dir, (
            "for-each-ref", "--sort=-committerdate", "--format=%(objectname) %(refname)",
            f"{HEADS}{prefix}/", f"refs/unlit/stale/{prefix}/", ref, f"{ref}-*", *bases,
        ))
        refs = {name: sha for sha, name in (line.split(" ", 1) for line in filter(None, (listing or "").split("\n")))}
        cards = {name: sha for name, sha in refs.items() if f"/{prefix}/task-" in name}
        wanted = [*([ref] if ref in refs else []), *tips, *dict.fromkeys(cards.values())]
        if listing is None or not wanted:
            return None if listing is None else (build_history(refs, "", "", prefix), refs)
        commits = [*wanted, "--not", *[name for name in bases if name in refs], "--"]
        plain = ("--no-show-signature", "--no-color", "--encoding=UTF-8")
        log = self._steps.run_git(repo_dir, ("log", *plain, "--format=%H %P%x09%T %at%x09%s", *commits))
        plans = self._steps.run_git(repo_dir, (
            "-c", "log.showRoot=true", "-c", "log.diffMerges=separate", "log", *plain, "--no-follow", "--no-renames", "--no-relative",
            "--full-history", "--diff-filter=A", "--name-only", "--format=%x09%H", *commits, DEFAULT_PLANS_DIR,
        ))
        return None if log is None or plans is None else (build_history(refs, log, plans, prefix), refs)

    def free_name(self, repo_dir: Path, branch: str, refs: Collection[str]) -> str:
        """The first of `<branch>-old`, `<branch>-old-2`, ... that is no branch in `refs` and has no worktree folder."""
        names = (f"{branch}-old" if n == 1 else f"{branch}-old-{n}" for n in count(1))
        return next(
            name for name in names
            if HEADS + name not in refs and self._steps.run_git(worktree_for(repo_dir, name), ("rev-parse", "--git-dir")) is None
        )
