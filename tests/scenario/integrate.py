"""The `integrate_*` scenario family: a clean merge with no resolver, a same-line conflict resolved and verified, and a
clean merge whose suite is red, escalated at `integrate`.

Re-expresses `tests/e2e/test_integrate.py` of the pinned `am`, on its two-story board: A (a1) and B (b1) independent.
Each case seeds files on `main` and writes the stand-in's implement-edits marker, then runs one `am run --milestone`
under the default four slots. The two lanes run at once, so every case is recorded in the lane form. The merge order,
A then B, is `am`'s own and is kept in `integrated.merged` and in the graph-ordered log of the integration branch.
"""

import json
import shlex
import shutil
import subprocess
from collections.abc import Mapping, Sequence
from pathlib import Path

from tests.scenario.drive import (
    AM_TIMEOUT,
    Pin,
    RecordingError,
    answered_ok,
    board_state,
    data_of,
    git_state,
    launches_by_card,
    milestone_args,
    printed,
    run_am,
)
from tests.scenario.fake_claude import IMPLEMENT_EDITS_MARKER
from tests.scenario.lanes import lane_form
from tests.scenario.milestone_run import (
    TWO_STORY_ORDER,
    TWO_STORY_SLUGS,
    MilestoneCase,
    build_two_story_board,
    checked,
    contained,
    lane_order_failures,
    main_unmoved,
    planned_branch,
    properties_failures,
    recorded_runs,
    run_id_of,
    run_properties,
    sides,
    worktree_of,
)
from tests.scenario.sandbox import Sandbox, git
from tests.scenario.story_run import INTEGRATION_BRANCH

SHARED = "shared.txt"
"""The file both stories rewrite in `integrate_conflict_resolved`."""

BASE_LINE = "the line both stories rewrite\n"
A_LINE = "story A rewrote this line\n"
B_LINE = "story B rewrote this line\n"

BOTH_LINES = A_LINE + B_LINE
"""What the resolver leaves in `SHARED`: both sides, A's (merged first) then B's, with no conflict markers."""

CALC_SOURCE = "def add(a, b):\n    return a + b\n"

TEST_CALC_SOURCE = (
    "from calc import add\n"
    "\n"
    "\n"
    "def test_add():\n"
    "    assert add(2, 3) == 5\n"
)

RENAMED_CALC_SOURCE = "def plus(a, b):\n    return a + b\n"
"""Story A renames `add` to `plus`..."""

RENAMED_TEST_SOURCE = (
    "from calc import plus\n"
    "\n"
    "\n"
    "def test_plus():\n"
    "    assert plus(2, 3) == 5\n"
)
"""...and updates the base test that used the old name."""

EXTRA_TEST_SOURCE = (
    "from calc import add\n"
    "\n"
    "\n"
    "def test_add_negative():\n"
    "    assert add(-1, 1) == 0\n"
)
"""Story B adds a test that imports the old name: green on base, red once A lands."""

CHECK_SOURCE = '''"""A stdlib-only suite runner: every test_* function in every test_*.py here."""
import importlib
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
failed = []
ran = 0
for path in sorted(ROOT.glob("test_*.py")):
    try:
        module = importlib.import_module(path.stem)
    except Exception as error:
        print(f"{path.name}: {type(error).__name__}: {error}", file=sys.stderr)
        failed.append(f"{path.name} ({type(error).__name__})")
        continue
    for name, test in sorted(vars(module).items()):
        if name.startswith("test_") and callable(test):
            ran += 1
            try:
                test()
            except Exception as error:
                print(f"{path.name}::{name}: {type(error).__name__}: {error}", file=sys.stderr)
                failed.append(f"{path.name}::{name} ({type(error).__name__})")
if failed:
    print("check.py: FAILED " + ", ".join(failed), file=sys.stderr)
    sys.exit(1)
if ran == 0:
    print("check.py: FAILED no test ran", file=sys.stderr)
    sys.exit(1)
print(f"check.py: {ran} passed")
'''
"""The red case's own suite, `am`'s `CHECK_SOURCE`: stdlib only, and it writes no bytecode."""

