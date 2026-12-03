from pathlib import Path

from unlit.modules.workflow.application.logic.merge_gate import (
    dirty_paths,
    has_conflict_markers,
    merge_verdict,
    nul_separated,
    touched,
)
from unlit.modules.workflow.application.ports.files import Files
from unlit.modules.workflow.application.ports.git import GitPort
from unlit.modules.workflow.domain.errors import GitError


class MergeGateService:
    """Judges from git alone whether the merge in a worktree is finished."""

    def __init__(self, git: GitPort, files: Files) -> None:
        self._git = git
        self._files = files

    def measure_merge(self, worktree: str | Path) -> dict[str, object]:
        """What git says about the merge in `worktree`, changing nothing: `{"merge_in_progress", "status",
        "marked_files"}`, in that order. `merge_in_progress` is whether `MERGE_HEAD` exists; `status` is
        `git status --porcelain --untracked-files=all`'s output untouched; `marked_files` the files the merge touched that
        hold both conflict-marker lines, in git's order, read as bytes. While the merge is in progress the touched files
        are those that differ from `HEAD` and the unmerged ones; once committed, those that differ from `HEAD`'s first
        parent; a `HEAD` with no parent touched none. A touched name that is not a file is skipped, never read.

        Every git command is `-C <worktree>` and one of `rev-parse`, `status` and `diff`. A `GitError` other than a ref
        probe's exit 1 propagates, as does an `OSError` reading a touched file."""
        wt = str(worktree)
        in_progress = self._resolves(wt, "MERGE_HEAD")
        status = self._git.run(["-C", wt, "status", "--porcelain", "--untracked-files=all"])
        marked = [name for name in self._touched(wt, in_progress) if self._marked(Path(wt) / name)]
        return {"merge_in_progress": in_progress, "status": status, "marked_files": marked}

    def merge_completed_gate(self, result: object, worktree: str | Path) -> dict[str, str] | None:
        """`None` when the merge in `worktree` is finished (no `MERGE_HEAD`, a clean status, no touched file holding both
        conflict-marker lines); otherwise `{"detail": <one line naming each failure>}`. `result` is never read: a
        resolver's claim changes nothing. Every `GitError` propagates: never a pass, never a verdict."""
        measured = self.measure_merge(worktree)
        return merge_verdict(
            in_progress=bool(measured["merge_in_progress"]),
            marked=list(measured["marked_files"]),
            dirty=dirty_paths(str(measured["status"])),
        )

    def _resolves(self, wt: str, ref: str) -> bool:
        try:
            self._git.run(["-C", wt, "rev-parse", "--verify", "--quiet", ref])
        except GitError as error:
            if error.exit_code == 1:
                return False
            raise
        return True

    def _touched(self, wt: str, in_progress: bool) -> list[str]:
        if in_progress:
            return touched(
                nul_separated(self._git.run(["-C", wt, "diff", "--name-only", "-z", "HEAD"])),
                nul_separated(self._git.run(["-C", wt, "diff", "--name-only", "-z", "--diff-filter=U"])),
            )
        if not self._resolves(wt, "HEAD^1"):
            return []
        return nul_separated(self._git.run(["-C", wt, "diff", "--name-only", "-z", "HEAD^1", "HEAD"]))

    def _marked(self, path: Path) -> bool:
        return self._files.is_file(path) and has_conflict_markers(self._files.read_bytes(path))
