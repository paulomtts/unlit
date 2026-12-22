from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import get_args

import typer

from unlit.cli.dependencies import argv_warnings, runs_controller, verify_json
from unlit.cli.terminal import EXIT_ESCALATED, engine_fail, engine_show, one_of, whole_number, with_warnings
from unlit.modules.runs.contract import (
    BlockerCycle,
    BoardFailed,
    CheckpointMismatched,
    Claimed,
    IsolationRequest,
    MilestoneBlockers,
    MilestoneNotFound,
    ParentlessCard,
    RecordsRefused,
    RepositoryBusy,
    RunBoard,
    RunCard,
    RunDetached,
    RunFlagRefused,
    RunIsLive,
    RunMilestone,
    RunPreviewed,
    RunRefused,
    RunReported,
    RunResult,
    RunSettled,
    RunStory,
    SettleRefused,
    SettleRun,
    SiblingsUnordered,
    StartRun,
    StoryBlocked,
    StoryNotFound,
    WalkFailed,
    WorkflowStepFailed,
)
from unlit.modules.runstore.contract import LeaseLostError

RUN_EXAMPLES = """Examples:
  unlit run --milestone "M9" --branch-prefix m9 --dry-run --pretty       # preview the plan
  unlit run --milestone "M9" --branch-prefix m9 --verify "uv run pytest"  # run it
  unlit run --milestone "M9" --branch-prefix m9 --verify "uv run pytest" --detach  # run it in the background
  unlit run --story "Story 3.1" --branch-prefix m9 --verify "uv run pytest"  # one story, no Integrate
  unlit run --board --verify "uv run pytest"                             # run every open milestone
  unlit run --board --verify "uv run pytest" --detach                    # ... in the background
  unlit status <run-id> --pretty                                         # watch it (another terminal)
  unlit resume <run-id> --verify "uv run pytest"                         # after a fix, stop or crash
"""
"""The examples `unlit run --help` ends with."""


