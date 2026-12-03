from operator import methodcaller
from pathlib import Path

import pytest

from tests.fakes.fake_dispatch_files import FakeDispatchFiles
from unlit.modules.workflow.application.ports.dispatch_files import DispatchFiles

ATTEMPT = Path("/data/unlit/runs/r1/bf8e415b/explore.1")
RESULT = ATTEMPT / "result.json"
PROMPT = ATTEMPT / "prompt.txt"
REFUSED = PermissionError(13, "Permission denied")


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"folders": {ATTEMPT}}, methodcaller("is_folder", ATTEMPT), True, id="a held folder is a folder"),
    pytest.param({}, methodcaller("is_folder", ATTEMPT), False, id="an unknown path is no folder"),
    pytest.param({"files": {RESULT: b"{}"}}, methodcaller("is_folder", RESULT), False, id="a held file is no folder"),
    pytest.param({"files": {RESULT: b"{}"}}, methodcaller("is_file", RESULT), True, id="a held file is a file"),
    pytest.param({"files": {RESULT: REFUSED}}, methodcaller("is_file", RESULT), True,
                 id="an unreadable held file is still a file"),
    pytest.param({"folders": {ATTEMPT}}, methodcaller("is_file", ATTEMPT), False, id="a held folder is no file"),
    pytest.param({}, methodcaller("is_file", RESULT), False, id="an unknown path is no file"),
    pytest.param({"files": {RESULT: "café ✓\n".encode()}}, methodcaller("read_text", RESULT), "café ✓\n",
                 id="held bytes are read as utf-8 text"),
])
def test_the_fake(given, when, then):
    port: DispatchFiles = FakeDispatchFiles(**given)
    assert when(port) == then


@pytest.mark.parametrize("given, text", [
    pytest.param({"folders": {ATTEMPT}}, "first prompt\n", id="a write into a known folder reads back"),
    pytest.param({"folders": {ATTEMPT}, "files": {PROMPT: b"from attempt 1\n"}}, "second prompt\n",
                 id="a write replaces the file there"),
])
def test_a_written_file_reads_back(given, text):
    port: DispatchFiles = FakeDispatchFiles(**given)

    port.write_text(PROMPT, text)

    assert port.read_text(PROMPT) == text


@pytest.mark.parametrize("given, when, error", [
    pytest.param({"files": {RESULT: b"\xff\xfe not utf-8"}}, methodcaller("read_text", RESULT), UnicodeDecodeError,
                 id="held bytes that are not utf-8 raise UnicodeDecodeError"),
    pytest.param({"files": {RESULT: REFUSED}}, methodcaller("read_text", RESULT), PermissionError,
                 id="a held error raises on read"),
    pytest.param({}, methodcaller("read_text", RESULT), FileNotFoundError, id="an unknown file raises on read"),
    pytest.param({"folders": {ATTEMPT}}, methodcaller("read_text", ATTEMPT), IsADirectoryError,
                 id="a folder raises on read"),
    pytest.param({}, methodcaller("write_text", PROMPT, "x"), FileNotFoundError,
                 id="a write into an unknown folder raises"),
    pytest.param({"folders": {ATTEMPT}, "files": {PROMPT: REFUSED}}, methodcaller("write_text", PROMPT, "x"),
                 PermissionError, id="a held error raises on write"),
    pytest.param({"files": {ATTEMPT: REFUSED}}, methodcaller("make_folder", ATTEMPT), PermissionError,
                 id="a held error raises on make folder"),
    pytest.param({"files": {ATTEMPT: b"{}"}}, methodcaller("make_folder", ATTEMPT), FileExistsError,
                 id="a held file in the way raises on make folder"),
])
def test_the_fake_refuses(given, when, error):
    port: DispatchFiles = FakeDispatchFiles(**given)
    with pytest.raises(error):
        when(port)


def test_a_write_into_an_unknown_folder_adds_no_folder_and_no_file():
    fake = FakeDispatchFiles()

    with pytest.raises(FileNotFoundError):
        fake.write_text(PROMPT, "x")

    assert (fake.folders, fake.files, fake.writes) == (set(), {}, [])




@pytest.mark.parametrize("given, then", [
    pytest.param({}, {ATTEMPT, *ATTEMPT.parents}, id="a folder is made with its parents"),
    pytest.param({"folders": {ATTEMPT}}, {ATTEMPT, *ATTEMPT.parents}, id="an existing folder is kept"),
])
def test_make_folder(given, then):
    fake = FakeDispatchFiles(**given)
    port: DispatchFiles = fake

    port.make_folder(ATTEMPT)

    assert (fake.folders, fake.calls[-1]) == (then, ("make_folder", ATTEMPT))


def test_a_made_folder_takes_a_write():
    port: DispatchFiles = FakeDispatchFiles()

    port.make_folder(ATTEMPT)
    port.write_text(PROMPT, "first prompt\n")

    assert port.read_text(PROMPT) == "first prompt\n"
