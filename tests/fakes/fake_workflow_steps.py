from collections.abc import Mapping
from pathlib import Path


class FakeWorkflowSteps:
    """`WorkflowSteps` answering from scripts.

    `run_git` answers git from `answers`, keyed by `argv`: a `str` or `None` answer is returned on every call with that
    `argv`, whatever the `repo`. An unscripted `argv` raises `LookupError`, a bug of the test and never a git failure.
    `calls` holds every `(repo, argv)` in order, an unscripted one included. Every other method first appends its call
    to `journal` (the list given, kept as that very object, else a new list) as a tuple led by the method's name and
    followed by its arguments in order, then answers: `ref_exists` from `refs`, keyed by the ref, an unscripted ref
    raising `LookupError`; `refresh_repository` with `refreshed`; `set_card_status` by raising `status_failures[card_id]`
    when the card has one, else with `None`. A scripted exception is raised instead of answered.
    """

    def __init__(
        self,
        answers: Mapping[tuple[str, ...], str | None] | None = None,
        *,
        journal: list[tuple] | None = None,
        refreshed: bool | Exception = False,
        status_failures: Mapping[str, Exception] | None = None,
        refs: Mapping[str, bool | Exception] | None = None,
    ) -> None:
        self.answers: dict[tuple[str, ...], str | None] = dict(answers or {})
        self.calls: list[tuple[Path, tuple[str, ...]]] = []
        self.journal: list[tuple] = journal if journal is not None else []
        self.refreshed = refreshed
        self.status_failures: dict[str, Exception] = dict(status_failures or {})
        self.refs: dict[str, bool | Exception] = dict(refs or {})

    def run_git(self, repo: Path, argv: tuple[str, ...]) -> str | None:
        self.calls.append((repo, argv))
        if argv not in self.answers:
            raise LookupError(f"no git answer scripted for {argv!r}")
        return self.answers[argv]

    def ref_exists(self, repo: Path, ref: str) -> bool:
        self.journal.append(("ref_exists", repo, ref))
        if ref not in self.refs:
            raise LookupError(f"no ref answer scripted for {ref!r}")
        answer = self.refs[ref]
        if isinstance(answer, Exception):
            raise answer
        return answer

    def refresh_repository(self, repo: Path) -> bool:
        self.journal.append(("refresh_repository", repo))
        if isinstance(self.refreshed, Exception):
            raise self.refreshed
        return self.refreshed

    def set_card_status(self, repo: Path, card_id: str, status: str) -> None:
        self.journal.append(("set_card_status", repo, card_id, status))
        if card_id in self.status_failures:
            raise self.status_failures[card_id]
