import pytest

from unlit.modules.board.application.logic.restore_step import restore_step
from unlit.modules.board.domain.errors import RestoreConflict


@pytest.mark.parametrize("source_hash, force, then", [
    pytest.param(None, False, True, id="no source: write (brd test_documents.py:182)"),
    pytest.param(None, True, True, id="no source, with force: write"),
    pytest.param("h", False, False, id="the stored hash: no write (brd test_documents.py:211)"),
    pytest.param("h", True, False, id="the stored hash, with force: still no write"),
    pytest.param("n", True, True, id="differs, with force: write (brd test_documents.py:205)"),
])
def test_restore_step(source_hash, force, then):
    assert restore_step("docs/a.md", source_hash, "h", force) is then


def test_a_differing_source_without_force_is_a_conflict_naming_its_path():
    with pytest.raises(RestoreConflict) as raised:
        restore_step("docs/a.md", "n", "h", False)
    assert raised.value.source_path == "docs/a.md"
