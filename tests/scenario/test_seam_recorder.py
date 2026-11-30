"""The seam recorder without `am`: a fake driver script stands in for the launcher driver; the launcher cases and their checks."""

import copy

import pytest

from tests.scenario.seam_recorder import CALLS, LAUNCHER_CASES, RUN_CALLS, STEP_CALLS, launcher_failures

TIMED_OUT = {
    "direct_timeout_keeps_the_partial_log",
    "direct_timeout_kills_the_tree",
    "bwrap_timeout_kills_the_tree",
    "unshare_timeout_kills_the_tree",
}
"""The cases whose run the launcher kills at its timeout."""

TREE = {"log": "started\n", "ready": True, "tree_gone": True}
"""What a tree case observes when the whole tree was killed."""

OBSERVED = {
    "direct_timeout_keeps_the_partial_log": {"log": "started\n"},
    "direct_timeout_kills_the_tree": TREE,
    "bwrap_timeout_kills_the_tree": TREE,
    "unshare_timeout_kills_the_tree": TREE,
    "direct_stdin_is_at_eof": {"log": "stdin gave ''\n"},
    "direct_old_log_is_truncated": {"log": "this attempt\n"},
    "direct_on_spawn_sees_the_live_process": {
        "log": "done\n",
        "spawn_calls": 1,
        "spawn_saw_live_process": True,
        "spawn_args0": "<python>",
        "spawn_returncode": 0,
    },
    "direct_raising_on_spawn_kills_the_child": {"log": "", "spawn_calls": 1, "child_exited": True},
    "kill_tree_spares_the_own_group": {"killed": True, "waited": True},
}
"""What each case with a check on `observed` observes when it passes."""


def _raised(case_id):
    if case_id == "direct_raising_on_spawn_kills_the_child":
        return {"type": "RuntimeError", "message": "hook broke"}
    return {"type": "ValueError", "message": "refused"}


def _returned(case):
    if case["call"] in RUN_CALLS:
        timed_out = case["id"] in TIMED_OUT
        return {"argv": ["x"], "exit_code": None if timed_out else 0, "timed_out": timed_out, "duration": 0.5, "stdout_path": "/x"}
    return "answer"


def _answer(case):
    observed = copy.deepcopy(OBSERVED.get(case["id"], {}))
    if case["call"] == "wrap_argv":
        observed = {"input_unchanged": True, "new_list": True}
    answer = {"id": case["id"], "call": case["call"], "given": case["given"], "returned": None, "raised": None, "observed": observed}
    if case["call"] in STEP_CALLS:
        answer["returned"] = [{"returned": None} if kind == "returned" else {"raised": _raised(case["id"])} for kind in case["expect"]]
    elif case["expect"] == "returned":
        answer["returned"] = _returned(case)
    else:
        answer["raised"] = _raised(case["id"])
    return answer


def _answers():
    """A raw driver answer to every launcher case, each as `LAUNCHER_CASES` expects it."""
    return {"cases": [_answer(case) for case in LAUNCHER_CASES]}


def _case(value, case_id):
    return next(case for case in value["cases"] if case["id"] == case_id)


def test_launcher_cases_are_well_formed():
    ids = [case["id"] for case in LAUNCHER_CASES]

    assert len(ids) == len(set(ids))
    assert all(isinstance(case_id, str) and case_id for case_id in ids)
    assert [case["id"] for case in LAUNCHER_CASES if case["call"] not in CALLS] == []
    for case in LAUNCHER_CASES:
        if case["call"] in STEP_CALLS:
            assert isinstance(case["expect"], list), case["id"]
            assert len(case["expect"]) == len(case["given"]["steps"]), case["id"]
            assert set(case["expect"]) <= {"returned", "raised"}, case["id"]
        else:
            assert case["expect"] in ("returned", "raised"), case["id"]
        if case["call"] in RUN_CALLS:
            assert {"argv", "cwd", "timeout", "stdout_path"} <= set(case["given"]), case["id"]


def test_launcher_failures_accepts_the_expected_answers():
    raw = _answers()
    masked = copy.deepcopy(raw)
    for case in masked["cases"]:
        if isinstance(case["returned"], dict) and "duration" in case["returned"]:
            case["returned"]["duration"] = "<duration>"

    assert launcher_failures(raw) == []
    assert launcher_failures(masked) == []


