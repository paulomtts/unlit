from pathlib import Path

from unlit.modules.workflow.application.logic.docs_commit import (
    SUBJECT_TEMPLATE,
    TRAILER_PREFIX,
    branch_carries,
    missing_document,
    not_a_worktree,
    plan_hash,
    required_base_branch,
    required_inside,
    required_relative_path,
    required_title,
    required_worktree,
)
from unlit.modules.workflow.application.ports.files import Files
from unlit.modules.workflow.application.ports.git import GitPort
from unlit.modules.workflow.application.services.docs_backfill_service import DocsBackfillService
from unlit.modules.workflow.domain.errors import GitError, PartlyIgnoredDocumentsError, UntaggedDocumentsError


class DocsCommitService:
    """Commits a task's spec and plan in its worktree, tagged with the plan's hash."""

    def __init__(self, git: GitPort, files: Files, backfill: DocsBackfillService) -> None:
        self._git = git
        self._files = files
        self._backfill = backfill

    def commit_documents(
        self, card_details: object, spec_path: object, plan_path: object, worktree: object, base_branch: object,
    ) -> dict[str, object]:
        """Commit the spec and the plan at `spec_path` and `plan_path`, relative to `worktree`, under the subject
        `docs: add spec and plan for <title>` and the trailer `Plan-Hash: <hash>`, `<hash>` being the plan file's hash.

        Returns `plan_hash` (the hash of the plan's bytes on disk), `backfilled` (the pre-rewrite shas of the commits of
        the task branch that gained the trailer, oldest first) and `documents_committed`: `False` when git ignores both
        documents, which are then hashed but never added or committed; `True` when they are committed, or already
        committed under a commit carrying this hash. A fourth key, `preserved_ref`, is present only when a branch whose
        commits all belong to an older plan was preserved under that ref and recreated at its base. Only the two
        documents are committed; anything else in the index stays staged.

        A bad argument, a worktree that is no existing absolute folder, a document outside the worktree or missing, is a
        `ValueError` before any git command and before any file is read; a plan that cannot be read raises its `OSError`
        before any git command. `PartlyIgnoredDocumentsError` when git ignores exactly one document, before anything is
        written; `SharedStaleBranchError` when a branch of an older plan holds another branch's commits, before anything is
        reset or committed; `UntaggedDocumentsError` when tracked documents have nothing to commit and no commit on the branch
        carries the hash. Any other `GitError` propagates as it is."""
        root = required_worktree(worktree)
        if not self._files.is_folder(Path(root)):
            raise not_a_worktree(worktree)
        spec = required_relative_path(spec_path, "spec_path")
        plan = required_relative_path(plan_path, "plan_path")
        title = required_title(card_details)
        base = required_base_branch(base_branch)

        real_root = self._files.real_path(Path(root))
        documents: dict[str, Path] = {}
        for field, relative in (("spec_path", spec), ("plan_path", plan)):
            candidate = Path(root) / relative
            documents[field] = required_inside(root, candidate, real_root, self._files.real_path(candidate), field)
        for field, path in documents.items():
            if not self._files.is_file(path):
                raise missing_document(field, path)

        digest = plan_hash(self._files.read_bytes(documents["plan_path"]))
        spec_ignored = self._ignored(root, spec)
        plan_ignored = self._ignored(root, plan)
        if spec_ignored != plan_ignored:
            ignored, tracked = (spec, plan) if spec_ignored else (plan, spec)
            raise PartlyIgnoredDocumentsError(ignored=ignored, tracked=tracked)
        preserved = self._backfill.retire_stale_branch(root, base, digest, (spec, plan))
        backfilled = self._backfill.backfill(root, base, digest)
        kept: dict[str, object] = {} if preserved is None else {"preserved_ref": preserved}
        if spec_ignored:
            return {"plan_hash": digest, "backfilled": backfilled, "documents_committed": False, **kept}

        self._git.run(["-C", root, "add", "--", spec, plan])
        staged = self._git.run(["-C", root, "diff", "--cached", "--name-only", "--", spec, plan])
        if staged.strip() == "":
            if branch_carries(self._log(root), digest):
                return {"plan_hash": digest, "backfilled": backfilled, "documents_committed": True, **kept}
            raise UntaggedDocumentsError(plan_hash=digest, spec_path=spec, plan_path=plan)
        self._git.run([
            "-C", root, "commit", "-m", SUBJECT_TEMPLATE.format(title=title), "-m", f"{TRAILER_PREFIX}{digest}", "--", spec, plan,
        ])
        return {"plan_hash": digest, "backfilled": backfilled, "documents_committed": True, **kept}

    def _ignored(self, root: str, path: str) -> bool:
        try:
            self._git.run(["-C", root, "check-ignore", "-q", "--", path])
        except GitError as error:
            if error.exit_code == 1:
                return False
            raise
        return True

    def _log(self, root: str) -> str:
        try:
            return self._git.run(["-C", root, "log", "--format=%B"])
        except GitError:
            return ""
