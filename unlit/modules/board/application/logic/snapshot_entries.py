from collections.abc import Mapping

from unlit.modules.board.domain.errors import SnapshotMalformed

_BODY_KEYS = ("cards", "issues", "documents", "comments", "tags", "refs")
_ENTRY_KEYS = ("project", *_BODY_KEYS)
_PROJECT_KEYS = ("id", "name", "root_path", "created_at")
_UNKNOWN = "expected a `brd export` object or a `brd tree` snapshot list"
_ENTRY = "malformed snapshot: a project entry must be an object with project, cards, issues, documents, comments, tags, refs"
_PROJECT = "malformed snapshot: an entry's project must be an object with string id, name, root_path, created_at"


def snapshot_entries(raw: object) -> tuple[Mapping[str, object], ...]:
    """The project entries of the snapshot `raw`, in file order, as they are. `raw` is unwrapped once first: an object
    whose `data` is an object stands for that `data`. An object with `brd_export` the integer 2 is format 2, its
    `projects`; the integer 1 is format 1, one entry with no `project` holding those of the six body keys the object
    has; any other `brd_export` is `SnapshotMalformed`. Otherwise the value's `data`, when it is an object with that key,
    else the value itself, is a tree: one entry whose `cards` are that list, `SnapshotMalformed` when it is no list. A
    format 2 snapshot is `SnapshotMalformed` when `projects` is no list, when an entry, in order, is no object holding
    the seven keys or its `project` no object of four string fields, when there is no entry, and when two entries record one id,
    then (all ids compared first) one root_path, the first repeat in file order named."""
    value = raw["data"] if isinstance(raw, dict) and isinstance(raw.get("data"), dict) else raw
    if isinstance(value, dict) and "brd_export" in value:
        version = value["brd_export"]
        if type(version) is int and version == 2:
            return _projects(value)
        if type(version) is int and version == 1:
            return ({key: value[key] for key in _BODY_KEYS if key in value},)
        raise SnapshotMalformed(f"unsupported brd_export version {version!r}")
    cards = value["data"] if isinstance(value, dict) and "data" in value else value
    if not isinstance(cards, list):
        raise SnapshotMalformed(_UNKNOWN)
    return ({"cards": cards},)


def _projects(value: Mapping[str, object]) -> tuple[Mapping[str, object], ...]:
    projects = value.get("projects")
    if not isinstance(projects, list):
        raise SnapshotMalformed(f"malformed snapshot: `projects` must be a list, got {type(projects).__name__}")
    for item in projects:
        _check_entry(item)
    if not projects:
        raise SnapshotMalformed("snapshot has no project entries")
    for key in ("id", "root_path"):
        _require_distinct(projects, key)
    return tuple(projects)


def _require_distinct(projects: list[Mapping[str, Mapping[str, str]]], key: str) -> None:
    seen: set[str] = set()
    for item in projects:
        recorded = item["project"][key]
        if recorded in seen:
            raise SnapshotMalformed(f"snapshot has two project entries with {key} {recorded}")
        seen.add(recorded)


def _check_entry(item: object) -> None:
    if not isinstance(item, dict) or any(key not in item for key in _ENTRY_KEYS):
        raise SnapshotMalformed(_ENTRY)
    project = item["project"]
    if not isinstance(project, dict) or any(not isinstance(project.get(key), str) for key in _PROJECT_KEYS):
        raise SnapshotMalformed(_PROJECT)