def _swap_first_two(value):
    value["cases"][0], value["cases"][1] = value["cases"][1], value["cases"][0]


def _set(case_id, key, item):
    return lambda value: _case(value, case_id).update({key: item})


def _observe(case_id, key, item):
    return lambda value: _case(value, case_id)["observed"].update({key: item})


def _outcome(case_id, key, item):
    return lambda value: _case(value, case_id)["returned"].update({key: item})


def _unexpected_raise(value):
    _case(value, "direct_exit_zero_captures_stdout").update(returned=None, raised={"type": "OSError", "message": "boom"})


def _missing_raise(value):
    _case(value, "direct_missing_cwd_is_refused").update(returned={"argv": ["x"]}, raised=None)


def _wrong_step(value):
    _case(value, "probe_other_error_propagates_uncached")["returned"][0] = {"returned": None}


@pytest.mark.parametrize(
    "change, start",
    [
        pytest.param(
            _unexpected_raise, "direct_exit_zero_captures_stdout: expected returned, got raised OSError: boom", id="an unexpected raise"
        ),
        pytest.param(_missing_raise, "direct_missing_cwd_is_refused: expected raised, got returned", id="a missing raise"),
        pytest.param(_wrong_step, "probe_other_error_propagates_uncached: step 0: expected raised", id="a step of the wrong kind"),
        pytest.param(
            _outcome("direct_exit_zero_captures_stdout", "exit_code", None),
            "direct_exit_zero_captures_stdout: timed_out is False with exit_code None",
            id="a null exit code that did not time out",
        ),
        pytest.param(
            _outcome("direct_non_zero_exit_is_a_value", "duration", 0),
            "direct_non_zero_exit_is_a_value: duration 0",
            id="a zero duration",
        ),
        pytest.param(
            _observe("bwrap_timeout_kills_the_tree", "tree_gone", False),
            "bwrap_timeout_kills_the_tree: tree_gone",
            id="a tree that outlived the kill",
        ),
        pytest.param(
            _observe("unshare_timeout_kills_the_tree", "ready", False),
            "unshare_timeout_kills_the_tree: ready",
            id="a tree that was never ready",
        ),
        pytest.param(
            _observe("direct_timeout_keeps_the_partial_log", "log", ""),
            "direct_timeout_keeps_the_partial_log: log",
            id="a partial log that is not started",
        ),
        pytest.param(
            _observe("direct_stdin_is_at_eof", "log", "stdin gave 'y\\n'\n"),
            "direct_stdin_is_at_eof: log",
            id="a child that read the driver's stdin",
        ),
        pytest.param(
            _observe("direct_old_log_is_truncated", "log", "output from the attempt before the crash\nthis attempt\n"),
            "direct_old_log_is_truncated: log",
            id="a log that kept the attempt before",
        ),
        pytest.param(
            _observe("direct_on_spawn_sees_the_live_process", "spawn_calls", 2),
            "direct_on_spawn_sees_the_live_process: spawn_calls",
            id="a hook called twice",
        ),
        pytest.param(
            _observe("direct_raising_on_spawn_kills_the_child", "child_exited", False),
            "direct_raising_on_spawn_kills_the_child: child_exited",
            id="a child left running by a raising hook",
        ),
        pytest.param(
            _observe("kill_tree_spares_the_own_group", "killed", False),
            "kill_tree_spares_the_own_group: killed",
            id="a stand-in that was not killed",
        ),
        pytest.param(_observe("wrap_bwrap", "input_unchanged", False), "wrap_bwrap: input_unchanged", id="a wrap that changed its input"),
        pytest.param(_observe("wrap_direct", "new_list", False), "wrap_direct: new_list", id="a direct wrap that returned its input"),
        pytest.param(
            _swap_first_two,
            f"{LAUNCHER_CASES[1]['id']}: answered at position 0",
            id="answers out of order",
        ),
        pytest.param(
            _set("direct_raising_on_spawn_kills_the_child", "raised", {"type": "RuntimeError", "message": "other"}),
            "direct_raising_on_spawn_kills_the_child: raised",
            id="a raising hook whose error is not the hook's",
        ),
    ],
)
def test_launcher_failures_names_each_failure(change, start):
    value = _answers()
    change(value)

    failures = launcher_failures(value)

    assert len(failures) == 1, failures
    assert failures[0].startswith(start), failures
