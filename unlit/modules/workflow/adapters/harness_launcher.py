from pathlib import Path
from typing import Protocol

from unlit.modules.harness.contract import (
    BuildCommand,
    BuildCommandResult,
    CommandRefused,
    Harnesses,
    IsolationUnavailable,
    Launch,
    Launched,
    LauncherUnsupported,
    LaunchHandle,
    LaunchRefused,
    LaunchResult,
    ListHarnesses,
)
from unlit.modules.workflow.application.ports.agent_launcher import AgentLauncher
from unlit.modules.workflow.domain.dispatch import Dispatch, HarnessNames, ProcessEnd
from unlit.modules.workflow.domain.errors import LaunchFailed


class _Harness(Protocol):
    def list_harnesses(self, cmd: ListHarnesses) -> Harnesses: ...

    def build_command(self, cmd: BuildCommand) -> BuildCommandResult: ...

    def launch(self, cmd: Launch) -> LaunchResult: ...


class HarnessLauncher(AgentLauncher):
    """An attempt's harness process, started and ended by the `harness` module; every launch gets a new handle."""

    def __init__(self, harness: _Harness) -> None:
        self._harness = harness

    def harnesses(self) -> HarnessNames:
        """The names the `harness` module has an adapter for, and its default harness."""
        listed = self._harness.list_harnesses(ListHarnesses())
        return HarnessNames(names=frozenset(listed.names), default=listed.default)

    def launch(self, dispatch: Dispatch, *, mode: str, stdout_path: Path) -> ProcessEnd:
        """Build `dispatch`'s argv and launch it with a new `LaunchHandle`, never killed here; answer how it ended.

        `LaunchFailed(kind, message)` when the build is refused (nothing is launched then), or when the launch answers
        `LauncherUnsupported` (`kind` `LauncherUnsupported`, message `<mode>: <reason>`), `IsolationUnavailable`
        (`kind` `IsolationUnavailable`, message `<mode>: <detail>`) or `LaunchRefused` (its own kind and message).
        """
        built = self._harness.build_command(
            BuildCommand(
                harness=dispatch.harness,
                model=dispatch.model,
                prompt_path=dispatch.prompt_path,
                result_path=dispatch.result_path,
                cwd=dispatch.cwd,
            )
        )
        if isinstance(built, CommandRefused):
            raise LaunchFailed(built.kind, built.message)
        launched = self._harness.launch(
            Launch(
                mode=mode,
                argv=built.argv,
                cwd=dispatch.cwd,
                timeout=dispatch.timeout,
                stdout_path=stdout_path,
                handle=LaunchHandle(),
            )
        )
        match launched:
            case Launched(outcome, limit):
                return ProcessEnd(outcome.exit_code, outcome.timed_out, outcome.duration, limit)
            case LauncherUnsupported(kind, reason):
                raise LaunchFailed("LauncherUnsupported", f"{kind}: {reason}")
            case IsolationUnavailable(unavailable, detail):
                raise LaunchFailed("IsolationUnavailable", f"{unavailable}: {detail}")
            case LaunchRefused(kind, message):
                raise LaunchFailed(kind, message)
