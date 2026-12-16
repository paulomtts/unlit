from pathlib import Path

from tests.fakes.scripted_agent import ScriptedAgent
from unlit.modules.harness.domain.launcher_form import LauncherForm
from unlit.modules.harness.domain.outcome import Outcome
from unlit.modules.harness.domain.published import LaunchHandle


class FakeProcessLauncher:
    """`ProcessLauncher` over `answers`, then `agent`: `launch(...)` appends `(mode, argv, cwd, timeout, stdout_path,
    handle)` to `calls`, `argv` as it was handed; then raises `UnsupportedLauncherError` for `container` or a name that
    is not a launcher mode, with the real reasons; else takes the first of `answers`, raising it when it is an
    exception. With no answer left, `agent.play(argv, cwd, stdout_path)` answers, and what it raises propagates; with no
    answer left and no `agent`, `launch` raises `IndexError`. Nothing is started, and `handle` is never touched."""

    def __init__(self, answers: list[Outcome | BaseException] | None = None, *, agent: ScriptedAgent | None = None) -> None:
        self.answers = list(answers or [])
        self.agent = agent
        self.calls: list[tuple[str, list[str], Path, float, Path, LaunchHandle]] = []

    def launch(
        self, mode: str, argv: list[str], *, cwd: Path, timeout: float, stdout_path: Path, handle: LaunchHandle
    ) -> Outcome:
        self.calls.append((mode, argv, cwd, timeout, stdout_path, handle))
        LauncherForm.of(mode)
        if not self.answers and self.agent is not None:
            return self.agent.play(argv, cwd, stdout_path)
        answer = self.answers.pop(0)
        if isinstance(answer, BaseException):
            raise answer
        return answer
