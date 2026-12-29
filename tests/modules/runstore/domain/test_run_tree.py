"""Unit: the run tree `runstore` stores, read from and dumped to its payloads."""

import json
from datetime import timedelta

import pytest
from pydantic import ValidationError

from unlit.modules.runstore.domain import published, run_config, run_tree
from unlit.modules.runstore.domain.run_config import DEFAULT_HARNESS_TIMEOUT, RunConfig
from unlit.modules.runstore.domain.run_tree import Attempt, Dispatch, Run

_DISPATCH = {"harness": "claude", "model": "sonnet", "role": "planner", "cwd": "/w/ub-7", "prompt_path": "/s/r-7/plan.1/prompt.txt",
             "result_path": "/s/r-7/plan.1/result.json", "timeout": 600.0}
_ATTEMPT = {"n": 2, "dispatch": _DISPATCH, "status": "gate_failed", "exit_code": 1, "duration": 12.5, "stdout_path": "/s/r-7/out.log",
            "prompt_path": "/s/r-7/plan.2/prompt.txt", "result_path": "/s/r-7/plan.2/result.json"}
_PHASE = {"name": "plan", "kind": "agent", "status": "failed", "started_at": "2026-12-27T14:00:00Z",
          "ended_at": "2026-12-27T16:20:00+02:00", "detail": "the gate failed", "attempts": [_ATTEMPT]}
_SUBTASK = {"card_id": "s-7", "branch": "ub/7", "base_branch": "ub/6", "status": "started", "worktree_path": "/w/ub-7", "phases": [_PHASE]}
_STORY = {"card_id": "st-7", "title": "the store tree", "level": 1, "status": "started", "tip_branch": "ub/7", "subtasks": [_SUBTASK]}
_RUN = {"id": "r-7", "workflow": "milestone", "repo_dir": "/w/repo", "base_branch": "dev", "branch_prefix": "ub", "status": "started",
        "started_at": "2026-12-27T13:59:15Z", "config": {"max_concurrent_stories": 2, "verify": ["make check"]}, "milestone_id": "m-7",
        "stories": [_STORY]}
"""A run with one story, one subtask, one phase and one attempt, every optional key set."""

_MINIMAL_RUN = {key: _RUN[key] for key in ("id", "workflow", "repo_dir", "base_branch", "branch_prefix")}

_PHASE_AT = ("stories", 0, "subtasks", 0, "phases", 0)
_TRAIL = {
    "run": (), "config": ("config",), "story": _PHASE_AT[:2], "subtask": _PHASE_AT[:4], "phase": _PHASE_AT,
    "attempt": (*_PHASE_AT, "attempts", 0), "dispatch": (*_PHASE_AT, "attempts", 0, "dispatch"),
}
"""Where each level of the tree sits in a run, as a validation error locates it."""


def _node(tree, at):
    for step in _TRAIL[at]:
        tree = tree[step] if isinstance(step, int) or isinstance(tree, dict) else getattr(tree, step)
    return tree


def _run_payload(at="run", **changes):
    payload = json.loads(json.dumps(_RUN))
    _node(payload, at).update(changes)
    return payload


def _refused_at(payload):
    with pytest.raises(ValidationError) as refused:
        Run.model_validate(payload)
    return [error["loc"] for error in refused.value.errors()]


@pytest.mark.parametrize("at", list(_TRAIL))
def test_an_unknown_key_is_refused(at):
    with pytest.raises(ValidationError, match="Extra inputs are not permitted") as refused:
        Run.model_validate(_run_payload(at, surplus=1))
    assert [error["loc"] for error in refused.value.errors()] == [(*_TRAIL[at], "surplus")]


@pytest.mark.parametrize("at", ["run", "story", "subtask", "phase"])
def test_the_legacy_cancel_status_reads_canonical(at):
    run = Run.model_validate(_run_payload(at, status="cancelled"))
    assert (_node(run, at).status, _node(json.loads(run.model_dump_json()), at)["status"]) == ("canceled", "canceled")


@pytest.mark.parametrize(
    "at, status",
    [
        pytest.param("run", "bogus", id="run"),
        pytest.param("story", "bogus", id="story"),
        pytest.param("subtask", "bogus", id="subtask"),
        pytest.param("phase", "bogus", id="phase"),
        pytest.param("story", "Canceled", id="story-capitalized"),
        pytest.param("phase", 3, id="phase-not-a-string"),
    ],
)
def test_a_status_outside_the_seven_is_refused(at, status):
    assert _refused_at(_run_payload(at, status=status)) == [(*_TRAIL[at], "status")]


def test_an_attempt_in_flight_has_no_exit_code():
    attempt = Attempt(n=1, dispatch=Dispatch.model_validate(_DISPATCH))
    terminal = (attempt.exit_code, attempt.duration, attempt.prompt_path, attempt.result_path, attempt.stdout_path)
    assert (attempt.status, terminal) == ("started", (None, None, None, None, None))


def test_a_run_without_a_milestone_loads_none():
    run = Run.model_validate(_MINIMAL_RUN)
    dispatch = Dispatch.model_validate({key: value for key, value in _DISPATCH.items() if key != "timeout"})
    assert (run.milestone_id, run.config, run.stories, run.status, run.started_at) == (None, RunConfig(), [], "pending", None)
    assert dispatch.timeout == DEFAULT_HARNESS_TIMEOUT == 1800.0
    assert " ".join(run.model_dump()) == "id workflow repo_dir base_branch branch_prefix status started_at config milestone_id stories"


@pytest.mark.parametrize(
    "at, key, value",
    [
        pytest.param("attempt", "n", 0, id="attempt-zero"),
        pytest.param("attempt", "n", "1", id="attempt-number-as-text"),
        pytest.param("attempt", "n", True, id="attempt-number-as-bool"),
        pytest.param("attempt", "duration", -1.0, id="negative-duration"),
        pytest.param("attempt", "duration", float("inf"), id="infinite-duration"),
        pytest.param("attempt", "status", "done", id="unknown-attempt-status"),
        pytest.param("dispatch", "timeout", 0, id="zero-timeout"),
        pytest.param("phase", "kind", "manual", id="unknown-phase-kind"),
        pytest.param("phase", "name", "", id="empty-phase-name"),
        pytest.param("story", "level", -1, id="negative-level"),
        pytest.param("run", "id", "", id="empty-run-id"),
    ],
)
def test_a_value_out_of_bounds_is_refused(at, key, value):
    assert _refused_at(_run_payload(at, **{key: value})) == [(*_TRAIL[at], key)]


def test_a_full_run_round_trips():
    run = Run.model_validate(_run_payload())
    assert (Run.model_validate(run.model_dump(mode="json")), Run.model_validate_json(run.model_dump_json())) == (run, run)
    assert (run.stories[0].subtasks[0].phases[0].ended_at.utcoffset(), run.config.verify) == (timedelta(hours=2), ["make check"])


@pytest.mark.parametrize(
    "ours, source",
    [
        (published.Attempt, run_tree.Attempt), (published.CheckConfig, run_config.CheckConfig), (published.Dispatch, run_tree.Dispatch),
        (published.HarnessAssignment, run_config.HarnessAssignment), (published.PhaseRun, run_tree.PhaseRun), (published.Run, run_tree.Run),
        (published.RunConfig, run_config.RunConfig), (published.StoryRun, run_tree.StoryRun), (published.SubtaskRun, run_tree.SubtaskRun),
    ],
    ids=lambda record: record.__name__,
)
def test_the_domain_publishes_the_nine_records(ours, source):
    assert ours is source
