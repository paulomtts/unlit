"""The recording format on hand-built values: its canonical text, reading it back, and naming each malformation."""

import copy

import pytest

from tests.scenario.recording import dump, load, problems

SHA = "74cc2a0" + "0" * 33
"""A well-formed pin commit."""


def _command(argv, exit_code, envelope, stdout=None):
    return {"argv": argv, "exit_code": exit_code, "envelope": envelope, "stdout": stdout, "stderr": ""}


def _event(n):
    return {"seq": n, "gseq": n, "event": "run_upsert", "story": None, "card": None, "phase": None, "attempt": None}


def _recording():
    """One minimal well-formed recording of the scenario `x`."""
    ok = {"ok": True, "data": {}}
    git_state = {
        "branches": {"main": SHA},
        "log": {"main": [{"sha": SHA, "parents": [], "subject": "base", "body": ""}]},
        "contains": {"main": []},
        "worktrees": [{"path": "/tmp/x", "head": SHA, "branch": "main"}],
        "status": "",
    }
    attempt = {"n": 1, "status": "ok", "exit_code": 0}
    phase = {"name": "explore", "kind": "agent", "status": "done", "attempts": [attempt]}
    comment = {"author": "am", "body": "b"}
    card = {"id": "c1", "title": "Subtask", "status": "done", "parent_id": None, "blocked_by": [], "comments": [comment]}
    value = {
        "format": 1,
        "scenario": "x",
        "am": {"commit": SHA},
        "cards": {"subtask": "c1"},
        "commands": [_command(["run", "--card", "c1"], 0, ok)],
        "events": [_event(1), _event(2)],
        "final_status": {
            "run": "done",
            "stories": [
                {"card_id": "s1", "status": "done", "subtasks": [{"card_id": "c1", "status": "done", "phases": [phase]}]}
            ],
        },
        "board": {
            "before": [],
            "after": [card],
            "changes": [{"id": "c1", "title": "Subtask", "status": [None, "done"], "comments_added": [comment]}],
        },
        "git": {"before": git_state, "after": git_state, "changes": {"created": [], "deleted": [], "moved": {}}},
        "reads": {
            "status": _command(["status", "r1"], 0, ok),
            "runs": _command(["runs"], 0, ok),
            "events": _command(["events", "r1"], 0, ok),
            "logs": [_command(["logs", "r1", "c1"], 0, ok)],
        },
    }
    return copy.deepcopy(value)


def test_a_minimal_recording_has_no_problems():
    assert problems(_recording(), "x") == []


@pytest.mark.parametrize(
    "change, field",
    [
        pytest.param(lambda r: r.pop("git"), "git", id="a missing top-level key is named"),
        pytest.param(lambda r: r.update(extra=1), "extra", id="an extra top-level key is named"),
        pytest.param(lambda r: r.update(format=2), "format", id="another format version is named"),
        pytest.param(lambda r: r.update(scenario="y"), "scenario", id="a scenario that differs from the name is named"),
        pytest.param(lambda r: r["am"].update(commit="74cc2a0"), "am.commit", id="a short am commit is named"),
        pytest.param(lambda r: r.update(commands=[]), "commands", id="an empty command list is named"),
        pytest.param(
            lambda r: r["commands"][0].update(envelope=None, stdout=None),
            "commands[0]",
            id="a command with neither an envelope nor stdout is named",
        ),
        pytest.param(
            lambda r: r["commands"][0].update(exit_code=3),
            "commands[0].envelope",
            id="an ok envelope with exit code 3 is named",
        ),
        pytest.param(
            lambda r: r["commands"].append(_command(["x"], 0, {"ok": False, "error": {"type": "E", "message": "m"}})),
            "commands[1].envelope",
            id="a refusal with exit code 0 is named",
        ),
        pytest.param(
            lambda r: r["commands"].append(_command(["x"], 3, {"ok": False, "error": {"message": "m"}})),
            "commands[1].envelope.error.type",
            id="an error without a type is named",
        ),
        pytest.param(lambda r: r["events"][1].update(seq=3), "events[1].seq", id="an event seq that skips is named"),
        pytest.param(lambda r: r["events"][1].update(gseq=1), "events[1].gseq", id="a gseq that does not increase is named"),
        pytest.param(lambda r: r["events"][0].update(event="nope"), "events[0].event", id="an unknown event kind is named"),
        pytest.param(lambda r: r["reads"].pop("logs"), "reads", id="reads without logs is named"),
    ],
)
def test_each_malformation_is_named(change, field):
    value = _recording()
    change(value)

    found = problems(value, "x")

    assert [line.partition(":")[0] for line in found] == [field], found


def test_a_value_that_is_not_an_object_is_one_problem():
    assert problems([], "x") == ["recording: a list, not an object"]


def test_dump_is_sorted_indented_and_ends_with_a_newline():
    assert dump({"b": 1, "a": "é"}) == '{\n  "a": "é",\n  "b": 1\n}\n'


def test_load_reads_back_what_dump_wrote(tmp_path):
    path = tmp_path / "x.json"
    path.write_text(dump(_recording()), encoding="utf-8")

    assert load(path) == _recording()


def test_load_names_the_file_on_invalid_json(tmp_path):
    path = tmp_path / "broken.json"
    path.write_text("{not json", encoding="utf-8")

    with pytest.raises(ValueError, match="broken.json"):
        load(path)
