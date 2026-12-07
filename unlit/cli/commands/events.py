from pathlib import Path

import typer

from unlit.cli.dependencies import runstore_controller
from unlit.cli.terminal import engine_fail, engine_show, whole_number
from unlit.modules.runstore.contract import EventsRefused, EventsShown, ShowEvents


def events(
    ctx: typer.Context,
    run_id: str | None = typer.Argument(None, metavar="RUN", help="The run whose events are read."),
    escalations: bool = typer.Option(
        False,
        "--escalations",
        help="List every run's escalation events (a run_upsert whose status is"
        " escalated) instead of one run's. Not with RUN, --tail or --before-seq.",
    ),
    project: Path | None = typer.Option(
        None,
        "--project",
        help="With --escalations, list only this repository's escalations. A path"
        " that never ran is an empty page.",
    ),
    after_seq: int | None = typer.Option(
        None,
        "--after-seq",
        metavar="<int>",
        parser=whole_number,
        help="List events with a gseq above this (0 or more). To page forward,"
        " pass the last gseq of the previous page.",
    ),
    limit: int | None = typer.Option(
        None, "--limit", metavar="<int>", parser=whole_number, help="List at most this many events (at least 1)."
    ),
    tail: int | None = typer.Option(
        None,
        "--tail",
        metavar="<int>",
        parser=whole_number,
        help="List the run's last N events (at least 1). Not with --after-seq,"
        " --before-seq or --limit.",
    ),
    before_seq: int | None = typer.Option(
        None,
        "--before-seq",
        metavar="<int>",
        parser=whole_number,
        help="List events with a gseq below this (at least 1), the nearest --limit of"
        " them. To page backwards, pass the first gseq of the previous page. Not"
        " with --after-seq or --tail.",
    ),
    pretty: bool = typer.Option(False, "--pretty", help="Indent the JSON envelope."),
) -> None:
    """List one run's events, or every run's escalations, in gseq order, with
    the machine-wide head.

    The run is found by id alone, whichever repository recorded it. Pass the
    last gseq as --after-seq to read the next page, or the first gseq as
    --before-seq (with --limit) to read the previous one; --tail N reads the
    last N. --escalations, given instead of RUN, lists the escalation events
    of every run (or of one --project), paged forward the same way with
    --after-seq and --limit.
    """
    match runstore_controller(ctx).events(ShowEvents(run_id, escalations, project, after_seq, limit, tail, before_seq)):
        case EventsShown(data):
            engine_show(data, pretty=pretty)
        case EventsRefused(kind, message):
            engine_fail(kind, message, pretty=pretty)


def register(cli: typer.Typer) -> None:
    """Add `events` to `cli` as a top-level command."""
    cli.command()(events)
