from pathlib import Path

from unlit.modules.projects.adapters.local_document_backups import LocalDocumentBackups
from unlit.platform.files import LocalFiles


def _backups(folder: Path) -> LocalDocumentBackups:
    return LocalDocumentBackups(LocalFiles(), folder)


def _files(folder: Path) -> dict[str, str]:
    return {path.name: path.read_text(encoding="utf-8") for path in folder.iterdir()}


def test_a_discarded_backup_is_deleted_and_the_others_keep_their_text(tmp_path: Path):
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "d1.md").write_text("one", encoding="utf-8")
    (docs / "d2.md").write_text("two", encoding="utf-8")
    _backups(docs).discard(["d1"])
    assert _files(docs) == {"d2.md": "two"}


def test_a_missing_backup_is_not_an_error(tmp_path: Path):
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "d2.md").write_text("two", encoding="utf-8")
    _backups(docs).discard(["d1", "d2"])
    assert _files(docs) == {}


def test_discarding_nothing_touches_nothing(tmp_path: Path):
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "d1.md").write_text("one", encoding="utf-8")
    _backups(docs).discard([])
    assert _files(docs) == {"d1.md": "one"}


def test_an_absent_folder_is_not_an_error(tmp_path: Path):
    _backups(tmp_path / "docs").discard(["d1"])
    assert not (tmp_path / "docs").exists()
