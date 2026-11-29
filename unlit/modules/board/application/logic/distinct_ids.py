from collections.abc import Sequence

from unlit.modules.board.domain.errors import SnapshotMalformed
from unlit.modules.board.domain.incoming import IncomingEntry


def require_distinct_ids(entries: Sequence[IncomingEntry]) -> None:
    """Nothing when the ids of the cards, issues and documents of all `entries` are all distinct; otherwise
    `SnapshotMalformed`."""
    ids = [entity_id for entry in entries for entity_id in entry.entity_ids()]
    if len(set(ids)) < len(ids):
        raise SnapshotMalformed("snapshot contains duplicate ids")
