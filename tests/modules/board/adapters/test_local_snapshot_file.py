import json
from pathlib import Path

import pytest

from unlit.modules.board.adapters.local_snapshot_file import LocalSnapshotFile
from unlit.modules.board.domain.errors import SnapshotUnreadable
from unlit.platform.files import LocalFiles


def _read(path: Path) -> object:
    return LocalSnapshotFile(LocalFiles()).read(path)


def test_a_json_file_reads_as_its_value_utf8_text_included(tmp_path: Path):
    value = {"brd_export": 2, "projects": [], "name": "café"}
    (tmp_path / "s.json").write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")
    assert _read(tmp_path / "s.json") == value


@pytest.mark.parametrize("prepare, reason", [
    pytest.param(lambda path: None, "[Errno 2] No such file or directory: '{path}'", id="a missing file"),
    pytest.param(lambda path: path.mkdir(), "[Errno 21] Is a directory: '{path}'", id="a directory"),
    pytest.param(lambda path: path.write_text("not json", encoding="utf-8"), "Expecting value: line 1 column 1 (char 0)",
                 id="text that is not JSON"),
    pytest.param(lambda path: path.write_bytes(b"\xff"), "'utf-8' codec can't decode byte 0xff in position 0: invalid start byte",
                 id="bytes that are not UTF-8"),
])
def test_a_file_that_cannot_be_read_as_json_is_unreadable_naming_its_path_and_why(tmp_path: Path, prepare, reason):
    path = tmp_path / "s.json"
    prepare(path)
    with pytest.raises(SnapshotUnreadable) as raised:
        _read(path)
    assert (raised.value.path, raised.value.reason) == (str(path), reason.format(path=path))


def test_a_relative_path_is_read_and_named_as_given():
    with pytest.raises(SnapshotUnreadable) as raised:
        _read(Path("nope.json"))
    assert (raised.value.path, raised.value.reason) == ("nope.json", "[Errno 2] No such file or directory: 'nope.json'")
