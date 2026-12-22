"""Rendering: `unlit run` hands its flags to `Settle`, the settled values to `Run`, and prints the answer."""

import json
import re
from pathlib import Path
from unittest.mock import Mock

import pytest

from unlit.cli.commands.run import RUN_EXAMPLES
from unlit.modules.runs.contract import (
    BlockerCycle,
    BoardFailed,
    CheckConfig,
    CheckpointMismatched,
    Claimed,
    MilestoneBlockers,
    MilestoneNotFound,
    ParentlessCard,
    RecordedSettings,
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

ROOT = Path("/w/repo")
CHECK = CheckConfig(commands=["uv run pytest -q"], max_fixes=3, protected=["tests/x.py"])
EDITS = {"name": "task", "remove": ["validate_plan"]}
SETTLED = RunSettled(ROOT, RecordedSettings(), "main")
CARD_ARGS = ["run", "--card", "c1", "--branch-prefix", "m9"]
MILESTONE_ARGS = ["run", "--milestone", "M9", "--branch-prefix", "m9"]
STORY_ARGS = ["run", "--story", "Story 3.1", "--branch-prefix", "m9"]
BOARD_ARGS = ["run", "--board"]
WARNING = "isolation: none (bwrap and unshare are unavailable): agents can signal the engine"
ARGV = "argv: verification commands visible in the process command line"
FULL = RunSettled(
    ROOT,
    RecordedSettings(base_branch="trunk", max_concurrent=3, isolation="bwrap", verify=("uv run pytest",),
                     harness_timeout=900.0, harness_timeouts={"implement": 3600.0}, max_limit_wait_hours=1.5,
                     check=CHECK),
    "trunk", "bwrap", WARNING,
)
EXAMPLES = (
    "Examples:\n"
    '  unlit run --milestone "M9" --branch-prefix m9 --dry-run --pretty       # preview the plan\n'
    '  unlit run --milestone "M9" --branch-prefix m9 --verify "uv run pytest"  # run it\n'
    '  unlit run --milestone "M9" --branch-prefix m9 --verify "uv run pytest" --detach  # run it in the background\n'
    '  unlit run --story "Story 3.1" --branch-prefix m9 --verify "uv run pytest"  # one story, no Integrate\n'
    '  unlit run --board --verify "uv run pytest"                             # run every open milestone\n'
    '  unlit run --board --verify "uv run pytest" --detach                    # ... in the background\n'
    "  unlit status <run-id> --pretty                                         # watch it (another terminal)\n"
    '  unlit resume <run-id> --verify "uv run pytest"                         # after a fix, stop or crash\n'
)
DETACH_HELP = (
    "With --card, --milestone, --story or --board: make every check here (and, for --card, --milestone or --story,"
    " record and lease the run), then hand the run to a background process in its own session and print its pid and"
    " log. A card, milestone or story run's output goes to <data dir>/runs/<run-id>/run.log and its final envelope to"
    " report.json; a board's output goes to <data dir>/boards/<stamp>-<digest>.log and its final envelope to"
    " <stamp>-<digest>.report.json."
)
HARNESS_HELP = (
    "The harness timeout in seconds (60 to 86400), repeatable: a bare value is the run's default, PHASE=SECONDS"
    " overrides one agent phase. Recorded with the run. Omitted: the profile's harness.timeout and harness.timeouts."
    " Ignored with --dry-run."
)
MAX_CONCURRENT_HELP = (
    "With --milestone: how many stories run at once (default: the profile's run.max_concurrent, else 4). A story"
    " starts as soon as its blockers finish. With --board: how many stories run at once across the whole board. Not"
    " with --card or --story."
)
BASE_HELP = (
    "Where unblocked stories start (and --card's branch is cut from). Must be an existing branch. Default: the"
    " profile's run.base_branch, else the repository's default branch (origin/HEAD, else the checked-out branch, else"
    " `master`). Never modified."
)
ISOLATION_HELP = (
    "Run every agent in a PID namespace of its own, so it cannot signal the engine: `bwrap`, `unshare`, `auto` (bwrap,"
    " then unshare, else none with a warning) or `none`. Omitted: the profile's run.isolation, else auto. A named mode"
    " this host cannot start is refused before anything is written. Ignored with --dry-run."
)
VERIFY_HELP = (
    "One whole verification command, repeatable. Passed through verbatim and in the order given; the engine runs them"
    " in sequence. Omitted: the profile's verify.commands."
)
LIMIT_WAIT_HELP = (
    "Hours a phase may wait for a harness usage limit to reset before it escalates; a wait does not use up an"
    " attempt. The default 5 waits up to five hours: to the stated reset, else an hour at a time. 0 never waits."
    " Recorded in the run and kept on resume."
)


def _plain(output: str) -> str:
    return " ".join(re.sub(r"\x1b\[[0-9;]*m", "", output).replace("│", " ").split())


def a_controller(answer: object = None, settled: object = SETTLED) -> Mock:
    if isinstance(answer, BaseException):
        run = Mock(side_effect=answer)
    else:
        run = Mock(return_value=RunReported({"status": "done"}) if answer is None else answer)
    return Mock(settle=Mock(return_value=settled), run=run)


def data_of(answer: RunReported | RunDetached | RunPreviewed) -> dict[str, object]:
    match answer:
        case RunReported(data) | RunDetached(data) | RunPreviewed(data):
            return data


def envelope(kind: str, message: str) -> str:
    return json.dumps({"error": {"message": message, "type": kind}, "ok": False}, separators=(",", ":")) + "\n"


@pytest.mark.parametrize("args, verify_json, sent", [
    pytest.param(CARD_ARGS, None, SettleRun(Path("."), card="c1", branch_prefix="m9"), id="defaults-not-given"),
    pytest.param(MILESTONE_ARGS, None, SettleRun(Path("."), milestone="M9", branch_prefix="m9"), id="milestone"),
    pytest.param(STORY_ARGS, None, SettleRun(Path("."), story="Story 3.1", branch_prefix="m9"), id="story"),
    pytest.param(BOARD_ARGS, None, SettleRun(Path("."), board=True), id="board"),
    pytest.param([*MILESTONE_ARGS, "--dry-run"], None,
                 SettleRun(Path("."), milestone="M9", branch_prefix="m9", dry_run=True), id="dry-run"),
    pytest.param([*CARD_ARGS, "--detach"], None, SettleRun(Path("."), card="c1", branch_prefix="m9", detach=True),
                 id="detach"),
    pytest.param([*MILESTONE_ARGS, "--max-concurrent", "2"], None,
                 SettleRun(Path("."), milestone="M9", branch_prefix="m9", max_concurrent=2), id="max-concurrent"),
    pytest.param([*MILESTONE_ARGS, "--base-branch", "trunk"], None,
                 SettleRun(Path("."), milestone="M9", branch_prefix="m9", base_branch="trunk"), id="base-branch"),
    pytest.param([*MILESTONE_ARGS, "--isolation", "unshare"], None,
                 SettleRun(Path("."), milestone="M9", branch_prefix="m9", isolation="unshare"), id="isolation"),
    pytest.param([*CARD_ARGS, "--verify", "uv run pytest", "--verify", "ruff check"], None,
                 SettleRun(Path("."), card="c1", branch_prefix="m9", verify=("uv run pytest", "ruff check")),
                 id="verify-repeated-in-order"),
    pytest.param([*CARD_ARGS, "--verify", "pytest -k 'not slow'", "--verify", ""], None,
                 SettleRun(Path("."), card="c1", branch_prefix="m9", verify=("pytest -k 'not slow'", "")),
                 id="verify-verbatim-and-empty"),
    pytest.param([*CARD_ARGS, "--verify-from-env"], '["uv run pytest"]',
                 SettleRun(Path("."), card="c1", branch_prefix="m9", verify_from_env=True, verify_json='["uv run pytest"]'),
                 id="verify-from-env"),
    pytest.param([*CARD_ARGS, "--harness-timeout", "900", "--harness-timeout=implement=3600"], None,
                 SettleRun(Path("."), card="c1", branch_prefix="m9", harness_timeouts=("900", "implement=3600")),
                 id="harness-timeouts-in-order"),
    pytest.param([*CARD_ARGS, "--harness-timeout", "59"], None,
                 SettleRun(Path("."), card="c1", branch_prefix="m9", harness_timeouts=("59",)), id="harness-timeout-as-typed"),
    pytest.param([*MILESTONE_ARGS, "--max-limit-wait", "1.5"], None,
                 SettleRun(Path("."), milestone="M9", branch_prefix="m9", max_limit_wait_hours=1.5), id="max-limit-wait"),
    pytest.param([*MILESTONE_ARGS, "--max-limit-wait", "0"], None,
                 SettleRun(Path("."), milestone="M9", branch_prefix="m9", max_limit_wait_hours=0.0),
                 id="max-limit-wait-zero"),
    pytest.param([*CARD_ARGS, "--repo-dir", "rel/dir"], None, SettleRun(Path("rel/dir"), card="c1", branch_prefix="m9"),
                 id="repo-dir-as-typed"),
])
def test_the_flags_reach_settle_as_typed(client, args, verify_json, sent):
    runs = a_controller()

    result = client(runs=runs, verify_json=verify_json)(args)

    assert (result.exit_code, runs.settle.call_args.args) == (0, (sent,))


@pytest.mark.parametrize("args, settled, sent", [
    pytest.param(CARD_ARGS, SETTLED, StartRun(RunCard("c1", "m9"), ROOT, "main", max_limit_wait_hours=5.0), id="card"),
    pytest.param(STORY_ARGS, SETTLED, StartRun(RunStory("Story 3.1", "m9"), ROOT, "main", max_limit_wait_hours=5.0), id="story"),
    pytest.param(MILESTONE_ARGS, SETTLED, StartRun(RunMilestone("M9", "m9", 4), ROOT, "main", max_limit_wait_hours=5.0),
                 id="milestone-default-bound"),
    pytest.param(BOARD_ARGS, SETTLED, StartRun(RunBoard(None, 4), ROOT, "main", max_limit_wait_hours=5.0),
                 id="board-without-a-prefix"),
    pytest.param([*BOARD_ARGS, "--branch-prefix", "sprint9"], SETTLED,
                 StartRun(RunBoard("sprint9", 4), ROOT, "main", max_limit_wait_hours=5.0), id="board-with-a-prefix"),
    pytest.param(MILESTONE_ARGS, FULL,
                 StartRun(RunMilestone("M9", "m9", 3), ROOT, "trunk", commands=("uv run pytest",), launcher="bwrap",
                          isolation_warning=WARNING, harness_timeout=900.0, harness_timeouts={"implement": 3600.0},
                          max_limit_wait_hours=1.5, checks=CHECK),
                 id="every-settled-value"),
    pytest.param([*CARD_ARGS, "--allow-no-verification"], SETTLED,
                 StartRun(RunCard("c1", "m9"), ROOT, "main", allow_no_verification=True,
                          max_limit_wait_hours=5.0), id="opt-out"),
    pytest.param([*CARD_ARGS, "--detach"], SETTLED, StartRun(RunCard("c1", "m9"), ROOT, "main", detach=True, max_limit_wait_hours=5.0),
                 id="detach"),
    pytest.param([*MILESTONE_ARGS, "--dry-run"], RunSettled(ROOT, RecordedSettings(harness_timeout=900.0), "trunk"),
                 StartRun(RunMilestone("M9", "m9", 4), ROOT, "trunk", harness_timeout=900.0, dry_run=True,
                          max_limit_wait_hours=5.0),
                 id="dry-run-keeps-the-settled-values"),
    pytest.param([*CARD_ARGS, "--detach"], RunSettled(ROOT, RecordedSettings(check=CHECK), "main"),
                 StartRun(RunCard("c1", "m9"), ROOT, "main", detach=True, checks=CHECK,
                          max_limit_wait_hours=5.0), id="checker-with-detach"),
    pytest.param(CARD_ARGS, RunSettled(ROOT, RecordedSettings(task_edits=EDITS), "main"),
                 StartRun(RunCard("c1", "m9"), ROOT, "main", task_edits=EDITS, max_limit_wait_hours=5.0),
                 id="task-edits"),
])
def test_the_settled_values_reach_run(client, args, settled, sent):
    runs = a_controller(settled=settled)

    result = client(runs=runs)(args)

    assert (result.exit_code, runs.run.call_args.args) == (0, (sent,))


@pytest.mark.parametrize("args, answer, code", [
    pytest.param(CARD_ARGS, RunReported({"status": "done"}), 0, id="card-done"),
    pytest.param(CARD_ARGS, RunReported({"status": "escalated"}), 1, id="card-escalated"),
    pytest.param(CARD_ARGS, RunReported({"status": "stopped"}), 0, id="card-stopped"),
    pytest.param(CARD_ARGS, RunReported({"status": "done", "escalated": True}), 0, id="card-reads-only-its-status"),
    pytest.param(MILESTONE_ARGS, RunReported({"escalated": True}), 1, id="milestone-escalated"),
    pytest.param(STORY_ARGS, RunReported({"escalated": True}), 1, id="story-escalated"),
    pytest.param(MILESTONE_ARGS, RunReported({"done": True}), 0, id="milestone-done"),
    pytest.param(MILESTONE_ARGS, RunReported({"stopped": True}), 0, id="milestone-stopped"),
    pytest.param(MILESTONE_ARGS, RunReported({"cancelled": True}), 0, id="milestone-cancelled"),
    pytest.param(MILESTONE_ARGS, RunReported({"paused": True}), 0, id="milestone-paused"),
    pytest.param(MILESTONE_ARGS, RunReported({"done": True, "levels": []}), 0, id="milestone-nothing-to-run"),
    pytest.param(MILESTONE_ARGS, RunReported({"escalated": "yes"}), 0, id="milestone-escalated-truthy-is-not-true"),
    pytest.param(MILESTONE_ARGS, RunReported({"status": "escalated"}), 0, id="milestone-reads-only-escalated"),
    pytest.param(BOARD_ARGS, RunReported({"ok": False, "milestones": [{"milestone_id": "m1", "status": "done"},
                                                                     {"milestone_id": "m2", "status": "escalated"}]}),
                 1, id="board-one-escalated"),
    pytest.param(BOARD_ARGS, RunReported({"ok": False, "milestones": [{"status": "done"}, {"status": "blocked"},
                                                                     {"status": "stopped"}]}),
                 0, id="board-done-blocked-stopped"),
    pytest.param(BOARD_ARGS, RunReported({"ok": True, "board": True, "levels": []}), 0, id="board-without-milestones"),
    pytest.param(MILESTONE_ARGS, RunDetached({"run_id": "r1", "status": "escalated", "escalated": True}), 0,
                 id="detached-that-looks-escalated"),
    pytest.param([*MILESTONE_ARGS, "--dry-run"], RunPreviewed({"levels": [], "escalated": True}), 0, id="preview"),
])
def test_an_ok_answer_is_printed_unchanged_and_exits_by_its_target(client, args, answer, code):
    result = client(runs=a_controller(answer))(args)

    assert (result.exit_code, json.loads(result.stdout)) == (code, {"ok": True, "data": data_of(answer)})


def test_an_ok_answer_is_indented_with_pretty(client):
    result = client(runs=a_controller())([*CARD_ARGS, "--pretty"])

    assert (result.exit_code, result.stdout) == (0, '{\n  "data": {\n    "status": "done"\n  },\n  "ok": true\n}\n')


@pytest.mark.parametrize("answer, kind", [
    pytest.param(StoryNotFound("the reason"), "StoryNotFoundError", id="story-not-found"),
    pytest.param(StoryBlocked("s3", ("s1",), "the reason"), "StoryBlockedError", id="story-blocked"),
    pytest.param(MilestoneNotFound("the reason"), "MilestoneNotFoundError", id="milestone-not-found"),
    pytest.param(SiblingsUnordered("the reason"), "CensusOrderError", id="siblings-unordered"),
    pytest.param(BlockerCycle("the reason"), "DependencyCycleError", id="blocker-cycle"),
    pytest.param(MilestoneBlockers("the reason"), "MilestoneBlockersError", id="milestone-blockers"),
    pytest.param(RunRefused("the reason"), "ValueError", id="run-refused"),
    pytest.param(RunRefused("the reason", "IsolationUnavailableError"), "IsolationUnavailableError",
                 id="run-refused-isolation-unavailable"),
    pytest.param(RunRefused("the reason", "BoardLogExistsError"), "BoardLogExistsError", id="run-refused-board-log"),
    pytest.param(ParentlessCard("the reason"), "ParentlessCardError", id="parentless-card"),
    pytest.param(Claimed("card:c1", "r2", "the reason"), "ClaimedError", id="claimed"),
    pytest.param(RunIsLive("r1", "the reason"), "RunIsLiveError", id="run-is-live"),
    pytest.param(BoardFailed("the reason", "CardNotFoundError"), "BoardError", id="board-failed"),
    pytest.param(RecordsRefused("StoreBusyError", "the reason"), "StoreBusyError", id="records-refused-store-busy"),
    pytest.param(RecordsRefused("RepoDirError", "the reason"), "RepoDirError", id="records-refused-repo-dir"),
    pytest.param(RepositoryBusy("/w/repo", "the reason"), "LockTimeoutError", id="repository-busy"),
    pytest.param(WorkflowStepFailed("the reason"), "WorkflowStepError", id="workflow-step-failed"),
    pytest.param(WalkFailed("the reason"), "SubtaskWalkError", id="walk-failed"),
    pytest.param(CheckpointMismatched("the reason"), "CheckpointMismatchError", id="checkpoint-mismatched"),
])
def test_a_refusal_is_its_envelope_at_exit_3_with_no_argv_warning(client, answer, kind):
    result = client(runs=a_controller(answer), argv_warnings=(ARGV,))(CARD_ARGS)

    assert (result.exit_code, result.stdout) == (3, envelope(kind, "the reason"))


def test_a_refusal_is_indented_with_pretty(client):
    result = client(runs=a_controller(Claimed("card:c1", "r2", "m")))([*CARD_ARGS, "--pretty"])

    assert (result.exit_code, result.stdout) == (
        3, '{\n  "error": {\n    "message": "m",\n    "type": "ClaimedError"\n  },\n  "ok": false\n}\n',
    )


@pytest.mark.parametrize("args", [
    pytest.param([*MILESTONE_ARGS, "--isolation", "bogus"], id="isolation-bogus"),
    pytest.param([*MILESTONE_ARGS, "--max-limit-wait", "-1"], id="max-limit-wait-negative"),
    pytest.param([*MILESTONE_ARGS, "--max-concurrent", "two"], id="max-concurrent-not-an-integer"),
    pytest.param([*MILESTONE_ARGS, "--engine", "pygents"], id="engine-flag"),
])
def test_a_typer_usage_error_calls_nothing(client, args):
    runs = Mock()

    result = client(runs=runs)(args)

    assert (result.exit_code, runs.settle.called, runs.run.called, result.stdout) == (2, False, False, "")


@pytest.mark.parametrize("args, refusal", [
    pytest.param(["run"], RunFlagRefused("'--card' / '--milestone' / '--story' / '--board'",
                                         "one of --card, --milestone, --story or --board is required"), id="no-target"),
    pytest.param(["run", "--card", "c1", "--milestone", "M9", "--branch-prefix", "m9"],
                 RunFlagRefused("'--card' / '--milestone'", "give --card or --milestone, not both"), id="two-targets"),
    pytest.param(["run", "--card", "c1"],
                 RunFlagRefused("'--branch-prefix'", "--branch-prefix is required with --card, --milestone or --story"),
                 id="missing-prefix"),
    pytest.param([*MILESTONE_ARGS, "--detach", "--dry-run"],
                 RunFlagRefused("'--detach' / '--dry-run'", "--dry-run writes nothing and cannot be detached"),
                 id="detach-with-dry-run"),
    pytest.param([*CARD_ARGS, "--harness-timeout", "59"],
                 RunFlagRefused("'--harness-timeout'", "'59': seconds must be from 60 to 86400 inclusive"), id="timeout"),
])
def test_a_flag_refusal_is_a_usage_error_and_run_is_not_called(client, args, refusal):
    runs = a_controller(settled=refusal)

    result = client(runs=runs, argv_warnings=(ARGV,))(args)

    assert (
        result.exit_code, result.stdout, f"Invalid value for {refusal.option}: {refusal.message}" in _plain(result.output),
        runs.run.called, ARGV in result.output,
    ) == (2, "", True, False, False)


@pytest.mark.parametrize("refusal", [
    pytest.param(SettleRefused("RepoDirError", "--repo-dir 'nope' is not a directory"), id="repo-dir"),
    pytest.param(SettleRefused("InvalidProfileError", "/w/repo/unlit.toml is not a valid profile"), id="profile"),
    pytest.param(SettleRefused("IsolationUnavailableError", "isolation bwrap is unavailable: no bwrap"), id="isolation"),
    pytest.param(SettleRefused("BaseBranchError", "--base-branch 'nope' is not a branch of /w/repo"), id="base-branch"),
])
def test_a_settle_refusal_is_an_envelope_at_exit_3_and_run_is_not_called(client, refusal):
    runs = a_controller(settled=refusal)

    result = client(runs=runs, argv_warnings=(ARGV,))(CARD_ARGS)

    assert (result.exit_code, result.stdout, runs.run.called) == (3, envelope(refusal.kind, refusal.message), False)


@pytest.mark.parametrize("args, answer, data", [
    pytest.param(CARD_ARGS, RunReported({"status": "done", "warnings": [WARNING]}),
                 {"status": "done", "warnings": [WARNING, ARGV]}, id="after-the-isolation-warning"),
    pytest.param(CARD_ARGS, RunDetached({"run_id": "r1", "detached": True}),
                 {"run_id": "r1", "detached": True, "warnings": [ARGV]}, id="detached-key-created"),
    pytest.param([*MILESTONE_ARGS, "--dry-run"], RunPreviewed({"levels": []}), {"levels": [], "warnings": [ARGV]},
                 id="preview"),
])
def test_the_argv_warning_ends_every_ok_payload(client, args, answer, data):
    result = client(runs=a_controller(answer), argv_warnings=(ARGV,))(args)

    assert (result.exit_code, json.loads(result.stdout)) == (0, {"ok": True, "data": data})


def test_no_argv_warning_leaves_the_payload_unchanged(client):
    result = client(runs=a_controller(RunReported({"status": "done"})))(CARD_ARGS)

    assert json.loads(result.stdout) == {"ok": True, "data": {"status": "done"}}


def test_a_lost_lease_is_an_envelope_at_exit_3(client):
    result = client(runs=a_controller(LeaseLostError("r1", None)), argv_warnings=(ARGV,))(CARD_ARGS)

    assert (result.exit_code, result.stdout) == (
        3, envelope("LeaseLostError", "this process lost the lease of run 'r1': no process holds it now"),
    )


def test_a_runtime_error_from_run_is_not_caught(client):
    boom = RuntimeError("boom")

    result = client(runs=a_controller(boom))(CARD_ARGS)

    assert (result.exit_code, result.exception, result.stdout) == (1, boom, "")


def test_the_examples_are_unlit_s():
    assert RUN_EXAMPLES == EXAMPLES


def test_the_help_shows_the_targets_and_the_examples_and_hides_verify_from_env(client):
    shown = _plain(client()(["run", "--help"]).output)
    flags = ("--card", "--milestone", "--story", "--board", "--dry-run", "--detach", "--max-limit-wait",
             "--max-concurrent", "--repo-dir", "--base-branch", "--branch-prefix", "--allow-no-verification", "--verify",
             "--isolation", "--harness-timeout", "[PHASE=]SECONDS", "--pretty")

    assert (
        [flag in shown for flag in flags], "--verify-from-env" in shown, "--engine" in shown, "Examples:" in shown,
        'unlit run --board --verify "uv run pytest" --detach # ... in the background' in shown,
        'unlit run --story "Story 3.1" --branch-prefix m9' in shown,
    ) == ([True] * len(flags), False, False, True, True, True)


def test_the_option_help_texts(client):
    shown = _plain(client()(["run", "--help"]).output)
    texts = (
        "Drive one subtask card, one story (--story, no Integrate), a whole milestone, or every open milestone (--board)"
        " end to end, or preview a story, a milestone or the board with --dry-run.",
        "The repository and unlit board to work in.",
        DETACH_HELP, HARNESS_HELP, MAX_CONCURRENT_HELP, BASE_HELP, ISOLATION_HELP, VERIFY_HELP, LIMIT_WAIT_HELP,
    )

    assert [text in shown for text in texts] == [True] * len(texts)


@pytest.mark.parametrize("value", ["bogus", "AUTO", ""])
def test_an_unknown_isolation_is_a_usage_error_in_ams_words(client, value):
    runs = Mock()

    result = client(runs=runs)([*MILESTONE_ARGS, "--isolation", value])

    assert (
        result.exit_code, result.stdout, runs.settle.called, "Value error" in result.output,
        f"Invalid value for '--isolation': {value!r} is not one of 'auto', 'bwrap', 'unshare', 'none'." in _plain(result.output),
    ) == (2, "", False, False, True)


@pytest.mark.parametrize("value", ["auto", "bwrap", "unshare", "none"])
def test_each_isolation_choice_reaches_settle_as_typed(client, value):
    runs = a_controller()

    client(runs=runs)([*MILESTONE_ARGS, "--isolation", value])

    assert runs.settle.call_args.args[0].isolation == value


def test_the_isolation_option_shows_its_choices_in_the_help(client):
    assert "--isolation <auto|bwrap|unshare|none> Run every agent" in _plain(client()(["run", "--help"]).output)


def test_a_non_integer_max_concurrent_is_a_usage_error_in_ams_words(client):
    runs = Mock()

    result = client(runs=runs)([*MILESTONE_ARGS, "--max-concurrent", "two"])

    assert (
        result.exit_code, runs.settle.called, "Input should be" in _plain(result.output),
        "Invalid value for '--max-concurrent': 'two' is not a valid int." in _plain(result.output),
    ) == (2, False, False, True)


@pytest.mark.parametrize("args, sent", [
    pytest.param([*CARD_ARGS, "--workflow", "fast"], SettleRun(Path("."), card="c1", branch_prefix="m9", workflow="fast"),
                 id="named"),
    pytest.param(CARD_ARGS, SettleRun(Path("."), card="c1", branch_prefix="m9", workflow=None), id="not-given"),
    pytest.param([*MILESTONE_ARGS, "--dry-run", "--workflow", "fast"],
                 SettleRun(Path("."), milestone="M9", branch_prefix="m9", dry_run=True, workflow="fast"),
                 id="with-dry-run"),
    pytest.param([*BOARD_ARGS, "--workflow", "task"], SettleRun(Path("."), board=True, workflow="task"), id="board-task"),
])
def test_run_passes_the_workflow_flag(client, args, sent):
    runs = a_controller()

    result = client(runs=runs)(args)

    assert (result.exit_code, runs.settle.call_args.args) == (0, (sent,))


def test_an_unknown_workflow_is_a_usage_error_and_run_is_not_called(client):
    refusal = RunFlagRefused("'--workflow'", "names no workflow of /r/unlit.toml; it has: none")
    runs = a_controller(settled=refusal)

    result = client(runs=runs)([*CARD_ARGS, "--workflow", "quick"])

    assert (
        result.exit_code, result.stdout,
        "Invalid value for '--workflow': names no workflow of /r/unlit.toml; it has: none" in _plain(result.output),
        runs.run.called,
    ) == (2, "", True, False)


def test_the_workflow_option_is_not_in_the_help(client):
    assert "--workflow" not in _plain(client()(["run", "--help"]).output)