def run(
    ctx: typer.Context,
    card: str | None = typer.Option(
        None, "--card", help="The subtask card id to drive. Exclusive with --milestone, --story and --board.",
    ),
    milestone: str | None = typer.Option(
        None,
        "--milestone",
        help=(
            "A milestone card id or title substring: drive every remaining subtask. Exclusive with --card, --story and"
            " --board."
        ),
    ),
    story: str | None = typer.Option(
        None,
        "--story",
        help=(
            "A story card id or title piece: drive every remaining subtask of that one story, on its own stack, with no"
            " Integrate. Exclusive with --card, --milestone and --board."
        ),
    ),
    whole_board: bool = typer.Option(
        False,
        "--board",
        help=(
            "Drive every open milestone on the board as one dependency graph: a milestone starts once every milestone"
            " blocking it finished done. Exclusive with --card, --milestone and --story."
        ),
    ),
    dry_run: bool = typer.Option(
        False,
        "--dry-run",
        help=(
            "With --milestone: show the plan (story order, each subtask's branch and base, merged bases) and write"
            " nothing. With --story: show that one story's plan, with no Integrate, and write nothing. With --board:"
            " show every open milestone by level, each with its own plan, and write nothing."
        ),
    ),
    detach: bool = typer.Option(
        False,
        "--detach",
        help=(
            "With --card, --milestone, --story or --board: make every check here (and, for --card, --milestone or"
            " --story, record and lease the run), then hand the run to a background process in its own session and"
            " print its pid and log. A card, milestone or story run's output goes to <data dir>/runs/<run-id>/run.log"
            " and its final envelope to report.json; a board's output goes to <data dir>/boards/<stamp>-<digest>.log"
            " and its final envelope to <stamp>-<digest>.report.json."
        ),
    ),
    max_limit_wait: float | None = typer.Option(
        None,
        "--max-limit-wait",
        min=0,
        help=(
            "Hours a phase may wait for a harness usage limit to reset before it escalates; a wait does not use up an"
            " attempt. The default 5 waits up to five hours: to the stated reset, else an hour at a time."
            " 0 never waits. Recorded in the run and kept on resume."
        ),
    ),
    max_concurrent: int | None = typer.Option(
        None,
        "--max-concurrent",
        metavar="<int>",
        parser=whole_number,
        help=(
            "With --milestone: how many stories run at once (default: the profile's run.max_concurrent, else 4). A"
            " story starts as soon as its blockers finish. With --board: how many stories run at once across the whole"
            " board. Not with --card or --story."
        ),
    ),
    repo_dir: Path = typer.Option(Path("."), "--repo-dir", help="The repository and unlit board to work in."),
    base_branch: str | None = typer.Option(
        None,
        "--base-branch",
        help=(
            "Where unblocked stories start (and --card's branch is cut from). Must be an existing branch. Default: the"
            " profile's run.base_branch, else the repository's default branch (origin/HEAD, else the checked-out"
            " branch, else `master`). Never modified."
        ),
    ),
    branch_prefix: str | None = typer.Option(
        None,
        "--branch-prefix",
        help=(
            "Milestone prefix for the derived branch name, e.g. `m2`. Required with --card, --milestone and --story."
            " Optional with --board: each milestone's prefix is its own card stem, or `<prefix>-<stem>` when given."
        ),
    ),
    allow_no_verification: bool = typer.Option(
        False, "--allow-no-verification", help="Proceed without any --verify command, on purpose.",
    ),
    verify: list[str] = typer.Option(
        [],
        "--verify",
        help=(
            "One whole verification command, repeatable. Passed through verbatim and in the order given; the engine"
            " runs them in sequence. Omitted: the profile's verify.commands."
        ),
    ),
    verify_from_env: bool = typer.Option(False, "--verify-from-env", hidden=True),
    workflow: str | None = typer.Option(
        None,
        "--workflow",
        metavar="NAME",
        hidden=True,
        help=(
            "Run with the flow NAME of the profile's [workflow] table instead of the flow task. A name the profile does"
            " not hold is refused before anything is probed or written. Recorded with the run and kept on resume."
        ),
    ),
    isolation: IsolationRequest | None = typer.Option(
        None,
        "--isolation",
        metavar="<auto|bwrap|unshare|none>",
        parser=one_of(*get_args(IsolationRequest)),
        help=(
            "Run every agent in a PID namespace of its own, so it cannot signal the engine: `bwrap`, `unshare`, `auto`"
            " (bwrap, then unshare, else none with a warning) or `none`. Omitted: the profile's run.isolation, else"
            " auto. A named mode this host cannot start is refused before anything is written. Ignored with --dry-run."
        ),
    ),
    harness_timeouts: list[str] = typer.Option(
        [],
        "--harness-timeout",
        metavar="[PHASE=]SECONDS",
        help=(
            "The harness timeout in seconds (60 to 86400), repeatable: a bare value is the run's default, PHASE=SECONDS"
            " overrides one agent phase. Recorded with the run. Omitted: the profile's harness.timeout and"
            " harness.timeouts. Ignored with --dry-run."
        ),
    ),
    pretty: bool = typer.Option(False, "--pretty", help="Indent the JSON envelope."),
) -> None:
    """Drive one subtask card, one story (--story, no Integrate), a whole milestone, or every open milestone (--board)
    end to end, or preview a story, a milestone or the board with --dry-run."""
    controller = runs_controller(ctx)
    settled = controller.settle(SettleRun(
        repo_dir,
        card=card,
        milestone=milestone,
        story=story,
        board=whole_board,
        branch_prefix=branch_prefix,
        dry_run=dry_run,
        detach=detach,
        max_concurrent=max_concurrent,
        base_branch=base_branch,
        isolation=isolation,
        verify=tuple(verify),
        verify_from_env=verify_from_env,
        verify_json=verify_json(ctx),
        harness_timeouts=tuple(harness_timeouts),
        max_limit_wait_hours=max_limit_wait,
        workflow=workflow,
    ))
    match settled:
        case RunFlagRefused(option, message):
            raise typer.BadParameter(message, param_hint=option)
        case SettleRefused(kind, message):
            engine_fail(kind, message, pretty=pretty)
        case RunSettled():
            target = _target(card, milestone, story, branch_prefix, settled.settings.max_concurrent)
            start = StartRun(
                target,
                settled.root,
                settled.base_branch,
                commands=settled.settings.verify,
                allow_no_verification=allow_no_verification,
                launcher=settled.launcher,
                isolation_warning=settled.isolation_warning,
                harness_timeout=settled.settings.harness_timeout,
                harness_timeouts=settled.settings.harness_timeouts,
                max_limit_wait_hours=settled.settings.max_limit_wait_hours,
                checks=settled.settings.check,
                task_edits=settled.settings.task_edits,
                detach=detach,
                dry_run=dry_run,
            )
            try:
                answer = controller.run(start)
            except LeaseLostError as error:
                engine_fail("LeaseLostError", str(error), pretty=pretty)
            _render(answer, target, warnings=argv_warnings(ctx), pretty=pretty)


