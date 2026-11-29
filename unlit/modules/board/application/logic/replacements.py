from collections.abc import Mapping, Sequence

from unlit.modules.board.domain.incoming import IncomingEntry, PlacedEntry
from unlit.modules.board.domain.published import Removed, Replacement

_NOTHING = Removed(0, 0, 0, 0)


def replacements(placed: Sequence[PlacedEntry], held: Mapping[str, Removed]) -> tuple[Replacement, ...]:
    """The replacements an import makes, in the order of `placed`: each target the import does not register whose
    counts in `held`, by project id, are not all zero, with those counts as removed and its entry's cards, issues,
    documents and comments as added."""
    return tuple(Replacement(item.target, held[item.target.id], _added(item.entry)) for item in placed
                 if not item.registered and held[item.target.id] != _NOTHING)


def _added(entry: IncomingEntry) -> Removed:
    return Removed(len(entry.cards), len(entry.issues), len(entry.documents), len(entry.comments))
