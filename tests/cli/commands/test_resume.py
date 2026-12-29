import json
import re
from pathlib import Path
from unittest.mock import Mock

import pytest

from unlit.modules.runs.contract import ResumeRefused, ResumeRun, RunFlagRefused, RunResumed
from unlit.modules.runstore.contract import LeaseLostError

ARGV = "argv: verification commands visible in the process command line"
ISOLATION = "isolation: none (bwrap and unshare are unavailable): agents can signal the engine"
REPLACED = "verification: replaced in run record: ['uv run pytest']"


def _done(cmd: ResumeRun) -> RunResumed:
    return RunResumed({"run_id": cmd.run_id, "status": "done"})


def _stopped(cmd: ResumeRun) -> RunResumed:
    return RunResumed({"run_id": cmd.run_id, "status": "stopped"})


def _escalated(cmd: ResumeRun) -> RunResumed:
    return RunResumed({"run_id": cmd.run_id, "status": "escalated"})


def _milestone_done(cmd: ResumeRun) -> RunResumed:
    return RunResumed({"done": True, "run_id": cmd.run_id})


def _milestone_escalated(cmd: ResumeRun) -> RunResumed:
    return RunResumed({"escalated": True, "run_id": cmd.run_id})


def _refused(cmd: ResumeRun) -> ResumeRefused:
    return ResumeRefused("NotResumableError", f"run {cmd.run_id} was canceled")


def _changed(cmd: ResumeRun) -> ResumeRefused:
    return ResumeRefused("CheckpointMismatchError", "workflow changed since checkpoint")


def _plain(output: str) -> str:
    return " ".join(re.sub(r"\x1b\[[0-9;]*m", "", output).replace("│", " ").split())


HARNESS_HELP = (
    "The harness timeout in seconds (60 to 86400), repeatable: a bare value is the run's default, PHASE=SECONDS"
    " overrides one agent phase. Replaces both recorded values and is recorded; without it the run keeps the timeouts"
    " it was started with."
)
MAX_CONCURRENT_HELP = (
    "How many stories run at once from here on, for a milestone run. Replaces the recorded value and is recorded;"
    " without it the run keeps the value it was started with."
)
MAX_LIMIT_WAIT_HELP = (
    "Hours a phase may wait for a harness usage limit to reset before it escalates. Replaces the recorded value and is"
    " recorded; without it the run keeps the value it was started with."
)


@pytest.mark.parametrize("answer, args, code, printed", [
    pytest.param(_done, ["resume", "r1"], 0, '{"data":{"run_id":"r1","status":"done"},"ok":true}\n', id="done"),
    pytest.param(_stopped, ["resume", "r1"], 0, '{"data":{"run_id":"r1","status":"stopped"},"ok":true}\n',
                 id="stopped"),
    pytest.param(_escalated, ["resume", "r1"], 1, '{"data":{"run_id":"r1","status":"escalated"},"ok":true}\n',
                 id="escalated-status"),
    pytest.param(_milestone_done, ["resume", "r1"], 0, '{"data":{"done":true,"run_id":"r1"},"ok":true}\n',
                 id="milestone-done"),
    pytest.param(_milestone_escalated, ["resume", "r1"], 1, '{"data":{"escalated":true,"run_id":"r1"},"ok":true}\n',
                 id="milestone-escalated"),
    pytest.param(_done, ["resume", "r1", "--pretty"], 0,
                 '{\n  "data": {\n    "run_id": "r1",\n    "status": "done"\n  },\n  "ok": true\n}\n', id="pretty"),
    pytest.param(_refused, ["resume", "r1"], 3,
                 '{"error":{"message":"run r1 was canceled","type":"NotResumableError"},"ok":false}\n', id="refused"),
    pytest.param(_refused, ["resume", "r1", "--pretty"], 3,
                 '{\n  "error": {\n    "message": "run r1 was canceled",\n    "type": "NotResumableError"\n  },\n'
                 '  "ok": false\n}\n',
                 id="refused-pretty"),
    pytest.param(_changed, ["resume", "r1"], 3,
                 '{"error":{"message":"workflow changed since checkpoint","type":"CheckpointMismatchError"},"ok":false}\n',
                 id="workflow-changed"),
])
def test_resume_renders_the_controllers_answer(client, answer, args, code, printed):
    runs = Mock(resume=Mock(side_effect=answer))

    result = client(runs=runs)(args)

    assert (result.exit_code, result.stdout, runs.resume.call_args.args) == (code, printed, (ResumeRun("r1", Path(".")),))


