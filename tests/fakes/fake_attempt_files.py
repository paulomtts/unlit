from collections.abc import Callable
from pathlib import Path


class FakeAttemptFiles:
    """`AttemptFiles` over dicts. `read_text` answers from `texts` (`None` for a path it lacks); `read_bytes` slices
    `logs[path]` from the offset (`b""` for a path it lacks or one shorter than the offset); `step_attempts` answers
    `steps[(run_id, card, phase)]` (`{}` when absent). Each `read_bytes` is kept in `reads` as `(path, offset)`; after
    the slice is taken, `after_read(count)` runs with the number of reads so far, and may change the fakes or raise.
    Every attribute may be replaced between calls."""

    def __init__(
        self,
        texts: dict[Path, str] | None = None,
        logs: dict[Path, bytes] | None = None,
        steps: dict[tuple[str, str, str], dict[int, Path]] | None = None,
        after_read: Callable[[int], None] | None = None,
    ) -> None:
        self.texts = dict(texts or {})
        self.logs = dict(logs or {})
        self.steps = dict(steps or {})
        self.after_read = after_read
        self.reads: list[tuple[Path, int]] = []

    def read_text(self, path: Path) -> str | None:
        return self.texts.get(path)

    def read_bytes(self, path: Path, offset: int) -> bytes:
        data = self.logs.get(path, b"")[offset:]
        self.reads.append((path, offset))
        if self.after_read is not None:
            self.after_read(len(self.reads))
        return data

    def step_attempts(self, run_id: str, card: str, phase: str) -> dict[int, Path]:
        return dict(self.steps.get((run_id, card, phase), {}))
