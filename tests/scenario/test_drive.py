"""The driving helpers without `am`: its environment, command entries, the board and git readers, a stand-in `uv`
for the background and follow helpers, and the readers of what a run left on disk."""

import json
import os
import shutil
import sys

import pytest

from tests.scenario.drive import (
    TERMINAL_PINS,
    TERMINAL_VARIABLES,
    VERIFY_VARIABLE,
    Follower,
    Holds,
    Pin,
    RecordingError,
    am_environment,
    board_changes,
    board_state,
    command_entry,
    control_handled,
    events_of,
    fake_log,
    final_status_of,
    finish_am,
    git_changes,
    git_state,
    kill_am,
    launches_by_card,
    lease_released,
    milestone_args,
    ok_data,
    phase_log_arguments,
    run_am,
    run_am_with_stdout,
    run_dir,
    start_am,
    wait_until,
    worktree_facts,
)
from tests.scenario.sandbox import add_card, brd, build_sandbox, git

FAKE_PIN_COMMIT = "74cc2a0" + "0" * 33
"""A commit a faked pin claims; no real checkout is at it."""

HELLO = {"event": "watch", "head": 0}
"""The first line the stand-in `uv` of the follow tests prints."""


def _with_uv(tmp_path, script):
    """A sandbox whose `uv` is a stand-in running `script`, a Python body that may read `sys.argv` and the environment."""
    tools = tmp_path / "tools"
    tools.mkdir()
    for name in ("git", "brd"):
        (tools / name).symlink_to(shutil.which(name))
    uv = tools / "uv"
    uv.write_text(f"#!{sys.executable}\nimport json, os, sys, time\n{script}\n", encoding="utf-8")
    uv.chmod(0o755)
    return build_sandbox(tmp_path / "sandbox", search_path=str(tools))


def _printing(lines, then="time.sleep(60)"):
    body = "".join(f"print({line!r}, flush=True)\n" for line in lines)
    return body + then


