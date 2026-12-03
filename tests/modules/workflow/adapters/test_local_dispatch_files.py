from pathlib import Path

import pytest

from unlit.infra.files import LocalFiles
from unlit.modules.workflow.adapters.local_dispatch_files import LocalDispatchFiles

TEXT = "# phase: explore\nrésumé — ✓\n"


def files() -> LocalDispatchFiles:
    return LocalDispatchFiles(LocalFiles())


def a_folder(root: Path) -> Path:
    (root / "explore.1").mkdir()
    return root / "explore.1"


def a_file(root: Path) -> Path:
    (root / "result.json").write_text("{}", encoding="utf-8")
    return root / "result.json"


def nothing(root: Path) -> Path:
    return root / "absent.json"


def a_link_to_a_folder(root: Path) -> Path:
    (root / "linked").symlink_to(a_folder(root), target_is_directory=True)
    return root / "linked"


def a_link_to_a_file(root: Path) -> Path:
    (root / "linked.json").symlink_to(a_file(root))
    return root / "linked.json"


def a_dangling_link(root: Path) -> Path:
    (root / "dangling.json").symlink_to(root / "gone.json")
    return root / "dangling.json"


def latin_1(root: Path) -> Path:
    (root / "result.json").write_bytes(b'{"path": "caf\xe9"}')
    return root / "result.json"


@pytest.mark.parametrize("make, then", [
    pytest.param(a_folder, (True, False), id="a folder is a folder"),
    pytest.param(a_file, (False, True), id="a file is a file"),
    pytest.param(nothing, (False, False), id="a missing path is neither"),
    pytest.param(a_link_to_a_folder, (True, False), id="a symlink to a folder is a folder"),
    pytest.param(a_link_to_a_file, (False, True), id="a symlink to a file is a file"),
    pytest.param(a_dangling_link, (False, False), id="a dangling symlink is neither"),
])
def test_is_folder_and_is_file(tmp_path, make, then):
    path = make(tmp_path)
    assert (files().is_folder(path), files().is_file(path)) == then


def test_a_path_under_a_folder_that_cannot_be_entered_is_neither(tmp_path):
    locked = tmp_path / "locked"
    locked.mkdir()
    locked.chmod(0o000)

    answer = (files().is_folder(locked / "explore.1"), files().is_file(locked / "result.json"))

    locked.chmod(0o700)
    assert answer == (False, False)


def test_read_text_decodes_utf8(tmp_path):
    (tmp_path / "result.json").write_bytes(TEXT.encode("utf-8"))

    assert files().read_text(tmp_path / "result.json") == TEXT


@pytest.mark.parametrize("make, error", [
    pytest.param(latin_1, UnicodeDecodeError, id="bytes that are not utf-8"),
    pytest.param(nothing, FileNotFoundError, id="a missing path"),
    pytest.param(a_folder, IsADirectoryError, id="a folder"),
])
def test_read_text_refuses(tmp_path, make, error):
    path = make(tmp_path)
    with pytest.raises(error):
        files().read_text(path)


def test_write_text_writes_the_exact_utf8_bytes(tmp_path):
    files().write_text(tmp_path / "prompt.txt", TEXT)

    assert (tmp_path / "prompt.txt").read_bytes() == TEXT.encode("utf-8")


def test_write_text_replaces_an_existing_file(tmp_path):
    (tmp_path / "prompt.txt").write_text("from attempt 1, which was longer\n", encoding="utf-8")

    files().write_text(tmp_path / "prompt.txt", TEXT)

    assert (tmp_path / "prompt.txt").read_bytes() == TEXT.encode("utf-8")


def test_write_text_into_a_missing_folder_raises_and_creates_nothing(tmp_path):
    missing = tmp_path / "runs" / "r1" / "explore.1"

    with pytest.raises(FileNotFoundError):
        files().write_text(missing / "prompt.txt", TEXT)

    assert not (tmp_path / "runs").exists()




def test_make_folder_makes_the_folder_and_its_parents(tmp_path):
    files().make_folder(tmp_path / "runs" / "r1" / "explore.1")

    assert (tmp_path / "runs" / "r1" / "explore.1").is_dir()


def test_make_folder_keeps_an_existing_folder_and_what_it_holds(tmp_path):
    folder = a_folder(tmp_path)
    (folder / "prompt.txt").write_text("kept\n", encoding="utf-8")

    files().make_folder(folder)

    assert (folder / "prompt.txt").read_text(encoding="utf-8") == "kept\n"


def test_make_folder_over_a_file_raises(tmp_path):
    with pytest.raises(FileExistsError):
        files().make_folder(a_file(tmp_path))
