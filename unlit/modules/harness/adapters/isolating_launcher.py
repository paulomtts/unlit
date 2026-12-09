import subprocess
from collections.abc import Callable, Mapping
from pathlib import Path

from unlit.modules.harness.adapters.direct_launcher import DirectLauncher
from unlit.modules.harness.domain.launcher_form import LauncherForm
from unlit.modules.harness.domain.outcome import Outcome


class IsolatingLauncher:
    """Runs a harness process under an isolating form (`bwrap` or `unshare`) through the direct launcher, so everything
    the direct launcher guarantees holds here too."""

    def __init__(self, direct: DirectLauncher, form: LauncherForm) -> None:
        self._direct = direct
        self._form = form

    def run(
        self,
        argv: list[str],
        *,
        cwd: Path,
        timeout: float,
        stdout_path: Path,
        on_spawn: Callable[[subprocess.Popen[bytes]], None] | None = None,
        env: Mapping[str, str] | None = None,
        pass_fds: tuple[int, ...] = (),
    ) -> Outcome:
        """The direct launcher's answer for the form's prefix followed by `argv`, every other argument passed on as given.

        An empty `argv` raises `ValueError` before anything is started or timed. `Outcome.argv` is the wrapped argv. A
        missing isolation tool is the direct launcher's `FileNotFoundError`: nothing is probed here.
        """
        return self._direct.run_direct(
            self._form.wrap(argv),
            cwd=cwd,
            timeout=timeout,
            stdout_path=stdout_path,
            on_spawn=on_spawn,
            env=env,
            pass_fds=pass_fds,
        )
