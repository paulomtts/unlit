import pytest

from unlit.modules.board.application.logic.sync_step import sync_step


@pytest.mark.parametrize("new_hash, backup_present, stored_hash, then", [
    pytest.param(None, True, "h", ("missing", False, False), id="no source, a backup: missing (brd test_documents.py:96)"),
    pytest.param(None, False, "h", ("lost", False, False), id="no source, no backup: lost (brd test_documents.py:99)"),
    pytest.param("h", True, "h", ("ok", False, False), id="same hash and a backup: ok, nothing written (brd test_documents.py:86)"),
    pytest.param("h", False, "h", ("updated", True, False),
                 id="same hash, no backup: the backup rewritten, the hash kept (brd test_documents.py:104)"),
    pytest.param("n", True, "h", ("updated", True, True), id="a new hash: the backup and the hash (brd test_documents.py:91)"),
    pytest.param("n", False, "h", ("updated", True, True), id="a new hash and no backup"),
])
def test_sync_step(new_hash, backup_present, stored_hash, then):
    assert sync_step(new_hash, backup_present, stored_hash) == then
