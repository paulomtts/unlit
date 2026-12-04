"""The replay: each replayed scenario run against `unlit` gives its recording's expected form, and the support the replay
rests on (the shims, the sandbox, the renaming back, the expectations, the replay map) does what it says."""

import copy
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from tests.scenario import drive, recording, sandbox
from tests.scenario.masking import as_unlit
from tests.scenario.replay_subject import REPLAYED, SHIM_FOLDER, as_am, build_replay_sandbox, install_shims, replay_pin

REPORTED = ("AM_VERIFY_JSON", "UNLIT_VERIFY_JSON", "REPLAY_PROBE")
"""The variables the shims' test target reports."""

TARGET_BODY = """import json
import os
import sys

print(json.dumps({"argv": sys.argv[1:], "env": {name: os.environ.get(name) for name in NAMES}}))
sys.exit(3 if sys.argv[1:2] == ["fail"] else 0)
"""


@pytest.mark.parametrize(
    "shim, args, added, code, argv, reported",
    [
        pytest.param("am", ["run", "--card", "x"], {"AM_VERIFY_JSON": '["true"]'}, 0, ["run", "--card", "x"],
                     {"AM_VERIFY_JSON": None, "UNLIT_VERIFY_JSON": '["true"]', "REPLAY_PROBE": "kept"},
                     id="am-moves-the-verify-list-to-unlit"),
        pytest.param("am", ["run"], {"AM_VERIFY_JSON": ""}, 0, ["run"],
                     {"AM_VERIFY_JSON": None, "UNLIT_VERIFY_JSON": "", "REPLAY_PROBE": "kept"},
                     id="am-keeps-an-empty-verify-list-empty"),
        pytest.param("am", ["runs"], {}, 0, ["runs"],
                     {"AM_VERIFY_JSON": None, "UNLIT_VERIFY_JSON": None, "REPLAY_PROBE": "kept"},
                     id="am-without-a-verify-list-adds-none"),
        pytest.param("am", ["run", "--verify", "git rev-parse --verify HEAD"], {}, 0,
                     ["run", "--verify", "git rev-parse --verify HEAD"],
                     {"AM_VERIFY_JSON": None, "UNLIT_VERIFY_JSON": None, "REPLAY_PROBE": "kept"},
                     id="am-hands-an-argument-with-spaces-on-whole"),
        pytest.param("am", ["fail"], {}, 3, ["fail"],
                     {"AM_VERIFY_JSON": None, "UNLIT_VERIFY_JSON": None, "REPLAY_PROBE": "kept"},
                     id="am-hands-back-the-exit-code"),
        pytest.param("brd", ["list"], {"AM_VERIFY_JSON": '["true"]'}, 0, ["list"],
                     {"AM_VERIFY_JSON": '["true"]', "UNLIT_VERIFY_JSON": None, "REPLAY_PROBE": "kept"},
                     id="brd-changes-no-variable"),
        pytest.param("brd", ["fail"], {}, 3, ["fail"],
                     {"AM_VERIFY_JSON": None, "UNLIT_VERIFY_JSON": None, "REPLAY_PROBE": "kept"},
                     id="brd-hands-back-the-exit-code"),
    ],
)
def test_the_shims_hand_unlit_the_arguments_and_the_verify_list(shim, args, added, code, argv, reported, tmp_path):
    target = tmp_path / "target"
    target.write_text(f"#!{sys.executable}\nNAMES = {REPORTED!r}\n{TARGET_BODY}", encoding="utf-8")
    target.chmod(0o755)
    am, brd = install_shims(tmp_path / SHIM_FOLDER, target=target)
    env = {name: value for name, value in os.environ.items() if name not in REPORTED}
    env.update({"REPLAY_PROBE": "kept", **added})

    completed = subprocess.run(
        [str({"am": am, "brd": brd}[shim]), *args], env=env, capture_output=True, text=True, stdin=subprocess.DEVNULL,
        check=False,
    )

    assert (completed.returncode, json.loads(completed.stdout)) == (code, {"argv": argv, "env": reported}), completed.stderr


def test_a_replay_sandbox_answers_am_and_brd_as_unlit(tmp_path):
    built = build_replay_sandbox(tmp_path)

    found = [shutil.which(name, path=built.env["PATH"]) for name in ("am", "brd")]
    listing = drive.run_am(built, replay_pin(), "runs", "--repo-dir", str(built.root))

    assert [Path(path) for path in found] == [tmp_path / SHIM_FOLDER / "am", tmp_path / SHIM_FOLDER / "brd"]
    assert drive.answered_ok(listing), drive.printed(listing)
    assert listing["envelope"]["data"]["runs"] == []
    assert sandbox.brd(built, "list") == []
    assert drive.run_dir(built, "x").parent.resolve() == (built.data_home / "unlit" / "runs").resolve()


@pytest.mark.parametrize("name", list(REPLAYED))
def test_as_am_undoes_as_unlit(name):
    loaded = recording.load(recording.RECORDINGS_DIR / f"{name}.json")

    assert as_am(as_unlit(loaded)) == loaded


@pytest.mark.parametrize(
    "text, expected",
    [
        pytest.param("unlit-key: a", "am-key: a", id="the-key-prefix"),
        pytest.param("UNLIT_RUN_ID", "AM_RUN_ID", id="a-variable"),
        pytest.param("run unlit status", "run am status", id="the-word"),
        pytest.param("unlit-docs-commit-x", "unlit-docs-commit-x", id="not-inside-a-hyphenated-name"),
        pytest.param("x_unlit", "x_unlit", id="not-after-an-underscore"),
        pytest.param("unlitted", "unlitted", id="not-inside-a-longer-word"),
        pytest.param("data/unlit/runs", "data/am/runs", id="between-slashes"),
    ],
)
def test_as_am_renames_each_form_back(text, expected):
    assert as_am(text) == expected


def test_as_am_rebuilds_lists_and_dicts_and_leaves_its_input():
    value = {"UNLIT_X": ["unlit", 3, None, True, {"unlit": 1.5}]}
    kept = copy.deepcopy(value)

    renamed = as_am(value)

    assert (renamed, value) == ({"AM_X": ["am", 3, None, True, {"am": 1.5}]}, kept)
