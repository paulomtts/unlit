from datetime import datetime
from pathlib import Path

from unlit.kernel.logic.project_digest import project_digest
from unlit.modules.runs.application.logic.run_id import RUN_ID_TIME_FORMAT


def board_stem(now: datetime, root: Path) -> str:
    """The file stem of a detached board run of the repository at `root`, an already resolved path, started at `now`:
    `<now as RUN_ID_TIME_FORMAT>-<project_digest(root)>`, `now` used as given."""
    return f"{now.strftime(RUN_ID_TIME_FORMAT)}-{project_digest(root)}"
