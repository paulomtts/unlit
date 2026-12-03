from collections.abc import Iterable
from pathlib import Path


class FakeSuiteLogs:
    """`SuiteLogs` in memory: `files` maps a log's path to its text. A `log_dir` not in `folders` raises
    `FileNotFoundError(2, "No such file or directory", "<log_dir>/stdout.log")`, as a missing folder does. `asked` holds
    the `log_dir` of every `start` and `append` call, a refused one included, in order."""

    def __init__(self, folders: Iterable[Path] = ()) -> None:
        self.folders = set(folders)
        self.files: dict[Path, str] = {}
        self.asked: list[Path] = []

    def _require(self, log_dir: Path) -> None:
        self.asked.append(log_dir)
        if log_dir not in self.folders:
            raise FileNotFoundError(2, "No such file or directory", str(log_dir / "stdout.log"))

    def start(self, log_dir: Path) -> None:
        self._require(log_dir)
        self.files[log_dir / "stdout.log"] = ""
        self.files[log_dir / "stderr.log"] = ""

    def append(self, log_dir: Path, stdout: str, stderr: str) -> None:
        self._require(log_dir)
        self.files[log_dir / "stdout.log"] = self.files.get(log_dir / "stdout.log", "") + stdout
        self.files[log_dir / "stderr.log"] = self.files.get(log_dir / "stderr.log", "") + stderr
