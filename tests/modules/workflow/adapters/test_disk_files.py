from pathlib import Path

import pytest

from unlit.infra.files import LocalFiles
from unlit.modules.workflow.adapters.disk_files import DiskFiles

MARKER_LINE = "<!-- task-pipeline: validated -->\n"


def disk() -> DiskFiles:
    return DiskFiles(LocalFiles())


def test_the_names_in_a_folder_are_listed(tmp_path):
    (tmp_path / "task-a32af745.md").write_text("# plan\n", encoding="utf-8")
    (tmp_path / "old").mkdir()

    assert set(disk().list_names(tmp_path)) == {"task-a32af745.md", "old"}


@pytest.mark.parametrize("make, error, message", [
    pytest.param(lambda folder: None, FileNotFoundError, "[Errno 2] No such file or directory: '{}'",
                 id="a missing folder raises file not found"),
    pytest.param(lambda folder: folder.write_text("a file", encoding="utf-8"), NotADirectoryError,
                 "[Errno 20] Not a directory: '{}'", id="a file raises not a directory"),
])
def test_listing_a_missing_folder_or_a_file_raises(tmp_path, make, error, message):
    folder = tmp_path / "plans"
    make(folder)

    with pytest.raises(error) as raised:
        disk().list_names(folder)

    assert (type(raised.value), str(raised.value)) == (error, message.format(folder))


def test_a_file_is_read_as_utf8(tmp_path):
    plan = tmp_path / "task-a32af745.md"
    plan.write_bytes("# plan\nü\n".encode())

    assert disk().read_text(plan) == "# plan\nü\n"


def test_a_windows_or_old_mac_line_ending_is_read_as_a_newline(tmp_path):
    plan = tmp_path / "task-a32af745.md"
    plan.write_bytes(b"a\r\nb\rc\n")

    assert disk().read_text(plan) == "a\nb\nc\n"


@pytest.mark.parametrize("make, error, message", [
    pytest.param(lambda path: None, FileNotFoundError, "[Errno 2] No such file or directory: '{}'",
                 id="a missing file raises file not found"),
    pytest.param(lambda path: path.mkdir(), IsADirectoryError, "[Errno 21] Is a directory: '{}'",
                 id="a folder raises is a directory"),
    pytest.param(lambda path: path.write_bytes(b"\xff\xfe\x00"), UnicodeDecodeError,
                 "'utf-8' codec can't decode byte 0xff in position 0: invalid start byte", id="bytes not utf-8 raise a decode error"),
])
def test_reading_raises_what_the_file_system_says(tmp_path, make, error, message):
    path = tmp_path / "task-a32af745.md"
    make(path)

    with pytest.raises(error) as raised:
        disk().read_text(path)

    assert (type(raised.value), str(raised.value)) == (error, message.format(path))


def test_appending_keeps_every_byte_already_there(tmp_path):
    plan = tmp_path / "task-a32af745.md"
    plan.write_bytes(b"a\r\nb\xff")

    disk().append_text(plan, "\n" + MARKER_LINE)

    assert plan.read_bytes() == b"a\r\nb\xff\n" + MARKER_LINE.encode("utf-8")


def test_appending_to_a_missing_file_creates_it(tmp_path):
    plan = tmp_path / "task-a32af745.md"

    disk().append_text(plan, MARKER_LINE)

    assert plan.read_bytes() == MARKER_LINE.encode("utf-8")


@pytest.mark.parametrize("make, answer", [
    pytest.param(lambda path: path.mkdir(), True, id="a folder is a folder"),
    pytest.param(lambda path: path.write_text("a file", encoding="utf-8"), False, id="a file is not a folder"),
    pytest.param(lambda path: None, False, id="a missing path is not a folder"),
    pytest.param(lambda path: (path.parent / "target").mkdir() or path.symlink_to(path.parent / "target"), True,
                 id="a symlink to a folder is a folder"),
])
def test_whether_a_path_is_a_folder(tmp_path, make, answer):
    path = tmp_path / "wt"
    make(path)

    assert disk().is_folder(path) is answer


@pytest.mark.parametrize("second, answer", [
    pytest.param(lambda place: place, True, id="one path"),
    pytest.param(lambda place: place / ".", True, id="a dot component"),
    pytest.param(lambda place: place / "x" / "..", True, id="a dot dot component"),
    pytest.param(lambda place: place.parent / "link" / "wt", True, id="a symlinked parent"),
    pytest.param(lambda place: place.parent.parent / "other", False, id="two different paths"),
])
def test_whether_two_paths_are_one_place(tmp_path, second, answer):
    place = tmp_path / "real" / "wt"
    place.mkdir(parents=True)
    (tmp_path / "other").mkdir()
    (tmp_path / "real" / "link").symlink_to(tmp_path / "real")

    assert disk().same_place(place, second(place)) is answer


def test_a_missing_tail_is_one_place_with_itself_only(tmp_path):
    assert disk().same_place(tmp_path / "gone", tmp_path / "gone") is True
    assert disk().same_place(tmp_path / "gone", tmp_path / "other") is False
    assert disk().same_place(tmp_path / "gone" / "x" / "..", tmp_path / "gone") is True


def test_bytes_are_read_as_they_are(tmp_path):
    plan = tmp_path / "task-a32af745.md"
    plan.write_bytes(b"a\r\nb\xff")

    assert disk().read_bytes(plan) == b"a\r\nb\xff"


