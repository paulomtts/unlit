"""The `wiring_*` family without `am`: each case's check passes its committed recording and names each broken part."""

import copy
import json
from datetime import UTC, datetime

import pytest

from tests.scenario.production_wiring import CASES, CHECKS, LIMITS, brief, feedback_of, result
from tests.scenario.recording import RECORDINGS_DIR, load


def _recording(name):
    return copy.deepcopy(load(RECORDINGS_DIR / f"{name}.json"))


def _artifact(value, phase, attempt, name):
    entry = next(e for e in value["runs"][0]["reads"]["logs"] if e["argv"][-4:] == ["--phase", phase, "--attempt", str(attempt)])
    return entry["envelope"]["data"]["artifacts"][name]


def _rewrite_result(value, phase, **fields):
    artifact = _artifact(value, phase, 1, "result")
    artifact["text"] = json.dumps({**json.loads(artifact["text"]), **fields})


def _append_to_brief(value, phase, attempt, text):
    _artifact(value, phase, attempt, "prompt")["text"] += text


def _rename_in_brief(value, phase, old, new):
    artifact = _artifact(value, phase, 1, "prompt")
    artifact["text"] = artifact["text"].replace(old, new)


def _subtask_card(value):
    return next(card for card in value["board"]["after"] if card["id"] == value["cards"]["subtask"])


def _agent_phase(value, name):
    phases = value["runs"][0]["final_status"]["stories"][0]["subtasks"][0]["phases"]
    return next(phase for phase in phases if phase["name"] == name)


def _worktree(value):
    return value["observed"]["worktree"]


@pytest.mark.parametrize("case", [pytest.param(case, id=case.name) for case in CASES])
def test_each_case_passes_its_committed_recording(case):
    assert CHECKS[case.name](_recording(case.name)) == []


