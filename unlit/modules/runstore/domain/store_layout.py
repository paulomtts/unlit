from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from unlit.modules.runstore.domain.journal import JOURNAL_NAME

STDOUT_LOG = "stdout.log"
"""A deterministic attempt's captured stdout, in its `<phase>.N` folder."""

STDERR_LOG = "stderr.log"
"""A deterministic attempt's captured stderr, in its `<phase>.N` folder."""


@dataclass(frozen=True)
class StoreLayout:
    """Where the store's files are under one data folder. Naming a path reads nothing and creates nothing."""

    data_dir: Path

    @property
    def db_path(self) -> Path:
        """The run database, `runs.db` in the data folder."""
        return self.data_dir / "runs.db"

    @property
    def runs_path(self) -> Path:
        """The run tree, `runs` in the data folder."""
        return self.data_dir / "runs"

    @property
    def boards_path(self) -> Path:
        """The boards folder, `boards` in the data folder."""
        return self.data_dir / "boards"

    def run_path(self, run_id: str) -> Path:
        """The folder of the run `run_id`, in the run tree."""
        return self.runs_path / run_id

    def journal_path(self, run_id: str) -> Path:
        """The journal file of the run `run_id`, `journal.jsonl` in the run's folder."""
        return self.run_path(run_id) / JOURNAL_NAME

    def attempt_path(self, run_id: str, card: str, phase: str, attempt: int) -> Path:
        """The folder of one attempt, `<phase>.<attempt>` with the attempt in plain decimal, in the card's folder of the
        run's folder."""
        return self.run_path(run_id) / card / f"{phase}.{attempt}"

    def backup_path(self, now: datetime) -> Path:
        """The default backup file, `backups/unlit-<stamp>.db` in the data folder, where the stamp is `now` in UTC as
        `YYYYMMDDTHHMMSSZ`; a naive `now` is read as UTC."""
        aware = now.replace(tzinfo=timezone.utc) if now.tzinfo is None else now
        stamp = aware.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        return self.data_dir / "backups" / f"unlit-{stamp}.db"
