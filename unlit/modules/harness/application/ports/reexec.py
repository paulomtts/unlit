from collections.abc import Mapping, Sequence
from typing import Protocol


class Reexec(Protocol):
    def exec(self, argv: Sequence[str], environ: Mapping[str, str]) -> None:
        """Replace this process with the interpreter running `argv` under `environ`.

        Does not return when the exec succeeds. Raises `OSError` when it fails, and this process then goes on unchanged.
        """
        ...
