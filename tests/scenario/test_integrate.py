"""The `integrate_*` family without `am`: each check passes a hand-built passing value, raw and masked, and names each
broken part of it; the seeding, the implement-edits marker, the suite probe and the merge probe on real temporary
folders."""

import json
import os
from pathlib import Path

import pytest

from tests.scenario import recorder
from tests.scenario.drive import RecordingError
from tests.scenario.fake_claude import IMPLEMENT_EDITS_MARKER
from tests.scenario.integrate import (
    A_LINE,
    B_LINE,
    BASE_LINE,
    BOTH_LINES,
    CALC_SOURCE,
    CASES,
    CHECK_SOURCE,
    CHECKS,
    EXTRA_TEST_SOURCE,
    RENAMED_CALC_SOURCE,
    SCENARIOS,
    SEED_SUBJECT,
    TEST_CALC_SOURCE,
    integrate_clean_failures,
    integrate_conflict_resolved_failures,
    integrate_red_suite_failures,
    merge_in_progress,
    seed,
    suite,
    write_edits,
)
from tests.scenario.lanes import LANE_PROPERTIES
from tests.scenario.masking import mask
from tests.scenario.milestone_run import TWO_STORY_SLUGS, planned_branch
from tests.scenario.production_wiring import AGENT_PHASES
from tests.scenario.sandbox import SandboxError, git

ROOT = Path("/tmp/unlit-integrate-q8v3")
"""A sandbox's temporary folder as the recorder names it; nothing is made there."""

PROJECT = f"{ROOT}/sandbox/project"
WORKTREES = f"{PROJECT}/.claude/worktrees"
INTEGRATE_TREE = f"{WORKTREES}/m3-integrate"

NAMES = ("milestone", "A", "B", "a1", "b1")

TITLES = {"A": "Story A: one side of the merge", "B": "Story B: the other side of the merge"}

FAILURES = {
    "integrate_clean": integrate_clean_failures,
    "integrate_conflict_resolved": integrate_conflict_resolved_failures,
    "integrate_red_suite": integrate_red_suite_failures,
}


def _cards():
    return {name: f"{index:02x}ffffff-0000-4000-8000-{index:012x}" for index, name in enumerate(NAMES, start=1)}


def _sha(index):
    return f"{index:040x}"


def _ok(argv, data, exit_code=0):
    return {"argv": list(argv), "exit_code": exit_code, "envelope": {"ok": True, "data": data}, "stdout": None, "stderr": ""}


def _branches(cards):
    return {name: planned_branch(cards, TWO_STORY_SLUGS, name) for name in ("a1", "b1")}


def _git(cards):
    branch = _branches(cards)
    return {
        "after": {
            "branches": {"main": _sha(1), branch["a1"]: _sha(2), branch["b1"]: _sha(3), "m3-integrate": _sha(4)},
            "contains": {
                branch["a1"]: ["main"],
                branch["b1"]: ["main"],
                "m3-integrate": ["main", branch["a1"], branch["b1"]],
            },
            "worktrees": [
                {"path": PROJECT, "head": _sha(1), "branch": "main"},
                {"path": INTEGRATE_TREE, "head": _sha(4), "branch": "m3-integrate"},
                {"path": f"{WORKTREES}/{branch['a1']}", "head": _sha(2), "branch": branch["a1"]},
                {"path": f"{WORKTREES}/{branch['b1']}", "head": _sha(3), "branch": branch["b1"]},
            ],
        },
        "changes": {"created": [], "deleted": [], "moved": {}},
    }


def _subtask(card, phases):
    return {
        "card_id": card,
        "status": "done",
        "phases": [
            {"name": phase, "kind": "agent", "status": "done", "attempts": [{"n": 1, "status": "ok", "exit_code": 0}]}
            for phase in phases
        ],
    }


def _final(cards, run, integrate):
    stories = [
        {"card_id": cards[story], "status": "done", "subtasks": [_subtask(cards[subtask], AGENT_PHASES)]}
        for story, subtask in (("A", "a1"), ("B", "b1"))
    ]
    if integrate:
        stories.append({"card_id": "integrate", "status": "done", "subtasks": [_subtask(cards["B"], ("resolve", "verify"))]})
    return {"run": run, "stories": stories}


