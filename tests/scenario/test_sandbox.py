"""The scenario sandbox: its repository and board, its private folders, its stand-in `claude` and its environment."""

import json
import os
import shutil
import subprocess
import sys
import uuid
from pathlib import Path

import pytest

from tests.scenario import fake_claude
from tests.scenario.sandbox import SandboxError, add_card, brd, build_sandbox, git

CRITIC_SCHEMA = {
    "properties": {
        "blockers": {"type": "boolean"},
        "reason": {"anyOf": [{"type": "string"}, {"type": "null"}]},
        "summary": {"type": "string"},
    },
    "type": "object",
}
"""A critic result's shape, as a brief's result contract carries it."""


def _validate_spec_brief(folder, result_path):
    """A `validate_spec` brief with a result contract naming `result_path`, written into `folder`."""
    text = (
        "# Spec critic\n\nstanding instructions\n\n"
        "# phase: validate_spec\n# role: spec_critic\n"
        "\n## spec_path\ndocs/superpowers/specs/x-00000001.md\n"
        f"\n{fake_claude.RESULT_HEADING}\n"
        f"When you are done, {fake_claude.RESULT_PATH_LEAD}\n\n{result_path}\n\n"
        "The JSON must validate against this schema:\n\n"
        f"```json\n{json.dumps(CRITIC_SCHEMA, indent=2)}\n```\n"
    )
    prompt_path = folder / "prompt.txt"
    prompt_path.write_text(text, encoding="utf-8")
    return prompt_path


def _brd_show(sandbox, card):
    completed = subprocess.run(
        ["brd", "show", card], cwd=sandbox.root, env=dict(sandbox.env), capture_output=True, text=True, check=True
    )
    return json.loads(completed.stdout)["data"]


def test_the_sandbox_repository_is_on_main_with_a_clean_tree_and_two_commits(sandbox):
    assert git(sandbox.env, sandbox.root, "branch", "--show-current").strip() == "main"
    assert git(sandbox.env, sandbox.root, "status", "--porcelain") == ""
    assert git(sandbox.env, sandbox.root, "log", "--format=%s").splitlines() == ["brd init", "base"]


def test_every_sandbox_path_lies_inside_its_base(sandbox):
    paths = [
        sandbox.root,
        sandbox.data_home,
        sandbox.config_home,
        sandbox.state_home,
        sandbox.bin_dir,
        sandbox.stand_in,
        *(sandbox.env[name] for name in ("GIT_CONFIG_GLOBAL", "XDG_DATA_HOME", "XDG_CONFIG_HOME", "XDG_STATE_HOME")),
    ]

    outside = [str(path) for path in paths if not os.path.realpath(path).startswith(os.path.realpath(sandbox.base) + os.sep)]

    assert outside == []


def test_the_board_database_is_created_in_the_sandbox_data_home(sandbox):
    assert (sandbox.data_home / "brd" / "brd.db").is_file()


def test_an_added_card_carries_its_parent_and_blockers(sandbox):
    parent = add_card(sandbox, "parent")
    blocker = add_card(sandbox, "blocker")

    card = add_card(sandbox, "child", parent=parent, blocked_by=[blocker])

    shown = _brd_show(sandbox, card)
    assert shown["parent_id"] == parent
    assert shown["blocked_by"] == [blocker]


def test_a_refused_card_raises_naming_brds_error(sandbox):
    with pytest.raises(SandboxError) as caught:
        add_card(sandbox, "orphan", parent=str(uuid.uuid4()))

    assert "no card with id" in str(caught.value)


def test_the_claude_found_on_the_sandbox_path_is_the_stand_in(sandbox):
    found = shutil.which("claude", path=sandbox.env["PATH"])

    assert found == str(sandbox.bin_dir / "claude")
    assert os.access(found, os.X_OK)
    shebang, _, source = sandbox.stand_in.read_text(encoding="utf-8").partition("\n")
    assert shebang == f"#!{sys.executable}"
    assert source == Path(fake_claude.__file__).read_text(encoding="utf-8")


def test_the_stand_in_run_by_name_writes_its_result_where_the_brief_says(sandbox, tmp_path):
    """The copy runs on its own, outside the package, found by name on the sandbox's `PATH`."""
    result_path = tmp_path / "runs" / "r1" / "card" / "validate_spec.1" / "result.json"
    prompt_path = _validate_spec_brief(tmp_path, result_path)
    sentence = f"Read {prompt_path} and follow the instructions in it exactly. It is your complete brief for this task."

    completed = subprocess.run(
        ["claude", "-p", sentence], cwd=sandbox.root, env=dict(sandbox.env), capture_output=True, text=True
    )

    assert completed.returncode == 0, completed.stderr
    assert json.loads(result_path.read_text(encoding="utf-8")) == {
        "blockers": False,
        "reason": None,
        "summary": fake_claude.SUMMARY,
    }


def test_the_sandbox_git_reads_only_its_own_global_config(sandbox):
    listed = git(sandbox.env, sandbox.root, "config", "--global", "--list").splitlines()

    assert sorted(listed) == ["commit.gpgsign=false", "user.email=scenario@example.com", "user.name=scenario tests"]


