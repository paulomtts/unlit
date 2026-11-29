import stat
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
    (tmp_path / "linked").symlink_to(tmp_path / "docs")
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


def test_write_creates_missing_folders_and_writes_the_bytes(tmp_path: Path):
    _sources().write(tmp_path, Path("deep/dir/a.md"), b"v1")
    assert (tmp_path / "deep" / "dir" / "a.md").read_bytes() == b"v1"


def test_write_over_a_file_writes_it_in_place_keeping_its_mode(tree: Path):
    target = tree / "docs" / "real.md"
    target.chmod(0o600)
    _sources().write(tree, Path("docs/real.md"), b"v1")
    assert (target.read_bytes(), stat.S_IMODE(target.stat().st_mode)) == (b"v1", 0o600)


def test_write_through_a_symlink_writes_its_target_and_keeps_the_link(tree: Path):
    _sources().write(tree, Path("docs/link.md"), b"v1")
    assert ((tree / "docs" / "real.md").read_bytes(), (tree / "docs" / "link.md").is_symlink()) == (b"v1", True)


@pytest.mark.parametrize("path, error", [
    pytest.param(Path("dir.md"), IsADirectoryError, id="a folder at the path"),
    pytest.param(Path("docs/real.md/x.md"), FileExistsError, id="a file where a parent folder should be"),
])
def test_write_onto_a_folder_or_under_a_file_raises(tree: Path, path, error):
    with pytest.raises(error):
        _sources().write(tree, path, b"v1")


@pytest.mark.parametrize("path, then", [
    pytest.param("docs", True, id="a folder"),
    pytest.param("linked", True, id="a symlink to a folder is followed"),
    pytest.param("docs/real.md", False, id="a file"),
    pytest.param("ghost", False, id="nothing"),
])
def test_folder_says_whether_a_folder_is_at_the_path(tree: Path, path, then):
    assert _sources().folder(str(tree / path)) == then
