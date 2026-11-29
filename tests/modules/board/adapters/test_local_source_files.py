from pathlib import Path

import pytest

from unlit.modules.board.adapters.local_source_files import LocalSourceFiles
from unlit.platform.files import LocalFiles


@pytest.fixture
def tree(tmp_path: Path) -> Path:
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "real.md").write_bytes(b"# Real\n")
    (tmp_path / "docs" / "link.md").symlink_to(tmp_path / "docs" / "real.md")
    (tmp_path / "dir.md").mkdir()
    return tmp_path


def _sources() -> LocalSourceFiles:
    return LocalSourceFiles(LocalFiles())


@pytest.mark.parametrize("path, then", [
    pytest.param(Path("docs/real.md"), Path("docs/real.md"), id="a relative path is joined to the base"),
    pytest.param(Path("docs/link.md"), Path("docs/real.md"), id="a symlink is followed"),
    pytest.param(Path("docs/../docs/real.md"), Path("docs/real.md"), id="dot-dot is collapsed"),
    pytest.param(Path("docs/ghost/a.md"), Path("docs/ghost/a.md"), id="a missing tail is kept"),
    pytest.param(Path(), Path(), id="an empty path is the base itself"),
])
def test_real_joins_follows_symlinks_and_collapses_dot_dot(tree: Path, path, then):
    assert _sources().real(tree, path) == tree / then


def test_real_of_an_absolute_path_ignores_the_base(tree: Path):
    assert _sources().real(tree / "docs", tree / "dir.md") == tree / "dir.md"


@pytest.mark.parametrize("path, then", [
    pytest.param(Path("docs/real.md"), b"# Real\n", id="the bytes of a file"),
    pytest.param(Path("docs/link.md"), b"# Real\n", id="through a symlink"),
    pytest.param(Path("ghost.md"), None, id="an absent file"),
    pytest.param(Path("dir.md"), None, id="a folder named .md is no file"),
])
def test_read_answers_the_bytes_of_a_regular_file_only(tree: Path, path, then):
    assert _sources().read(tree, path) == then
