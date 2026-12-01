"""The recorder without `am`: the pin check, the registry, and the record command's outcomes."""

import os
import tempfile

import pytest

from tests.scenario import (
    agent_signals,
    board_comments,
    board_run,
    contract_control,
    contract_reads,
    contract_run,
    detached_board_pause_resume,
    detached_pause_resume,
    detached_run,
    feed_contract,
    harness_timeout,
    integrate,
    live_control,
    milestone_resume,
    milestone_run,
    multi_process,
    parallel_milestone,
    production_wiring,
    recorder,
    recording,
    store_contention,
    story_run,
)
from tests.scenario.drive import Pin, RecordingError
from tests.scenario.masking import mask
from tests.scenario.recorder import CHECKS, SCENARIOS, main, pin_checkout
from tests.scenario.sandbox import git

FAKE_PIN_COMMIT = "74cc2a0" + "0" * 33
"""A commit a faked pin claims; no real checkout is at it."""


def _ok(argv):
    return {"argv": argv, "exit_code": 0, "envelope": {"ok": True, "data": {}}, "stdout": None, "stderr": ""}


def _body(subject="base"):
    """A well-formed recording body: everything but `format`, `scenario` and `am`; `subject` is its one commit's."""
    sha = "a" * 40
    git_state_value = {
        "branches": {"main": sha},
        "log": {"main": [{"sha": sha, "parents": [], "subject": subject, "body": ""}]},
        "contains": {"main": []},
        "worktrees": [{"path": "/tmp/x", "head": sha, "branch": "main"}],
        "status": "",
    }
    return {
        "cards": {"subtask": "c1"},
        "commands": [_ok(["run", "--card", "c1"])],
        "events": [{"seq": 1, "gseq": 1, "event": "run_upsert", "story": None, "card": None, "phase": None, "attempt": None}],
        "final_status": {"run": "done", "stories": []},
        "board": {"before": [], "after": [], "changes": []},
        "git": {"before": git_state_value, "after": git_state_value, "changes": {"created": [], "deleted": [], "moved": {}}},
        "reads": {"status": _ok(["status"]), "runs": _ok(["runs"]), "events": _ok(["events"]), "logs": [_ok(["logs"])]},
    }


def _committed_repository(folder):
    folder.mkdir()
    env = dict(os.environ)
    git(env, folder, "init", "-b", "main")
    (folder / "pyproject.toml").write_text("[project]\nname = 'not-am'\n", encoding="utf-8")
    git(env, folder, "add", "pyproject.toml")
    git(env, folder, "commit", "-m", "not am")
    return folder


def _missing(tmp_path):
    return tmp_path / "nowhere"


def _without_pyproject(tmp_path):
    folder = tmp_path / "empty"
    folder.mkdir()
    return folder


def _not_a_checkout(tmp_path):
    folder = tmp_path / "plain"
    folder.mkdir()
    (folder / "pyproject.toml").write_text("[project]\nname = 'plain'\n", encoding="utf-8")
    return folder


def _at_another_commit(tmp_path):
    return _committed_repository(tmp_path / "other")


def _dirty(tmp_path):
    folder = _committed_repository(tmp_path / "dirty")
    (folder / "stray.txt").write_text("stray\n", encoding="utf-8")
    return folder


@pytest.fixture
def faked_pin(tmp_path, monkeypatch):
    """`main` sees a valid pin, writes under `tmp_path / "rec"`, and makes its temporary folders under `tmp_path`."""
    pin = Pin(tmp_path, FAKE_PIN_COMMIT)
    monkeypatch.setattr(recorder, "pin_checkout", lambda environ: pin)
    monkeypatch.setattr(recording, "RECORDINGS_DIR", tmp_path / "rec")
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    return pin


@pytest.mark.parametrize(
    "environ",
    [
        pytest.param({}, id="an unset variable is refused"),
        pytest.param({"UNLIT_PIN_AM": ""}, id="an empty variable is refused"),
    ],
)
def test_a_missing_pin_variable_fails_with_a_clear_message(environ):
    with pytest.raises(RecordingError) as caught:
        pin_checkout(environ)

    assert "UNLIT_PIN_AM" in str(caught.value)
    assert "python -m tests.scenario.recorder" in str(caught.value)