@pytest.mark.parametrize("args, sent", [
    pytest.param(["resume", "r1", "--repo-dir", "rel/dir"], ResumeRun("r1", Path("rel/dir")), id="repo-dir"),
    pytest.param(["resume", "r1", "--verify", "uv run pytest", "--verify", "ruff check"],
                 ResumeRun("r1", Path("."), verify=("uv run pytest", "ruff check")), id="verify-repeated-in-order"),
    pytest.param(["resume", "r1", "--verify", ""], ResumeRun("r1", Path("."), verify=("",)), id="verify-empty-string"),
    pytest.param(["resume", "r1", "--allow-no-verification"], ResumeRun("r1", Path("."), allow_no_verification=True),
                 id="opt-out"),
    pytest.param(["resume", "r1", "--isolation", "none"], ResumeRun("r1", Path("."), isolation="none"),
                 id="isolation-none"),
    pytest.param(["resume", "r1"],
                 ResumeRun("r1", Path("."), isolation=None, harness_timeouts=(), max_concurrent=None,
                           max_limit_wait_hours=None),
                 id="no-isolation"),
    pytest.param(["resume", "r1", "--max-concurrent", "4", "--max-limit-wait", "8"],
                 ResumeRun("r1", Path("."), max_concurrent=4, max_limit_wait_hours=8.0),
                 id="max-concurrent-and-limit-wait"),
    pytest.param(["resume", "r1", "--max-limit-wait", "0"], ResumeRun("r1", Path("."), max_limit_wait_hours=0.0),
                 id="limit-wait-zero-is-given"),
    pytest.param(["resume", "r1", "--max-limit-wait", "1.5"], ResumeRun("r1", Path("."), max_limit_wait_hours=1.5),
                 id="limit-wait-fraction"),
    pytest.param(["resume", "r1", "--max-concurrent", "0"], ResumeRun("r1", Path("."), max_concurrent=0),
                 id="max-concurrent-zero-reaches-the-controller"),
    pytest.param(["resume", "r1", "--detach"], ResumeRun("r1", Path("."), detach=True), id="detach"),
])
def test_the_options_reach_the_command(client, args, sent):
    runs = Mock(resume=Mock(side_effect=_done))

    result = client(runs=runs)(args)

    assert (result.exit_code, runs.resume.call_args.args) == (0, (sent,))


@pytest.mark.parametrize("args", [
    pytest.param(["resume"], id="no-run-id"),
    pytest.param(["resume", "r1", "--isolation", "bwrap"], id="isolation-bwrap"),
    pytest.param(["resume", "r1", "--isolation", "unshare"], id="isolation-unshare"),
    pytest.param(["resume", "r1", "--isolation", "auto"], id="isolation-auto"),
    pytest.param(["resume", "r1", "--isolation", "bogus"], id="isolation-bogus"),
    pytest.param(["resume", "r1", "--engine", "pygents"], id="engine-flag"),
    pytest.param(["resume", "r1", "--max-concurrent", "two"], id="max-concurrent-two"),
    pytest.param(["resume", "r1", "--max-limit-wait", "-1"], id="max-limit-wait-negative"),
    pytest.param(["resume", "r1", "--max-limit-wait", "soon"], id="max-limit-wait-word"),
])
def test_a_usage_error_calls_nothing(client, args):
    runs = Mock()

    result = client(runs=runs)(args)

    assert (result.exit_code, runs.resume.called, '"ok"' in result.stdout) == (2, False, False)


