from collections.abc import Mapping
from pathlib import Path

from unlit.modules.runs.domain.models import CheckConfig
from unlit.modules.runs.domain.steps import CheckVerdict, SuiteVerdict, TipMerge

_DIGESTED = ("task", "integrate")

CLEAN_CHECK = CheckVerdict("clean", {"clean": True, "count": 0, "findings": [], "detail": "", "protected": {}})
"""A `clean` verdict as the port gives one: with the check's report, which has no finding and an empty fingerprint."""


class FakeWorkflowSteps:
    """`WorkflowSteps` answering from scripts.

    `run_git` answers git from `answers`, keyed by `argv`: a `str` or `None` answer is returned on every call with that
    `argv`, whatever the `repo`, and `calls` holds every `(repo, argv)` in order, an unscripted one included. Every
    other method first appends its call to `journal` (the list given, kept as that very object, else a new list) as a
    tuple led by the method's name and followed by its arguments in order, then answers: `ref_exists` from `refs` and
    `resolve_ref` from `resolved`, each keyed by the ref (a ref absent from `refs` that has a scripted merge exists);
    `merge_tip` from `merges`, keyed by the tip; `ensure_worktree` with `None`, or by raising `ensured` when it is set;
    `verify_suite` with `verdict`; `check` with `checked` (`CLEAN_CHECK` unless given); `refresh_repository` with
    `refreshed`; `set_card_status` by raising `status_failures[card_id]` when the card has one, else with `None`;
    `workflow_digests` with the digests of `digests` the port names for its `max_fixes`, in this order: `task`,
    `integrate`, then `repair` when `max_fixes` is not `None`. A scripted exception is raised instead of answered. An
    unscripted `argv`, ref, tip, `digests` or digest of a name the port answers raises `LookupError`, a bug of the test
    and never a git failure or a refusal, except that with `no_other_refs` an unscripted ref is answered as absent.
    """

    def __init__(
        self,
        answers: Mapping[tuple[str, ...], str | None] | None = None,
        *,
        refs: Mapping[str, bool | Exception] | None = None,
        resolved: Mapping[str, str | None | Exception] | None = None,
        ensured: BaseException | None = None,
        merges: Mapping[str, TipMerge | Exception] | None = None,
        verdict: SuiteVerdict | Exception = SuiteVerdict("verified"),
        checked: CheckVerdict | Exception = CLEAN_CHECK,
        refreshed: bool | Exception = False,
        status_failures: Mapping[str, Exception] | None = None,
        digests: Mapping[str, str] | Exception | None = None,
        journal: list[tuple] | None = None,
        no_other_refs: bool = False,
    ) -> None:
        self.answers: dict[tuple[str, ...], str | None] = dict(answers or {})
        self.calls: list[tuple[Path, tuple[str, ...]]] = []
        self.refs: dict[str, bool | Exception] = dict(refs or {})
        self.resolved: dict[str, str | None | Exception] = dict(resolved or {})
        self.ensured = ensured
        self.merges: dict[str, TipMerge | Exception] = dict(merges or {})
        self.verdict = verdict
        self.checked = checked
        self.refreshed = refreshed
        self.status_failures: dict[str, Exception] = dict(status_failures or {})
        self.digests = digests
        self.journal: list[tuple] = journal if journal is not None else []
        self.no_other_refs = no_other_refs

    def run_git(self, repo: Path, argv: tuple[str, ...]) -> str | None:
        self.calls.append((repo, argv))
        if argv not in self.answers:
            raise LookupError(f"no git answer scripted for {argv!r}")
        return self.answers[argv]

    def ref_exists(self, repo: Path, ref: str) -> bool:
        self.journal.append(("ref_exists", repo, ref))
        if ref not in self.refs:
            if ref in self.merges:
                return True
            if self.no_other_refs:
                return False
            raise LookupError(f"no ref answer scripted for {ref!r}")
        return _answer(self.refs[ref])

    def resolve_ref(self, repo: Path, ref: str) -> str | None:
        self.journal.append(("resolve_ref", repo, ref))
        if ref not in self.resolved:
            raise LookupError(f"no resolved ref scripted for {ref!r}")
        return _answer(self.resolved[ref])

    def ensure_worktree(self, branch: str, base: str, worktree: Path, repo_dir: Path) -> None:
        self.journal.append(("ensure_worktree", branch, base, worktree, repo_dir))
        if self.ensured is not None:
            raise self.ensured

    def merge_tip(self, repo_dir: Path, worktree: Path, integration_branch: str, base_branch: str, tip: str) -> TipMerge:
        self.journal.append(("merge_tip", repo_dir, worktree, integration_branch, base_branch, tip))
        if tip not in self.merges:
            raise LookupError(f"no merge scripted for {tip!r}")
        return _answer(self.merges[tip])

    def verify_suite(self, worktree: Path, commands: tuple[str, ...], allow_no_verification: bool) -> SuiteVerdict:
        self.journal.append(("verify_suite", worktree, commands, allow_no_verification))
        return _answer(self.verdict)

    def check(self, worktree: Path, checks: CheckConfig) -> CheckVerdict:
        self.journal.append(("check", worktree, checks))
        return _answer(self.checked)

    def refresh_repository(self, repo: Path) -> bool:
        self.journal.append(("refresh_repository", repo))
        return _answer(self.refreshed)

    def set_card_status(self, repo: Path, card_id: str, status: str) -> None:
        self.journal.append(("set_card_status", repo, card_id, status))
        if card_id in self.status_failures:
            raise self.status_failures[card_id]

    def workflow_digests(self, max_fixes: int | None, task_edits: Mapping[str, object] | None) -> Mapping[str, str]:
        self.journal.append(("workflow_digests", max_fixes, task_edits))
        if self.digests is None:
            raise LookupError("no digests scripted")
        scripted = _answer(self.digests)
        names = _DIGESTED if max_fixes is None else (*_DIGESTED, "repair")
        missing = [name for name in names if name not in scripted]
        if missing:
            raise LookupError(f"no digest scripted for {', '.join(missing)}")
        return {name: scripted[name] for name in names}


def _answer[T](answer: T | Exception) -> T:
    if isinstance(answer, Exception):
        raise answer
    return answer