CHECK_FILE = "check.py"
"""The file name of the red case's suite."""

EXTRA_TEST_FILE = "test_calc_extra.py"
"""The file of story B's test that turns red once story A lands."""

CHECK_COMMAND = "python3 -B check.py"
"""The red case's verify command. `am` runs it with `shlex` and no shell, in the worktree. It names no machine path,
unlike `am`'s `sys.executable`, so none reaches a recording."""

SEED_SUBJECT = "seed the scenario's base files"
"""The subject of the commit `seed` makes on `main`."""

STORY_SUBTASKS = {"A": "a1", "B": "b1"}
"""Each story of the two-story board with its only subtask, whose branch keys the implement-edits marker."""

INTEGRATE_STORY = "integrate"
"""The card id `am` gives the synthetic story that holds a resolver's row (pin `integration.py` l. 41)."""

INTEGRATE_TITLE = "Integrate"
"""That story's title (pin `integration.py` l. 44)."""

RESOLVE_PHASE = "resolve"
"""The phase a resolver agent runs in."""

CLEAN_FILES = {"a.txt": "written by story A\n", "b.txt": "written by story B\n"}
"""The files the clean case's stories write, and what `m3-integrate` must hold for each."""

CLEAN_EDITS = {"A": {"a.txt": CLEAN_FILES["a.txt"]}, "B": {"b.txt": CLEAN_FILES["b.txt"]}}
"""The clean case's implement edits, by story."""

CONFLICT_EDITS = {"A": {SHARED: A_LINE}, "B": {SHARED: B_LINE}}
"""The conflict case's implement edits, by story: each rewrites the one line of `SHARED`."""

RED_SEED = {"calc.py": CALC_SOURCE, "test_calc.py": TEST_CALC_SOURCE, CHECK_FILE: CHECK_SOURCE}
"""The red case's base files on `main`: green under `CHECK_COMMAND`."""

RED_EDITS = {
    "A": {"calc.py": RENAMED_CALC_SOURCE, "test_calc.py": RENAMED_TEST_SOURCE},
    "B": {EXTRA_TEST_FILE: EXTRA_TEST_SOURCE},
}
"""The red case's implement edits, by story: each green alone, red together."""


def seed(sandbox: Sandbox, files: Mapping[str, str]) -> str:
    """Write each `{relative path: content}` under the sandbox's repository, commit everything on `main` with
    `SEED_SUBJECT`, and return `main`'s new tip."""
    env, root = sandbox.env, sandbox.root
    for relative, content in files.items():
        (root / relative).write_text(content, encoding="utf-8")
    git(env, root, "add", "-A")
    git(env, root, "commit", "-m", SEED_SUBJECT)
    return git(env, root, "rev-parse", "main").strip()


def write_edits(sandbox: Sandbox, cards: Mapping[str, str], edits: Mapping[str, Mapping[str, str]]) -> None:
    """Write the stand-in's implement-edits marker: each story's files of `edits`, keyed by the planned branch of the
    story's subtask (`STORY_SUBTASKS`) on the two-story board."""
    table = {planned_branch(cards, TWO_STORY_SLUGS, STORY_SUBTASKS[story]): dict(files) for story, files in edits.items()}
    (sandbox.root / ".git" / IMPLEMENT_EDITS_MARKER).write_text(json.dumps(table), encoding="utf-8")


def _last_line(text: str) -> str:
    lines = [line for line in text.splitlines() if line.strip()]
    return lines[-1] if lines else ""