def _runs(cards, run_id, run, integrate):
    final = _final(cards, run, integrate)
    titles = {cards["A"]: TITLES["A"], cards["B"]: TITLES["B"], "integrate": "Integrate"}
    rows = [{"card_id": story["card_id"], "title": titles[story["card_id"]]} for story in final["stories"]]
    status = _ok(["status", run_id], {"stories": rows})
    return [{"run": run_id, "final_status": final, "reads": {"status": status}}]


def _launches(cards):
    branch = _branches(cards)
    return {
        name: [{"phase": phase, "attempt": 1, "cwd": f"{WORKTREES}/{branch[name]}"} for phase in AGENT_PHASES]
        for name in ("a1", "b1")
    }


def _observed(cards, **facts):
    return {
        "order": "lanes",
        "launches": [_launches(cards)],
        "properties": [dict.fromkeys(LANE_PROPERTIES, True)],
        "merge_in_progress": False,
        "remotes": [],
        "remote_refs": [],
        **facts,
    }


def _run_id(cards):
    return f"20261130T120001Z-{cards['milestone'][:8]}"


def _integrated(cards, resolved):
    return {"branch": "m3-integrate", "worktree": INTEGRATE_TREE, "merged": [cards["A"], cards["B"]], "resolved": resolved}


def _clean():
    cards = _cards()
    run_id = _run_id(cards)
    data = {"run_id": run_id, "done": True, "integrated": _integrated(cards, [])}
    return {
        "cards": cards,
        "commands": [_ok(["run", "--milestone", cards["milestone"]], data)],
        "runs": _runs(cards, run_id, "done", integrate=False),
        "git": _git(cards),
        "observed": _observed(cards, files={"a.txt": "written by story A\n", "b.txt": "written by story B\n"}),
    }


def _conflict():
    cards = _cards()
    run_id = _run_id(cards)
    data = {"run_id": run_id, "done": True, "integrated": _integrated(cards, [cards["B"]])}
    observed = _observed(cards, shared={"worktree": BOTH_LINES, "branch": BOTH_LINES}, worktree_status="")
    observed["launches"][0]["B"] = [{"phase": "resolve", "attempt": 1, "cwd": INTEGRATE_TREE}]
    return {
        "cards": cards,
        "commands": [_ok(["run", "--milestone", cards["milestone"]], data)],
        "runs": _runs(cards, run_id, "done", integrate=True),
        "git": _git(cards),
        "observed": observed,
    }


def _red():
    cards = _cards()
    run_id = _run_id(cards)
    data = {
        "run_id": run_id,
        "escalated": True,
        "phase": "integrate",
        "story": None,
        "files": [],
        "detail": f"verify failed in {INTEGRATE_TREE}: python3 -B check.py: check.py: FAILED test_calc_extra.py (ImportError)",
    }
    green = {"exit_code": 0, "stdout": "check.py: 1 passed", "stderr": ""}
    suites = {
        "a1": green,
        "b1": {"exit_code": 0, "stdout": "check.py: 2 passed", "stderr": ""},
        "integrate": {"exit_code": 1, "stdout": "", "stderr": "check.py: FAILED test_calc_extra.py (ImportError)"},
    }
    return {
        "cards": cards,
        "commands": [_ok(["run", "--milestone", cards["milestone"], "--verify", "python3 -B check.py"], data, exit_code=1)],
        "runs": _runs(cards, run_id, "escalated", integrate=False),
        "git": _git(cards),
        "observed": _observed(cards, base_suite=dict(green), suites=suites),
    }


BUILDERS = {"integrate_clean": _clean, "integrate_conflict_resolved": _conflict, "integrate_red_suite": _red}


@pytest.mark.parametrize("name", list(BUILDERS))
@pytest.mark.parametrize("masked", [pytest.param(False, id="raw"), pytest.param(True, id="masked")])
def test_each_case_check_passes_a_passing_value(name, masked):
    value = BUILDERS[name]()

    assert FAILURES[name](mask(value, ROOT) if masked else value) == []


def _data(value):
    return value["commands"][0]["envelope"]["data"]


def _final_stories(value):
    return value["runs"][0]["final_status"]["stories"]


def _final_story(value, card_id):
    return next(story for story in _final_stories(value) if story["card_id"] == card_id)


def _drop_final_story(value, card_id):
    _final_stories(value).remove(_final_story(value, card_id))


def _status_story(value, card_id):
    stories = value["runs"][0]["reads"]["status"]["envelope"]["data"]["stories"]
    return next(story for story in stories if story["card_id"] == card_id)


def _integrate_subtask(value):
    return _final_story(value, "integrate")["subtasks"][0]


