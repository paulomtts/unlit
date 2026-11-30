"""The recorder without `am`: the pin check, `am`'s environment, board and git state, and the record command's outcomes."""

import os
import shutil
import tempfile

import pytest

from tests.scenario import recorder, recording
from tests.scenario.masking import mask
from tests.scenario.recorder import (
    SCENARIOS,
    Pin,
    RecordingError,
    am_environment,
    board_changes,
    board_state,
    command_entry,
    events_of,
    final_status_of,
    git_changes,
    git_state,
    main,
    ok_data,
    phase_log_arguments,
    pin_checkout,
    run_am,
)
from tests.scenario.sandbox import add_card, brd, build_sandbox, git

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


def test_the_scenarios_this_card_records_are_registered():
    assert list(SCENARIOS) == ["one_card_run"]


def test_am_environment_drops_outer_venv_and_am_variables(tmp_path, monkeypatch):
    monkeypatch.setenv("VIRTUAL_ENV", str(tmp_path / "venv"))
    monkeypatch.setenv("AM_VERIFY_JSON", "[]")
    sandbox = build_sandbox(tmp_path / "sandbox")

    env = am_environment(sandbox)

    assert "VIRTUAL_ENV" not in env
    assert [name for name in env if name.startswith("AM_")] == []
    assert (env["UV_FROZEN"], env["UV_PYTHON_DOWNLOADS"]) == ("1", "never")
    assert env["XDG_DATA_HOME"] == str(sandbox.data_home)


def test_a_command_without_uv_on_path_is_refused(tmp_path):
    tools = tmp_path / "tools"
    tools.mkdir()
    for name in ("git", "brd"):
        (tools / name).symlink_to(shutil.which(name))
    sandbox = build_sandbox(tmp_path / "sandbox", search_path=str(tools))

    with pytest.raises(RecordingError) as caught:
        run_am(sandbox, Pin(tmp_path, FAKE_PIN_COMMIT), "runs")

    assert "the uv command must be on PATH" in str(caught.value)


@pytest.mark.parametrize(
    "stdout, envelope, raw",
    [
        pytest.param('{"ok": true, "data": 1}\n', {"ok": True, "data": 1}, None, id="one JSON object is kept as the envelope"),
        pytest.param("not json\n", None, "not json\n", id="text that is not JSON is kept raw"),
        pytest.param("[1, 2]\n", None, "[1, 2]\n", id="JSON that is not an object is kept raw"),
        pytest.param("", None, "", id="empty output is kept raw"),
    ],
)
def test_a_command_entry_keeps_the_envelope_or_the_raw_text(stdout, envelope, raw):
    entry = command_entry(("runs",), 0, stdout, "warn\n")

    assert entry == {"argv": ["runs"], "exit_code": 0, "envelope": envelope, "stdout": raw, "stderr": "warn\n"}


def test_board_state_reads_statuses_and_comments(sandbox):
    milestone = add_card(sandbox, "Milestone 1")
    story = add_card(sandbox, "Story", parent=milestone)
    subtask = add_card(sandbox, "Subtask", parent=story)
    brd(sandbox, "comment", "add", subtask, "a note", "--author", "tester")

    state = board_state(sandbox)

    status = brd(sandbox, "show", milestone)["status"]
    assert state == [
        {"id": milestone, "title": "Milestone 1", "status": status, "parent_id": None, "blocked_by": [], "comments": []},
        {"id": story, "title": "Story", "status": status, "parent_id": milestone, "blocked_by": [], "comments": []},
        {
            "id": subtask,
            "title": "Subtask",
            "status": status,
            "parent_id": story,
            "blocked_by": [],
            "comments": [{"author": "tester", "body": "a note"}],
        },
    ]


def test_board_changes_name_status_moves_and_added_comments():
    note = {"author": "am", "body": "done"}
    before = [
        {"id": "a", "title": "Moved", "status": "todo", "parent_id": None, "blocked_by": [], "comments": []},
        {"id": "b", "title": "Commented", "status": "done", "parent_id": None, "blocked_by": [], "comments": [note]},
        {"id": "c", "title": "Still", "status": "todo", "parent_id": None, "blocked_by": [], "comments": []},
    ]
    after = [
        {"id": "a", "title": "Moved", "status": "done", "parent_id": None, "blocked_by": [], "comments": []},
        {"id": "b", "title": "Commented", "status": "done", "parent_id": None, "blocked_by": [], "comments": [note, note]},
        {"id": "c", "title": "Still", "status": "todo", "parent_id": None, "blocked_by": [], "comments": []},
        {"id": "d", "title": "New", "status": "todo", "parent_id": None, "blocked_by": [], "comments": [note]},
    ]

    assert board_changes(before, after) == [
        {"id": "a", "title": "Moved", "status": ["todo", "done"], "comments_added": []},
        {"id": "b", "title": "Commented", "status": ["done", "done"], "comments_added": [note]},
        {"id": "d", "title": "New", "status": [None, "todo"], "comments_added": [note]},
    ]