@pytest.mark.parametrize("make", [
    pytest.param(lambda path: None, id="a missing path"),
    pytest.param(lambda path: path.mkdir(), id="a folder"),
])
def test_reading_bytes_of_a_missing_path_or_a_folder_raises(tmp_path, make):
    path = tmp_path / "task-a32af745.md"
    make(path)

    with pytest.raises(FileNotFoundError) as raised:
        disk().read_bytes(path)

    assert str(raised.value) == f"[Errno 2] No such file or directory: '{path}'"


def a_file(path: Path) -> None:
    path.write_text("# plan\n", encoding="utf-8")


def a_folder(path: Path) -> None:
    path.mkdir()


def nothing(path: Path) -> None:
    return None


def a_link_to_a_file(path: Path) -> None:
    (path.parent / "target.md").write_text("# plan\n", encoding="utf-8")
    path.symlink_to(path.parent / "target.md")


def a_dangling_link(path: Path) -> None:
    path.symlink_to(path.parent / "gone.md")


@pytest.mark.parametrize("make, answer", [
    pytest.param(a_file, True, id="a file is a file"),
    pytest.param(a_folder, False, id="a folder is not a file"),
    pytest.param(nothing, False, id="a missing path is not a file"),
    pytest.param(a_link_to_a_file, True, id="a symlink to a file is a file"),
    pytest.param(a_dangling_link, False, id="a dangling symlink is not a file"),
])
def test_whether_a_path_is_a_file(tmp_path, make, answer):
    path = tmp_path / "task-a32af745.md"
    make(path)

    assert disk().is_file(path) is answer


@pytest.mark.parametrize("given, under_real_tmp", [
    pytest.param(lambda tmp: tmp / "link" / "wt", ("real", "wt"), id="a symlinked folder is followed"),
    pytest.param(lambda tmp: tmp / "real" / "x" / ".." / "wt", ("real", "wt"), id="a dot dot hop is undone"),
    pytest.param(lambda tmp: tmp / "real" / "gone" / "a" / ".." / "b", ("real", "gone", "b"), id="a missing tail is kept"),
])
def test_the_real_path_follows_a_symlink_and_undoes_dots(tmp_path, given, under_real_tmp):
    (tmp_path / "real" / "wt").mkdir(parents=True)
    (tmp_path / "link").symlink_to(tmp_path / "real")
    files = disk()

    assert files.real_path(given(tmp_path)) == files.real_path(tmp_path).joinpath(*under_real_tmp)


@pytest.mark.parametrize("make, answer", [
    pytest.param(a_link_to_a_file, "{}/target.md", id="a link to a file names its target"),
    pytest.param(a_dangling_link, "{}/gone.md", id="a dangling link names its target"),
    pytest.param(lambda path: path.symlink_to("../elsewhere"), "../elsewhere", id="a relative target is kept as written"),
    pytest.param(a_file, None, id="a file is no link"),
    pytest.param(a_folder, None, id="a folder is no link"),
    pytest.param(nothing, None, id="a missing path is no link"),
])
def test_a_link_names_its_target(tmp_path, make, answer):
    path = tmp_path / "task-a32af745.md"
    make(path)

    assert disk().link_target(path) == (None if answer is None else answer.format(tmp_path))


def test_a_folder_and_a_file_are_listed_and_read_through_their_links(tmp_path):
    (tmp_path / "real").mkdir()
    (tmp_path / "real" / "a.md").write_bytes(b"A\xff")
    (tmp_path / "wt").mkdir()
    (tmp_path / "wt" / "folder").symlink_to(tmp_path / "real")
    (tmp_path / "wt" / "file").symlink_to(tmp_path / "real" / "a.md")
    files = disk()

    assert files.list_names(tmp_path / "wt" / "folder") == ["a.md"]
    assert files.read_bytes(tmp_path / "wt" / "folder" / "a.md") == b"A\xff"
    assert files.read_bytes(tmp_path / "wt" / "file") == b"A\xff"
    assert sorted(files.list_names(tmp_path / "wt")) == ["file", "folder"]


def test_a_link_back_to_its_own_folder_lists_that_folder_and_resolves_to_it(tmp_path):
    (tmp_path / "wt" / "sub").mkdir(parents=True)
    (tmp_path / "wt" / "sub" / "deep.md").write_bytes(b"deep")
    (tmp_path / "wt" / "sub" / "loop").symlink_to(tmp_path / "wt" / "sub")
    files = disk()
    loop = tmp_path / "wt" / "sub" / "loop"

    assert (files.is_folder(loop), files.is_file(loop)) == (True, False)
    assert files.real_path(loop) == files.real_path(tmp_path / "wt" / "sub")
    assert sorted(files.list_names(loop)) == ["deep.md", "loop"]
    assert files.read_bytes(loop / "loop" / "deep.md") == b"deep"


def test_a_link_to_itself_is_neither_a_file_nor_a_folder_and_is_not_read(tmp_path):
    path = tmp_path / "self"
    path.symlink_to(path)
    files = disk()

    assert (files.is_folder(path), files.is_file(path), files.link_target(path)) == (False, False, str(path))
    with pytest.raises(FileNotFoundError):
        files.read_bytes(path)


def test_remove_deletes_a_file(tmp_path):
    plan = tmp_path / "task-a32af745.md"
    plan.write_text("# plan\n", encoding="utf-8")
    sibling = tmp_path / "task-deadbeef.md"
    sibling.write_text("# other\n", encoding="utf-8")

    disk().remove(plan)

    assert (plan.exists(), sibling.read_text(encoding="utf-8")) == (False, "# other\n")


def test_remove_of_a_missing_file_raises(tmp_path):
    gone = tmp_path / "gone.md"

    with pytest.raises(FileNotFoundError, match="No such file or directory") as raised:
        disk().remove(gone)

    assert str(raised.value) == f"[Errno 2] No such file or directory: '{gone}'"
