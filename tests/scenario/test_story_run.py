"""The `story_*` family without `am`: each case's check passes its committed recording and names each broken part."""

import copy

import pytest

from tests.scenario.recording import RECORDINGS_DIR, load
from tests.scenario.story_run import CASES, CHECKS, TITLES, branch_of


def _recording(name):
    return copy.deepcopy(load(RECORDINGS_DIR / f"{name}.json"))


def _card(value, name):
    return next(card for card in value["board"]["after"] if card["id"] == value["cards"][name])


def _data(value, index):
    return value["commands"][index]["envelope"]["data"]


def _branch(value, name):
    return branch_of(value["git"]["after"]["branches"], value["cards"][name])


def _add_branch(value, name):
    value["git"]["after"]["branches"][name] = "<sha:1>"


def _lease(value, index):
    return _data(value, index)["runs"][0]["lease"]


@pytest.mark.parametrize("case", [pytest.param(case, id=case.name) for case in CASES])
def test_each_case_passes_its_committed_recording(case):
    assert CHECKS[case.name](_recording(case.name)) == []


@pytest.mark.parametrize(
    "name, change, start",
    [
        pytest.param(
            "story_blocked_refused",
            lambda r: r["commands"][0]["envelope"]["error"].update(type="CliError"),
            "run: exit 3",
            id="a refusal of another type fails",
        ),
        pytest.param(
            "story_blocked_refused",
            lambda r: r["commands"][0]["envelope"]["error"].update(message="blocked"),
            "run: the refusal",
            id="a refusal that names neither story fails",
        ),
        pytest.param("story_blocked_refused", lambda r: r["observed"].update(runs_dir=["x"]), "observed.runs_dir", id="a run folder fails"),
        pytest.param("story_blocked_refused", lambda r: _add_branch(r, "m3/x"), "git: branches", id="a branch made by a refusal fails"),
        pytest.param(
            "story_blocked_refused",
            lambda r: r["board"]["changes"].append({"id": "x"}),
            "board:",
            id="a card moved by a refusal fails",
        ),
        pytest.param(
            "story_two_in_sequence", lambda r: _data(r, 0).update(done=False), "story A: exit 0", id="a story run not done fails"
        ),
        pytest.param(
            "story_two_in_sequence",
            lambda r: _data(r, 1).update(completed=[r["cards"]["b1"], r["cards"]["c1"]]),
            "story B: data.completed",
            id="a story run completing another story's subtask fails",
        ),
        pytest.param(
            "story_two_in_sequence",
            lambda r: _data(r, 1).update(integrated=True),
            "story B: data holds ['integrated']",
            id="a story run that integrates fails",
        ),
        pytest.param(
            "story_two_in_sequence",
            lambda r: r["git"]["after"]["contains"][_branch(r, "b1")].remove(_branch(r, "a2")),
            "git: ",
            id="story B not rooted on story A's tip fails",
        ),
        pytest.param(
            "story_two_in_sequence",
            lambda r: r["observed"]["between"]["branches"].update({_branch(r, "a2"): "<sha:99>"}),
            "git: story B's run moved",
            id="story A's branch moved by story B's run fails",
        ),
        pytest.param(
            "story_two_in_sequence", lambda r: _add_branch(r, "m3-integrate"), "git: branches of", id="an integration branch fails"
        ),
        pytest.param(
            "story_two_in_sequence",
            lambda r: r["observed"]["between"]["statuses"].update(C="todo"),
            "board after story A",
            id="story C unblocked by story A alone fails",
        ),
        pytest.param(
            "story_two_in_sequence",
            lambda r: _card(r, "c1").update(status="done"),
            "board after story B",
            id="a subtask of story C run fails",
        ),
        pytest.param(
            "story_two_in_sequence",
            lambda r: r["listing"]["envelope"]["data"]["runs"][0].update(story_id=None),
            "listing: run",
            id="a run listed without its story fails",
        ),
        pytest.param(
            "story_two_in_sequence",
            lambda r: r["observed"]["launches"][1].append(r["observed"]["launches"][1][0]),
            "launches:",
            id="a phase launched twice fails",
        ),
        pytest.param(
            "story_detached_pause_resume",
            lambda r: _data(r, 0).update(extra=1),
            "detach:",
            id="a detach answer with other keys fails",
        ),
        pytest.param(
            "story_detached_pause_resume",
            lambda r: _lease(r, 1).update(pid="<pid:99>"),
            "held listing: lease",
            id="a lease held by another pid fails",
        ),
        pytest.param(
            "story_detached_pause_resume",
            lambda r: _data(r, 2)["run"].update(status="stopped"),
            "held status",
            id="a held run that is not started fails",
        ),
        pytest.param(
            "story_detached_pause_resume",
            lambda r: _data(r, 4)["control"]["requests"][0].update(handled_at=None),
            "handled status",
            id="a pause not handled fails",
        ),
        pytest.param(
            "story_detached_pause_resume",
            lambda r: r["observed"]["report"]["data"].update(done=True),
            "report:",
            id="a parked report that says done fails",
        ),
        pytest.param(
            "story_detached_pause_resume",
            lambda r: _data(r, 6)["run"].update(status="started"),
            "stopped status",
            id="a parked run not stopped fails",
        ),
        pytest.param(
            "story_detached_pause_resume",
            lambda r: _data(r, 7).update(resumed=False),
            "resume: ",
            id="a resume that does not say resumed fails",
        ),
        pytest.param(
            "story_detached_pause_resume",
            lambda r: r["observed"]["launches"].append({**r["observed"]["launches"][0], "result_path": "/r/x/c/explore.1/result.json"}),
            "launches: cards",
            id="a card of another story launched fails",
        ),
    ],
)
def test_each_check_names_its_failure(name, change, start):
    value = _recording(name)
    change(value)

    failures = CHECKS[name](value)

    assert len(failures) == 1, failures
    assert failures[0].startswith(start), failures


def test_a_card_branch_is_found_by_its_short_id_raw_or_masked():
    branches = {"main": "s", "m3/task-a1-first-subtask-of-0123abcd": "s", "m3/task-b1-only-subtask-of-<uuid8:7>": "s"}

    assert branch_of(branches, "0123abcd-0000-4000-8000-000000000000") == "m3/task-a1-first-subtask-of-0123abcd"
    assert branch_of(branches, "<uuid:7>") == "m3/task-b1-only-subtask-of-<uuid8:7>"
    assert branch_of(branches, "<uuid:8>") is None


def test_the_board_holds_am_s_milestone_titles():
    value = _recording("story_two_in_sequence")

    assert {name: _card(value, name)["title"] for name in TITLES} == TITLES