def _target(
    card: str | None, milestone: str | None, story: str | None, branch_prefix: str | None, bound: int,
) -> RunCard | RunStory | RunMilestone | RunBoard:
    if card is not None:
        return RunCard(card, branch_prefix)
    if story is not None:
        return RunStory(story, branch_prefix)
    if milestone is not None:
        return RunMilestone(milestone, branch_prefix, max_concurrent=bound)
    return RunBoard(branch_prefix, max_concurrent=bound)


def _escalated(report: Mapping[str, object], target: RunCard | RunStory | RunMilestone | RunBoard) -> bool:
    if isinstance(target, RunCard):
        return report.get("status") == "escalated"
    if isinstance(target, RunBoard):
        return any(entry.get("status") == "escalated" for entry in report.get("milestones", []))
    return report.get("escalated") is True


def _render(
    answer: RunResult, target: RunCard | RunStory | RunMilestone | RunBoard, *, warnings: Sequence[str], pretty: bool,
) -> None:
    match answer:
        case RunReported(report):
            engine_show(with_warnings(report, warnings), pretty=pretty)
            if _escalated(report, target):
                raise typer.Exit(EXIT_ESCALATED)
        case RunDetached(payload):
            engine_show(with_warnings(payload, warnings), pretty=pretty)
        case RunPreviewed(preview):
            engine_show(with_warnings(preview, warnings), pretty=pretty)
        case StoryNotFound(message):
            engine_fail("StoryNotFoundError", message, pretty=pretty)
        case StoryBlocked(_story_id, _blockers, message):
            engine_fail("StoryBlockedError", message, pretty=pretty)
        case MilestoneNotFound(message):
            engine_fail("MilestoneNotFoundError", message, pretty=pretty)
        case SiblingsUnordered(message):
            engine_fail("CensusOrderError", message, pretty=pretty)
        case BlockerCycle(message):
            engine_fail("DependencyCycleError", message, pretty=pretty)
        case MilestoneBlockers(message):
            engine_fail("MilestoneBlockersError", message, pretty=pretty)
        case RunRefused(message, kind):
            engine_fail(kind, message, pretty=pretty)
        case ParentlessCard(message):
            engine_fail("ParentlessCardError", message, pretty=pretty)
        case Claimed(_key, _run_id, message):
            engine_fail("ClaimedError", message, pretty=pretty)
        case RunIsLive(_run_id, message):
            engine_fail("RunIsLiveError", message, pretty=pretty)
        case BoardFailed(message, _error_type):
            engine_fail("BoardError", message, pretty=pretty)
        case RecordsRefused(kind, message):
            engine_fail(kind, message, pretty=pretty)
        case RepositoryBusy(_repo, message):
            engine_fail("LockTimeoutError", message, pretty=pretty)
        case WorkflowStepFailed(message):
            engine_fail("WorkflowStepError", message, pretty=pretty)
        case WalkFailed(message):
            engine_fail("SubtaskWalkError", message, pretty=pretty)
        case CheckpointMismatched(message):
            engine_fail("CheckpointMismatchError", message, pretty=pretty)


def register(cli: typer.Typer) -> None:
    """Add `run` to `cli` as a top-level command, its help ending with `RUN_EXAMPLES`."""
    cli.command(epilog=RUN_EXAMPLES)(run)