@pytest.mark.parametrize(
    "name, change, start",
    [
        pytest.param("wiring_card_run", lambda r: r["commands"][0].update(exit_code=1), "run: exit 1", id="a run that exits 1 fails"),
        pytest.param(
            "wiring_card_run",
            lambda r: _subtask_card(r).update(status="todo"),
            "board: the subtask",
            id="a subtask not done on the board fails",
        ),
        pytest.param(
            "wiring_card_run",
            lambda r: _agent_phase(r, "review")["attempts"][0].update(status="failed"),
            "phase review",
            id="an agent attempt that is not ok fails",
        ),
        pytest.param(
            "wiring_card_run",
            lambda r: r["observed"]["launches"].reverse(),
            "launches: phases",
            id="phases launched out of order fail",
        ),
        pytest.param(
            "wiring_card_run",
            lambda r: r["observed"]["launches"][0].update(cwd="<tmp>/sandbox/project"),
            "launches: ['explore'] did not run in the worktree",
            id="an agent run outside the worktree fails",
        ),
        pytest.param(
            "wiring_card_run",
            lambda r: _worktree(r).update(stray=["prompt.txt"]),
            "worktree: status",
            id="a run file left in the worktree fails",
        ),
        pytest.param(
            "wiring_card_run",
            lambda r: _rename_in_brief(r, "plan", "## Result contract", "## Result"),
            "briefs: plan's brief has no",
            id="a brief without the result contract fails",
        ),
        pytest.param(
            "wiring_card_run",
            lambda r: r["observed"]["documents"].update(spec_exists=False),
            "documents: spec_path",
            id="a spec that is not on disk fails",
        ),
        pytest.param(
            "wiring_card_run",
            lambda r: _worktree(r)["files"].remove(r["observed"]["documents"]["plan_path"]),
            "documents: plan_path",
            id="a plan that is not tracked fails",
        ),
        pytest.param(
            "wiring_card_run",
            lambda r: _worktree(r)["commits"][0].update(subject="feat: early"),
            "worktree: the oldest commit",
            id="a branch whose oldest commit is not the docs commit fails",
        ),
        pytest.param(
            "wiring_card_run",
            lambda r: _worktree(r)["commits"][0].update(body="Plan-Hash: 00000000"),
            "worktree: the docs commit ends",
            id="a docs commit with another plan hash fails",
        ),
        pytest.param(
            "wiring_card_run",
            lambda r: _worktree(r)["commits"][-1].update(body=""),
            "worktree: commits",
            id="a commit without the trailer fails",
        ),
        pytest.param(
            "wiring_card_run",
            lambda r: _rewrite_result(r, "implement", plan_hash="00000000"),
            "results: implement's plan_hash",
            id="an implement result with another plan hash fails",
        ),
        pytest.param(
            "wiring_card_run",
            lambda r: _rewrite_result(r, "review", porcelain="?? x"),
            "results: review's porcelain",
            id="a review that saw a dirty tree fails",
        ),
        pytest.param(
            "wiring_card_run",
            lambda r: _rewrite_result(r, "review", commit_count=1, tagged_count=1),
            "results: review counted",
            id="a review that counted other commits fails",
        ),
        pytest.param(
            "wiring_card_run",
            lambda r: _append_to_brief(r, "explore", 1, "\n## feedback\nFeedback from review\n"),
            "briefs: ['explore.1'] carry a feedback section",
            id="a clean run with a feedback section fails",
        ),
        pytest.param(
            "wiring_critic_spec_once",
            lambda r: r["observed"].update(budget={"validate_spec": 1}),
            "observed.budget",
            id="an unspent block fails",
        ),
        pytest.param(
            "wiring_critic_spec_once",
            lambda r: r["observed"]["launches"][3].update(result_path=r["observed"]["launches"][1]["result_path"]),
            "launches: spec ran in",
            id="a looped spec in its first attempt folder fails",
        ),
        pytest.param(
            "wiring_critic_plan_once",
            lambda r: _artifact(r, "plan", 2, "prompt").update(text="no feedback"),
            "briefs: plan.2 has no feedback section",
            id="a looped plan without feedback fails",
        ),
        pytest.param(
            "wiring_critic_plan_once",
            lambda r: _append_to_brief(r, "implement", 1, "\n## feedback\nFeedback from review\n"),
            "briefs: ['implement.1'] carry a feedback section",
            id="feedback beyond the looped phase fails",
        ),
        pytest.param(
            "wiring_critic_spec_twice",
            lambda r: r["commands"][0]["envelope"]["data"].update(detail="blocked"),
            "run: data.detail",
            id="an escalation that does not say blocked=validation fails",
        ),
        pytest.param(
            "wiring_critic_spec_twice",
            lambda r: _subtask_card(r).update(status="done"),
            "board: the subtask is 'done'",
            id="an escalated subtask marked done fails",
        ),
        pytest.param(
            "wiring_critic_both_once", lambda r: r["observed"]["launches"].pop(), "launches: phases", id="a walk without review fails"
        ),
        pytest.param(
            "wiring_ignored_documents",
            lambda r: _worktree(r)["files"].append(r["observed"]["documents"]["spec_path"]),
            "worktree: ['docs/superpowers/",
            id="a tracked ignored document fails",
        ),
        pytest.param(
            "wiring_ignored_documents",
            lambda r: _worktree(r)["commits"][0].update(subject="docs: add spec and plan for Subtask"),
            "worktree: ['docs: add spec and plan for Subtask']",
            id="a docs commit in an ignoring repository fails",
        ),
        pytest.param(
            "wiring_usage_limit_far",
            lambda r: r["observed"]["limit"].update(reset="<time:1:iso-offset>"),
            "run: data.detail",
            id="an escalation that does not name the reset fails",
        ),
        pytest.param(
            "wiring_usage_limit_far",
            lambda r: r["observed"]["limit"]["table"]["explore"].update(hits=1),
            "observed.limit",
            id="an unspent limit hit fails",
        ),
        pytest.param(
            "wiring_usage_limit_far",
            lambda r: r["observed"]["launches"].append({"phase": "explore", "cwd": "", "result_path": "/a/explore.1/result.json"}),
            "launches:",
            id="a launch past a far limit fails",
        ),
        pytest.param(
            "wiring_usage_limit_waited",
            lambda r: r["observed"]["launches"][0].update(result_path="/runs/r/c/explore.1/result.json"),
            "launches: explore ran in",
            id="an explore that was not dispatched again fails",
        ),
        pytest.param(
            "wiring_usage_limit_waited",
            lambda r: _artifact(r, "explore", 1, "stdout").update(text=""),
            "logs: explore.1's stdout",
            id="a first explore without the limit line fails",
        ),
    ],
)
def test_each_check_names_its_failure(name, change, start):
    value = _recording(name)
    change(value)

    failures = CHECKS[name](value)

    assert len(failures) == 1, failures
    assert failures[0].startswith(start), failures


def test_the_brief_readers_find_the_feedback_of_a_looped_phase():
    value = _recording("wiring_critic_spec_once")
    feedback = feedback_of(brief(value["runs"][0], "spec", 2))

    assert feedback.splitlines()[0] == "Feedback from review"
    assert feedback_of(brief(value["runs"][0], "spec", 1)) is None
    assert result(value["runs"][0], "spec", 2)["path"].startswith("docs/superpowers/specs/")
    assert brief(value["runs"][0], "spec", 3) is None


@pytest.mark.parametrize(
    "kind, now, line, reset",
    [
        pytest.param(
            "far",
            datetime(2026, 12, 30, 9, 0, tzinfo=UTC),
            "You've hit your weekly limit · resets Jan 2, 8pm (UTC)",
            "2027-01-02T20:00:00+00:00",
            id="a far reset is three days on at 8pm, across a year end",
        ),
        pytest.param(
            "waited",
            datetime(2026, 11, 30, 16, 36, 50, tzinfo=UTC),
            "You've hit your session limit · resets 4:38pm (UTC)",
            "2026-11-30T16:38:00+00:00",
            id="a waited reset is the first whole minute at least 20 seconds on",
        ),
        pytest.param(
            "waited",
            datetime(2026, 11, 30, 11, 59, 30, tzinfo=UTC),
            "You've hit your session limit · resets 12:00pm (UTC)",
            "2026-11-30T12:00:00+00:00",
            id="a waited reset at noon is written 12pm",
        ),
    ],
)
def test_the_limit_lines_name_their_reset(kind, now, line, reset):
    assert LIMITS[kind](now) == (line, reset)
