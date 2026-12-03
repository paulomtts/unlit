import contextlib
import sys
from collections.abc import Callable, Mapping, Sequence
from typing import NoReturn

from unlit.infra.process_exec import replace_process as system_replace_process


class InterpreterReexec:
    """Replaces this process with the interpreter `executable` running the given argv; reads no ambient environment."""

    def __init__(
        self,
        executable: str,
        replace_process: Callable[[str, Sequence[str], Mapping[str, str]], NoReturn] = system_replace_process,
    ) -> None:
        self._executable = executable
        self._replace_process = replace_process

    def exec(self, argv: Sequence[str], environ: Mapping[str, str]) -> NoReturn:
        """Run `executable` on `argv` under a plain copy of `environ`, in place of this process.

        `argv[0]` is the script the interpreter runs. `sys.stdout` and then `sys.stderr` are flushed first, an `OSError`
        or `ValueError` from a stream that cannot be flushed being ignored. Does not return when the exec succeeds; an `OSError` from it
        propagates, and this process then goes on unchanged.
        """
        for stream in (sys.stdout, sys.stderr):
            with contextlib.suppress(OSError, ValueError):
                stream.flush()
        self._replace_process(self._executable, [self._executable, *argv], dict(environ))
