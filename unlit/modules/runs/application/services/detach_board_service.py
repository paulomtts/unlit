from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

from unlit.kernel.time import Clock
from unlit.modules.runs.application.logic.board_stem import board_stem
from unlit.modules.runs.application.logic.report_text import error_report, ok_report
from unlit.modules.runs.application.logic.reported_errors import REPORTED_ERRORS
from unlit.modules.runs.application.logic.suite_warnings import with_trailing_warnings
from unlit.modules.runs.application.ports.run_detacher import RunDetacher
from unlit.modules.runs.application.services.board_preflight_service import BoardPreflightService
from unlit.modules.runs.application.services.board_run_service import BoardRunService
from unlit.modules.runs.domain.models import CheckConfig, Launcher
from unlit.modules.runs.domain.published import CardNode


class DetachBoardService:
    """A board run whose preflight runs here and whose engine runs in a detached child that writes the board's report.
    A board run has no run id, lease or record of its own. Reaches the files and the child through `RunDetacher`, with
    time from `Clock`. Construction does nothing."""

    def __init__(
        self, preflight: BoardPreflightService, boards: BoardRunService, detacher: RunDetacher, clock: Clock,
    ) -> None:
        self._preflight = preflight
        self._boards = boards
        self._detacher = detacher
        self._clock = clock

    def run(
        self,
        *,
        root: Path,
        base_branch: str | None,
        branch_prefix_of: Callable[[CardNode], str],
        max_concurrent: int = 1,
        commands: Sequence[str] = (),
        allow_no_verification: bool = False,
        launcher: Launcher | None = None,
        isolation_warning: str | None = None,
        harness_timeout: float | None = None,
        harness_timeouts: Mapping[str, float] | None = None,
        max_limit_wait_hours: float = 0.0,
        checks: CheckConfig | None = None,
        task_edits: Mapping[str, object] | None = None,
    ) -> dict[str, Any]:
        """Start a board run of the repository at `root` whose engine runs in a detached child, and answer
        `{"board": True, "detached": True, "pid", "log", "report", "levels"}`, `log` and `report` as text and `levels`
        the preflight's `levels_payload`, and `warnings` with the child's warning when it has one.

        The board preflight runs first with `root`, `base_branch`, `branch_prefix_of` and `max_concurrent`, as
        `BoardRunService.run` runs it; its refusals propagate unchanged with nothing opened or detached. The board's
        log is then created under the stem `board_stem(<the clock read once>, root)`: `BoardLogExistsError` when it
        exists propagates with nothing detached. The child is detached with its output appended to that log; a
        `DetachRefusedError` propagates, the log staying as created. The child is then let go.

        The child runs the live engine, `BoardRunService.engine` on this very preflight with `branch_prefix_of` and the
        run arguments: the board is read again at every pick, and no claim is checked at launch. It writes the engine's
        answer to the report as `ok_report`; an error of `REPORTED_ERRORS` the engine raises is written as
        `error_report` and the child returns normally; any other exception propagates with no report written.
        """
        pre = self._preflight.preflight(
            root=root, base_branch=base_branch, branch_prefix_of=branch_prefix_of, max_concurrent=max_concurrent,
        )
        files = self._detacher.open_board_log(board_stem(self._clock.now(), pre.root))

        def body() -> None:
            try:
                payload = self._boards.engine(
                    pre,
                    branch_prefix_of=branch_prefix_of,
                    commands=commands,
                    allow_no_verification=allow_no_verification,
                    launcher=launcher,
                    isolation_warning=isolation_warning,
                    harness_timeout=harness_timeout,
                    harness_timeouts=harness_timeouts,
                    max_limit_wait_hours=max_limit_wait_hours,
                    checks=checks,
                    task_edits=task_edits,
                )
            except REPORTED_ERRORS as error:
                self._detacher.write_report(files.report, error_report(error))
                return
            self._detacher.write_report(files.report, ok_report(payload))

        child = self._detacher.detach(body, files.log)
        child.go()
        return with_trailing_warnings({
            "board": True,
            "detached": True,
            "pid": child.pid,
            "log": str(files.log),
            "report": str(files.report),
            "levels": pre.levels_payload,
        }, child.warning)
