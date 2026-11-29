from collections.abc import Collection, Sequence
from typing import Protocol

from unlit.modules.board.domain.incoming import PlacedEntry


class BoardLoader(Protocol):
    def load(self, placed: Sequence[PlacedEntry], replaced: Collection[str]) -> None:
        """Store each of `placed` as contents of its target, all in one atomic step: first each target the import
        registers, in order; then, for each project id of `replaced`, every entity of that project removed with all that
        hangs on it (its cards, issues and documents, their comments and tags, their own blocker edges and references),
        the project itself and other projects' edges into it kept; then each entry's cards (in order, parents first),
        issues and documents as entities of its target, entry after entry; then each entry's blocker edges, comments in
        order, tags and `explicit` references, entry after entry, every field as recorded. Or nothing: a row the store
        refuses (an unknown entity, a value out of range, a key given twice) raises `SnapshotInconsistent` with the
        store's reason."""
        ...
