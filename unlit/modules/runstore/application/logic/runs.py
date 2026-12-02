from unlit.modules.runstore.application.logic.status import lease_fields
from unlit.modules.runstore.domain.run_summary import RunLease
from unlit.modules.runstore.domain.runs_read import RunsEntry, RunsRead


def runs_payload(read: RunsRead) -> dict[str, object]:
    """`runs`' payload: `runs`, one entry per run in the read's order, then `as_of_seq` and `store_id` as read.

    An entry is the run's summary dumped with `lease` set: `None` without a lease row, else `lease_fields` of it (so
    `status`' `control.lease` without `acquired_at`). Values keep their `Path` and `datetime` objects.
    """
    return {"runs": [_entry(entry) for entry in read.entries], "as_of_seq": read.as_of_seq, "store_id": read.store_id}


def _entry(entry: RunsEntry) -> dict[str, object]:
    shown = None if entry.lease is None else RunLease(**lease_fields(entry.lease, entry.live))
    return entry.summary.model_copy(update={"lease": shown}).model_dump()
