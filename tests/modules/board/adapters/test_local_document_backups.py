from pathlib import Path

import pytest

from unlit.modules.board.adapters.local_document_backups import LocalDocumentBackups
from unlit.platform.files import LocalFiles

D1 = "d0d0d0d0-d0d0-4d0d-8d0d-d0d0d0d0d0d0"


def _backups(folder: Path) -> LocalDocumentBackups:
    return LocalDocumentBackups(LocalFiles(), folder)


def _names(folder: Path) -> list[str]:
    return sorted(path.name for path in folder.iterdir())


def test_a_written_backup_is_its_bytes_in_its_file_its_folder_created_no_tmp_left(tmp_path: Path):
    folder = tmp_path / "data" / "docs"
    backups = _backups(folder)
    backups.write(D1, b"ok \xff\xfe")
    assert (backups.read(D1), (folder / f"{D1}.md").read_bytes(), _names(folder)) == (b"ok \xff\xfe", b"ok \xff\xfe", [f"{D1}.md"])


def test_a_second_write_replaces_the_backup(tmp_path: Path):
    backups = _backups(tmp_path / "docs")
    backups.write(D1, b"one")
    backups.write(D1, b"two")
    assert (backups.read(D1), _names(tmp_path / "docs")) == (b"two", [f"{D1}.md"])


def test_an_absent_backup_reads_none(tmp_path: Path):
    assert _backups(tmp_path / "docs").read(D1) is None


def test_a_write_into_a_folder_that_is_a_file_raises_and_leaves_nothing(tmp_path: Path):
    (tmp_path / "docs").write_text("x", encoding="utf-8")
    with pytest.raises(FileExistsError):
        _backups(tmp_path / "docs").write(D1, b"x")
    assert _names(tmp_path) == ["docs"]


def test_a_write_that_cannot_replace_its_target_raises_and_leaves_no_tmp(tmp_path: Path):
    (tmp_path / "docs" / f"{D1}.md").mkdir(parents=True)
    with pytest.raises(IsADirectoryError):
        _backups(tmp_path / "docs").write(D1, b"x")
    assert _names(tmp_path / "docs") == [f"{D1}.md"]


def test_a_discarded_backup_is_gone_and_the_others_are_kept(tmp_path: Path):
    backups = _backups(tmp_path / "docs")
    backups.write(D1, b"one")
    backups.write("d2", b"two")
    backups.discard(D1)
    assert (backups.read(D1), _names(tmp_path / "docs")) == (None, ["d2.md"])


def test_discarding_an_absent_backup_is_not_an_error(tmp_path: Path):
    _backups(tmp_path / "docs").discard(D1)
    assert not (tmp_path / "docs").exists()
