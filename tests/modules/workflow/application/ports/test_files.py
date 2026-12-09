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


@pytest.mark.parametrize("given, path, answer", [
    pytest.param(dict(folders=[PLANS]), PLANS, True, id="a folder is a folder"),
    pytest.param(dict(files={PLAN: "# plan"}), PLAN, False, id="a file is not a folder"),
    pytest.param(dict(), PLANS, False, id="a missing path is not a folder"),
    pytest.param(dict(folders=[PLANS]), PLANS / "x" / "..", True, id="a folder spelled with a dot dot is a folder"),
])
def test_the_fake_says_whether_a_path_is_a_folder(given, path, answer):
    port: Files = FakeFiles(**given)
    assert port.is_folder(path) is answer


@pytest.mark.parametrize("first, second, answer", [
    pytest.param(PLANS, PLANS, True, id="one path"),
    pytest.param(PLANS, Path("/repo/plans/./"), True, id="a trailing dot and separator"),
    pytest.param(PLANS, PLANS / "x" / "..", True, id="a dot dot component"),
    pytest.param(PLANS, Path("/repo/other"), False, id="two different paths"),
])
def test_the_fake_says_whether_two_paths_are_one_place(first, second, answer):
    port: Files = FakeFiles()
    assert port.same_place(first, second) is answer


def test_the_fake_records_every_question():
    fake = FakeFiles(folders=[PLANS])

    fake.is_folder(PLANS)
    fake.same_place(PLANS, PLAN)
    fake.is_file(PLAN)
    fake.real_path(PLANS / ".." / "plans")

    assert fake.asked == [("is_folder", "/repo/plans"), ("same_place", "/repo/plans", "/repo/plans/task-a32af745.md"),
                          ("is_file", "/repo/plans/task-a32af745.md"), ("real_path", "/repo/plans/../plans")]


def test_the_fake_reads_bytes_untouched():
    fake = FakeFiles(files={PLAN: b"a\r\nb\xff"})
    port: Files = fake

    assert port.read_bytes(PLAN) == b"a\r\nb\xff"
    assert fake.read == [PLAN]


@pytest.mark.parametrize("given, error, message", [
    pytest.param(dict(folders=[PLANS]), FileNotFoundError, "[Errno 2] No such file or directory: '/repo/plans/task-a32af745.md'",
                 id="a missing file"),
    pytest.param(dict(folders=[PLAN]), FileNotFoundError, "[Errno 2] No such file or directory: '/repo/plans/task-a32af745.md'",
                 id="a folder"),
    pytest.param(dict(files={PLAN: "# plan"}, refused={PLAN: PermissionError(13, "EACCES: permission denied")}),
                 PermissionError, "[Errno 13] EACCES: permission denied", id="a refused file"),
])
def test_the_fake_refuses_bytes(given, error, message):
    port: Files = FakeFiles(**given)

    with pytest.raises(error) as raised:
        port.read_bytes(PLAN)

    assert (type(raised.value), str(raised.value)) == (error, message)


@pytest.mark.parametrize("given, path, answer", [
    pytest.param(dict(files={PLAN: "# plan"}), PLAN, True, id="a file is a file"),
    pytest.param(dict(folders=[PLAN]), PLAN, False, id="a folder is not a file"),
    pytest.param(dict(), PLAN, False, id="a missing path is not a file"),
    pytest.param(dict(files={PLAN: "# plan"}), PLANS / "x" / ".." / "task-a32af745.md", True,
                 id="a file spelled with a dot dot is a file"),
])
def test_the_fake_says_whether_a_path_is_a_file(given, path, answer):
    port: Files = FakeFiles(**given)
    assert port.is_file(path) is answer


@pytest.mark.parametrize("path, real", [
    pytest.param(Path("/repo/x/../plans/./a.md"), Path("/repo/plans/a.md"), id="dot and dot dot are undone"),
    pytest.param(Path("/repo/plans"), Path("/repo/plans"), id="a plain path is kept"),
])
def test_the_fake_real_path_undoes_dots(path, real):
    port: Files = FakeFiles()
    assert port.real_path(path) == real


def test_fake_files_follows_links_when_given_them():
    real = Path("/l/real")
    wt = Path("/l/wt")
    fake = FakeFiles(
        files={real / "a.md": b"A"},
        folders=[wt],
        links={wt / "link": real, wt / "twice": wt / "link", wt / "file": real / "a.md"},
    )
    port: Files = fake

    assert port.real_path(wt / "link" / "a.md") == real / "a.md"
    assert port.real_path(wt / "twice") == real
    assert port.real_path(wt / "file") == real / "a.md"
    assert port.real_path(wt / "plain") == wt / "plain"
    assert (port.is_folder(wt / "link"), port.is_file(wt / "link")) == (True, False)
    assert (port.is_folder(wt / "file"), port.is_file(wt / "file")) == (False, True)
    assert port.is_file(wt / "twice" / "a.md") is True
    assert port.list_names(wt) == ["file", "link", "twice"]
    assert port.list_names(wt / "twice") == ["a.md"]
    assert port.read_bytes(wt / "twice" / "a.md") == b"A"
    assert port.read_bytes(wt / "file") == b"A"
    assert fake.listed == [wt, wt / "twice"]
    assert fake.read == [wt / "twice" / "a.md", wt / "file"]


def test_the_fake_names_a_link_s_target_and_none_for_anything_else():
    wt = Path("/l/wt")
    fake = FakeFiles(files={wt / "a.md": b"A"}, links={wt / "link": Path("/l/real"), wt / "rel": Path("../up")})
    port: Files = fake

    assert [port.link_target(wt / name) for name in ("link", "rel", "a.md", "missing")] == ["/l/real", "../up", None, None]
    assert port.link_target(wt / "link" / "inside") is None
    assert fake.asked[-5:] == [("link_target", str(wt / name)) for name in ("link", "rel", "a.md", "missing", "link/inside")]
