from datetime import UTC, datetime
from pathlib import Path

from unlit.kernel.logic.project_digest import project_digest
from unlit.modules.runs.application.logic.board_stem import board_stem

NOW = datetime(2026, 9, 30, 12, 34, 56, tzinfo=UTC)
ROOT = Path("/w/repo")


def test_the_stem_is_the_run_id_time_a_dash_and_the_roots_project_digest():
    assert board_stem(NOW, ROOT) == f"20260930T123456Z-{project_digest(ROOT)}"


def test_two_roots_or_two_seconds_give_two_stems():
    later = datetime(2026, 9, 30, 12, 34, 57, tzinfo=UTC)

    assert len({board_stem(NOW, ROOT), board_stem(NOW, Path("/w/other")), board_stem(later, ROOT)}) == 3
