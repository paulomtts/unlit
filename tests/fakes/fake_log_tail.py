from pathlib import Path


class FakeLogTail:
    """`LogTail` over `texts`: `tail(path)` appends `path` to `calls` and answers the text held for `path`, or `None`
    when it holds none."""

    def __init__(self, texts: dict[Path, str] | None = None) -> None:
        self.texts = dict(texts or {})
        self.calls: list[Path] = []

    def tail(self, path: Path) -> str | None:
        self.calls.append(path)
        return self.texts.get(path)
