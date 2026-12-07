from pathlib import Path

from unlit.modules.runstore.domain.errors import CliError, RefusedValueError
from unlit.modules.runstore.domain.event_row import EventRow
from unlit.modules.runstore.domain.events_read import EventsRead


def check_events_request(
    run_id: str | None,
    escalations: bool,
    project: Path | None,
    after_seq: int | None,
    limit: int | None,
    tail: int | None,
    before_seq: int | None,
) -> None:
    """`events`' checks: raises the first failing one as `CliError`, else returns.

    In this order: the values (`limit` below 1, `after_seq` below 0, `tail` below 1, `before_seq` below 1); the form
    (`escalations` with a `run_id`, a `project` without `escalations`, neither `escalations` nor a `run_id`,
    `escalations` with `tail`, with `before_seq`); then the run window's combinations (`tail` with `after_seq`, with
    `before_seq`, with `limit`, and `before_seq` with `after_seq`). `None` means "not given"; any other value is given,
    so an explicit `after_seq` of 0 counts and the empty string is a `run_id`.
    """
    refusals = (
        (limit is not None and limit < 1, f"--limit must be at least 1, got {limit}"),
        (after_seq is not None and after_seq < 0, f"--after-seq must be 0 or more, got {after_seq}"),
        (tail is not None and tail < 1, f"--tail must be at least 1, got {tail}"),
        (before_seq is not None and before_seq < 1, f"--before-seq must be at least 1, got {before_seq}"),
        (escalations and run_id is not None, "--escalations cannot be combined with RUN"),
        (project is not None and not escalations, "--project requires --escalations"),
        (not escalations and run_id is None, "RUN is required unless --escalations is given"),
        (escalations and tail is not None, "--escalations cannot be combined with --tail"),
        (escalations and before_seq is not None, "--escalations cannot be combined with --before-seq"),
        (tail is not None and after_seq is not None, "--tail cannot be combined with --after-seq"),
        (tail is not None and before_seq is not None, "--tail cannot be combined with --before-seq"),
        (tail is not None and limit is not None, "--tail cannot be combined with --limit"),
        (before_seq is not None and after_seq is not None, "--before-seq cannot be combined with --after-seq"),
    )
    for refused, message in refusals:
        if refused:
            raise CliError(message)


def event_line(row: EventRow) -> dict[str, object]:
    """One `events` line: `row`'s journal line dumped in JSON mode (its `seq` the row's `run_seq`, its `event` the row's
    `kind`) plus `gseq`, the row's global `seq`. A row the journal line refuses raises
    `RefusedValueError` of kind `ValidationError`."""
    with RefusedValueError.raising():
        line = row.journal_line()
    return {**line.model_dump(mode="json"), "gseq": row.seq}


def events_payload(read: EventsRead) -> dict[str, object]:
    """`events`' payload: `events`, one line per row in the read's order, and `head` as read; nothing else."""
    return {"events": [event_line(row) for row in read.rows], "head": read.head}
