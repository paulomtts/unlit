from collections.abc import Mapping
from pathlib import Path


class FakeWorkflowSteps:
    """`WorkflowSteps` answering git from a script keyed by `argv`.

    A `str` or `None` answer is returned on every call with that `argv`, whatever the `repo`. An unscripted `argv`
    raises `LookupError`, a bug of the test and never a git failure. `calls` holds every `(repo, argv)` in order, an
    unscripted one included.
    """

    def __init__(self, answers: Mapping[tuple[str, ...], str | None] | None = None) -> None:
        self.answers: dict[tuple[str, ...], str | None] = dict(answers or {})
        self.calls: list[tuple[Path, tuple[str, ...]]] = []

    def run_git(self, repo: Path, argv: tuple[str, ...]) -> str | None:
        self.calls.append((repo, argv))
        if argv not in self.answers:
            raise LookupError(f"no git answer scripted for {argv!r}")
        return self.answers[argv]