def suite(env: Mapping[str, str], cwd: Path) -> dict:
    """Run `CHECK_COMMAND` in `cwd` with `env`, and return its exit code and the last non-empty line of its stdout and
    of its stderr (`""` when there is none).

    A non-zero exit is a result, never an error. No `python3` on `env`'s `PATH`, a start that fails, or a run past
    `drive.AM_TIMEOUT` raises `RecordingError`.
    """
    program, *arguments = shlex.split(CHECK_COMMAND)
    executable = shutil.which(program, path=env.get("PATH", ""))
    if executable is None:
        raise RecordingError(f"{program} must be on PATH to run {CHECK_FILE}")
    try:
        completed = subprocess.run(
            [executable, *arguments],
            cwd=cwd,
            env=dict(env),
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=AM_TIMEOUT,
        )
    except subprocess.TimeoutExpired as error:
        raise RecordingError(f"{CHECK_COMMAND} in {cwd} did not finish within {AM_TIMEOUT} seconds") from error
    except OSError as error:
        raise RecordingError(f"{CHECK_COMMAND} in {cwd} could not start: {error}") from error
    return {"exit_code": completed.returncode, "stdout": _last_line(completed.stdout), "stderr": _last_line(completed.stderr)}


def merge_in_progress(env: Mapping[str, str], worktree: Path) -> bool:
    """Whether git holds a `MERGE_HEAD` for `worktree`: the file `git rev-parse --git-path MERGE_HEAD` names exists,
    a relative path read against `worktree`."""
    found = Path(git(env, worktree, "rev-parse", "--git-path", "MERGE_HEAD").strip())
    return (found if found.is_absolute() else worktree / found).is_file()


def base_untouched(value: dict) -> list[str]:
    """One `base:` failure per way the run touched its base: `main` moved, the root worktree off `main`, a remote, a
    remote ref."""
    failures = [f"base: {failure}" for failure in main_unmoved(value)]
    root = (value["git"]["after"].get("worktrees") or [{}])[0]
    if root.get("branch") != "main":
        failures.append(f"base: the root worktree is on {root.get('branch')!r}, expected main")
    observed = value["observed"]
    if observed.get("remotes") != []:
        failures.append(f"base: remotes {observed.get('remotes')!r}, expected none")
    if observed.get("remote_refs") != []:
        failures.append(f"base: remote refs {observed.get('remote_refs')!r}, expected none")
    return failures


def _run_done(value: dict) -> list[str]:
    run = value["commands"][0]
    data = data_of(run)
    if not answered_ok(run) or data.get("done") is not True or "escalated" in data:
        return [f"run: {printed(run)}, expected exit 0, done, not escalated"]
    return []


def _integrated(value: dict, resolved: tuple[str, ...]) -> list[str]:
    cards = value["cards"]
    expected = {
        "branch": INTEGRATION_BRANCH,
        "worktree": worktree_of(value["git"]["after"], INTEGRATION_BRANCH),
        "merged": [cards["A"], cards["B"]],
        "resolved": [cards[name] for name in resolved],
    }
    found = data_of(value["commands"][0]).get("integrated")
    return [] if found == expected else [f"integrated: {found}, expected {expected}"]


def _contained(value: dict) -> list[str]:
    pairs = [(name, INTEGRATION_BRANCH, True) for name in STORY_SUBTASKS.values()]
    return [f"contained: {failure}" for failure in contained(value, pairs)]


def _run_status(value: dict, expected: str) -> list[str]:
    found = value["runs"][0]["final_status"]["run"]
    return [] if found == expected else [f"run status: {found!r}, expected {expected!r}"]


def _merge(value: dict, prefix: str = "merge") -> list[str]:
    found = value["observed"].get("merge_in_progress")
    return [] if found is False else [f"{prefix}: merge in progress {found!r} in the integration worktree, expected false"]


def _launch_entries(value: dict) -> list[dict]:
    return [entry for entries in value["observed"]["launches"][0].values() for entry in entries]


def _resolves(value: dict) -> list[dict]:
    return [entry for entry in _launch_entries(value) if entry["phase"] == RESOLVE_PHASE]


def _final_stories(value: dict) -> list[dict]:
    return value["runs"][0]["final_status"]["stories"]


def _status_titles(value: dict) -> dict[str, str]:
    stories = data_of(value["runs"][0]["reads"]["status"]).get("stories") or []
    return {story["card_id"]: story.get("title") for story in stories}


def _phase_names(value: dict) -> set[str]:
    return {phase["name"] for story in _final_stories(value) for node in story["subtasks"] for phase in node["phases"]}


