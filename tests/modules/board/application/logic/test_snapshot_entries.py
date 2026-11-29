import pytest

from unlit.modules.board.application.logic.snapshot_entries import snapshot_entries
from unlit.modules.board.domain.errors import SnapshotMalformed

OLD = "2026-01-02T03:04:05.000006+00:00"
PROJECT = {"id": "5e5e5e5e-5e5e-45e5-85e5-5e5e5e5e5e5e", "name": "source", "root_path": "/r/source", "created_at": OLD}
NODE = {"id": "c1c1c1c1-c1c1-4c1c-8c1c-c1c1c1c1c1c1", "title": "t", "status": "todo", "created_at": OLD, "updated_at": OLD}
UNKNOWN = "expected a `brd export` object or a `brd tree` snapshot list"
ENTRY = "malformed snapshot: a project entry must be an object with project, cards, issues, documents, comments, tags, refs"
RECORDED = "malformed snapshot: an entry's project must be an object with string id, name, root_path, created_at"
A = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
B = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"


def _entry(**more) -> dict:
    return {"project": dict(PROJECT), "cards": [], "issues": [], "documents": [], "comments": [], "tags": [], "refs": [], **more}


def _without(record: dict, key: str) -> dict:
    return {name: value for name, value in record.items() if name != key}


def _v2(*entries) -> dict:
    return {"brd_export": 2, "projects": list(entries)}


def _at(project_id: str, root_path: str) -> dict:
    return {**PROJECT, "id": project_id, "root_path": root_path}


@pytest.mark.parametrize("raw, detail", [
    pytest.param({"hello": 1}, UNKNOWN, id="an object without brd_export or data is no snapshot (brd test_snapshot.py:148)"),
    pytest.param("x", UNKNOWN, id="a string is no snapshot"),
    pytest.param(5, UNKNOWN, id="a number is no snapshot"),
    pytest.param(None, UNKNOWN, id="null is no snapshot"),
    pytest.param({"data": "x"}, UNKNOWN, id="an object whose data is a string"),
    pytest.param({"data": 5}, UNKNOWN, id="an object whose data is a number"),
    pytest.param({"ok": True, "data": {"hello": 1}}, UNKNOWN, id="an envelope around no snapshot"),
    pytest.param({"data": {"data": _v2(_entry())}}, UNKNOWN, id="unwrapped only once (brd snapshot.py:178)"),
    pytest.param({"brd_export": 99}, "unsupported brd_export version 99", id="an unknown version (brd test_snapshot.py:148)"),
    pytest.param({"ok": True, "data": {"brd_export": 7}}, "unsupported brd_export version 7",
                 id="the version is read inside the envelope"),
    pytest.param({"brd_export": "2"}, "unsupported brd_export version '2'", id="the string 2 is not the version"),
    pytest.param({"brd_export": 2.0}, "unsupported brd_export version 2.0", id="the float 2.0 is not the version"),
    pytest.param({"brd_export": 1.0}, "unsupported brd_export version 1.0", id="the float 1.0 is not format 1"),
    pytest.param({"brd_export": True}, "unsupported brd_export version True", id="true is neither 1 nor 2"),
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
    pytest.param(_v2(_entry(), _entry(project=_at(PROJECT["id"], "/r/b"))), f"snapshot has two project entries with id {PROJECT['id']}",
                 id="two entries with one id (brd snapshot.py:225)"),
    pytest.param(_v2(_entry(), _entry(project=_at(A, "/r/source"))), "snapshot has two project entries with root_path /r/source",
                 id="two entries with one root (brd snapshot.py:235)"),
    pytest.param(_v2(_entry(), _entry()), f"snapshot has two project entries with id {PROJECT['id']}",
                 id="one id and one root both repeated: the id is named, ids being compared first"),
    pytest.param(_v2(_entry(project=_at(A, "/r/a")), _entry(project=_at(B, "/r/b")), _entry(project=_at(B, "/r/c")),
                     _entry(project=_at(A, "/r/d"))), f"snapshot has two project entries with id {B}",
                 id="the first repeat in file order is named"),
    pytest.param(_v2(_entry(project=_at(A, "/r/a")), _entry(project=_at(B, "/r/b")), _entry(project=_at(B, "/r/b"))),
                 f"snapshot has two project entries with id {B}", id="three entries, the second and third repeating"),
    pytest.param(_v2(_entry(), _entry(), 5), ENTRY, id="a malformed third entry is answered before a repeated id of the first two"),
    pytest.param(_v2(_entry(), 5), ENTRY, id="every entry is checked before the count"),
])
def test_snapshot_entries_refuses(raw, detail):
    with pytest.raises(SnapshotMalformed) as raised:
        snapshot_entries(raw)
    assert raised.value.detail == detail


@pytest.mark.parametrize("raw, expected", [
    pytest.param(_v2(_entry(extra="kept")), (_entry(extra="kept"),), id="format 2: its one entry as it is"),
    pytest.param({"ok": True, "data": _v2(_entry())}, (_entry(),), id="a full envelope around format 2 (brd test_snapshot.py:132)"),
    pytest.param({"data": _v2(_entry())}, (_entry(),), id="an object whose data is format 2, with no ok"),
    pytest.param({"ok": False, "data": _v2(_entry())}, (_entry(),), id="whatever ok holds"),
    pytest.param({"brd_export": 1, "cards": [NODE], "projects": 5, "other": 1}, ({"cards": [NODE]},),
                 id="format 1: the body keys it has, its projects ignored (brd test_snapshot.py:538)"),
    pytest.param({"brd_export": 1}, ({},), id="format 1 with no body key"),
    pytest.param({"brd_export": 1, "cards": 5, "tags": []}, ({"cards": 5, "tags": []},),
                 id="format 1 body values are judged with the records"),
    pytest.param([NODE], ({"cards": [NODE]},), id="a bare tree list (brd test_snapshot.py:125)"),
    pytest.param([], ({"cards": []},), id="an empty tree list"),
    pytest.param({"ok": True, "data": [NODE]}, ({"cards": [NODE]},), id="a tree envelope (brd test_cli.py:685)"),
    pytest.param({"data": {"data": [NODE]}}, ({"cards": [NODE]},), id="unwrapped once, then the data list is a tree"),
    pytest.param({"brd_export": 2, "data": {"brd_export": 1}}, ({},),
                 id="an object whose data is an object is unwrapped even beside brd_export (brd oddity)"),
    pytest.param(_v2(_entry(project=_at(A, "/r/a")), _entry(project=_at(B, "/r/b"))),
                 (_entry(project=_at(A, "/r/a")), _entry(project=_at(B, "/r/b"))),
                 id="two entries, in file order (brd test_snapshot.py:702)"),
])
def test_snapshot_entries(raw, expected):
    assert snapshot_entries(raw) == expected
