from collections.abc import Mapping, Sequence

from unlit.modules.harness.application.logic.argv_guard import neutralize
from unlit.modules.harness.application.ports.reexec import Reexec


class ReexecNeutralService:
    def __init__(self, reexec: Reexec) -> None:
        self._reexec = reexec

    def reexec_neutral(self, argv: Sequence[str], environ: Mapping[str, str]) -> None:
        """Return without touching `Reexec` when `neutralize` leaves `argv` alone; otherwise exec the neutral argv and
        environment through `Reexec.exec`, which does not return on success. Its `OSError`, and any other error, raises
        as it is."""
        neutral = neutralize(argv, environ)
        if neutral is None:
            return
        new_argv, new_environ = neutral
        self._reexec.exec(new_argv, new_environ)