def _integrate_story(value: dict) -> list[str]:
    found = [story for story in _final_stories(value) if story["card_id"] == INTEGRATE_STORY]
    if len(found) != 1:
        return [f"integrate story: {len(found)} stories with card id {INTEGRATE_STORY!r}, expected one"]
    story = found[0]
    shown = (
        story["status"],
        _status_titles(value).get(INTEGRATE_STORY),
        [node["card_id"] for node in story["subtasks"]],
        [[phase["name"], phase["status"]] for node in story["subtasks"] for phase in node["phases"]],
    )
    expected = ("done", INTEGRATE_TITLE, [value["cards"]["B"]], [[RESOLVE_PHASE, "done"], ["verify", "done"]])
    return [] if shown == expected else [f"integrate story: status, title, rows and phases {shown}, expected {expected}"]


def integrate_clean_failures(value: dict) -> list[str]:
    """Every check of `integrate_clean` the recording fails; empty when it passed."""
    observed = value["observed"]
    failures = lane_order_failures(value)
    failures += _run_done(value)
    failures += _integrated(value, ())
    if observed.get("files") != CLEAN_FILES:
        failures.append(f"files: {observed.get('files')!r} on {INTEGRATION_BRANCH}, expected {CLEAN_FILES!r}")
    if not observed["launches"][0] or _resolves(value):
        failures.append(f"launches: {observed['launches'][0]}, expected some and none in {RESOLVE_PHASE}")
    failures += _run_status(value, "done")
    titles = _status_titles(value)
    if INTEGRATE_STORY in [story["card_id"] for story in _final_stories(value)] or INTEGRATE_TITLE in titles.values():
        failures.append(
            f"integrate story: stories {sorted(titles)} titled {sorted(map(str, titles.values()))}, expected no {INTEGRATE_TITLE}"
        )
    if RESOLVE_PHASE in _phase_names(value):
        failures.append(f"resolve phase: phases {sorted(_phase_names(value))}, expected no {RESOLVE_PHASE}")
    failures += _contained(value)
    failures += _merge(value)
    failures += base_untouched(value)
    failures += properties_failures(value)
    return failures


def integrate_conflict_resolved_failures(value: dict) -> list[str]:
    """Every check of `integrate_conflict_resolved` the recording fails; empty when it passed."""
    observed = value["observed"]
    failures = lane_order_failures(value)
    failures += _run_done(value)
    failures += _integrated(value, ("B",))
    shared = observed.get("shared") or {}
    wrong = {side: shared.get(side) for side in ("worktree", "branch") if shared.get(side) != BOTH_LINES}
    if wrong:
        failures.append(f"shared: {SHARED} holds {wrong}, expected {BOTH_LINES!r}")
    if observed.get("merge_in_progress") is not False or observed.get("worktree_status") != "":
        failures.append(
            f"clean worktree: merge in progress {observed.get('merge_in_progress')!r}, status {observed.get('worktree_status')!r}, "
            "expected false and clean"
        )
    failures += _contained(value)
    tree = worktree_of(value["git"]["after"], INTEGRATION_BRANCH)
    cwds = [entry["cwd"] for entry in _resolves(value)]
    if tree is None or cwds != [tree]:
        failures.append(f"one resolve: resolve launches in {cwds}, expected one in {tree}")
    failures += _run_status(value, "done")
    failures += _integrate_story(value)
    failures += base_untouched(value)
    failures += properties_failures(value)
    return failures


