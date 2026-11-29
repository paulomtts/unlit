from typing import Protocol

from unlit.modules.board.domain.incoming import IncomingEntry
from unlit.modules.board.domain.published import ProjectRecord


class BoardLoader(Protocol):
    def load(self, project: ProjectRecord, register: bool, entry: IncomingEntry) -> None:
        """Store `entry` as the contents of `project`, all in one atomic step: with `register` the project itself first,
        then each card (in order, parents first), issue and document as an entity of it, then each card's blocker edges,
        the comments in order, the tags and the `explicit` references, every field as recorded; or nothing, a row the
        store refuses (an unknown entity, a value out of range, a key given twice) raising `SnapshotInconsistent` with the
        store's reason."""
        ...
