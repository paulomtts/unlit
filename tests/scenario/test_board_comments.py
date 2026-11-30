"""The `brd` shim in a real sandbox, and the `board_down_comments` check on hand-built values, raw and masked: no `am`."""

import re
import shutil
import subprocess
from pathlib import Path

import pytest

from tests.scenario import recorder
from tests.scenario.board_comments import CASES, CHECKS, COMMENT_CAP, ORDER, SHIM_MESSAGE, BrdShim
from tests.scenario.drive import RecordingError
from tests.scenario.masking import mask
from tests.scenario.milestone_run import MILESTONE_SLUGS, planned_branch
from tests.scenario.sandbox import Sandbox, add_card, brd, build_sandbox

ROOT = Path("/tmp/unlit-comments-h3v7")
"""A sandbox's temporary folder as the recorder names it; nothing is made there."""

NAMES = ("milestone", "A", "B", "C", "a1", "a2", "b1", "c1")
ERROR = f"brd comment add failed: {SHIM_MESSAGE}"


def _shim_call(sandbox, *args):
    executable = shutil.which("brd", path=sandbox.env["PATH"])
    return subprocess.run(
        [executable, *args], cwd=sandbox.root, env=dict(sandbox.env), capture_output=True, text=True, stdin=subprocess.DEVNULL
    )


def test_the_brd_shim_fails_only_comment_calls_while_down(tmp_path):
    sandbox = build_sandbox(tmp_path / "sandbox")
    card = add_card(sandbox, "a1: the card the shim is tried on")
    shim = BrdShim(sandbox)

    assert Path(shutil.which("brd", path=sandbox.env["PATH"])) == shim.path

    shim.down()
    listed = _shim_call(sandbox, "comment", "list", card)
    added = _shim_call(sandbox, "comment", "add", card, "shim check\nam-key: shim/check")
    for completed in (listed, added):
        assert (completed.returncode, completed.stdout, completed.stderr) == (1, "", f"{SHIM_MESSAGE}\n")
    status = brd(sandbox, "show", card)["status"]
    assert brd(sandbox, "update", card, "--status", status)["status"] == status

    shim.up()
    assert brd(sandbox, "comment", "list", card) == []
    brd(sandbox, "comment", "add", card, "shim check")
    assert [comment["body"] for comment in brd(sandbox, "comment", "list", card)] == ["shim check"]


def test_up_with_the_board_already_up_is_fine(tmp_path):
    shim = BrdShim(build_sandbox(tmp_path / "sandbox"))

    shim.up()

    assert not shim.flag.exists()


def test_a_second_shim_in_one_sandbox_is_refused(tmp_path):
    sandbox = build_sandbox(tmp_path / "sandbox")
    first = BrdShim(sandbox)
    script = first.path.read_text(encoding="utf-8")

    with pytest.raises(RecordingError, match="brd"):
        BrdShim(sandbox)
    assert first.path.read_text(encoding="utf-8") == script


def test_a_sandbox_without_a_real_brd_is_refused(tmp_path):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    sandbox = Sandbox(
        base=tmp_path,
        root=tmp_path,
        data_home=tmp_path / "data",
        config_home=tmp_path / "config",
        state_home=tmp_path / "state",
        bin_dir=bin_dir,
        stand_in=bin_dir / "claude",
        env={"PATH": str(bin_dir)},
    )

    with pytest.raises(RecordingError, match="brd"):
        BrdShim(sandbox)
    assert not (bin_dir / "brd").exists()


def _cards():
    return {name: f"{index:02x}ffffff-0000-4000-8000-{index:012x}" for index, name in enumerate(NAMES, start=1)}


def _sha(index):
    return f"{index:040x}"


def _token(index):
    return f"{0xABCDEF00 + index:032x}"


def _ok(argv, data, exit_code=0):
    return {"argv": list(argv), "exit_code": exit_code, "envelope": {"ok": True, "data": data}, "stdout": None, "stderr": ""}


def _comment(run_id, key, branch=None):
    lines = [f"am · done · run {run_id}", "outcome: done", *([f"branch: {branch}"] if branch else []), f"am-key: {key}"]
    return {"author": "am", "body": "\n".join(lines)}


def _state(cards, comments):
    return [
        {
            "id": cards[name],
            "title": name,
            "status": "done",
            "parent_id": None,
            "blocked_by": [],
            "comments": [dict(comment) for comment in comments.get(name, [])],
        }
        for name in NAMES
    ]


def _warning(key, card, error=ERROR):
    return f"board comment {key} on card {card} not posted (attempt 1 of 3), will retry: {error}"


