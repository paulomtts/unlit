import pytest

from unlit.modules.board.application.logic.snapshot_entry import snapshot_entry
from unlit.modules.board.domain.errors import SnapshotMalformed

OLD = "2026-01-02T03:04:05.000006+00:00"
PROJECT = {"id": "5e5e5e5e-5e5e-45e5-85e5-5e5e5e5e5e5e", "name": "source", "root_path": "/r/source", "created_at": OLD}
UNKNOWN = "expected a `brd export` object or a `brd tree` snapshot list"
ENTRY = "malformed snapshot: a project entry must be an object with project, cards, issues, documents, comments, tags, refs"
RECORDED = "malformed snapshot: an entry's project must be an object with string id, name, root_path, created_at"


def _entry(**more) -> dict:
    return {"project": dict(PROJECT), "cards": [], "issues": [], "documents": [], "comments": [], "tags": [], "refs": [], **more}


def _without(record: dict, key: str) -> dict:
    return {name: value for name, value in record.items() if name != key}


def _v2(*entries) -> dict:
    return {"brd_export": 2, "projects": list(entries)}


@pytest.mark.parametrize("raw, detail", [
    pytest.param({"hello": 1}, UNKNOWN, id="an object without brd_export is no export (brd test_snapshot.py:148)"),
    pytest.param([], UNKNOWN, id="a list is refused in this slice, as brd words it"),
    pytest.param("x", UNKNOWN, id="a string is no export"),
    pytest.param(5, UNKNOWN, id="a number is no export"),
    pytest.param(None, UNKNOWN, id="null is no export"),
    pytest.param({"ok": True, "data": _v2(_entry())}, UNKNOWN, id="a full envelope is refused in this slice"),
    pytest.param({"brd_export": 99}, "unsupported brd_export version 99", id="an unknown version (brd test_snapshot.py:148)"),
    pytest.param({"brd_export": 1, "cards": []}, "unsupported brd_export version 1", id="format 1 is refused in this slice"),
    pytest.param({"brd_export": "2"}, "unsupported brd_export version '2'", id="the string 2 is not the version"),
    pytest.param({"brd_export": 2.0}, "unsupported brd_export version 2.0", id="the float 2.0 is not the version"),
    pytest.param({"brd_export": True}, "unsupported brd_export version True", id="true is not the version"),
    pytest.param({"brd_export": None}, "unsupported brd_export version None", id="null is not the version"),
    pytest.param({"brd_export": 2}, "malformed snapshot: `projects` must be a list, got NoneType", id="projects missing"),
    pytest.param({"brd_export": 2, "projects": "x"}, "malformed snapshot: `projects` must be a list, got str",
                 id="projects not a list"),
    pytest.param(_v2(5), ENTRY, id="an entry that is not an object (brd test_snapshot.py:255)"),
    pytest.param(_v2({"project": dict(PROJECT), "cards": []}), ENTRY, id="an entry missing keys (brd test_snapshot.py:255)"),
    pytest.param(_v2(_without(_entry(), "project")), ENTRY, id="an entry without project"),
    pytest.param(_v2(_entry(project=5)), RECORDED, id="a project that is not an object"),
    pytest.param(_v2(_entry(project=_without(PROJECT, "root_path"))), RECORDED,
                 id="a project without root_path (brd test_snapshot.py:269)"),
    pytest.param(_v2(_entry(project={**PROJECT, "id": 5})), RECORDED, id="a project whose id is not a string"),
    pytest.param(_v2(), "snapshot has no project entries", id="no entries (brd test_snapshot.py:317)"),
    pytest.param(_v2(_entry(), _entry()), "snapshot has 2 project entries; only a one-project snapshot can be imported",
                 id="two entries are refused in this slice"),
    pytest.param(_v2(_entry(), 5), ENTRY, id="every entry is checked before the count"),
])
def test_snapshot_entry_refuses(raw, detail):
    with pytest.raises(SnapshotMalformed) as raised:
        snapshot_entry(raw)
    assert raised.value.detail == detail


def test_the_one_entry_of_a_format_2_snapshot_is_answered_as_it_is():
    entry = _entry(extra="kept")
    assert snapshot_entry(_v2(entry)) == entry
