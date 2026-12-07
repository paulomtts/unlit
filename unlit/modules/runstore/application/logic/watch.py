from collections.abc import Sequence
from pathlib import Path

from unlit.modules.runstore.application.logic.events import event_line
from unlit.modules.runstore.domain.errors import CliError
from unlit.modules.runstore.domain.event_row import EventRow
from unlit.modules.runstore.domain.watch_read import WatchStart


def check_watch_request(
    run_id: str | None,
    all_runs: bool,
    project: Path | None,
    since: int | None,
    since_seq: int | None,
    from_now: bool,
    follow: bool,
) -> None:
    """`watch`'s checks: raises the first failing one as `CliError`, else returns.

    In this order: `project` with a `run_id`; `project` with `all_runs`; anything but exactly one of `run_id`,
    `all_runs` and `project`; `since` below 0; `since_seq` below 0; `from_now` with `since` given; `from_now` with
    `since_seq` given; `from_now` without `follow`. `None` means "not given"; any other value is given, so an explicit 0
    counts and the empty string is a `run_id`.
    """
    refusals = (
        (project is not None and run_id is not None, "--project cannot be combined with RUN"),
        (project is not None and all_runs, "--project cannot be combined with --all or --all-projects"),
        (
            sum((run_id is not None, all_runs, project is not None)) != 1,
            "give exactly one of RUN_ID, --all (or --all-projects) or --project:"
            " `unlit watch RUN_ID` reads one run, `unlit watch --all` every run of every"
            " project, `unlit watch --project PATH` one repository's runs",
        ),
        (since is not None and since < 0, f"--since must be 0 or more, got {since}"),
        (since_seq is not None and since_seq < 0, f"--since-seq must be 0 or more, got {since_seq}"),
        (
            from_now and since is not None,
            "--from-now and --since are exclusive: --from-now skips the whole"
            " backlog, --since picks where in it to start; give one of them",
        ),
        (
            from_now and since_seq is not None,
            "--from-now and --since-seq are exclusive: --from-now starts at head,"
            " --since-seq resumes after a cursor you already hold; give one of them",
        ),
        (
            from_now and not follow,
            "--from-now needs --follow: it skips the backlog of a stream,"
            " and without --follow there is only the backlog",
        ),
    )
    for refused, message in refusals:
        if refused:
            raise CliError(message)


def start_cursor(head: int, from_now: bool, since_seq: int | None) -> tuple[int, bool]:
    """Where a stream's cursor starts, and whether that is a reset: a `since_seq` above `head` belongs to another
    database, so the cursor resets to `head`; `from_now` also starts at `head`; otherwise it starts at `since_seq`, 0
    when `None`. A `since_seq` equal to `head` is no reset."""
    reset = since_seq is not None and since_seq > head
    if from_now or reset:
        return head, reset
    return since_seq or 0, False


def watch_hello(version: str, start: WatchStart, cursor_reset: bool, runs_dir: Path) -> dict[str, object]:
    """The first line of `watch --follow`, under `schema` 2, with exactly these seven keys: `event`, `schema`,
    `am` (the installed version), `head` and `store_id` (as the start read them), `cursor_reset`, and `runs_dir` as
    text. The order of the dict is no contract: the line is printed with its keys sorted."""
    return {
        "event": "watch",
        "schema": 2,
        "am": version,
        "head": start.head,
        "cursor_reset": cursor_reset,
        "store_id": start.store_id,
        "runs_dir": str(runs_dir),
    }


def watch_lines(rows: Sequence[EventRow], since: int) -> list[dict[str, object]]:
    """`event_line(row)` for each row whose per-run `run_seq` is above `since`, in the given order. A row the journal
    line refuses raises `RefusedValueError` of kind `ValidationError`."""
    return [event_line(row) for row in rows if row.run_seq > since]