def _value():
    cards = _cards()
    milestone = cards["milestone"]
    r1, r2, r3 = (f"20261130T12000{index}Z-{milestone[:8]}" for index in (1, 2, 3))
    ends = [f"{run_id}/{milestone}/run-end:{_token(index)}" for index, run_id in enumerate((r1, r2, r3), start=1)]
    branches = {name: planned_branch(cards, MILESTONE_SLUGS, name) for name in ORDER}
    done = {name: [_comment(r1, f"{r1}/{cards[name]}/done", branches[name])] for name in ORDER}
    after_second = {**done, "milestone": [_comment(r1, ends[0]), _comment(r2, ends[1])]}
    after = {**done, "milestone": [*after_second["milestone"], _comment(r3, ends[2])]}
    warnings = [*(_warning(f"{r1}/{cards[name]}/done", cards[name]) for name in ORDER), _warning(ends[0], milestone)]
    args = ["run", "--milestone", milestone]
    return {
        "cards": cards,
        "commands": [
            _ok(args, {"run_id": r1, "done": True, "completed": [cards[name] for name in ORDER], "warnings": warnings}),
            _ok(args, {"run_id": r2, "done": True, "completed": [], "warnings": []}),
            _ok(args, {"run_id": r3, "done": True, "completed": [], "warnings": []}),
        ],
        "runs": [{"run": run_id, "final_status": {"run": "done", "stories": []}} for run_id in (r1, r2, r3)],
        "board": {"after": _state(cards, after)},
        "git": {"after": {"branches": {"main": _sha(1), **{branches[name]: _sha(index) for index, name in enumerate(ORDER, start=2)}}}},
        "observed": {"launches": [{}, {}, {}], "between": _state(cards, {}), "after_second": _state(cards, after_second)},
    }


def _data(value, index):
    return value["commands"][index]["envelope"]["data"]


def _card(board, value, name):
    return next(card for card in board if card["id"] == value["cards"][name])


def _both(value, name, change):
    """Apply `change` to card `name` both after run 2 and at the end, so only the after-run-2 clause sees it."""
    for board in (value["observed"]["after_second"], value["board"]["after"]):
        change(_card(board, value, name))


def _rewarn(value, index, old, new):
    warnings = _data(value, 0)["warnings"]
    warnings[index] = re.sub(old, new, warnings[index])


def _pad(card):
    lines = card["comments"][0]["body"].splitlines()
    card["comments"][0]["body"] = "\n".join([lines[0], "x" * COMMENT_CAP, *lines[1:]])


def _without_branch(card):
    body = card["comments"][0]["body"]
    card["comments"][0]["body"] = "\n".join(line for line in body.splitlines() if not line.startswith("branch: "))


def _same_run_id(value):
    first, second = _data(value, 0)["run_id"], _data(value, 1)["run_id"]
    _data(value, 1)["run_id"] = first
    for board in (value["observed"]["after_second"], value["board"]["after"]):
        comment = _card(board, value, "milestone")["comments"][1]
        comment["body"] = comment["body"].replace(second, first)


@pytest.mark.parametrize("masked", [pytest.param(False, id="raw"), pytest.param(True, id="masked")])
def test_board_down_comments_check_passes_a_passing_value(masked):
    value = _value()

    assert CHECKS["board_down_comments"](mask(value, ROOT) if masked else value) == []


