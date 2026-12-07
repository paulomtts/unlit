from pathlib import Path

from unlit.kernel.stop import Command
from unlit.modules.runs.application.logic.control_payload import control_payload
from unlit.modules.runs.application.ports.run_records import RunRecords


class ControlService:
    """Asks the process that holds a run to pause or cancel it, through the run records."""

    def __init__(self, records: RunRecords) -> None:
        self._records = records

    def request(self, run_id: str, command: Command, repo_dir: Path) -> dict[str, object]:
        """The `control_payload` of recording `command` for the run `run_id`, as the repository `repo_dir` (as typed)
        asks. The records' `ControlRefusedError` propagates."""
        return control_payload(run_id, self._records.request_control(run_id, command, repo_dir))
