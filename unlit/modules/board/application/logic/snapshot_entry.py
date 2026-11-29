from collections.abc import Mapping

from unlit.modules.board.domain.errors import SnapshotMalformed

_ENTRY_KEYS = ("project", "cards", "issues", "documents", "comments", "tags", "refs")
_PROJECT_KEYS = ("id", "name", "root_path", "created_at")
_UNKNOWN = "expected a `brd export` object or a `brd tree` snapshot list"
_ENTRY = "malformed snapshot: a project entry must be an object with project, cards, issues, documents, comments, tags, refs"
_PROJECT = "malformed snapshot: an entry's project must be an object with string id, name, root_path, created_at"


def snapshot_entry(raw: object) -> Mapping[str, object]:
    """The one project entry of the format 2 snapshot `raw`, as it is. `SnapshotMalformed` when `raw` is no object with
    `brd_export`; when that is not the integer 2; when `projects` is no list; when an entry, in order, is no object
    holding the seven keys, or its `project` is no object of four string fields; when there is no entry; when there
    are two or more."""
    if not isinstance(raw, dict) or "brd_export" not in raw:
        raise SnapshotMalformed(_UNKNOWN)
    version = raw["brd_export"]
    if type(version) is not int or version != 2:
        raise SnapshotMalformed(f"unsupported brd_export version {version!r}")
    projects = raw.get("projects")
    if not isinstance(projects, list):
        raise SnapshotMalformed(f"malformed snapshot: `projects` must be a list, got {type(projects).__name__}")
    for item in projects:
        _check_entry(item)
    if not projects:
        raise SnapshotMalformed("snapshot has no project entries")
    if len(projects) > 1:
        raise SnapshotMalformed(f"snapshot has {len(projects)} project entries; only a one-project snapshot can be imported")
    return projects[0]


def _check_entry(item: object) -> None:
    if not isinstance(item, dict) or any(key not in item for key in _ENTRY_KEYS):
        raise SnapshotMalformed(_ENTRY)
    project = item["project"]
    if not isinstance(project, dict) or any(not isinstance(project.get(key), str) for key in _PROJECT_KEYS):
        raise SnapshotMalformed(_PROJECT)