def integrate_red_suite_failures(value: dict) -> list[str]:
    """Every check of `integrate_red_suite` the recording fails; empty when it passed."""
    run = value["commands"][0]
    data = data_of(run)
    observed = value["observed"]
    failures = lane_order_failures(value)
    if run["exit_code"] != 1 or (run["envelope"] or {}).get("ok") is not True:
        failures.append(f"run: {printed(run)}, expected exit 1 with an ok envelope")
    shown = (data.get("escalated"), data.get("phase"), data.get("story", "<absent>"), data.get("files"), "integrated" in data)
    if shown != (True, "integrate", None, [], False):
        failures.append(f"escalation: escalated, phase, story, files, integrated {shown}, expected (True, 'integrate', None, [], False)")
    detail = str(data.get("detail"))
    if CHECK_FILE not in detail or EXTRA_TEST_FILE not in detail:
        failures.append(f"detail: {detail!r}, expected it to name {CHECK_FILE} and {EXTRA_TEST_FILE}")
    failures += _merge(value)
    failures += _contained(value)
    if (observed.get("base_suite") or {}).get("exit_code") != 0:
        failures.append(f"base suite: {observed.get('base_suite')}, expected exit 0 on main")
    suites = observed.get("suites") or {}
    red_alone = {name: suites.get(name) for name in STORY_SUBTASKS.values() if (suites.get(name) or {}).get("exit_code") != 0}
    if red_alone:
        failures.append(f"green alone: {red_alone}, expected exit 0 in each subtask's worktree")
    together = suites.get("integrate") or {}
    if together.get("exit_code") in (0, None) or EXTRA_TEST_FILE not in str(together.get("stderr")):
        failures.append(f"red together: {together}, expected a non-zero exit naming {EXTRA_TEST_FILE}")
    if _resolves(value):
        failures.append(f"no resolve: resolve launches {_resolves(value)}, expected none")
    failures += _run_status(value, "escalated")
    failures += base_untouched(value)
    failures += properties_failures(value)
    return failures


def _integration_tree(sandbox: Sandbox, run: dict) -> Path:
    tree = worktree_of(git_state(sandbox), INTEGRATION_BRANCH)
    if tree is None:
        raise RecordingError(f"no worktree is on {INTEGRATION_BRANCH} after am {' '.join(run['argv'])}: {printed(run)}")
    return Path(tree)


def _subtask_tree(sandbox: Sandbox, cards: Mapping[str, str], name: str) -> Path:
    branch = planned_branch(cards, TWO_STORY_SLUGS, name)
    tree = worktree_of(git_state(sandbox), branch)
    if tree is None:
        raise RecordingError(f"no worktree is on {name}'s branch {branch} after the run")
    return Path(tree)


def _body(
    sandbox: Sandbox,
    pin: Pin,
    cards: dict[str, str],
    before: tuple[list, dict],
    run: dict,
    blockers: Mapping[str, Sequence[str]],
    facts: dict,
) -> dict:
    env, root = sandbox.env, sandbox.root
    run_id = run_id_of(run)
    board, git_section = sides(before, sandbox)
    runs = recorded_runs(sandbox, pin, [run_id])
    body = {
        "cards": cards,
        "commands": [run],
        "streams": [],
        "runs": runs,
        "listing": run_am(sandbox, pin, "runs", "--repo-dir", str(root)),
        "board": board,
        "git": git_section,
        "observed": {
            "launches": [launches_by_card(sandbox, run_id, cards)],
            "properties": run_properties(runs, blockers),
            "remotes": git(env, root, "remote").splitlines(),
            "remote_refs": git(env, root, "for-each-ref", "refs/remotes").splitlines(),
            **facts,
        },
    }
    return lane_form(body, [cards[name] for name in TWO_STORY_ORDER])


def integrate_clean(sandbox: Sandbox, pin: Pin) -> dict:
    """Run the two-story milestone with A writing `a.txt` and B writing `b.txt`; return the body in the lane form."""
    cards = build_two_story_board(sandbox)
    write_edits(sandbox, cards, CLEAN_EDITS)
    before = board_state(sandbox), git_state(sandbox)
    run = run_am(sandbox, pin, *milestone_args(sandbox, cards["milestone"]))
    tree = _integration_tree(sandbox, run)
    facts = {
        "files": {path: git(sandbox.env, sandbox.root, "show", f"{INTEGRATION_BRANCH}:{path}") for path in CLEAN_FILES},
        "merge_in_progress": merge_in_progress(sandbox.env, tree),
    }
    return checked(_body(sandbox, pin, cards, before, run, {}, facts), integrate_clean_failures)


