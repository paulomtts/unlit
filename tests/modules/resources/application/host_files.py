"""The host files a test's machine has, written under the wired app's host root."""
from collections.abc import Mapping
from pathlib import Path

from tests.fakes.edges import SANDBOX

HOST: Path = SANDBOX / "host"
"""The host root of `wired_app()`: `/proc/meminfo` is read from `HOST / "proc/meminfo"`."""


def write_host(root: Path, files: Mapping[str, str]) -> None:
    """Write each relative path of `files` under `root` with its text, making the folders it needs."""
    for relative, text in files.items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
