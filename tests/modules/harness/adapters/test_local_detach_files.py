"""Unit: `LocalDetachFiles` makes a detached run's log and replaces its report, each at mode 0600, on real files."""
import os
import stat
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import pytest

from unlit.modules.harness.adapters.local_detach_files import FILE_MODE, LocalDetachFiles

EXCLUSIVE = [pytest.param(True, id="exclusive"), pytest.param(False, id="shared")]
UMASKS = [pytest.param(0o000, id="umask 000"), pytest.param(0o277, id="umask 277")]


def _mode(path: Path) -> int:
    return stat.S_IMODE(os.stat(path).st_mode)


@contextmanager
def _umask(mask: int) -> Iterator[None]:
    previous = os.umask(mask)
    try:
        yield
    finally:
        os.umask(previous)


@pytest.mark.parametrize("exclusive", EXCLUSIVE)
def test_open_log_makes_an_empty_0600_file(tmp_path: Path, exclusive: bool):
    log = tmp_path / "run.log"
    LocalDetachFiles().open_log(log, exclusive=exclusive)
    assert (log.read_bytes(), _mode(log), FILE_MODE) == (b"", 0o600, 0o600)


@pytest.mark.parametrize("exclusive", EXCLUSIVE)
@pytest.mark.parametrize("mask", UMASKS)
def test_open_log_is_0600_whatever_the_umask(tmp_path: Path, exclusive: bool, mask: int):
    log = tmp_path / "boards" / "board.log"
    log.parent.mkdir()
    with _umask(mask):
        LocalDetachFiles().open_log(log, exclusive=exclusive)
    assert _mode(log) == 0o600


def test_open_log_keeps_an_existing_file_and_makes_it_0600(tmp_path: Path):
    log = tmp_path / "run.log"
    log.write_text("earlier\n")
    log.chmod(0o644)
    with _umask(0o000):
        LocalDetachFiles().open_log(log, exclusive=False)
    assert (log.read_text(), _mode(log)) == ("earlier\n", 0o600)


def test_an_exclusive_open_refuses_an_existing_file_and_leaves_it_alone(tmp_path: Path):
    log = tmp_path / "board.log"
    log.write_text("first run\n")
    log.chmod(0o640)
    with pytest.raises(FileExistsError) as raised:
        LocalDetachFiles().open_log(log, exclusive=True)
    assert (str(raised.value.filename), log.read_text(), _mode(log)) == (str(log), "first run\n", 0o640)


def test_replace_whole_writes_the_text_at_0600_and_leaves_no_temp_file(tmp_path: Path):
    report = tmp_path / "report.json"
    LocalDetachFiles().replace_whole(report, '{"ok":true}\n')
    assert (report.read_text(), _mode(report), sorted(os.listdir(tmp_path))) == ('{"ok":true}\n', 0o600, ["report.json"])


def test_replace_whole_replaces_an_earlier_file_whole(tmp_path: Path):
    report = tmp_path / "report.json"
    LocalDetachFiles().replace_whole(report, '{"first":"a much longer earlier report"}\n')
    LocalDetachFiles().replace_whole(report, '{"second":1}\n')
    assert (report.read_text(), sorted(os.listdir(tmp_path))) == ('{"second":1}\n', ["report.json"])


@pytest.mark.parametrize("mask", UMASKS)
def test_replace_whole_is_0600_whatever_the_umask(tmp_path: Path, mask: int):
    report = tmp_path / "board.report.json"
    with _umask(mask):
        LocalDetachFiles().replace_whole(report, "{}\n")
    assert _mode(report) == 0o600


def test_a_failed_replace_leaves_no_temp_file_and_raises(tmp_path: Path):
    target = tmp_path / "report.json"
    target.mkdir()
    with pytest.raises(IsADirectoryError):
        LocalDetachFiles().replace_whole(target, "{}\n")
    assert (sorted(os.listdir(tmp_path)), target.is_dir()) == (["report.json"], True)


def test_replace_whole_does_not_create_a_missing_folder(tmp_path: Path):
    report = tmp_path / "gone" / "report.json"
    with pytest.raises(FileNotFoundError):
        LocalDetachFiles().replace_whole(report, "{}\n")
    assert os.listdir(tmp_path) == []
