from pathlib import Path


class FakeRunFolders:
    """`RunFolders`: a run's folder is `root/runs/<run_id>` and the boards folder `root/boards`; nothing is created.
    With `refusal`, every call raises it."""

    def __init__(self, root: Path, refusal: Exception | None = None) -> None:
        self.root = root
        self.refusal = refusal

    def run_folder(self, run_id: str) -> Path:
        if self.refusal is not None:
            raise self.refusal
        return self.root / "runs" / run_id

    def boards_folder(self) -> Path:
        if self.refusal is not None:
            raise self.refusal
        return self.root / "boards"
