from collections.abc import Sequence
from pathlib import PurePath

from unlit.modules.board.domain.incoming import IncomingEntry, PlacedEntry
from unlit.modules.board.domain.published import Owner, ProjectRecord


def import_target(owner: Owner | None, registered: Sequence[ProjectRecord], entry: IncomingEntry, cwd: PurePath, fresh: str,
                  now: str | None) -> PlacedEntry:
    """Where `entry`, the one entry of a snapshot, lands, and whether the import registers it: the `registered` record
    of `owner`, the project of the working directory `cwd`, when there is one. Otherwise a new project at `cwd`: with a
    recorded project, its name and `created_at`, and its id unless a registered project has it, then `fresh`; with none,
    `fresh`, the last part of `cwd`, and `now`, given only then."""
    if owner is not None:
        return PlacedEntry(next(record for record in registered if record.id == owner.id), False, entry)
    recorded = entry.project
    if recorded is None:
        return PlacedEntry(ProjectRecord(id=fresh, name=cwd.name, root_path=str(cwd), created_at=now), True, entry)
    taken = any(record.id == recorded.id for record in registered)
    target = ProjectRecord(id=fresh if taken else recorded.id, name=recorded.name, root_path=str(cwd), created_at=recorded.created_at)
    return PlacedEntry(target, True, entry)