def test_resume_help_says_the_recorded_settings_are_used(client):
    shown = _plain(client()(["resume", "--help"]).output)
    texts = (
        "Continue a stopped, escalated or killed run from its checkpoints, and drive it to the end.",
        "No `--base-branch` and no `--branch-prefix`: both were decided when the run started and are recorded. A `task`"
        " run continues its one subtask; a `milestone` run continues the whole milestone under the same run id.",
        "The run to pick back up.",
        "The repository and unlit board to work in.",
        "A run started with the opt-out keeps it. Passed, this adds the opt-out to a run that lacked it, and the run"
        " records it.",
        "Omitted, the run's recorded suite is used. Passed, it replaces the recorded suite for what starts afresh and is"
        " recorded. A walk continued from a checkpoint still keeps the checkpoint's suite, and says so in `warnings`"
        " when a passed one differs.",
        "Omitted, the run's recorded launcher is restored and re-probed, and a run recorded isolated is refused if this"
        " host can no longer start it. `none` runs the rest of it without isolation, on purpose, and records that.",
        "Indent the JSON envelope.",
    )
    flags = ("RUN_ID", "--repo-dir", "--allow-no-verification", "--verify", "--isolation", "--pretty")
    assert ([text in shown for text in texts], [flag in shown for flag in flags]) == ([True] * 8, [True] * 6)


@pytest.mark.parametrize("args, verify_json, sent", [
    pytest.param(
        ["resume", "r1", "--harness-timeout=900", "--harness-timeout=implement=3600", "--harness-timeout=resolve=600"], None,
        ResumeRun("r1", Path("."), harness_timeouts=("900", "implement=3600", "resolve=600")), id="harness-timeouts-in-order",
    ),
    pytest.param(["resume", "r1", "--harness-timeout", "59"], None, ResumeRun("r1", Path("."), harness_timeouts=("59",)),
                 id="harness-timeout-as-typed"),
    pytest.param(["resume", "--verify-from-env", "r1"], '["uv run pytest"]',
                 ResumeRun("r1", Path("."), verify_from_env=True, verify_json='["uv run pytest"]'),
                 id="verify-from-env-before-run-id"),
    pytest.param(["resume", "r1", "--verify-from-env"], None, ResumeRun("r1", Path("."), verify_from_env=True),
                 id="verify-from-env-with-the-variable-unset"),
])
def test_the_flag_options_reach_the_command(client, args, verify_json, sent):
    runs = Mock(resume=Mock(side_effect=_done))

    result = client(runs=runs, verify_json=verify_json)(args)

    assert (result.exit_code, runs.resume.call_args.args) == (0, (sent,))


@pytest.mark.parametrize("refusal", [
    pytest.param(RunFlagRefused("'--harness-timeout'", "'59': seconds must be from 60 to 86400 inclusive"), id="timeout"),
    pytest.param(RunFlagRefused("'--harness-timeout'",
                                "run r1 cannot dispatch phase 'resolve'; its agent phases are: explore, spec, review"),
                 id="undispatchable"),
    pytest.param(RunFlagRefused("--verify-from-env", "UNLIT_VERIFY_JSON is not a JSON list of strings"), id="from-env"),
    pytest.param(RunFlagRefused("'--max-concurrent'", "--max-concurrent must be at least 1, got 0"),
                 id="max-concurrent-below-one"),
])
def test_a_flag_refusal_is_a_usage_error_naming_the_option(client, refusal):
    runs = Mock(resume=Mock(return_value=refusal))

    result = client(runs=runs, verify_json='["SECRET", 1]')(["resume", "--verify-from-env", "r1"])

    assert (
        result.exit_code, '"ok"' in result.stdout, f"Invalid value for {refusal.option}: {refusal.message}" in _plain(result.output),
        "SECRET" in result.output,
    ) == (2, False, True, False)