def test_the_sandbox_env_drops_the_developers_stand_in_switches(tmp_path, monkeypatch):
    monkeypatch.setenv("FAKE_CLAUDE_HOLD_DIR", str(tmp_path / "hold"))

    sandbox = build_sandbox(tmp_path / "sandbox")

    assert [name for name in sandbox.env if name.startswith("FAKE_CLAUDE_")] == []


def test_the_sandbox_env_drops_inherited_git_variables(tmp_path, monkeypatch):
    elsewhere = tmp_path / "not-a-repository"
    elsewhere.mkdir()
    monkeypatch.setenv("GIT_DIR", str(elsewhere))
    monkeypatch.setenv("GIT_WORK_TREE", str(elsewhere))

    sandbox = build_sandbox(tmp_path / "sandbox")

    assert "GIT_DIR" not in sandbox.env
    assert "GIT_WORK_TREE" not in sandbox.env


def test_the_sandbox_leaves_the_process_environment_alone(tmp_path):
    before = dict(os.environ)

    build_sandbox(tmp_path / "sandbox")

    assert dict(os.environ) == before


def test_a_missing_git_fails_before_anything_is_written(tmp_path):
    empty = tmp_path / "empty-path"
    empty.mkdir()
    base = tmp_path / "sandbox"

    with pytest.raises(SandboxError) as caught:
        build_sandbox(base, search_path=str(empty))

    assert "the git CLI must be on PATH" in str(caught.value)
    assert not base.exists()


def test_a_missing_brd_fails_with_a_clear_message(tmp_path):
    only_git = tmp_path / "only-git"
    only_git.mkdir()
    (only_git / "git").symlink_to(shutil.which("git"))
    base = tmp_path / "sandbox"

    with pytest.raises(SandboxError) as caught:
        build_sandbox(base, search_path=str(only_git))

    assert "the brd CLI must be on PATH" in str(caught.value)
    assert not base.exists()


def test_a_failing_sandbox_git_call_raises_naming_its_arguments(sandbox):
    with pytest.raises(SandboxError) as caught:
        git(sandbox.env, sandbox.root, "rev-parse", "--verify", "no-such-ref")

    assert "no-such-ref" in str(caught.value)


def test_an_unknown_blocker_raises_naming_brds_error(sandbox):
    with pytest.raises(SandboxError) as caught:
        add_card(sandbox, "blocked", blocked_by=[str(uuid.uuid4())])

    assert "no card or issue with id" in str(caught.value)


def test_two_sandboxes_keep_separate_boards(tmp_path):
    first = build_sandbox(tmp_path / "first")
    second = build_sandbox(tmp_path / "second")

    add_card(first, "only in the first")

    listed = subprocess.run(
        ["brd", "list"], cwd=second.root, env=dict(second.env), capture_output=True, text=True, check=True
    )
    assert json.loads(listed.stdout)["data"] == []


def test_a_developers_armed_switch_does_not_reach_the_stand_in(tmp_path, monkeypatch):
    monkeypatch.setenv("FAKE_CLAUDE_USAGE_LIMIT", str(tmp_path / "no-such-table.json"))
    sandbox = build_sandbox(tmp_path / "sandbox")
    result_path = tmp_path / "runs" / "r1" / "card" / "validate_spec.1" / "result.json"
    prompt_path = _validate_spec_brief(tmp_path, result_path)
    sentence = f"Read {prompt_path} and follow the instructions in it exactly. It is your complete brief for this task."

    completed = subprocess.run(
        ["claude", "-p", sentence], cwd=sandbox.root, env=dict(sandbox.env), capture_output=True, text=True
    )

    assert completed.returncode == 0, completed.stderr
    assert result_path.is_file()


def test_a_base_with_a_space_in_its_path_still_runs_the_stand_in_by_name(tmp_path):
    sandbox = build_sandbox(tmp_path / "with a space")
    briefs = sandbox.base / "brief folder"
    briefs.mkdir()
    result_path = sandbox.base / "run folder" / "r1" / "card" / "validate_spec.1" / "result.json"
    prompt_path = _validate_spec_brief(briefs, result_path)
    sentence = f"Read {prompt_path} and follow the instructions in it exactly. It is your complete brief for this task."

    completed = subprocess.run(
        ["claude", "-p", sentence], cwd=sandbox.root, env=dict(sandbox.env), capture_output=True, text=True
    )

    assert completed.returncode == 0, completed.stderr
    assert result_path.is_file()


def test_the_tests_here_see_only_their_isolated_global_git_config():
    listed = subprocess.run(["git", "config", "--global", "--list"], capture_output=True, text=True, check=True)

    assert sorted(listed.stdout.splitlines()) == [
        "commit.gpgsign=false",
        "user.email=scenario@example.com",
        "user.name=scenario tests",
    ]
    assert sorted(name for name in os.environ if name.startswith("GIT_")) == ["GIT_CONFIG_GLOBAL", "GIT_CONFIG_NOSYSTEM"]


def test_brd_returns_the_data_of_an_ok_envelope_and_raises_on_a_refusal(sandbox):
    assert isinstance(brd(sandbox, "list"), list)

    with pytest.raises(SandboxError) as caught:
        brd(sandbox, "show", str(uuid.uuid4()))

    assert "brd show" in str(caught.value)