def _drop_contained(value, name):
    value["git"]["after"]["contains"]["m3-integrate"].remove(planned_branch(value["cards"], TWO_STORY_SLUGS, name))


def _add_resolve(value, cwd=INTEGRATE_TREE):
    value["observed"]["launches"][0].setdefault("b1", []).append({"phase": "resolve", "attempt": 1, "cwd": cwd})


def _rename_a1_phase(value, old, new):
    for phase in _final_story(value, value["cards"]["A"])["subtasks"][0]["phases"]:
        if phase["name"] == old:
            phase["name"] = new


SHARED_ROWS = [
    ("order:", lambda v: v["observed"].pop("order"), "a body not in the lane form fails"),
    ("properties[0]", lambda v: v["observed"]["properties"][0].update(phases_in_order=False), "a property not true fails"),
    ("contained:", lambda v: _drop_contained(v, "a1"), "a1 not in the integration branch fails"),
    ("contained:", lambda v: _drop_contained(v, "b1"), "b1 not in the integration branch fails"),
    ("base:", lambda v: v["git"]["changes"]["moved"].update(main=[_sha(1), _sha(9)]), "a moved main fails"),
    ("base:", lambda v: v["git"]["after"]["worktrees"][0].update(branch=None), "a root worktree off main fails"),
    ("base:", lambda v: v["observed"].update(remotes=["origin"]), "a remote fails"),
    ("base:", lambda v: v["observed"].update(remote_refs=[f"{_sha(5)} commit\trefs/remotes/origin/main"]), "a remote ref fails"),
]
"""Rows every case's check has: `(prefix, change, id)`."""