@pytest.mark.parametrize(
    "make, reason",
    [
        pytest.param(_missing, "does not exist", id="a folder that does not exist is refused"),
        pytest.param(_without_pyproject, "holds no pyproject.toml", id="a folder without pyproject.toml is refused"),
        pytest.param(_not_a_checkout, "is not a git checkout", id="a folder that is not a git checkout is refused"),
        pytest.param(_at_another_commit, "not am 74cc2a0", id="a clean checkout at another commit is refused"),
        pytest.param(_dirty, "uncommitted changes: stray.txt", id="a checkout with uncommitted changes is refused"),
    ],
)
def test_a_pin_folder_that_is_not_the_checkout_is_refused(tmp_path, make, reason):
    environ = {**os.environ, "UNLIT_PIN_AM": str(make(tmp_path))}

    with pytest.raises(RecordingError) as caught:
        pin_checkout(environ)

    assert reason in str(caught.value)
    assert "UNLIT_PIN_AM" in str(caught.value)


def test_main_without_the_pin_writes_nothing_and_returns_1(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(recording, "RECORDINGS_DIR", tmp_path / "rec")

    code = main([], {})

    assert code == 1
    assert "UNLIT_PIN_AM" in capsys.readouterr().err
    assert not (tmp_path / "rec").exists()


def test_main_refuses_an_unknown_scenario(capsys):
    code = main(["nope"], {"UNLIT_PIN_AM": "/nowhere"})

    err = capsys.readouterr().err
    assert code == 2
    assert "unknown scenario: nope" in err
    assert "one_card_run" in err


def test_every_scenario_is_registered_in_order_with_its_check():
    families = [
        production_wiring.CASES,
        story_run.CASES,
        feed_contract.CASES,
        milestone_run.CASES,
        milestone_resume.CASES,
        parallel_milestone.CASES,
        board_run.CASES,
        board_comments.CASES,
        integrate.CASES,
        detached_run.CASES,
        detached_pause_resume.CASES,
        detached_board_pause_resume.CASES,
        live_control.CASES,
        agent_signals.CASES,
        harness_timeout.CASES,
        multi_process.CASES,
        store_contention.CASES,
        contract_run.CASES,
        contract_reads.CASES,
        contract_control.CASES,
    ]

    assert list(SCENARIOS) == ["one_card_run", *(case.name for cases in families for case in cases)]
    assert list(CHECKS) == list(SCENARIOS)


def test_main_reports_a_failing_scenario_and_keeps_the_old_file(tmp_path, faked_pin, monkeypatch, capsys):
    def fails(sandbox, pin):
        raise RecordingError("boom")

    monkeypatch.setattr(recorder, "SCENARIOS", {"fails": fails})
    (tmp_path / "rec").mkdir()
    old = tmp_path / "rec" / "fails.json"
    old.write_text("old\n", encoding="utf-8")

    code = main([], {})

    assert code == 1
    assert "fails: boom" in capsys.readouterr().err
    assert old.read_text(encoding="utf-8") == "old\n"
    assert [path.name for path in tmp_path.iterdir() if path.name.startswith("unlit-")] == []


def test_main_writes_a_passing_scenario_canonically(tmp_path, faked_pin, monkeypatch, capsys):
    monkeypatch.setattr(recorder, "SCENARIOS", {"passes": lambda sandbox, pin: _body()})

    code = main(["passes"], {})

    path = tmp_path / "rec" / "passes.json"
    expected = {**mask(_body(), tmp_path / "elsewhere"), "format": 1, "scenario": "passes", "am": {"commit": FAKE_PIN_COMMIT}}
    text = path.read_text(encoding="utf-8")
    assert code == 0
    assert text == recording.dump(expected)
    assert "<sha:1>" in text
    assert "a" * 40 not in text
    assert recording.load(path)["am"] == {"commit": FAKE_PIN_COMMIT}
    assert f"recorded passes -> {path}" in capsys.readouterr().out
    assert [path.name for path in tmp_path.iterdir() if path.name.startswith("unlit-")] == []


def test_main_does_not_write_a_malformed_recording(tmp_path, faked_pin, monkeypatch, capsys):
    monkeypatch.setattr(recorder, "SCENARIOS", {"malformed": lambda sandbox, pin: {**_body(), "events": "none"}})

    code = main([], {})

    assert code == 1
    assert "malformed: the recording is malformed: events: not a list" in capsys.readouterr().err
    assert not (tmp_path / "rec" / "malformed.json").exists()


def test_main_fails_a_scenario_when_the_pin_moves_while_it_runs(tmp_path, monkeypatch, capsys):
    pins = iter([Pin(tmp_path, FAKE_PIN_COMMIT), Pin(tmp_path, "74cc2a0" + "1" * 33)])
    monkeypatch.setattr(recorder, "pin_checkout", lambda environ: next(pins))
    monkeypatch.setattr(recorder, "SCENARIOS", {"moves": lambda sandbox, pin: _body()})
    monkeypatch.setattr(recording, "RECORDINGS_DIR", tmp_path / "rec")
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))

    code = main([], {})

    assert code == 1
    assert "moves: the pin moved from" in capsys.readouterr().err
    assert not (tmp_path / "rec" / "moves.json").exists()


