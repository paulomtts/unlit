from pathlib import Path
from unittest.mock import Mock

import pytest

from unlit.modules.profile.contract import (
    Checked,
    Exists,
    Explained,
    Invalid,
    Key,
    Problem,
    Profile,
    Refused,
    Unknown,
    Unreadable,
    Written,
)

A_KEY = Key("run.isolation", "string", "auto", "auto, bwrap, unshare, none", "how a harness is fenced in")

_DEFAULTS = Profile(
    version=1, base_branch=None, max_concurrent=4, isolation="auto", verify_commands=(), harness_timeout=None,
    harness_timeouts=(), specs_dir="docs/superpowers/specs", plans_dir="docs/superpowers/plans",
)


@pytest.mark.parametrize("result, shown", [
    pytest.param(Checked(_DEFAULTS, False), '"found": false', id="defaults say no file was found"),
    pytest.param(Checked(_DEFAULTS, True), '"max_concurrent": 4', id="a checked profile shows its values"),
    pytest.param(Invalid((Problem("run.colour", "is not a key of the profile"),)), '"key": "run.colour"',
                 id="an invalid profile shows each bad key"),
    pytest.param(Invalid((Problem("a", "x"), Problem("b", "y"))), '"type": "ProfileInvalid"',
                 id="an invalid profile is an error"),
    pytest.param(Unreadable("line 3: expected a value"), "line 3: expected a value", id="an unreadable file shows the reason"),
])
def test_check(client, result, shown):
    assert shown in client(Mock(check=lambda cmd: result))(["profile", "check"]).output


@pytest.mark.parametrize("result, shown", [
    pytest.param(Explained((A_KEY,)), '"accepts": "auto, bwrap, unshare, none"', id="a key shows what it accepts"),
    pytest.param(Unknown("colour", ("version", "run.isolation")), "run.isolation", id="an unknown key shows the known ones"),
])
def test_explain(client, result, shown):
    assert shown in client(Mock(explain=lambda cmd: result))(["profile", "explain"]).output


@pytest.mark.parametrize("result, shown", [
    pytest.param(Written(Path("unlit.toml")), '"path": "unlit.toml"', id="a written file shows its path"),
    pytest.param(Exists(Path("unlit.toml")), '"type": "ProfileExists"', id="an existing file is reported as kept"),
    pytest.param(Refused("no such folder"), "no such folder", id="a refused write shows the reason"),
])
def test_new(client, result, shown):
    assert shown in client(Mock(new=lambda cmd: result))(["profile", "new"]).output


def test_output_is_one_line_unless_pretty(client):
    run = client(Mock(check=lambda cmd: Checked(_DEFAULTS, False)))
    assert run(["profile", "check"]).output.count("\n") == 1 and run(["profile", "check", "--pretty"]).output.count("\n") > 1


def test_a_folder_is_read_as_its_profile_file(client, tmp_path: Path):
    asked = []
    client(Mock(check=lambda cmd: asked.append(cmd.path) or Unreadable("x")))(["profile", "check", str(tmp_path)])
    assert asked == [tmp_path / "unlit.toml"]


def test_a_file_without_read_permission_reaches_the_controller(client, tmp_path: Path):
    path = tmp_path / "unlit.toml"
    path.write_text("version = 1\n", encoding="utf-8")
    path.chmod(0o000)
    try:
        output = client(Mock(check=lambda cmd: Unreadable("Permission denied")))(["profile", "check", str(path)]).output
    finally:
        path.chmod(0o600)
    assert '"type": "ProfileUnreadable"' in output


@pytest.mark.parametrize("arguments, asked_for", [
    pytest.param(["profile", "new", "{tmp}"], "{tmp}/unlit.toml", id="a folder is asked for its unlit.toml"),
    pytest.param(["profile", "new"], "unlit.toml", id="no folder means the current one"),
    pytest.param(["profile", "new", "nothere"], "nothere/unlit.toml", id="a name that is not a folder is still a folder"),
])
def test_new_asks_for_a_file_in_the_folder(client, tmp_path: Path, arguments, asked_for):
    asked = []
    client(Mock(new=lambda cmd: asked.append(cmd.path) or Refused("x")))([a.replace("{tmp}", str(tmp_path)) for a in arguments])
    assert asked == [Path(asked_for.replace("{tmp}", str(tmp_path)))]