CASE_ROWS = {
    "integrate_clean": [
        ("run:", lambda v: v["commands"][0].update(exit_code=1), "a run that exits 1 fails"),
        ("run:", lambda v: _data(v).update(done=False), "a run not done fails"),
        ("run:", lambda v: _data(v).update(escalated=True), "an escalated run fails"),
        ("integrated:", lambda v: _data(v)["integrated"].update(resolved=[v["cards"]["B"]]), "a resolved story fails"),
        ("integrated:", lambda v: _data(v)["integrated"]["merged"].reverse(), "B merged before A fails"),
        ("integrated:", lambda v: _data(v)["integrated"].update(worktree=PROJECT), "another integration worktree fails"),
        ("files:", lambda v: v["observed"]["files"].update({"b.txt": "written by story A\n"}), "a wrong file on the branch fails"),
        ("launches:", lambda v: v["observed"]["launches"].__setitem__(0, {}), "no launch at all fails"),
        ("launches:", _add_resolve, "a resolve launch fails"),
        ("run status:", lambda v: v["runs"][0]["final_status"].update(run="escalated"), "a run status not done fails"),
        ("integrate story:", lambda v: _final_stories(v).append({"card_id": "integrate", "status": "done", "subtasks": []}),
         "an integrate story in the status fails"),
        ("integrate story:", lambda v: _status_story(v, v["cards"]["A"]).update(title="Integrate"), "a story titled Integrate fails"),
        ("resolve phase:", lambda v: _rename_a1_phase(v, "implement", "resolve"), "a resolve phase in the status fails"),
        ("merge:", lambda v: v["observed"].update(merge_in_progress=True), "a merge left in progress fails"),
    ],
    "integrate_conflict_resolved": [
        ("run:", lambda v: v["commands"][0].update(exit_code=1), "a run that exits 1 fails"),
        ("run:", lambda v: _data(v).update(done=False), "a run not done fails"),
        ("run:", lambda v: _data(v).update(escalated=True), "an escalated run fails"),
        ("integrated:", lambda v: _data(v)["integrated"].update(resolved=[]), "nothing resolved fails"),
        ("integrated:", lambda v: _data(v)["integrated"].update(resolved=[v["cards"]["A"]]), "A resolved fails"),
        ("shared:", lambda v: v["observed"]["shared"].update(worktree=f"<<<<<<< HEAD\n{A_LINE}=======\n{B_LINE}>>>>>>> b1\n"),
         "conflict markers in the worktree fail"),
        ("shared:", lambda v: v["observed"]["shared"].update(branch=B_LINE + A_LINE), "B's side first on the branch fails"),
        ("clean worktree:", lambda v: v["observed"].update(merge_in_progress=True), "a merge left in progress fails"),
        ("clean worktree:", lambda v: v["observed"].update(worktree_status="UU shared.txt\n"), "a dirty integration worktree fails"),
        ("one resolve:", lambda v: v["observed"]["launches"][0].pop("B"), "no resolve launch fails"),
        ("one resolve:", _add_resolve, "a second resolve launch fails"),
        ("one resolve:", lambda v: v["observed"]["launches"][0]["B"][0].update(cwd=PROJECT),
         "a resolve outside the integration worktree fails"),
        ("run status:", lambda v: v["runs"][0]["final_status"].update(run="escalated"), "a run status not done fails"),
        ("integrate story:", lambda v: _drop_final_story(v, "integrate"), "no integrate story fails"),
        ("integrate story:", lambda v: _final_stories(v).append(dict(_final_story(v, "integrate"))),
         "two integrate stories fail"),
        ("integrate story:", lambda v: _final_story(v, "integrate").update(status="escalated"), "an integrate story not done fails"),
        ("integrate story:", lambda v: _status_story(v, "integrate").update(title="Merge"), "another title fails"),
        ("integrate story:", lambda v: _integrate_subtask(v).update(card_id=v["cards"]["A"]), "a resolver row for A fails"),
        ("integrate story:", lambda v: _integrate_subtask(v)["phases"].pop(), "no verify phase fails"),
        ("integrate story:", lambda v: _integrate_subtask(v)["phases"][1].update(status="failed"), "a verify phase not done fails"),
    ],
    "integrate_red_suite": [
        ("run:", lambda v: v["commands"][0].update(exit_code=0), "a run that exits 0 fails"),
        ("run:", lambda v: v["commands"][0]["envelope"].update(ok=False), "an envelope not ok fails"),
        ("escalation:", lambda v: _data(v).update(escalated=False), "a run not escalated fails"),
        ("escalation:", lambda v: _data(v).update(phase="verify"), "an escalation at another phase fails"),
        ("escalation:", lambda v: _data(v).update(story=v["cards"]["B"]), "an escalation at a story's tip fails"),
        ("escalation:", lambda v: _data(v).pop("story"), "an escalation without a story key fails"),
        ("escalation:", lambda v: _data(v).update(files=["shared.txt"]), "conflicting files fail"),
        ("escalation:", lambda v: _data(v).update(integrated=_integrated(v["cards"], [])), "an integrated key fails"),
        ("detail:", lambda v: _data(v).update(detail="the suite failed in test_calc_extra.py"), "a detail without check.py fails"),
        ("detail:", lambda v: _data(v).update(detail="check.py failed"), "a detail without the extra test fails"),
        ("merge:", lambda v: v["observed"].update(merge_in_progress=True), "a merge left in progress fails"),
        ("base suite:", lambda v: v["observed"]["base_suite"].update(exit_code=1), "a red base fails"),
        ("green alone:", lambda v: v["observed"]["suites"]["a1"].update(exit_code=1), "a1 red alone fails"),
        ("green alone:", lambda v: v["observed"]["suites"]["b1"].update(exit_code=1), "b1 red alone fails"),
        ("red together:", lambda v: v["observed"]["suites"]["integrate"].update(exit_code=0), "a green integration fails"),
        ("red together:", lambda v: v["observed"]["suites"]["integrate"].update(stderr="check.py: FAILED test_calc.py (ImportError)"),
         "a red integration without the extra test fails"),
        ("no resolve:", _add_resolve, "a resolve launch fails"),
        ("run status:", lambda v: v["runs"][0]["final_status"].update(run="done"), "a run status not escalated fails"),
    ],
}
"""Each case's own rows: `(prefix, change, id)`."""


def _rows():
    for name, rows in CASE_ROWS.items():
        for prefix, change, label in [*SHARED_ROWS, *rows]:
            yield pytest.param(name, change, prefix, id=f"{name}: {label}")


@pytest.mark.parametrize("name, change, start", list(_rows()))
def test_each_case_check_names_each_failure(name, change, start):
    value = BUILDERS[name]()
    change(value)

    failures = FAILURES[name](value)

    assert len(failures) == 1, failures
    assert failures[0].startswith(start), failures


def test_seed_commits_the_files_on_main_and_returns_the_new_tip(sandbox):
    env, root = sandbox.env, sandbox.root
    before = git(env, root, "rev-parse", "main").strip()

    tip = seed(sandbox, {"shared.txt": BASE_LINE, "calc.py": CALC_SOURCE})

    assert tip == git(env, root, "rev-parse", "main").strip()
    assert tip != before
    assert git(env, root, "show", "main:shared.txt") == BASE_LINE
    assert git(env, root, "show", "main:calc.py") == CALC_SOURCE
    assert git(env, root, "log", "-1", "--format=%s", "main").strip() == SEED_SUBJECT
    assert git(env, root, "status", "--porcelain") == ""


