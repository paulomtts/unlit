from pathlib import Path

import pytest

from tests.fakes.fake_files import FakeFiles
from unlit.modules.workflow.application.ports.files import Files

PLANS = Path("/repo/plans")
PLAN = PLANS / "task-a32af745.md"
MARKER_LINE = "<!-- task-pipeline: validated -->\n"


@pytest.mark.parametrize("given, when, then", [
    pytest.param(dict(files={PLAN: "# plan\n"}, folders=[PLANS / "old"]), lambda port: sorted(port.list_names(PLANS)),
                 ["old", "task-a32af745.md"], id="the files and folders in a folder are listed by name"),
    pytest.param(dict(folders=[PLANS]), lambda port: port.list_names(PLANS), [], id="an empty folder lists nothing"),
    pytest.param(dict(files={PLAN: "# plan\nü\n"}), lambda port: port.read_text(PLAN), "# plan\nü\n",
                 id="a file's text is read as utf-8"),
    pytest.param(dict(files={PLAN: b"a\r\nb\rc\n"}), lambda port: port.read_text(PLAN), "a\nb\nc\n",
                 id="a windows or old mac line ending is read as a newline"),
])
def test_the_fake_answers(given, when, then):
    port: Files = FakeFiles(**given)
    assert when(port) == then


@pytest.mark.parametrize("given, when, error, message", [
    pytest.param(dict(), lambda port: port.list_names(PLANS), FileNotFoundError,
                 "[Errno 2] No such file or directory: '/repo/plans'", id="a missing folder refuses listing"),
    pytest.param(dict(files={PLANS: "a file"}), lambda port: port.list_names(PLANS), NotADirectoryError,
                 "[Errno 20] Not a directory: '/repo/plans'", id="a file refuses listing"),
    pytest.param(dict(folders=[PLANS], refused={PLANS: PermissionError(13, "Permission denied", str(PLANS))}),
                 lambda port: port.list_names(PLANS), PermissionError, "[Errno 13] Permission denied: '/repo/plans'",
                 id="a refused folder refuses listing"),
    pytest.param(dict(folders=[PLANS]), lambda port: port.read_text(PLAN), FileNotFoundError,
                 "[Errno 2] No such file or directory: '/repo/plans/task-a32af745.md'", id="a missing file refuses reading"),
    pytest.param(dict(folders=[PLAN]), lambda port: port.read_text(PLAN), IsADirectoryError,
                 "[Errno 21] Is a directory: '/repo/plans/task-a32af745.md'", id="a folder refuses reading"),
    pytest.param(dict(files={PLAN: b"\xff\xfe\x00"}), lambda port: port.read_text(PLAN), UnicodeDecodeError,
                 "'utf-8' codec can't decode byte 0xff in position 0: invalid start byte", id="bytes not utf-8 refuse reading"),
    pytest.param(dict(files={PLAN: "# plan"}, refused={PLAN: PermissionError(13, "EACCES: permission denied")}),
                 lambda port: port.read_text(PLAN), PermissionError, "[Errno 13] EACCES: permission denied",
                 id="a refused file refuses reading"),
    pytest.param(dict(folders=[PLAN]), lambda port: port.append_text(PLAN, MARKER_LINE), IsADirectoryError,
                 "[Errno 21] Is a directory: '/repo/plans/task-a32af745.md'", id="a folder refuses appending"),
    pytest.param(dict(), lambda port: port.append_text(PLAN, MARKER_LINE), FileNotFoundError,
                 "[Errno 2] No such file or directory: '/repo/plans/task-a32af745.md'", id="a missing folder refuses appending"),
    pytest.param(dict(files={PLAN: "# plan"}, refused={PLAN: PermissionError(13, "EACCES: permission denied")}),
                 lambda port: port.append_text(PLAN, MARKER_LINE), PermissionError, "[Errno 13] EACCES: permission denied",
                 id="a refused file refuses appending"),
])
def test_the_fake_refuses(given, when, error, message):
    port: Files = FakeFiles(**given)
    with pytest.raises(error) as raised:
        when(port)
    assert (type(raised.value), str(raised.value)) == (error, message)


@pytest.mark.parametrize("given, then", [
    pytest.param(dict(files={PLAN: b"a\r\nb\xff"}), b"a\r\nb\xff\n" + MARKER_LINE.encode("utf-8"),
                 id="appending keeps every byte already there"),
    pytest.param(dict(folders=[PLANS]), b"\n" + MARKER_LINE.encode("utf-8"), id="appending to a missing file creates it"),
])
def test_the_fake_appends(given, then):
    fake = FakeFiles(**given)
    port: Files = fake
    port.append_text(PLAN, "\n" + MARKER_LINE)
    assert fake.files[PLAN] == then
