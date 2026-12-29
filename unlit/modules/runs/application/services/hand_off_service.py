from collections.abc import Callable
from pathlib import Path
from typing import Any

from unlit.modules.runs.application.logic.report_text import error_report, ok_report
from unlit.modules.runs.application.logic.reported_errors import REPORTED_ERRORS
from unlit.modules.runs.application.logic.suite_warnings import with_trailing_warnings
from unlit.modules.runs.application.ports.run_detacher import RunDetacher
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.domain.detach import RunFiles

Engine = Callable[[], dict[str, Any]]
"""Stage 3 of a recorded run: drives it under the lease the child adopted and answers the run's payload."""


class HandOffService:
    """Hands a recorded run, its lease already handed off, to a detached child, and is what that child runs. Writes the
    lease through `RunRecords` and reaches the child and the report through `RunDetacher`. Construction does nothing."""

    def __init__(self, records: RunRecords, detacher: RunDetacher) -> None:
        self._records = records
        self._detacher = detacher

    def hand_off(self, *, run_id: str, token: str, files: RunFiles, engine: Engine) -> dict[str, Any]:
        """Start the child that runs `engine` for the run `run_id`, point the lease `token` at it, let it go, and answer
        `{"run_id", "pid", "log", "detached": True}`, `log` as text, and `warnings` with the child's warning when it has
        one.

        Called once the hold that yielded `token` handed it off and exited, so no records are open. The child is
        detached with its output appended to `files.log`; when that raises, any `BaseException` included, the claims and
        the lease are released through `release_handed_off` and the error propagates. The child's pid is then recorded
        as the lease's holder; when that raises, the child is aborted, the claims and the lease are released, and the
        error propagates. Only then is the child let go.
        """

        def body() -> None:
            self.child(run_id=run_id, token=token, report=files.report, engine=engine)

        try:
            child = self._detacher.detach(body, files.log)
        except BaseException:
            self._records.release_handed_off(run_id, token)
            raise
        try:
            self._records.set_holder(run_id, token, child.pid)
        except BaseException:
            child.abort()
            self._records.release_handed_off(run_id, token)
            raise
        child.go()
        return with_trailing_warnings(
            {"run_id": run_id, "pid": child.pid, "log": str(files.log), "detached": True}, child.warning,
        )

    def child(self, *, run_id: str, token: str, report: Path, engine: Engine) -> None:
        """What the detached child of the run `run_id` runs: `engine` under the adopted lease `token`, then its report.

        The engine's payload is written to `report` as `ok_report`, and an error of `REPORTED_ERRORS` it raises as
        `error_report`, after which the child returns normally; both are written while the lease is held. Any other
        exception of the engine propagates with no report written; a refused adopt propagates with the engine not run
        and nothing reported, and a refused report write propagates. On every exit the adopted lease is released as
        `RunRecords.adopt` says.
        """
        with self._records.adopt(run_id, token):
            try:
                payload = engine()
            except REPORTED_ERRORS as error:
                self._detacher.write_report(report, error_report(error))
                return
            self._detacher.write_report(report, ok_report(payload))
