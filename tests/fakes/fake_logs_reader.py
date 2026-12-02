from pathlib import Path


class FakeLogsReader:
    """`LogsReader`: each `run_tree` call answers the first of `trees`, dropping it while more than one is left, so the
    last one repeats; with no tree it answers `None`. With `raises`, every call raises it. Every call's `(run_id, root)`
    is kept in `calls`. A test may replace `trees` or `raises` between calls."""

    def __init__(self, *trees: dict[str, object] | None, raises: BaseException | None = None) -> None:
        self.trees: list[dict[str, object] | None] = list(trees)
        self.raises = raises
        self.calls: list[tuple[str, Path]] = []

    def run_tree(self, run_id: str, root: Path) -> dict[str, object] | None:
        self.calls.append((run_id, root))
        if self.raises is not None:
            raise self.raises
        if not self.trees:
            return None
        if len(self.trees) > 1:
            return self.trees.pop(0)
        return self.trees[0]
