from collections.abc import Callable, Collection, Mapping
from pathlib import Path

from unlit.modules.runs.domain.detach import Child, RunFiles
from unlit.modules.runs.domain.errors import BoardLogExistsError


class FakeRunDetacher:
    """`RunDetacher` in memory: each call appends its entry to `journal`, the list given, kept as that very object, else
    a new list, then raises `refusals[<its method name>]` when there is one.

    `open_run_log(run_id)` appends `("open_run_log", run_id)` and answers `RunFiles(folder / "runs" / run_id /
    "run.log", folder / "runs" / run_id / "report.json")`. `open_board_log(stem)` appends `("open_board_log", stem)`;
    a stem in `taken` raises `BoardLogExistsError(folder / "boards" / f"{stem}.log")`, else it answers
    `RunFiles(folder / "boards" / f"{stem}.log", folder / "boards" / f"{stem}.report.json")`.
    `write_report(report, text)` appends `("write_report", report, text)` and keeps `reports[report] = text`.
    `detach(body, log)` appends `("detach", log)`, keeps `body` in `bodies`, and answers `Child(pid, go, abort)` whose
    `go` appends `("go", pid)` and `abort` `("abort", pid)`. No body ever runs unless a test calls it.
    """

    def __init__(
        self,
        journal: list[tuple] | None = None,
        *,
        folder: Path = Path("/data"),
        pid: int = 4242,
        taken: Collection[str] = (),
        refusals: Mapping[str, Exception] | None = None,
    ) -> None:
        self.journal: list[tuple] = journal if journal is not None else []
        self.folder = folder
        self.pid = pid
        self.taken: set[str] = set(taken)
        self.refusals: dict[str, Exception] = dict(refusals or {})
        self.reports: dict[Path, str] = {}
        self.bodies: list[Callable[[], None]] = []

    def open_run_log(self, run_id: str) -> RunFiles:
        self.journal.append(("open_run_log", run_id))
        self._refuse("open_run_log")
        folder = self.folder / "runs" / run_id
        return RunFiles(folder / "run.log", folder / "report.json")

    def open_board_log(self, stem: str) -> RunFiles:
        self.journal.append(("open_board_log", stem))
        self._refuse("open_board_log")
        boards = self.folder / "boards"
        if stem in self.taken:
            raise BoardLogExistsError(boards / f"{stem}.log")
        return RunFiles(boards / f"{stem}.log", boards / f"{stem}.report.json")

    def write_report(self, report: Path, text: str) -> None:
        self.journal.append(("write_report", report, text))
        self._refuse("write_report")
        self.reports[report] = text

    def detach(self, body: Callable[[], None], log: Path) -> Child:
        self.journal.append(("detach", log))
        self._refuse("detach")
        self.bodies.append(body)
        return Child(self.pid, self._go, self._abort)

    def _refuse(self, method: str) -> None:
        refusal = self.refusals.get(method)
        if refusal is not None:
            raise refusal

    def _go(self) -> None:
        self.journal.append(("go", self.pid))

    def _abort(self) -> None:
        self.journal.append(("abort", self.pid))