def integrate_conflict_resolved(sandbox: Sandbox, pin: Pin) -> dict:
    """Seed `shared.txt` on `main`, run the two-story milestone with A and B rewriting its one line differently, and
    return the body in the lane form."""
    cards = build_two_story_board(sandbox)
    seed(sandbox, {SHARED: BASE_LINE})
    write_edits(sandbox, cards, CONFLICT_EDITS)
    before = board_state(sandbox), git_state(sandbox)
    run = run_am(sandbox, pin, *milestone_args(sandbox, cards["milestone"]))
    tree = _integration_tree(sandbox, run)
    facts = {
        "shared": {
            "worktree": (tree / SHARED).read_text(encoding="utf-8"),
            "branch": git(sandbox.env, sandbox.root, "show", f"{INTEGRATION_BRANCH}:{SHARED}"),
        },
        "worktree_status": git(sandbox.env, tree, "status", "--porcelain"),
        "merge_in_progress": merge_in_progress(sandbox.env, tree),
    }
    blockers = {INTEGRATE_STORY: [cards["A"], cards["B"]]}
    return checked(_body(sandbox, pin, cards, before, run, blockers, facts), integrate_conflict_resolved_failures)


def integrate_red_suite(sandbox: Sandbox, pin: Pin) -> dict:
    """Seed a green suite on `main`, run the two-story milestone verified by `CHECK_COMMAND` with A renaming `add` and
    B adding a test of the old name, probe the suite in each worktree, and return the body in the lane form."""
    cards = build_two_story_board(sandbox)
    seed(sandbox, RED_SEED)
    base_suite = suite(sandbox.env, sandbox.root)
    if base_suite["exit_code"] != 0:
        raise RecordingError(f"the seeded base is red: {base_suite}, expected {CHECK_COMMAND} to pass on main")
    write_edits(sandbox, cards, RED_EDITS)
    before = board_state(sandbox), git_state(sandbox)
    run = run_am(sandbox, pin, *milestone_args(sandbox, cards["milestone"], verify=(CHECK_COMMAND,)))
    tree = _integration_tree(sandbox, run)
    suites = {name: suite(sandbox.env, _subtask_tree(sandbox, cards, name)) for name in STORY_SUBTASKS.values()}
    suites["integrate"] = suite(sandbox.env, tree)
    facts = {"base_suite": base_suite, "suites": suites, "merge_in_progress": merge_in_progress(sandbox.env, tree)}
    return checked(_body(sandbox, pin, cards, before, run, {}, facts), integrate_red_suite_failures)


CASES = (
    MilestoneCase(
        "integrate_clean",
        runs="am run --milestone on the two-story board, A writing a.txt and B writing b.txt",
        leaves="done; A then B merged into m3-integrate, nothing resolved, no resolve launch, no Integrate story; main unmoved; lane form",
        scenario=integrate_clean,
        check=integrate_clean_failures,
    ),
    MilestoneCase(
        "integrate_conflict_resolved",
        runs="shared.txt seeded on main; am run --milestone with A and B rewriting its one line differently",
        leaves="done; B resolved once in the integration worktree, both lines kept, no markers; the Integrate story done with resolve "
        "and verify; lane form",
        scenario=integrate_conflict_resolved,
        check=integrate_conflict_resolved_failures,
    ),
    MilestoneCase(
        "integrate_red_suite",
        runs="a green check.py seeded on main; am run --milestone --verify 'python3 -B check.py', A renaming add, B testing add",
        leaves="escalated at integrate, no story, no files; each subtask green alone, the merge red naming test_calc_extra.py; no "
        "resolve; lane form",
        scenario=integrate_red_suite,
        check=integrate_red_suite_failures,
    ),
)
"""The family's cases, in the order they are recorded."""

SCENARIOS = {case.name: case.scenario for case in CASES}
"""Each case's scenario, by name."""

CHECKS = {case.name: case.check for case in CASES}
"""Each case's check, by name: every way a whole recording departs from what the run must leave behind."""
