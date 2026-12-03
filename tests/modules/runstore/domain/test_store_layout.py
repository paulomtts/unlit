import time
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path

import pytest

from unlit.modules.runstore.domain.store_layout import StoreLayout

LAYOUT = StoreLayout(Path("/d"))


@pytest.mark.parametrize("path, expected", [
    pytest.param(LAYOUT.db_path, Path("/d/runs.db"), id="the database is runs.db in the data folder"),
    pytest.param(LAYOUT.runs_path, Path("/d/runs"), id="the run tree is runs in the data folder"),
    pytest.param(LAYOUT.run_path("run-abc"), Path("/d/runs/run-abc"), id="a run is the run tree's folder named by its id"),
    pytest.param(LAYOUT.journal_path("run-abc"), Path("/d/runs/run-abc/journal.jsonl"),
                 id="the journal is journal.jsonl in the run's folder"),
    pytest.param(LAYOUT.attempt_path("run-abc", "abc123", "implement", 2), Path("/d/runs/run-abc/abc123/implement.2"),
                 id="an attempt is phase dot number in the card's folder in the run's folder"),
    pytest.param(LAYOUT.attempt_path("run-abc", "abc123", "verify", 2), Path("/d/runs/run-abc/abc123/verify.2"),
                 id="the phase names the attempt's folder"),
    pytest.param(LAYOUT.boards_path, Path("/d/boards"), id="the boards folder is boards in the data folder"),
    pytest.param(LAYOUT.run_path("../x"), Path("/d/runs/../x"), id="a run id is joined as given, a parent step kept"),
])
def test_the_store_files_are_named_under_the_data_folder(path, expected):
    assert path == expected


@pytest.mark.parametrize("attempt, name", [
    pytest.param(0, "implement.0", id="attempt zero is rendered as 0"),
    pytest.param(1, "implement.1", id="attempt one is rendered as 1"),
    pytest.param(10, "implement.10", id="attempt ten is rendered as 10, unpadded and apart from attempt one"),
])
def test_an_attempt_is_rendered_as_plain_decimal(attempt, name):
    assert LAYOUT.attempt_path("run-abc", "abc123", "implement", attempt) == LAYOUT.run_path("run-abc") / "abc123" / name


def test_attempts_and_phases_are_siblings_under_the_card():
    paths = [LAYOUT.attempt_path("run-abc", "abc123", phase, attempt) for phase, attempt in
             [("implement", 1), ("implement", 2), ("review", 1)]]
    assert (len(set(paths)), {path.parent for path in paths}) == (3, {LAYOUT.run_path("run-abc") / "abc123"})


@pytest.mark.parametrize("now, expected", [
    pytest.param(datetime(2026, 10, 7, 9, 0, tzinfo=UTC), Path("/d/backups/unlit-20261007T090000Z.db"),
                 id="a time in UTC is stamped as it is"),
    pytest.param(datetime(2026, 10, 7, 11, 0, tzinfo=timezone(timedelta(hours=2))), Path("/d/backups/unlit-20261007T090000Z.db"),
                 id="a time in another zone is stamped in UTC"),
])
def test_the_backup_is_stamped_in_utc(now, expected):
    assert LAYOUT.backup_path(now) == expected


@pytest.mark.parametrize("zone", ["UTC", "America/Sao_Paulo", "Asia/Tokyo"])
def test_a_naive_time_is_read_as_utc_in_any_local_zone(monkeypatch: pytest.MonkeyPatch, zone: str):
    monkeypatch.setenv("TZ", zone)
    time.tzset()
    naive = datetime(2026, 10, 7, 9, 0, tzinfo=UTC).replace(tzinfo=None)
    try:
        assert LAYOUT.backup_path(naive) == Path("/d/backups/unlit-20261007T090000Z.db")
    finally:
        monkeypatch.undo()
        time.tzset()