def test_write_edits_keys_each_story_s_files_by_its_subtask_s_planned_branch(sandbox):
    cards = _cards()

    write_edits(sandbox, cards, {"A": {"a.txt": "x\n"}, "B": {"b.txt": "y\n", "c.txt": "z\n"}})

    table = json.loads((sandbox.root / ".git" / IMPLEMENT_EDITS_MARKER).read_text(encoding="utf-8"))
    assert table == {
        "m3/task-a1-only-subtask-of-04ffffff": {"a.txt": "x\n"},
        "m3/task-b1-only-subtask-of-05ffffff": {"b.txt": "y\n", "c.txt": "z\n"},
    }


def _write(folder, files):
    for name, content in files.items():
        (folder / name).write_text(content, encoding="utf-8")


def test_suite_reads_check_py_green_then_red(tmp_path):
    _write(tmp_path, {"check.py": CHECK_SOURCE, "calc.py": CALC_SOURCE, "test_calc.py": TEST_CALC_SOURCE})

    green = suite(os.environ, tmp_path)

    _write(tmp_path, {"calc.py": RENAMED_CALC_SOURCE, "test_calc_extra.py": EXTRA_TEST_SOURCE})
    red = suite(os.environ, tmp_path)

    assert green == {"exit_code": 0, "stdout": "check.py: 1 passed", "stderr": ""}
    assert red["exit_code"] != 0
    assert red["stdout"] == ""
    assert "test_calc_extra.py" in red["stderr"]
    assert not (tmp_path / "__pycache__").exists()


def test_suite_without_check_py_is_a_non_zero_result(tmp_path):
    result = suite(os.environ, tmp_path)

    assert result["exit_code"] != 0


def test_suite_without_python3_raises(tmp_path):
    empty = tmp_path / "empty"
    empty.mkdir()

    with pytest.raises(RecordingError, match="python3"):
        suite({"PATH": str(empty)}, tmp_path)


def _repo(tmp_path):
    env = dict(os.environ)
    root = tmp_path / "repo"
    root.mkdir()
    git(env, root, "init", "-b", "main")
    _write(root, {"shared.txt": BASE_LINE})
    git(env, root, "add", "shared.txt")
    git(env, root, "commit", "-m", "base")
    return env, root


def _diverge(env, cwd, ours, theirs):
    git(env, cwd, "checkout", "-b", theirs)
    _write(cwd, {"shared.txt": B_LINE})
    git(env, cwd, "commit", "-am", "b")
    git(env, cwd, "checkout", ours)
    _write(cwd, {"shared.txt": A_LINE})
    git(env, cwd, "commit", "-am", "a")


def test_merge_in_progress_is_false_in_a_fresh_repository(tmp_path):
    env, root = _repo(tmp_path)

    assert merge_in_progress(env, root) is False


def test_merge_in_progress_is_true_while_a_conflicting_merge_is_stopped(tmp_path):
    env, root = _repo(tmp_path)
    _diverge(env, root, "main", "other")

    with pytest.raises(SandboxError):
        git(env, root, "merge", "--no-ff", "other")

    assert merge_in_progress(env, root) is True


def test_merge_in_progress_reads_a_linked_worktree_s_own_merge(tmp_path):
    env, root = _repo(tmp_path)
    tree = tmp_path / "linked"
    git(env, root, "worktree", "add", "-b", "integrate", str(tree))
    _diverge(env, tree, "integrate", "other")

    with pytest.raises(SandboxError):
        git(env, tree, "merge", "--no-ff", "other")

    assert merge_in_progress(env, tree) is True
    assert merge_in_progress(env, root) is False


def test_the_cases_are_registered_in_order_with_their_checks():
    names = [case.name for case in CASES]

    assert names == ["integrate_clean", "integrate_conflict_resolved", "integrate_red_suite"]
    assert list(SCENARIOS) == names
    assert list(CHECKS) == names
    assert [CHECKS[name] for name in names] == [FAILURES[name] for name in names]
    assert [name for name in names if recorder.SCENARIOS.get(name) is not SCENARIOS[name]] == []
    assert [name for name in names if recorder.CHECKS.get(name) is not CHECKS[name]] == []