def _alive(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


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


def test_ok_data_returns_the_data_of_an_ok_entry_and_refuses_any_other():
    refused = command_entry(("status", "r1"), 3, '{"ok": false, "error": {"type": "E", "message": "m"}}', "")

    assert ok_data(command_entry(("status", "r1"), 0, '{"ok": true, "data": {"x": 1}}', "")) == {"x": 1}
    with pytest.raises(RecordingError, match="am status r1 did not answer ok: exit 3"):
        ok_data(refused)
    with pytest.raises(RecordingError, match="am runs did not answer ok: exit 0, stdout 'text'"):
        ok_data(command_entry(("runs",), 0, "text", ""))


def test_switches_of_the_stand_in_reach_am(tmp_path):
    sandbox = build_sandbox(tmp_path / "sandbox")

    env = am_environment(sandbox, {"FAKE_CLAUDE_HOLD_DIR": "/x"})

    assert env["FAKE_CLAUDE_HOLD_DIR"] == "/x"
    assert env["XDG_DATA_HOME"] == str(sandbox.data_home)


def test_a_variable_that_is_not_a_switch_is_refused(tmp_path):
    sandbox = build_sandbox(tmp_path / "sandbox")

    with pytest.raises(RecordingError, match="XDG_DATA_HOME is not a switch of the stand-in"):
        am_environment(sandbox, {"XDG_DATA_HOME": str(tmp_path)})


def test_run_am_runs_uv_with_the_pin_and_the_switches(tmp_path):
    script = 'print(json.dumps({"ok": True, "data": {"argv": sys.argv[1:], "hold": os.environ["FAKE_CLAUDE_HOLD_DIR"]}}))'
    sandbox = _with_uv(tmp_path, script)

    entry = run_am(sandbox, Pin(tmp_path / "pin", FAKE_PIN_COMMIT), "runs", switches={"FAKE_CLAUDE_HOLD_DIR": "/x"})

    assert entry["argv"] == ["runs"]
    assert ok_data(entry) == {"argv": ["run", "--project", str(tmp_path / "pin"), "am", "runs"], "hold": "/x"}


def test_a_background_command_finishes_into_its_entry(tmp_path):
    sandbox = _with_uv(tmp_path, 'print(json.dumps({"ok": False, "error": {"type": "E", "message": "m"}})); sys.exit(3)')

    entry = finish_am(start_am(sandbox, Pin(tmp_path, FAKE_PIN_COMMIT), "watch", "--all"), ["watch", "--all"])

    assert (entry["argv"], entry["exit_code"], entry["envelope"]["error"]["type"]) == (["watch", "--all"], 3, "E")


def test_a_background_command_past_its_timeout_is_stopped(tmp_path):
    sandbox = _with_uv(tmp_path, "time.sleep(60)")
    process = start_am(sandbox, Pin(tmp_path, FAKE_PIN_COMMIT), "run")

    with pytest.raises(RecordingError, match="am run did not finish within 0.5 seconds"):
        finish_am(process, ["run"], timeout=0.5)

    assert process.poll() is not None


def test_a_follower_reads_json_lines_up_to_a_gseq_and_stops_its_child(tmp_path):
    lines = [json.dumps(HELLO), *(json.dumps({"gseq": n}) for n in range(1, 6))]
    sandbox = _with_uv(tmp_path, _printing(lines))

    with Follower(sandbox, Pin(tmp_path, FAKE_PIN_COMMIT), "--since-seq", "0") as follower:
        hello = follower.next_line()
        read = follower.until_gseq(3)
        pid = follower.pid

    assert follower.argv == ["watch", "--all", "--follow", "--since-seq", "0"]
    assert (hello, read) == (HELLO, [{"gseq": 1}, {"gseq": 2}, {"gseq": 3}])
    assert follower.lines == [HELLO, {"gseq": 1}, {"gseq": 2}, {"gseq": 3}]
    assert not _alive(pid)


@pytest.mark.parametrize(
    "lines, then, read, why",
    [
        pytest.param(["not json"], "time.sleep(60)", "next", "a line that is not a JSON object", id="a line that is not JSON fails"),
        pytest.param(['{"gseq": 5}'], "time.sleep(60)", "until", "past gseq 3", id="a line past the awaited gseq fails"),
        pytest.param([], "time.sleep(60)", "next", "printed no line within 0.5 seconds", id="no line in time fails"),
        pytest.param([], "pass", "next", "ended its output", id="an output that ends fails"),
    ],
)
def test_a_follower_that_cannot_go_on_fails_and_stops_its_child(tmp_path, lines, then, read, why):
    sandbox = _with_uv(tmp_path, _printing(lines, then))
    follower = Follower(sandbox, Pin(tmp_path, FAKE_PIN_COMMIT), line_timeout=0.5)

    with pytest.raises(RecordingError, match=why):
        follower.next_line() if read == "next" else follower.until_gseq(3)

    assert follower.exited


def test_wait_until_returns_the_first_value_and_times_out():
    answers = iter([None, None, "ready"])

    assert wait_until(lambda: next(answers), "the answer", timeout=5, poll=0.01) == "ready"
    with pytest.raises(RecordingError, match="timed out waiting for nothing"):
        wait_until(lambda: None, "nothing", timeout=0.05, poll=0.01)


def test_the_stand_in_log_is_read_from_the_run_folder(tmp_path):
    sandbox = build_sandbox(tmp_path / "sandbox")
    folder = run_dir(sandbox, "r1")
    folder.mkdir(parents=True)
    entry = {"phase": "explore", "cwd": "/w", "result_path": "/r/explore.1/result.json", "argv": ["claude"]}
    (folder / "fake-claude.log").write_text(json.dumps(entry) + "\n\n", encoding="utf-8")

    assert folder == sandbox.data_home / "agent-manager" / "runs" / "r1"
    assert fake_log(sandbox, "r1") == [{"phase": "explore", "cwd": "/w", "result_path": "/r/explore.1/result.json"}]
    assert fake_log(sandbox, "r2") == []


def test_worktree_facts_read_status_files_commits_and_stray_run_files(sandbox):
    env, root = sandbox.env, sandbox.root
    git(env, root, "checkout", "-b", "work")
    (root / "docs").mkdir()
    (root / "docs" / "plan.md").write_text("plan\n", encoding="utf-8")
    git(env, root, "add", "docs/plan.md")
    git(env, root, "commit", "-m", "docs: plan", "-m", "Plan-Hash: 12345678")
    (root / "IMPLEMENTATION.md").write_text("x\n", encoding="utf-8")
    git(env, root, "add", "IMPLEMENTATION.md")
    git(env, root, "commit", "-m", "implement")
    (root / "docs" / "prompt.txt").write_text("stray\n", encoding="utf-8")

    facts = worktree_facts(env, root)

    assert facts["status"] == "?? docs/prompt.txt\n"
    board_files = [path for path in facts["files"] if path.startswith(".brd")]
    assert facts["files"] == sorted(["IMPLEMENTATION.md", "README.md", "docs/plan.md", *board_files])
    assert facts["commits"] == [
        {"subject": "docs: plan", "body": "Plan-Hash: 12345678", "files": ["docs/plan.md"]},
        {"subject": "implement", "body": "", "files": ["IMPLEMENTATION.md"]},
    ]
    assert facts["stray"] == ["docs/prompt.txt"]


CARD_A = "0123abcd-4567-89ef-0123-456789abcdef"
CARD_B = "89abcdef-0123-4567-89ab-cdef01234567"


def test_holds_switches_wait_and_release(tmp_path):
    sandbox = build_sandbox(tmp_path / "sandbox")
    holds = Holds(sandbox, [(CARD_A, "plan"), (CARD_B, "implement")])

    pairs = "0123abcd:plan,89abcdef:implement"
    assert holds.switches == {"FAKE_CLAUDE_HOLD_DIR": str(sandbox.base / "holds"), "FAKE_CLAUDE_HOLD_AT": pairs}
    assert holds.folder.is_dir()
    assert holds.held(CARD_A, "plan") is None
    (holds.folder / "0123abcd.plan.held").write_text("4242\n", encoding="utf-8")
    assert holds.held(CARD_A, "plan") == 4242
    assert holds.wait_held(CARD_A, "plan", timeout=0.05) == 4242
    with pytest.raises(RecordingError, match="timed out waiting for 89abcdef:implement held"):
        holds.wait_held(CARD_B, "implement", timeout=0.05)
    holds.release(CARD_A, "plan")
    assert (holds.folder / "0123abcd.plan.release").is_file()
    assert not (holds.folder / "89abcdef.implement.release").exists()


def test_release_all_releases_pairs_never_held(tmp_path):
    """A scenario that raised before any hold was reached still releases every pair in its `finally`."""
    holds = Holds(build_sandbox(tmp_path / "sandbox"), [(CARD_A, "plan"), (CARD_B, "implement")])

    holds.release_all()
    holds.release_all()

    assert sorted(path.name for path in holds.folder.iterdir()) == ["0123abcd.plan.release", "89abcdef.implement.release"]


def test_kill_am_stops_the_group_and_returns_an_entry(tmp_path):
    sandbox = _with_uv(tmp_path, "time.sleep(60)")
    process = start_am(sandbox, Pin(tmp_path, FAKE_PIN_COMMIT), "run", "--card", "x")

    entry = kill_am(process, ["run", "--card", "x"])

    assert entry == {"argv": ["run", "--card", "x"], "exit_code": -9, "envelope": None, "stdout": "", "stderr": ""}
    assert not _alive(process.pid)


def test_launches_by_card_groups_in_log_order(tmp_path):
    sandbox = build_sandbox(tmp_path / "sandbox")
    folder = run_dir(sandbox, "r1")
    folder.mkdir(parents=True)
    lines = [
        {"phase": "explore", "cwd": "/w/a", "result_path": f"{folder}/{CARD_A}/explore.1/result.json"},
        {"phase": "explore", "cwd": "/w/b", "result_path": f"{folder}/{CARD_B}/explore.1/result.json"},
        {"phase": "plan", "cwd": "/w/a", "result_path": f"{folder}/{CARD_A}/plan.1/result.json"},
        {"phase": "plan", "cwd": "/w/a", "result_path": f"{folder}/{CARD_A}/plan.2/result.json"},
    ]
    (folder / "fake-claude.log").write_text("".join(json.dumps(line) + "\n" for line in lines), encoding="utf-8")

    grouped = launches_by_card(sandbox, "r1", {"a1": CARD_A})

    assert list(grouped) == sorted(grouped)
    assert grouped == {
        "a1": [
            {"phase": "explore", "attempt": 1, "cwd": "/w/a"},
            {"phase": "plan", "attempt": 1, "cwd": "/w/a"},
            {"phase": "plan", "attempt": 2, "cwd": "/w/a"},
        ],
        CARD_B: [{"phase": "explore", "attempt": 1, "cwd": "/w/b"}],
    }
    assert launches_by_card(sandbox, "r2", {"a1": CARD_A}) == {}


def test_milestone_args_are_the_conftest_s(tmp_path):
    sandbox = build_sandbox(tmp_path / "sandbox")

    assert milestone_args(sandbox, "m-id", "--max-concurrent", "2") == (
        "run", "--milestone", "m-id", "--repo-dir", str(sandbox.root), "--base-branch", "main", "--branch-prefix", "m3",
        "--verify", "git rev-parse --verify HEAD", "--max-concurrent", "2",
    )


def test_milestone_args_without_verify_carry_the_one_default_command(tmp_path):
    sandbox = build_sandbox(tmp_path / "sandbox")

    assert milestone_args(sandbox, "m-id") == (
        "run", "--milestone", "m-id", "--repo-dir", str(sandbox.root), "--base-branch", "main", "--branch-prefix", "m3",
        "--verify", "git rev-parse --verify HEAD",
    )


def test_milestone_args_carry_each_verify_command_in_order_before_the_options(tmp_path):
    sandbox = build_sandbox(tmp_path / "sandbox")

    assert milestone_args(sandbox, "m-id", "--max-concurrent", "2", verify=("x", "y")) == (
        "run", "--milestone", "m-id", "--repo-dir", str(sandbox.root), "--base-branch", "main", "--branch-prefix", "m3",
        "--verify", "x", "--verify", "y", "--max-concurrent", "2",
    )


@pytest.mark.parametrize(
    "verify, message",
    [
        pytest.param((), "milestone_args needs at least one verify command", id="no command"),
        pytest.param("python3 -B check.py", "milestone_args takes a sequence of verify commands, not one string", id="a bare string"),
    ],
)
def test_milestone_args_refuse_a_verify_that_is_not_a_list_of_commands(tmp_path, verify, message):
    sandbox = build_sandbox(tmp_path / "sandbox")

    with pytest.raises(RecordingError) as raised:
        milestone_args(sandbox, "m-id", verify=verify)

    assert str(raised.value) == message


def test_milestone_args_carry_the_given_prefix_in_place_of_m3(tmp_path):
    sandbox = build_sandbox(tmp_path / "sandbox")

    assert milestone_args(sandbox, "m-id", "--max-concurrent", "1", prefix="m10a") == (
        "run", "--milestone", "m-id", "--repo-dir", str(sandbox.root), "--base-branch", "main", "--branch-prefix", "m10a",
        "--verify", "git rev-parse --verify HEAD", "--max-concurrent", "1",
    )


def test_milestone_args_refuse_an_empty_prefix(tmp_path):
    sandbox = build_sandbox(tmp_path / "sandbox")

    with pytest.raises(RecordingError) as raised:
        milestone_args(sandbox, "m-id", prefix="")

    assert str(raised.value) == "milestone_args needs a branch prefix"


def _answering(data, argv):
    return f"assert sys.argv[5:7] == {argv!r}, sys.argv\nprint(json.dumps({{'ok': True, 'data': {data!r}}}))"


@pytest.mark.parametrize(
    "target, argv",
    [
        pytest.param(None, ["watch", "--all", "--follow", "--since-seq", "0"], id="every run by default"),
        pytest.param(("R",), ["watch", "R", "--follow", "--since-seq", "0"], id="one run when given its id"),
    ],
)
def test_a_follower_follows_its_target(tmp_path, target, argv):
    sandbox = _with_uv(tmp_path, 'print(json.dumps({"argv": sys.argv[5:]}), flush=True)\ntime.sleep(60)')
    options = {} if target is None else {"target": target}

    with Follower(sandbox, Pin(tmp_path, FAKE_PIN_COMMIT), "--since-seq", "0", **options) as follower:
        line = follower.next_line()

    assert follower.argv == argv
    assert line == {"argv": argv}


def _interruptible(on_int, after=(), ready=None):
    printed = "".join(f"print({line!r}, flush=True)\n" for line in [json.dumps(HELLO), *after])
    announce = "" if ready is None else f"open({str(ready)!r}, 'w').close()\n"
    return f"import signal\ndef on_int(*_):\n{on_int}signal.signal(signal.SIGINT, on_int)\n{printed}{announce}time.sleep(60)"


def test_interrupt_ends_the_child_as_ctrl_c_does_and_keeps_every_line(tmp_path):
    on_int = "    os.write(1, b'{\"gseq\": 9}\\n')\n    sys.exit(0)\n"
    ready = tmp_path / "printed"
    sandbox = _with_uv(tmp_path, _interruptible(on_int, after=[json.dumps({"gseq": 1})], ready=ready))
    follower = Follower(sandbox, Pin(tmp_path, FAKE_PIN_COMMIT))
    hello = follower.next_line()
    wait_until(lambda: True if ready.exists() else None, "the child to print every line", timeout=10)

    ended = follower.interrupt()
    follower.stop()

    assert hello == HELLO
    assert ended == {"exit_code": 0, "stderr": ""}
    assert follower.lines == [HELLO, {"gseq": 1}, {"gseq": 9}]
    assert follower.exited


def test_interrupt_fails_on_a_line_that_is_not_json(tmp_path):
    ready = tmp_path / "printed"
    sandbox = _with_uv(tmp_path, _interruptible("    os.write(1, b'not json\\n')\n    sys.exit(0)\n", ready=ready))
    follower = Follower(sandbox, Pin(tmp_path, FAKE_PIN_COMMIT))
    follower.next_line()
    wait_until(lambda: True if ready.exists() else None, "the child to print every line", timeout=10)

    with pytest.raises(RecordingError, match="not a JSON object"):
        follower.interrupt()

    assert follower.exited


def test_interrupt_kills_a_child_that_ignores_sigint(tmp_path):
    script = f"import signal\nsignal.signal(signal.SIGINT, signal.SIG_IGN)\nprint({json.dumps(HELLO)!r}, flush=True)\ntime.sleep(60)"
    sandbox = _with_uv(tmp_path, script)
    follower = Follower(sandbox, Pin(tmp_path, FAKE_PIN_COMMIT))
    follower.next_line()

    with pytest.raises(RecordingError, match="did not exit within 0.5 seconds of SIGINT"):
        follower.interrupt(timeout=0.5)

    assert follower.exited


def test_interrupt_of_a_child_that_already_ended_returns_its_exit_and_lines(tmp_path):
    sandbox = _with_uv(tmp_path, _printing([json.dumps(HELLO), json.dumps({"gseq": 1})], then="sys.exit(0)"))
    follower = Follower(sandbox, Pin(tmp_path, FAKE_PIN_COMMIT))
    follower.next_line()
    wait_until(lambda: True if follower.exited else None, "the child to end", timeout=10)

    ended = follower.interrupt()
    follower.stop()

    assert ended == {"exit_code": 0, "stderr": ""}
    assert follower.lines == [HELLO, {"gseq": 1}]


HANDLED_AT = "2026-11-30T12:00:00+00:00"


@pytest.mark.parametrize(
    "requests, command, expected",
    [
        pytest.param([{"command": "pause", "handled_at": HANDLED_AT}], "pause", True, id="one handled pause is handled"),
        pytest.param([{"command": "cancel", "handled_at": HANDLED_AT}], "cancel", True, id="one handled cancel is handled"),
        pytest.param([], "pause", None, id="no request is not handled"),
        pytest.param([{"command": "pause", "handled_at": None}], "pause", None, id="an unhandled pause is not handled"),
        pytest.param(
            [{"command": "pause", "handled_at": HANDLED_AT}, {"command": "cancel", "handled_at": HANDLED_AT}],
            "pause",
            None,
            id="two requests are not handled",
        ),
        pytest.param([{"command": "cancel", "handled_at": HANDLED_AT}], "pause", None, id="another command is not handled"),
    ],
)
def test_control_handled_reads_the_status_control_requests(tmp_path, requests, command, expected):
    sandbox = _with_uv(tmp_path, _answering({"control": {"requests": requests}}, ["status", "R"]))

    assert control_handled(sandbox, Pin(tmp_path, FAKE_PIN_COMMIT), "R", command) is expected


LIVE = {"pid": 4242, "live": True}


@pytest.mark.parametrize(
    "rows, expected",
    [
        pytest.param([{"id": "R", "lease": None}], True, id="the run listed with no lease is released"),
        pytest.param([{"id": "S", "lease": None}], None, id="a run not listed is not released"),
        pytest.param([{"id": "R", "lease": LIVE}], None, id="a live lease is not released"),
        pytest.param([{"id": "S", "lease": LIVE}, {"id": "R", "lease": None}], True, id="the run's own row decides"),
    ],
)
def test_lease_released_reads_the_run_s_row_in_am_runs(tmp_path, rows, expected):
    sandbox = _with_uv(tmp_path, _answering({"runs": rows}, ["runs", "--repo-dir"]))

    assert lease_released(sandbox, Pin(tmp_path, FAKE_PIN_COMMIT), "R") is expected


def test_am_environment_drops_what_changes_the_terminal_and_pins_it(tmp_path, monkeypatch):
    for name in TERMINAL_VARIABLES:
        monkeypatch.setenv(name, "inherited")
    sandbox = build_sandbox(tmp_path / "sandbox")

    env = am_environment(sandbox)

    pinned = dict(TERMINAL_PINS)
    assert {name: env[name] for name in pinned} == {"COLUMNS": "100", "NO_COLOR": "1", "TERM": "dumb", "PYTHONIOENCODING": "utf-8"}
    assert [name for name in TERMINAL_VARIABLES if name in env and name not in pinned] == []


def test_the_verify_variable_and_the_stand_in_s_switches_reach_am(tmp_path):
    sandbox = build_sandbox(tmp_path / "sandbox")

    env = am_environment(sandbox, {VERIFY_VARIABLE: '["a"]', "FAKE_CLAUDE_HOLD_DIR": "/x"})

    assert (VERIFY_VARIABLE, env["AM_VERIFY_JSON"], env["FAKE_CLAUDE_HOLD_DIR"]) == ("AM_VERIFY_JSON", '["a"]', "/x")


@pytest.mark.parametrize("name", ["AM_OTHER", "AM_VERIFY_JSONX", "COLUMNS"])
def test_any_other_variable_is_still_refused(tmp_path, name):
    sandbox = build_sandbox(tmp_path / "sandbox")

    with pytest.raises(RecordingError, match=f"{name} is not a switch of the stand-in; only FAKE_CLAUDE_\\* may be set for am"):
        am_environment(sandbox, {name: "1"})


def test_run_am_runs_in_the_given_folder_and_run_am_with_stdout_keeps_the_raw_stdout(tmp_path):
    script = 'print(json.dumps({"ok": True, "data": {"cwd": os.getcwd()}}, indent=2, sort_keys=True))'
    sandbox = _with_uv(tmp_path, script)
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    pin = Pin(tmp_path / "pin", FAKE_PIN_COMMIT)

    default = run_am(sandbox, pin, "runs")
    moved = run_am(sandbox, pin, "runs", cwd=elsewhere)
    entry, stdout = run_am_with_stdout(sandbox, pin, "runs", "--pretty", cwd=elsewhere)

    assert ok_data(default) == {"cwd": str(sandbox.root.resolve())}
    assert ok_data(moved) == {"cwd": str(elsewhere.resolve())}
    assert entry["argv"] == ["runs", "--pretty"]
    assert stdout == json.dumps({"ok": True, "data": {"cwd": str(elsewhere.resolve())}}, indent=2, sort_keys=True) + "\n"


def test_run_am_with_stdout_past_its_timeout_is_refused(tmp_path):
    sandbox = _with_uv(tmp_path, "time.sleep(60)")

    with pytest.raises(RecordingError, match="am runs did not finish within 0.5 seconds"):
        run_am_with_stdout(sandbox, Pin(tmp_path, FAKE_PIN_COMMIT), "runs", timeout=0.5)
