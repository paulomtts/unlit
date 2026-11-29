from collections.abc import Collection, Sequence
from pathlib import PurePath

from unlit.modules.board.domain.errors import RootHeld, RootsMissing
from unlit.modules.board.domain.incoming import IncomingEntry, PlacedEntry
from unlit.modules.board.domain.published import ProjectRecord


def recorded_targets(registered: Sequence[ProjectRecord], entries: Sequence[IncomingEntry],
                     folders: Collection[str]) -> tuple[PlacedEntry, ...]:
    """Where each of `entries`, the entries of a multi-project snapshot, each with its recorded project, lands, in their
    order, and whether the import registers it: the `registered` project with the recorded id, as registered; else, when
    the recorded root is absolute and among `folders`, the roots at which a folder exists, a new project of the four
    recorded fields. `RootHeld` at once for the first entry whose recorded root, compared as a string, is that of a
    registered project of another id; otherwise `RootsMissing` naming, in order, every entry whose root is not absolute
    or holds no folder."""
    placed: list[PlacedEntry] = []
    missing: list[ProjectRecord] = []
    for entry in entries:
        recorded = entry.project
        same = next((record for record in registered if record.id == recorded.id), None)
        holder = next((record for record in registered if record.root_path == recorded.root_path), None)
        if same is not None:
            placed.append(PlacedEntry(same, False, entry))
        elif holder is not None:
            raise RootHeld(recorded, holder)
        elif PurePath(recorded.root_path).is_absolute() and recorded.root_path in folders:
            placed.append(PlacedEntry(recorded, True, entry))
        else:
            missing.append(recorded)
    if missing:
        raise RootsMissing(tuple(missing))
    return tuple(placed)