def test_the_harness_timeout_help_and_the_hidden_verify_from_env(client):
    shown = _plain(client()(["resume", "--help"]).output)

    assert (HARNESS_HELP in shown, "--harness-timeout" in shown, "[PHASE=]SECONDS" in shown, "--verify-from-env" in shown,
            "--verify " in shown) == (True, True, True, False, True)


def test_the_argv_warning_ends_a_resume_payloads_warnings(client):
    runs = Mock(resume=Mock(return_value=RunResumed({"run_id": "r1", "status": "done", "warnings": [ISOLATION, REPLACED]})))

    result = client(runs=runs, argv_warnings=(ARGV,))(["resume", "r1"])

    assert (result.exit_code, json.loads(result.stdout)["data"]["warnings"]) == (0, [ISOLATION, REPLACED, ARGV])


def test_an_escalated_resume_with_the_argv_warning_still_exits_1(client):
    runs = Mock(resume=Mock(side_effect=_escalated))

    result = client(runs=runs, argv_warnings=(ARGV,))(["resume", "r1"])

    assert (result.exit_code, json.loads(result.stdout)["data"]) == (
        1, {"run_id": "r1", "status": "escalated", "warnings": [ARGV]},
    )


def test_a_resume_refusal_carries_no_argv_warning(client):
    runs = Mock(resume=Mock(side_effect=_refused))

    result = client(runs=runs, argv_warnings=(ARGV,))(["resume", "r1"])

    assert (result.exit_code, result.stdout) == (
        3, '{"error":{"message":"run r1 was canceled","type":"NotResumableError"},"ok":false}\n',
    )


def test_a_lost_lease_in_resume_is_an_envelope_at_exit_3(client):
    runs = Mock(resume=Mock(side_effect=LeaseLostError("r1", None)))

    result = client(runs=runs, argv_warnings=(ARGV,))(["resume", "r1"])

    assert (result.exit_code, result.stdout) == (
        3, '{"error":{"message":"this process lost the lease of run \'r1\': no process holds it now",'
           '"type":"LeaseLostError"},"ok":false}\n',
    )


@pytest.mark.parametrize("value", ["bwrap", "unshare", "auto", "bogus"])
def test_an_isolation_other_than_none_is_a_usage_error_in_ams_words(client, value):
    runs = Mock()

    result = client(runs=runs)(["resume", "r1", "--isolation", value])

    assert (
        result.exit_code, runs.resume.called, "Value error" in result.output,
        f"Invalid value for '--isolation': {value!r} is not one of 'none'." in _plain(result.output),
    ) == (2, False, False, True)


def test_the_resume_isolation_option_shows_none_in_the_help(client):
    assert "--isolation <none> Omitted, the run's recorded launcher" in _plain(client()(["resume", "--help"]).output)


def test_a_max_concurrent_that_is_not_a_whole_number_is_refused_in_typers_words(client):
    runs = Mock()

    result = client(runs=runs)(["resume", "r1", "--max-concurrent", "two"])

    assert (
        result.exit_code, runs.resume.called, '"ok"' in result.stdout,
        "Invalid value for '--max-concurrent': 'two' is not a valid int." in _plain(result.output),
    ) == (2, False, False, True)


def test_the_resume_help_shows_the_concurrency_and_the_limit_wait(client):
    shown = _plain(client()(["resume", "--help"]).output)
    flags = (
        "RUN_ID", "--repo-dir", "--allow-no-verification", "--verify", "--isolation", "--harness-timeout", "--pretty",
        "--max-concurrent", "<int>", "--max-limit-wait",
    )

    assert (MAX_CONCURRENT_HELP in shown, MAX_LIMIT_WAIT_HELP in shown, [flag in shown for flag in flags]) == (
        True, True, [True] * 10,
    )
