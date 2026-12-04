from collections.abc import Iterator
from pathlib import Path

import typer

from unlit.cli.dependencies import runstore_controller
from unlit.cli.terminal import engine_fail, engine_show, silence_stdout, stream_fail, stream_line, whole_number
from unlit.modules.runstore.contract import LogsBroken, LogsFollowing, LogsRefused, LogsShown, ShowLogs


def logs(
    ctx: typer.Context,
    run_id: str = typer.Argument(..., metavar="RUN_ID", help="The run to read."),
    card: str = typer.Argument(..., metavar="CARD", help="The subtask card id."),
    phase: str | None = typer.Option(None, "--phase", help="Which phase. Defaults to the last one with attempts."),
    attempt: int | None = typer.Option(
        None, "--attempt", metavar="<int>", parser=whole_number, help="Which attempt. Defaults to the highest recorded."
    ),
    follow: bool = typer.Option(
        False,
        "--follow",
        help=(
            "Keep printing the attempt's stdout as it grows, one JSON object"
            " per line; once the attempt is over and the file stops growing,"
            ' print {"event":"end","status":...} and exit 0.'
        ),
    ),
    since_offset: int | None = typer.Option(
        None,
        "--since-offset",
        metavar="BYTES",
        parser=whole_number,
        help="With --follow, start at this byte offset of the stdout file (default 0).",
    ),
    repo_dir: Path = typer.Option(Path("."), "--repo-dir", help="The repository whose projection is read."),
    pretty: bool = typer.Option(False, "--pretty", help="Indent the JSON envelope."),
) -> None:
    """Print one attempt's prompt, result and captured stdout/stderr.

    With --follow, print a hello line naming the attempt's stdout file and
    then its bytes as `{"offset", "text"}` lines, the existing content first
    and then each append. Once the attempt has a terminal status and the
    file has stopped growing, a last `{"event": "end", "status": ...}` line
    follows and the exit is 0. A refusal is still one envelope at exit 3,
    printed before any stream line.
    """
    match runstore_controller(ctx).logs(ShowLogs(run_id, card, phase, attempt, follow, since_offset, repo_dir)):
        case LogsShown(data):
            engine_show(data, pretty=pretty)
        case LogsRefused(kind, message):
            engine_fail(kind, message, pretty=pretty)
        case LogsFollowing(hello, lines):
            _stream(hello, lines)


def _stream(hello: dict[str, object], lines: Iterator[dict[str, object] | LogsBroken]) -> None:
    try:
        stream_line(hello)
        for line in lines:
            if isinstance(line, LogsBroken):
                stream_fail("logs", line.message)
            stream_line(line)
    except KeyboardInterrupt:
        return
    except BrokenPipeError:
        silence_stdout()
        return


def register(cli: typer.Typer) -> None:
    """Add `logs` to `cli` as a top-level command."""
    cli.command()(logs)
