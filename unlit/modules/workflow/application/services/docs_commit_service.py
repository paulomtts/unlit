from pathlib import Path

from unlit.modules.workflow.application.logic.docs_commit import (
    PLAN_SUBJECT_TEMPLATE,
    SPEC_SUBJECT_TEMPLATE,
    SUBJECT_TEMPLATE,
    TRAILER_PREFIX,
    branch_carries,
    discarded_paths,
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
    """Commits a task's documents in its worktree, the spec and the plan or either alone, tagged with one document's
    hash."""

    def __init__(self, git: GitPort, files: Files, backfill: DocsBackfillService) -> None:
        self._git = git
        self._files = files
        self._backfill = backfill

    def commit_documents(
        self, card_details: object, spec_path: object, plan_path: object, worktree: object, base_branch: object,
        plan_check: object = None,
    ) -> dict[str, object]:
        """Commit the spec and the plan at `spec_path` and `plan_path`, relative to `worktree`, under the subject
        `docs: add spec and plan for <title>` and the trailer `Plan-Hash: <hash>`, `<hash>` being the plan file's hash.

        Returns `plan_hash` (the hash of the plan's bytes on disk), `backfilled` (the pre-rewrite shas of the commits of
        the task branch that gained the trailer, oldest first) and `documents_committed`: `False` when git ignores both
        documents, which are then hashed but never added or committed; `True` when they are committed, or already
        committed under a commit carrying this hash. A fourth key, `preserved_ref`, is present only when a branch whose
        commits all belong to an older plan was preserved under that ref and recreated at its base. Only the two
        documents and the deletions below are committed; anything else in the index stays staged.

        `plan_check` is the answer of the `plan_check` step. The paths `discarded_paths(plan_check)` gives that are
        neither document are the candidates: their deletion does not make the worktree dirty for the retirement of a
        stale branch; each one git still tracks is staged as deleted and committed in the one documents commit, and
        each one git does not track is skipped. A discarded path equal to a document is committed as that document.
        When git ignores both documents no candidate is looked at. With no candidates the git commands are those of a
        call without `plan_check`.

        A bad argument, a worktree that is no existing absolute folder, a document outside the worktree or missing, then
        a `discarded` that `discarded_paths` refuses, is a `ValueError` before any git command and before any file is
        read; a plan that cannot be read raises its `OSError` before any git command. `PartlyIgnoredDocumentsError` when
        git ignores exactly one document, before anything is written; `SharedStaleBranchError` when a branch of an
        older plan holds another branch's commits, before anything is reset or committed; `UntaggedDocumentsError` when
        tracked documents and deletions have nothing to commit and no commit on the branch carries the hash. Any other
        `GitError` propagates as it is."""
        return self._commit(
            card_details, (("spec_path", spec_path), ("plan_path", plan_path)), "plan_path", worktree, base_branch,
            SUBJECT_TEMPLATE, "commit_documents", plan_check,
        )

    def commit_plan(self, card_details: object, plan_path: object, worktree: object, base_branch: object) -> dict[str, object]:
        """Commit the plan alone at `plan_path`, relative to `worktree`, under the subject `docs: add plan for <title>`
        and the trailer `Plan-Hash: <hash>`, `<hash>` being the plan file's hash; no spec is read or committed.

        Returns what `commit_documents` returns, for the one document: `plan_hash` (the plan's hash), `backfilled`,
        `documents_committed` (`False` when git ignores the plan, which is then hashed but never added or committed) and
        `preserved_ref` only when a branch of an older hash was retired. Its refusals are those of `commit_documents`, in
        its order, every `ValueError` starting `docs_commit.commit_plan`; there is no partly-ignored case, and
        `UntaggedDocumentsError` carries `spec_path` `None`."""
        return self._commit(
            card_details, (("plan_path", plan_path),), "plan_path", worktree, base_branch, PLAN_SUBJECT_TEMPLATE, "commit_plan",
        )

    def commit_spec(self, card_details: object, spec_path: object, worktree: object, base_branch: object) -> dict[str, object]:
        """Commit the spec alone at `spec_path`, relative to `worktree`, under the subject `docs: add spec for <title>`
        and the trailer `Plan-Hash: <hash>`, `<hash>` being the spec file's hash; no plan is read or committed.

        Returns what `commit_documents` returns, for the one document: `plan_hash` (the spec's hash: what is stamped by
        the backfill and compared when a branch is retired), `backfilled`, `documents_committed` (`False` when git
        ignores the spec, which is then hashed but never added or committed) and `preserved_ref` only when a branch of
        an older hash was retired. Its refusals are those of `commit_documents`, in its order, every `ValueError`
        starting `docs_commit.commit_spec`; there is no partly-ignored case, and `UntaggedDocumentsError` carries
        `plan_path` `None`."""
        return self._commit(
            card_details, (("spec_path", spec_path),), "spec_path", worktree, base_branch, SPEC_SUBJECT_TEMPLATE, "commit_spec",
        )

    def _commit(
        self,
        card_details: object,
        documents: tuple[tuple[str, object], ...],
        hashed: str,
        worktree: object,
        base_branch: object,
        template: str,
        step: str,
        plan_check: object = None,
    ) -> dict[str, object]:
        root = required_worktree(worktree, step=step)
        if not self._files.is_folder(Path(root)):
            raise not_a_worktree(worktree, step=step)
        relative = {field: required_relative_path(path, field, step=step) for field, path in documents}
        title = required_title(card_details, step=step)
        base = required_base_branch(base_branch, step=step)

        real_root = self._files.real_path(Path(root))
        located: dict[str, Path] = {}
        for field, path in relative.items():
            candidate = Path(root) / path
            located[field] = required_inside(root, candidate, real_root, self._files.real_path(candidate), field, step=step)
        for field, path in located.items():
            if not self._files.is_file(path):
                raise missing_document(field, path, step=step)

        paths = tuple(relative.values())
        candidates = tuple(path for path in discarded_paths(plan_check, step=step) if path not in paths)

        digest = plan_hash(self._files.read_bytes(located[hashed]))
        flags = [(path, self._ignored(root, path)) for path in paths]
        ignored = [path for path, flag in flags if flag]
        tracked = [path for path, flag in flags if not flag]
        if ignored and tracked:
            raise PartlyIgnoredDocumentsError(ignored=ignored[0], tracked=tracked[0])
        preserved = self._backfill.retire_stale_branch(root, base, digest, (*paths, *candidates))
        backfilled = self._backfill.backfill(root, base, digest)
        kept: dict[str, object] = {} if preserved is None else {"preserved_ref": preserved}
        if not tracked:
            return {"plan_hash": digest, "backfilled": backfilled, "documents_committed": False, **kept}

        staging = (*paths, *(path for path in candidates if self._tracked(root, path)))
        self._git.run(["-C", root, "add", "--", *staging])
        staged = self._git.run(["-C", root, "diff", "--cached", "--name-only", "--", *staging])
        if staged.strip() == "":
            if branch_carries(self._log(root), digest):
                return {"plan_hash": digest, "backfilled": backfilled, "documents_committed": True, **kept}
            raise UntaggedDocumentsError(
                plan_hash=digest, spec_path=relative.get("spec_path"), plan_path=relative.get("plan_path"),
            )
        self._git.run([
            "-C", root, "commit", "-m", template.format(title=title), "-m", f"{TRAILER_PREFIX}{digest}", "--", *staging,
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

    def _tracked(self, root: str, path: str) -> bool:
        return self._git.run(["-C", root, "ls-files", "--", path]).strip() != ""

    def _log(self, root: str) -> str:
        try:
            return self._git.run(["-C", root, "log", "--format=%B"])
        except GitError:
            return ""
