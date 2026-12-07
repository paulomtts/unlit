from unlit.modules.runstore.domain.checkpoint_row import Checkpoint
from unlit.modules.runstore.domain.lease_row import LeaseRow
from unlit.modules.runstore.domain.published import CheckpointEntry, FloorEntry, HolderEntry, SavedEntry


def holder_entry(row: LeaseRow) -> HolderEntry:
    """The holder `row` names: its run, pid, host and last heartbeat."""
    return HolderEntry(row.run_id, row.pid, row.host, row.heartbeat_at)


def saved_entry(row: Checkpoint) -> SavedEntry:
    """`row` as a saved entry, its floor kept when it has one."""
    floor = row.floor
    return SavedEntry(
        row.run_id,
        row.card_id,
        row.seq,
        CheckpointEntry(
            row.workflow,
            row.digest,
            row.reason,
            row.agent,
            row.saved_at,
            None if floor is None else FloorEntry(floor.phase, floor.loop, floor.source_run, floor.floor),
        ),
    )