def test_main_runs_each_scenario_twice_in_fresh_sandboxes(tmp_path, faked_pin, monkeypatch):
    roots = []

    def passes(sandbox, pin):
        roots.append(sandbox.root)
        return _body()

    monkeypatch.setattr(recorder, "SCENARIOS", {"passes": passes})

    code = main([], {})

    assert code == 0
    assert len(roots) == 2
    assert roots[0] != roots[1]
    assert [root.exists() for root in roots] == [False, False]
    assert [path.name for path in (tmp_path / "rec").iterdir()] == ["passes.json"]


def test_the_sandbox_folder_is_masked_in_the_written_recording(tmp_path, faked_pin, monkeypatch):
    def in_the_sandbox(sandbox, pin):
        body = _body()
        after = dict(body["git"]["after"])
        after["worktrees"] = [{"path": str(sandbox.root), "head": "a" * 40, "branch": "main"}]
        body["git"] = {**body["git"], "after": after}
        return body

    monkeypatch.setattr(recorder, "SCENARIOS", {"paths": in_the_sandbox})

    code = main([], {})

    text = (tmp_path / "rec" / "paths.json").read_text(encoding="utf-8")
    assert code == 0
    assert '"path": "<tmp>/sandbox/project"' in text
    assert "unlit-paths-" not in text


def test_main_fails_when_the_two_passes_differ(tmp_path, faked_pin, monkeypatch, capsys):
    subjects = iter(["first subject", "second subject"])
    monkeypatch.setattr(recorder, "SCENARIOS", {"drifts": lambda sandbox, pin: _body(next(subjects))})
    (tmp_path / "rec").mkdir()
    old = tmp_path / "rec" / "drifts.json"
    old.write_text("old\n", encoding="utf-8")

    code = main([], {})

    err = capsys.readouterr().err
    assert code == 1
    assert "drifts: the two passes differ" in err
    assert "pass 1" in err
    assert "pass 2" in err
    assert "first subject" in err
    assert "second subject" in err
    assert old.read_text(encoding="utf-8") == "old\n"
    assert [path.name for path in tmp_path.iterdir() if path.name.startswith("unlit-")] == []


def test_a_failing_first_pass_stops_before_the_second(tmp_path, faked_pin, monkeypatch, capsys):
    calls = []

    def fails(sandbox, pin):
        calls.append(sandbox.root)
        raise RecordingError("boom")

    monkeypatch.setattr(recorder, "SCENARIOS", {"fails": fails})

    code = main([], {})

    assert code == 1
    assert len(calls) == 1
    assert "fails: boom" in capsys.readouterr().err


def test_the_saved_recording_keeps_the_name_am(tmp_path, faked_pin, monkeypatch):
    def commented(sandbox, pin):
        card = {"id": "c1", "title": "Subtask", "status": "done", "parent_id": None, "blocked_by": [], "comments": []}
        note = {"author": "am", "body": "am-key: x"}
        return {**_body(), "board": {"before": [card], "after": [{**card, "comments": [note]}], "changes": []}}

    monkeypatch.setattr(recorder, "SCENARIOS", {"commented": commented})

    code = main([], {})

    text = (tmp_path / "rec" / "commented.json").read_text(encoding="utf-8")
    assert code == 0
    assert '"author": "am"' in text
    assert "am-key: x" in text
    assert "unlit-key" not in text


def test_a_masking_collision_fails_the_scenario(tmp_path, faked_pin, monkeypatch, capsys):
    cards = {"2026-11-30T11:58:05.5Z": "c1", "2026-11-30T11:58:05.500000Z": "c2"}
    monkeypatch.setattr(recorder, "SCENARIOS", {"collides": lambda sandbox, pin: {**_body(), "cards": cards}})

    code = main([], {})

    err = capsys.readouterr().err
    assert code == 1
    assert err.startswith("collides: masking cards would merge its keys")
    assert not (tmp_path / "rec" / "collides.json").exists()
