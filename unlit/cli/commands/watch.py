from collections.abc import Iterator
from pathlib import Path

import typer

from unlit.cli.dependencies import runstore_controller
from unlit.cli.terminal import engine_fail, engine_show, silence_stdout, stream_fail, stream_line, whole_number
from unlit.modules.runstore.contract import WatchBroken, WatchEvents, WatchFollowing, WatchRefused, WatchShown


def watch(
    ctx: typer.Context,
    run_id: str | None = typer.Argument(
        None,
        metavar="[RUN_ID]",
        help="The run whose events are read. Omit it and pass --all,"
        " --all-projects or --project.",
    ),
    all_runs: bool = typer.Option(False, "--all", help="Read every run's events, of every project."),
    all_projects: bool = typer.Option(
        False,
        "--all-projects",
        help="Read every run's events, of every project (the same as --all).",
    ),
    project: Path | None = typer.Option(
        None,
        "--project",
        metavar="PATH",
        help="Read only the runs of this repository. A path that never ran has"
        " no events.",
    ),
    since: int | None = typer.Option(
        None,
        "--since",
        metavar="SEQ",
        parser=whole_number,
        help="Only events whose per-run seq is greater than SEQ (default 0);"
        " across runs, each run's own seq.",
    ),
    follow: bool = typer.Option(
        False,
        "--follow",
        help="Keep printing events, one JSON object per line, until interrupted.",
    ),
    since_seq: int | None = typer.Option(
        None,
        "--since-seq",
        metavar="GSEQ",
        parser=whole_number,
        help="Only events whose global gseq is greater than GSEQ: resume after"
        " the last gseq you read. Exclusive with --from-now.",
    ),
    from_now: bool = typer.Option(
        False,
        "--from-now",
        help=(
            "With --follow, skip the backlog: print only events appended after"
            " the command starts. Exclusive with --since and --since-seq."
        ),
    ),
    pretty: bool = typer.Option(False, "--pretty", help="Indent the JSON envelope."),
) -> None:
    """Print a run's events, every run's, or one repository's, once as one
    envelope, in gseq order. Each event is a journal line plus its gseq.

    With --follow, print a hello line and then each event as its own line of
    JSON, the backlog first and then new ones as they are recorded, until
    interrupted. With --follow --from-now, the backlog is skipped and only
    events recorded after the start are printed. With --since-seq GSEQ, only
    events whose gseq is above GSEQ are printed, once or as a stream: pass
    the last gseq you read to resume. A refusal is still one envelope at
    exit 3, printed before any stream line.
    """
    command = WatchEvents(run_id, all_runs or all_projects, project, since, follow, since_seq, from_now)
    match runstore_controller(ctx).watch(command):
        case WatchShown(data):
            engine_show(data, pretty=pretty)
        case WatchRefused(kind, message):
            engine_fail(kind, message, pretty=pretty)
        case WatchFollowing(hello, lines):
            _stream(hello, lines)


def _stream(hello: dict[str, object], lines: Iterator[dict[str, object] | WatchBroken]) -> None:
    try:
        stream_line(hello)
        for line in lines:
            if isinstance(line, WatchBroken):
                stream_fail("watch", line.message)
            stream_line(line)
    except KeyboardInterrupt:
        return
    except BrokenPipeError:
        silence_stdout()
        return


def register(cli: typer.Typer) -> None:
    """Add `watch` to `cli` as a top-level command."""
    cli.command()(watch)
