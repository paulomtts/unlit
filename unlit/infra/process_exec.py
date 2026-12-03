import os
from collections.abc import Mapping, Sequence
from typing import NoReturn


def replace_process(path: str, args: Sequence[str], env: Mapping[str, str]) -> NoReturn:
    """Replace this process, as `os.execve` does."""
    os.execve(path, args, env)