@pytest.mark.parametrize(
    "change, start",
    [
        pytest.param(lambda v: v["commands"][0].update(exit_code=1), "run 1:", id="run 1 exiting 1 fails"),
        pytest.param(lambda v: _data(v, 0).update(escalated=True), "run 1:", id="run 1 escalated fails"),
        pytest.param(lambda v: _data(v, 0)["completed"].reverse(), "run 1:", id="run 1 completing out of order fails"),
        pytest.param(
            lambda v: v["runs"][0]["final_status"].update(run="escalated"), "run 1 status:", id="run 1 not done in its status fails"
        ),
        pytest.param(lambda v: _rewarn(v, 0, r"attempt 1 of 3", "attempt 2 of 3"), "run 1 warnings:", id="a warning at attempt 2 fails"),
        pytest.param(lambda v: _rewarn(v, 4, r"run-end:[0-9a-f]+", "run-end:"), "run 1 warnings:", id="a run-end key with no token fails"),
        pytest.param(
            lambda v: _rewarn(v, 2, re.escape(SHIM_MESSAGE), "connection refused"),
            "run 1 warnings:",
            id="a warning without the shim's message fails",
        ),
        pytest.param(
            lambda v: _data(v, 0)["warnings"].append(f"board comment x on card y abandoned after 3 failed attempts: {ERROR}"),
            "run 1 warnings:",
            id="a sixth comment warning fails",
        ),
        pytest.param(
            lambda v: v["observed"]["between"][0]["comments"].append({"author": "am", "body": "x"}),
            "between:",
            id="a comment posted while down fails",
        ),
        pytest.param(lambda v: v["observed"]["between"][4].update(status="todo"), "between:", id="a card not done after run 1 fails"),
        pytest.param(lambda v: _data(v, 1).update(completed=[v["cards"]["a1"]]), "run 2:", id="run 2 completing a subtask again fails"),
        pytest.param(_same_run_id, "run 2:", id="run 2 under run 1's id fails"),
        pytest.param(lambda v: _data(v, 1)["warnings"].append(_warning("k", "c")), "run 2:", id="a comment warning in run 2 fails"),
        pytest.param(
            lambda v: _both(v, "a1", lambda card: card["comments"][0].update(author="someone")),
            "after run 2: a1",
            id="a done comment by another author fails",
        ),
        pytest.param(lambda v: _both(v, "a1", _without_branch), "after run 2: a1", id="a done comment without its branch fails"),
        pytest.param(lambda v: _both(v, "a1", _pad), "after run 2: a1", id="a done comment over the cap fails"),
        pytest.param(
            lambda v: _both(
                v,
                "a1",
                lambda card: card["comments"].append(
                    {**card["comments"][0], "body": card["comments"][0]["body"].replace("am-key: ", "am-key: other-")}
                ),
            ),
            "after run 2: a1",
            id="two done comments on one card fail",
        ),
        pytest.param(
            lambda v: _both(v, "A", lambda card: card["comments"].append({"author": "am", "body": "am · done · run x\nam-key: story/A"})),
            "after run 2: stories",
            id="a comment on a story fails",
        ),
        pytest.param(
            lambda v: _both(
                v, "milestone", lambda card: card["comments"][0].update(body=card["comments"][0]["body"].replace(_token(1), _token(7)))
            ),
            "after run 2: the milestone",
            id="a flushed run-end key not the one warned fails",
        ),
        pytest.param(
            lambda v: _both(
                v,
                "milestone",
                lambda card: card["comments"][1].update(
                    body=card["comments"][1]["body"].replace(_data(v, 1)["run_id"], _data(v, 0)["run_id"])
                ),
            ),
            "after run 2: the milestone",
            id="run 2's run-end comment under run 1 fails",
        ),
        pytest.param(lambda v: v["commands"][2].update(exit_code=1), "run 3:", id="run 3 exiting 1 fails"),
        pytest.param(lambda v: _data(v, 2)["warnings"].append(_warning("k", "c")), "run 3:", id="a comment warning in run 3 fails"),
        pytest.param(
            lambda v: _card(v["board"]["after"], v, "a1")["comments"].append(
                {"author": "am", "body": "am · done · run x\nam-key: again/a1"}
            ),
            "run 3: comments",
            id="a subtask commented again in run 3 fails",
        ),
        pytest.param(
            lambda v: _card(v["board"]["after"], v, "milestone")["comments"][0].update(
                body=_card(v["board"]["after"], v, "milestone")["comments"][0]["body"] + "\n"
            ),
            "run 3: the milestone",
            id="an earlier run-end comment changed fails",
        ),
        pytest.param(
            lambda v: _card(v["board"]["after"], v, "milestone")["comments"].pop(),
            "run 3: the milestone",
            id="no run-end comment of run 3 fails",
        ),
        pytest.param(
            lambda v: _card(v["board"]["after"], v, "milestone")["comments"][2].update(
                body=_card(v["board"]["after"], v, "milestone")["comments"][2]["body"].replace(_data(v, 2)["run_id"], _data(v, 1)["run_id"])
            ),
            "run 3: the milestone",
            id="run 3's run-end comment under run 2 fails",
        ),
        pytest.param(
            lambda v: v["board"]["after"].append(
                {
                    "id": "stray",
                    "title": "stray",
                    "status": "done",
                    "parent_id": None,
                    "blocked_by": [],
                    "comments": [_card(v["board"]["after"], v, "a1")["comments"][0]],
                }
            ),
            "keys:",
            id="an am-key posted twice fails",
        ),
    ],
)
def test_board_down_comments_check_names_each_failure(change, start):
    value = _value()
    change(value)

    failures = CHECKS["board_down_comments"](value)

    assert len(failures) == 1, failures
    assert failures[0].startswith(start), failures


def test_the_cases_are_registered():
    names = [case.name for case in CASES]

    assert names == ["board_down_comments"]
    assert [name for name in names if name not in recorder.SCENARIOS or recorder.CHECKS.get(name) is not CHECKS[name]] == []
