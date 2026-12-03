from pathlib import Path
from typing import Protocol

from unlit.modules.workflow.domain.dispatch import Dispatch, HarnessNames, ProcessEnd


class AgentLauncher(Protocol):
    """Where an attempt's harness process is started, waited on and ended."""

    def harnesses(self) -> HarnessNames:
        """The harness names that have an adapter, and the harness a role with no assignment goes to."""
        ...

    def launch(self, dispatch: Dispatch, *, mode: str, stdout_path: Path) -> ProcessEnd:
        """Run `dispatch`'s harness on its brief in `dispatch.cwd` under the launcher mode `mode`, its output in
        `stdout_path`, ended after `dispatch.timeout` seconds, and answer how it ended, with the usage-limit hit already
        read (`None` after a clean exit, a timeout, or when none is reported).

        `LaunchFailed` when the argv cannot be built or the process cannot be started; then no process is running.
        """
        ...
