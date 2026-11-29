from unlit.modules.board.domain.errors import SnapshotMalformed
from unlit.modules.board.domain.incoming import IncomingEntry


def require_distinct_ids(entry: IncomingEntry) -> None:
    """Nothing when the ids of `entry`'s cards, issues and documents are all distinct; otherwise `SnapshotMalformed`."""
    ids = entry.entity_ids()
    if len(set(ids)) < len(ids):
        raise SnapshotMalformed("snapshot contains duplicate ids")
