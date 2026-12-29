from pathlib import Path
from typing import Literal

import typer

from unlit.cli.dependencies import argv_warnings, runs_controller, verify_json
from unlit.cli.terminal import engine_fail, engine_report, one_of, whole_number, with_warnings
from unlit.modules.runs.contract import ResumeRefused, ResumeRun, RunFlagRefused, RunResumed
from unlit.modules.runstore.contract import LeaseLostError


def resume(
    ctx: typer.Context,
    run_id: str = typer.Argument(..., metavar="RUN_ID", help="The run to pick back up."),
    repo_dir: Path = typer.Option(Path("."), "--repo-dir", help="The repository and unlit board to work in."),
    allow_no_verification: bool = typer.Option(
        False,
        "--allow-no-verification",
        help=(
            "A run started with the opt-out keeps it. Passed, this adds the opt-out to a run that lacked it, and the run"
            " records it."
        ),
    ),
    verify: list[str] = typer.Option(
        [],
        "--verify",
        help=(
            "Omitted, the run's recorded suite is used. Passed, it replaces the recorded suite for what starts afresh"
            " and is recorded. A walk continued from a checkpoint still keeps the checkpoint's suite, and says so in"
            " `warnings` when a passed one differs."
        ),
    ),
    verify_from_env: bool = typer.Option(False, "--verify-from-env", hidden=True),
    isolation: Literal["none"] | None = typer.Option(
        None,
        "--isolation",
        metavar="<none>",
        parser=one_of("none"),
        help=(
            "Omitted, the run's recorded launcher is restored and re-probed, and a run recorded isolated is refused if"
            " this host can no longer start it. `none` runs the rest of it without isolation, on purpose, and records"
            " that."
        ),
    ),
    harness_timeouts: list[str] = typer.Option(
        [],
        "--harness-timeout",
        metavar="[PHASE=]SECONDS",
        help=(
            "The harness timeout in seconds (60 to 86400), repeatable: a bare value is the run's default, PHASE=SECONDS"
            " overrides one agent phase. Replaces both recorded values and is recorded; without it the run keeps the"
            " timeouts it was started with."
        ),
    ),
    max_concurrent: int | None = typer.Option(
        None,
        "--max-concurrent",
        metavar="<int>",
        parser=whole_number,
        help=(
            "How many stories run at once from here on, for a milestone run. Replaces the recorded value and is"
            " recorded; without it the run keeps the value it was started with."
        ),
    ),
    max_limit_wait: float | None = typer.Option(
        None,
        "--max-limit-wait",
        min=0,
        help=(
            "Hours a phase may wait for a harness usage limit to reset before it escalates. Replaces the recorded value"
            " and is recorded; without it the run keeps the value it was started with."
        ),
    ),
    detach: bool = typer.Option(
        False,
        "--detach",
        help=(
            "Make every check here and record and lease the run, then hand it to a background process in its own session"
            " and print its pid and log. Its output is added to <data dir>/runs/<run-id>/run.log and its final envelope"
            " goes to report.json there."
        ),
    ),
    pretty: bool = typer.Option(False, "--pretty", help="Indent the JSON envelope."),
) -> None:
    """Continue a stopped, escalated or killed run from its checkpoints, and drive it to the end.

    No `--base-branch` and no `--branch-prefix`: both were decided when the run started and are recorded. A `task` run
    continues its one subtask; a `milestone` run continues the whole milestone under the same run id.
    """
    cmd = ResumeRun(
        run_id, repo_dir, verify=tuple(verify), allow_no_verification=allow_no_verification, isolation=isolation,
        harness_timeouts=tuple(harness_timeouts), verify_from_env=verify_from_env, verify_json=verify_json(ctx),
        max_concurrent=max_concurrent, max_limit_wait_hours=max_limit_wait,
        detach=detach,
    )
    try:
        answer = runs_controller(ctx).resume(cmd)
    except LeaseLostError as error:
        engine_fail("LeaseLostError", str(error), pretty=pretty)
    match answer:
        case RunResumed(data):
            engine_report(with_warnings(data, argv_warnings(ctx)), pretty=pretty)
        case ResumeRefused(kind, message):
            engine_fail(kind, message, pretty=pretty)
        case RunFlagRefused(option, message):
            raise typer.BadParameter(message, param_hint=option)


def register(cli: typer.Typer) -> None:
    """Add `resume` to `cli` as a top-level command."""
    cli.command()(resume)