def test_git_state_reads_branches_logs_containment_and_worktrees(sandbox, tmp_path):
    env, root = sandbox.env, sandbox.root
    main_tip = git(env, root, "rev-parse", "main").strip()
    feature_tree = tmp_path / "a-feature-tree"
    detached_tree = tmp_path / "b-detached-tree"
    git(env, root, "worktree", "add", "-b", "feature", str(feature_tree), "main")
    (feature_tree / "f.txt").write_text("f\n", encoding="utf-8")
    git(env, feature_tree, "add", "f.txt")
    git(env, feature_tree, "commit", "-m", "feature work", "-m", "the body")
    git(env, root, "worktree", "add", "--detach", str(detached_tree), "main")
    feature_tip = git(env, root, "rev-parse", "feature").strip()

    state = git_state(sandbox)

    assert state["branches"] == {"feature": feature_tip, "main": main_tip}
    assert state["contains"] == {"feature": ["main"], "main": []}
    assert state["log"]["feature"][0] == {"sha": feature_tip, "parents": [main_tip], "subject": "feature work", "body": "the body"}
    assert [commit["subject"] for commit in state["log"]["main"]] == ["brd init", "base"]
    assert state["log"]["main"][-1]["parents"] == []
    assert state["worktrees"] == [
        {"path": str(root), "head": main_tip, "branch": "main"},
        {"path": str(feature_tree), "head": feature_tip, "branch": "feature"},
        {"path": str(detached_tree), "head": main_tip, "branch": None},
    ]
    assert state["status"] == ""


def test_git_changes_name_created_deleted_and_moved_branches():
    before = {"branches": {"gone": "1" * 40, "main": "2" * 40, "moved": "3" * 40}}
    after = {"branches": {"main": "2" * 40, "moved": "4" * 40, "new-b": "5" * 40, "new-a": "6" * 40}}

    assert git_changes(before, after) == {
        "created": ["new-a", "new-b"],
        "deleted": ["gone"],
        "moved": {"moved": ["3" * 40, "4" * 40]},
    }


def test_the_log_reads_follow_the_subtasks_phases():
    status_data = {
        "stories": [
            {
                "subtasks": [
                    {"card_id": "other", "phases": [{"name": "explore", "kind": "agent", "attempts": [{"n": 1}]}]},
                    {
                        "card_id": "c1",
                        "phases": [
                            {"name": "worktree", "kind": "deterministic", "attempts": []},
                            {"name": "spec", "kind": "agent", "attempts": [{"n": 1}, {"n": 2}]},
                            {"name": "verify", "kind": "deterministic", "attempts": []},
                        ],
                    },
                ]
            }
        ]
    }

    assert phase_log_arguments(status_data, "c1") == [
        ["--phase", "worktree"],
        ["--phase", "spec", "--attempt", "1"],
        ["--phase", "spec", "--attempt", "2"],
        ["--phase", "verify"],
    ]


def test_events_and_final_status_keep_only_the_recorded_fields():
    events_data = {
        "events": [
            {"seq": 1, "gseq": 7, "event": "run_upsert", "story": None, "card": None, "phase": None, "attempt": None,
             "payload": {"x": 1}, "run_id": "r1", "ts": "t"},
        ],
        "head": 7,
    }
    attempt = {"n": 1, "status": "ok", "exit_code": 0, "duration": 0.1, "dispatch": {}}
    phase = {"name": "spec", "kind": "agent", "status": "done", "attempts": [attempt], "started_at": "t", "detail": None}
    node = {"card_id": "c1", "status": "done", "phases": [phase], "branch": "b"}
    status_data = {"run": {"status": "done", "id": "r1"}, "stories": [{"card_id": "s1", "status": "done", "subtasks": [node], "level": 0}]}

    assert events_of(events_data) == [
        {"seq": 1, "gseq": 7, "event": "run_upsert", "story": None, "card": None, "phase": None, "attempt": None}
    ]
    assert final_status_of(status_data) == {
        "run": "done",
        "stories": [
            {
                "card_id": "s1",
                "status": "done",
                "subtasks": [
                    {
                        "card_id": "c1",
                        "status": "done",
                        "phases": [
                            {"name": "spec", "kind": "agent", "status": "done", "attempts": [{"n": 1, "status": "ok", "exit_code": 0}]}
                        ],
                    }
                ],
            }
        ],
    }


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


def test_ok_data_returns_the_data_of_an_ok_entry_and_refuses_any_other():
    refused = command_entry(("status", "r1"), 3, '{"ok": false, "error": {"type": "E", "message": "m"}}', "")

    assert ok_data(command_entry(("status", "r1"), 0, '{"ok": true, "data": {"x": 1}}', "")) == {"x": 1}
    with pytest.raises(RecordingError, match="am status r1 did not answer ok: exit 3"):
        ok_data(refused)
    with pytest.raises(RecordingError, match="am runs did not answer ok: exit 0, stdout 'text'"):
        ok_data(command_entry(("runs",), 0, "text", ""))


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
