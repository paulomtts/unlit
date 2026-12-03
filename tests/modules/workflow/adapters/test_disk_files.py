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
