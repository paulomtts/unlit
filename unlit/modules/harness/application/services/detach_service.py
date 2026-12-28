from collections.abc import Callable
from pathlib import Path

from unlit.modules.harness.application.logic.detach_files import board_files, report_text, run_files, single_component
from unlit.modules.harness.application.ports.detach_files import DetachFiles
from unlit.modules.harness.application.ports.detacher import Detacher
from unlit.modules.harness.application.ports.run_folders import RunFolders
from unlit.modules.harness.domain.published import Spawned


class DetachService:
    def __init__(self, folders: RunFolders, files: DetachFiles, detacher: Detacher) -> None:
        self._folders = folders
        self._files = files
        self._detacher = detacher

    def open_run_log(self, run_id: str) -> tuple[Path, Path]:
        """The run's log and report, in that order, the log opened (created when missing, content kept, mode 0600) in
        the run's folder; no report is there, an earlier one of the run removed. A run id that is not one path component
        raises `UnsafeNameError` before any folder is made; every other error raises as it is."""
        log, report = run_files(self._folders.run_folder(single_component(run_id)))
        self._files.open_log(log, exclusive=False)
        self._files.remove(report)
        return log, report

    def open_board_log(self, stem: str) -> tuple[Path, Path]:
        """The board run's log and report, in that order, the log created empty and exclusively in the boards folder;
        the report is not created. An existing log raises `FileExistsError`; every error raises as it is."""
        single_component(stem)
        log, report = board_files(self._folders.boards_folder(), stem)
        self._files.open_log(log, exclusive=True)
        return log, report

    def write_report(self, report: Path, text: str) -> Path:
        """`report`, once it holds `text` and one newline, replaced whole. Every error raises as it is."""
        self._files.replace_whole(report, report_text(text))
        return report

    def detach(self, body: Callable[[], None], log: Path) -> Spawned:
        """A child that will run `body`, its output appended to `log`; `log` is opened first (created when missing,
        content kept, mode 0600), and nothing is spawned when that fails. Every error raises as it is."""
        self._files.open_log(log, exclusive=False)
        return self._detacher.spawn(body, log)
