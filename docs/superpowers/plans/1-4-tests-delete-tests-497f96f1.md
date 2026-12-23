# 1.4 tests: delete tests/scenario, its CI job and its settings; the stand-in moves to tests/acceptance — design spec

Card `497f96f1`, story `76e7e625` ("1 The recordings and the stand-in move, the map follows, then the tier is
deleted"), milestone `058d0213` ("M11 The scenario tier goes"). Blocked by card `4daf52a6` (1.3, the other test-map
rows that name scenario tests become left; last commit `391df1be`).

## Parent constraints

M11 has no separate design document. The milestone card's description is the parent spec, as in
`docs/superpowers/specs/1-1-tests-the-92574380.md:6-8` and `docs/superpowers/specs/1-3-docs-the-other-test-4daf52a6.md:9-12`.
It is cited by paragraph: P1 "Goal", P2 "Why this is more than a deletion", P3 "Order", P4 "Decisions", P5 "Run
order". Repository rules are cited by line of `CLAUDE.md`.

- `tests/scenario/` is deleted, as the owner decided on 12-09. What real tests still need stays: the recordings (moved
  by 1.1 to `tests/recordings/`) and the stand-in agent (moved by this card) (milestone P1, P2).
- 1.4 comes after 1.1 to 1.3; each card leaves all three gates green (milestone P3; story description;
  `CLAUDE.md:9-20`, "Every card leaves all three green").
- The recordings were moved, not edited (milestone P4; card 1.1). This card edits no recording. `CLAUDE.md:34`
  ("`tests/scenario/` is frozen") is satisfied: nothing in the folder is edited; the folder is removed whole by the
  owner's decision. The sentence itself is a doc and belongs to card 1.5.
- No `#` comments in `tests/` (`CLAUDE.md:31-32`). Docstrings state the contract only (`CLAUDE.md:33`).
- Never loosen the profile, a guard, a gate or an existing test (`CLAUDE.md:38`). See "Guard and profile, not
  loosened" below for why the removals here are not loosening.
- Temporary files only through `tmp_path` or `tempfile` (`CLAUDE.md:39-41`).
- A card changes at most about 300 lines (`CLAUDE.md:24-27`). Edited lines here: about 40. The folder delete
  (95 tracked files) and the two renames edit no line of their content beyond what is listed below.
- STEP LIMIT RULE (card): no step runs the whole suite or a whole test folder beyond those the card names
  (`tests/acceptance`, `tests/architecture`). The run's own verify step runs the full gate.

## What must be true after this card

1. **`tests/scenario/` does not exist.** `git ls-files tests/scenario` prints nothing, and the directory is absent from
   the tree. Before the card it holds 95 tracked files (the card's "92 .py files, TEST_MAP.md, NOT_RECORDED.md,
   README.md" is stale; the deliverable is "every tracked file"). It includes `__init__.py`, `conftest.py`,
   `CLAUDE.md` and `pyproject.toml` of the folder. Nothing outside the folder imports `tests.scenario` other than the
   paths fixed in item 3.

2. **The stand-in lives in `tests/acceptance/`.**
   - `tests/acceptance/fake_claude.py` is a rename of `tests/scenario/fake_claude.py` with no line changed (git shows a
     100% rename). It still imports only the standard library.
   - `tests/acceptance/test_fake_claude.py` is a rename of `tests/scenario/test_fake_claude.py`. Its changes are only:
     - line 19 `from tests.scenario import fake_claude` becomes `from tests.acceptance import fake_claude`;
     - the two deadline loops the wall-clock guard reports become a wait the guard accepts (item 6).
   - It needs no fixture from `tests/scenario/conftest.py`: it uses only `tmp_path`, `monkeypatch` and its own
     helpers, and sets `user.*` git config inside the repositories it builds. Nothing is copied from that conftest.
   - Every test of the moved file collects and passes from its new place, with the same test ids and the same
     assertions as before.

3. **Every reader of the stand-in points at its new place.** These four constants resolve to
   `tests/acceptance/fake_claude.py`, an existing file:
   - `tests/acceptance/test_card_recovery.py:17` `STAND_IN`
   - `tests/acceptance/test_workflow_profile.py:22` `STAND_IN`
   - `tests/acceptance/test_agent_temp.py:13` `STAND_IN`
   - `tests/acceptance/checker_stand_ins.py:25` `FAKE_CLAUDE`

   The form is `Path(__file__).parent / "fake_claude.py"` (or `HERE / "fake_claude.py"` in `checker_stand_ins.py`).
   `tests/acceptance/fake_fixer.py` and `tests/acceptance/fake_flow_agent.py` are not touched: their docstrings do not
   name the old folder, and they read a copy of the stand-in beside themselves.

4. **CI has no scenario job.** `.github/workflows/ci.yml` ends with the `check` job: the blank line 40 and the
   `scenario:` job, lines 41-55, are removed. No other line of the file names it, and no job `needs:` it. The file
   still parses as YAML and still ends with a newline.

5. **pytest has no scenario entry.** `pyproject.toml:32` reads `norecursedirs = ["soak"]`. `soak` stays.

6. **The wall-clock guard has no exemption and passes.** In `tests/architecture/test_no_wall_clock.py`:
   - the constant `FROZEN` (line 10) and its filter in `_scanned` (line 201) are gone; `_scanned` returns every `*.py`
     file under `tests/`;
   - the module docstring (line 1) reads: no test asserts on the wall clock, and none waits on it outside
     `wait_until`; the `_scanned` docstring (line 199) reads: every `*.py` file under `tests/`, keyed by its path from
     the repository root;
   - no parametrized case of the guard changes; `HELPER_FILE` and `HELPER` stay as they are.

   The guard now scans the moved files. Measured before the card, it reports exactly two offences in them:
   `test_fake_claude.py:874` (the `release_once_held` loop of `test_a_hold_waits_until_its_release_appears`) and
   `test_fake_claude.py:1847` (the `_wait_for` helper, used by `test_a_targeted_hold_waits_only_for_its_pair` and
   `test_two_targeted_holds_in_two_phases`). `fake_claude.py` itself reports none.

   The obvious fix, `wait_until` from `tests/modules/runstore/wait.py`, is not available: `xarch check --strict`
   refuses that import from `tests/acceptance/` ("move what tests.modules.runstore.wait holds into
   tests/acceptance/, or drop the import"; checked on this branch). Copying `wait_until` into `tests/acceptance/`
   would add a second deadline helper the guard does not exempt, so that is not allowed either.

   The required behavior is therefore:
   - the moved file has one helper, `_appears(path) -> bool`, that returns `True` as soon as `path` exists and `False`
     if it does not exist after `HANG_GUARD` seconds, a module constant of `30.0`, the timeout both loops used;
   - it reads no clock: a watcher thread checks `path.exists()` and sleeps between checks with
     `stop.wait(...)` on a `threading.Event`; the caller blocks on a second `threading.Event` with
     `seen.wait(HANG_GUARD)`; the watcher is stopped and joined before `_appears` returns, so no thread outlives the
     call. This is the hang-guard form the tier already uses (`tests/acceptance/test_workflow_board.py:506-518`,
     `held.wait(HANG_GUARD)`): the timeout only ends a hang, nothing measures or asserts a duration;
   - `_wait_for` is replaced by `_appears` at both call sites (lines 1886 and 1920); `release_once_held` calls
     `_appears(marker)` in place of its loop, and keeps setting `saw_marker` and writing the release as before;
   - every assertion of the three tests stays, unchanged. The `time.sleep(0.3)` at line 1888 stays (it is not a
     reported offence).

7. **The xarch profile has no scenario tier.** In `architecture/unlit/unlit.yaml`:
   - the `scenario:` tier block (lines 320-340, from `scenario:` through its `data:` line, plus the blank line that
     separates it from `soak:`) is removed;
   - line 289, git tier litmus: the sentence "If an agent runs as well, it is a scenario test." is removed; the
     preceding sentence keeps its full stop;
   - line 346, soak tier litmus: "it is a git, scenario or acceptance test" becomes "it is a git or acceptance test";
   - the `scenario-coverage` guard (line 388) is not touched: it is about `Result` variants, not this folder.
   - `architecture/unlit/testing.md:67` uses "scenario" in its plain sense and is not touched.
   - `uv run xarch profile check` and `uv run xarch check --strict` pass.

8. **A test fixture stops naming the folder.** `tests/modules/workflow/application/logic/test_prompt.py:74`
   `PROTECTED = ["unlit.toml", "tests/scenario/"]` becomes `PROTECTED = ["unlit.toml", "tests/recordings/"]`. The
   constant is data the tests pass in and compare out (lines 395, 515, 517); no assertion spells the old string, so
   every test keeps its meaning and its strength. The grep in item 9 is then clean.

9. **Nothing outside docs names the folder.**
   `grep -rn 'tests/scenario' tests unlit .github pyproject.toml architecture` prints nothing, and
   `grep -rn '"scenario"' tests unlit pyproject.toml` prints only parametrize argument names in
   `tests/modules/runs/adapters/test_grafo_graph_runner.py` and `tests/modules/runstore/adapters/test_recording_loads.py`
   (the word, not the folder). Docs that still name it (`CLAUDE.md:17-18,34,53`, `AGENTS.md`, `docs/`,
   `.claude/skills/audit/`, `.claude/workflows/audit.js`) are card 1.5.

10. **All three gates stay green.** The step checks run only the targeted parts (card STEP LIMIT RULE):
    `uv run pytest -q tests/acceptance tests/architecture tests/modules/workflow/application/logic/test_prompt.py`,
    `uv run ruff check`, `uv run xarch check --strict`. The full `uv run pytest -q -n 4` is the run's verify step.

## Error paths

- **The guard still reports an offence in a moved file** after item 6: the fix is in the moved file only. Do not add
  an exemption, change `HELPER_FILE`, or edit a guard case. If the offence cannot be removed without weakening an
  assertion of the moved test, stop and report.
- **xarch reports a moved file** (dead code, a file no test reaches, a duplicate, an import rule): follow the finding's
  `fix:` line inside the moved file or the four readers. Do not edit the profile beyond item 7. If the fix needs more
  than that, stop and report.
- **A moved test needs a fixture from the deleted `tests/scenario/conftest.py`** (not expected: none is named): copy
  only that fixture into `tests/acceptance/test_fake_claude.py` and say so in the commit message; if it needs more
  than one fixture, stop and report (card).
- **Something outside `tests/scenario/` turns out to import from it** (beyond items 2-3): stop and report; do not
  move a second file.
- **A reader constant points at a missing file**: the acceptance tests that start the stand-in fail at once on the
  missing executable; item 3's targeted run catches it.

## Guard and profile, not loosened

- The wall-clock guard scanned every test but `tests/scenario/`. After this card it scans every test, the moved
  stand-in included: strictly more files, no exemption. The two loops are not hidden from it; they are replaced by
  a wait that reads no clock and asserts no duration, the same form as an existing acceptance test.
- The profile loses a tier whose folder no longer exists, by the owner's decision (milestone P1). No rule of any
  remaining tier is relaxed; the two litmus edits only drop the name of the deleted tier.
- No test is deleted except the 93 files left in the deleted tier after the two moves (milestone P1, the owner decision of
  12-09); every test of the moved stand-in file is kept.

## Tests that prove it

| Test | Tier | Why this tier |
| --- | --- | --- |
| `tests/acceptance/test_fake_claude.py` (all, moved) | acceptance | It drives the stand-in executable that acceptance tests start; it lives beside it and keeps every test id and assertion. Its passing from the new place proves items 2 and 6. |
| `tests/acceptance/test_card_recovery.py`, `test_workflow_profile.py`, `test_agent_temp.py`, and the tests that import `checker_stand_ins.py` (`grep -l checker_stand_ins tests/acceptance`) | acceptance | They start the stand-in by path through `bootstrap/`; they fail if a reader constant points at a missing file. Proves item 3. |
| `tests/architecture/test_no_wall_clock.py` | architecture | The guard over every test file; with `FROZEN` gone it scans the moved files. Proves item 6. |
| `tests/architecture/test_map_rows_name_real_tests.py`, `test_findings_name_their_closing.py` | architecture | The audit meta-tests (`CLAUDE.md:50-55`); they must stay green with the scenario tests gone (1.2 and 1.3 made every row that named one `left`). |
| `tests/modules/workflow/application/logic/test_prompt.py` | unit | The one test whose data named the folder; proves item 8 keeps it green. |
| `uv run xarch check --strict`, `uv run xarch profile check` | gate | Prove item 7 and that the moved files meet the acceptance tier's rules. |
| `uv run ruff check` | gate | The edited files lint clean. |

No new test is added: the deliverable is a removal and a move, and the guard and the moved tests already pin every
item. Items 1, 4, 5 and 9 are checked by the commands in them (`git ls-files`, `grep`, YAML parse of `ci.yml` with
`uv run python -c "import yaml, sys; yaml.safe_load(open('.github/workflows/ci.yml'))"` if PyYAML is present, else by
reading the file's end).

## Order for the planner

1. `git mv` the two stand-in files; change the import (item 2) and the four readers (item 3); replace the two waits
   with `_appears` (item 6, the moved-file part). Run `uv run pytest -q tests/acceptance` and
   `uv run pytest -q tests/architecture/test_no_wall_clock.py` (the guard still exempts `tests/scenario/` but now sees
   the moved files).
2. `git rm -r tests/scenario`; edit `ci.yml`, `pyproject.toml`, the guard (item 6, guard part), the profile (item 7)
   and `test_prompt.py` (item 8). Run `uv run pytest -q tests/architecture
   tests/modules/workflow/application/logic/test_prompt.py`, `uv run ruff check`, `uv run xarch profile check`,
   `uv run xarch check --strict`, and the greps of item 9.

Each task is green on its own: after task 1 the old folder still exists but no longer holds the stand-in, and nothing
imports it.

## Out of scope

- Every doc that names the folder or the CI job: `CLAUDE.md` (lines 17-18, 34, 53), `AGENTS.md`, `docs/`
  (`engine-test-map/`, `engine-deviations.md`, the roadmap), `.claude/skills/audit/`, `.claude/workflows/audit.js`.
  Card 1.5.
- The recordings in `tests/recordings/` and their readers (card 1.1, done).
- The test-map rows (cards 1.2 and 1.3, done).
- `tests/soak/`, its `norecursedirs` entry, and the `scenario-coverage` guard.
- Any change to `fake_claude.py`'s behavior, or to `fake_fixer.py` / `fake_flow_agent.py`.
- The pinned `am` checkout (read only).

---

# 1.4 Delete tests/scenario; move the stand-in to tests/acceptance — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Move the stand-in `claude` (`fake_claude.py`) and its tests to `tests/acceptance/`, then delete `tests/scenario/`, its CI job, its pytest entry, its wall-clock exemption and its xarch tier.

**Architecture:** Two tasks. Task 1 moves the two files with `git mv`, repoints the import and the four reader constants, and replaces the two clock-reading deadline loops in the moved test with one clock-free helper `_appears`. Task 2 removes the folder and every config line that names it.

**Tech Stack:** Python 3.13, pytest, `uv`, `ruff`, `xarch` (profile `architecture/unlit/unlit.yaml`), GitHub Actions YAML.

**Spec:** `docs/superpowers/specs/1-4-tests-delete-tests-497f96f1.md` (it is copied above this plan).

## Global Constraints

- No `#` comments in `unlit/` or `tests/`; tool directives (`# noqa`, `# type: ignore`, `# pragma:`) stay.
- Docstrings state the contract only (what a caller can rely on), not history, implementation or a comparison with `am`.
- Never loosen the profile, a guard, a gate or an existing test. Do not add an exemption to the wall-clock guard, do not change `HELPER_FILE`/`HELPER`, do not edit any parametrized case of the guard.
- Temporary files only through `tmp_path` or `tempfile`. Never set `TMPDIR` to `/tmp` or `/dev/shm`.
- No recording in `tests/recordings/` is edited. `fake_claude.py`, `fake_fixer.py` and `fake_flow_agent.py` keep every line.
- STEP LIMIT RULE: no step runs the whole suite or a whole test folder other than `tests/acceptance` and `tests/architecture`. The run's verify step runs `uv run pytest -q -n 4`.
- Docs that name the folder (`CLAUDE.md`, `AGENTS.md`, `docs/`, `.claude/skills/audit/`, `.claude/workflows/audit.js`) are out of scope (card 1.5). Do not edit them.
- Use `timeout` on long commands (for example `timeout 900 uv run pytest ...`). Never `pkill`/`killall`.

## Review Focus

1. **A watcher thread that outlives `_appears`** (the path never appears, or appears at the last moment): a reasonable person expects no thread left running after the call. Task 1 Step 1 adds `test_appears_leaves_no_watcher_running` for both outcomes.
2. **The path never appears**: `_appears` must return `False` (after `HANG_GUARD`), not raise or hang forever. Task 1 Step 1 adds `test_appears_is_false_when_the_path_never_appears` (it patches `HANG_GUARD` down to `0.05` so it is fast).
3. **The path already exists when `_appears` is called**: it must return `True` at once. Covered by `test_appears_is_true_for_a_path_that_exists` in Task 1 Step 1.
4. **A reader constant points at a missing file** (typo in `Path(__file__).parent / "fake_claude.py"`): the acceptance tests that copy the stand-in must fail loudly, not skip. Task 1 Step 6 asserts `is_file()` on all four constants; Task 1 Step 7 runs the acceptance tests that start the stand-in.
5. **Test ids change during the move** (a parametrize id or a test name lost): the collected ids before and after must be identical. Task 1 Step 0 records them, Task 1 Step 8 diffs them.

---

### Task 1: Move the stand-in and its tests to `tests/acceptance/`, with a clock-free wait

**Files:**
- Rename: `tests/scenario/fake_claude.py` → `tests/acceptance/fake_claude.py` (no line changed)
- Rename + modify: `tests/scenario/test_fake_claude.py` → `tests/acceptance/test_fake_claude.py` (line 19 import; lines 866-887 `release_once_held`; lines 1845-1849 `_wait_for`; lines 1886 and 1920 call sites; three new tests of `_appears`)
- Modify: `tests/acceptance/test_card_recovery.py:17`
- Modify: `tests/acceptance/test_workflow_profile.py:22`
- Modify: `tests/acceptance/test_agent_temp.py:13`
- Modify: `tests/acceptance/checker_stand_ins.py:25`

**Interfaces:**
- Consumes: nothing from other tasks.
- Produces: `tests/acceptance/fake_claude.py` (the stand-in executable, imported as `from tests.acceptance import fake_claude`); in `tests/acceptance/test_fake_claude.py` a module constant `HANG_GUARD = 30.0` and a helper `_appears(path: Path) -> bool`. Task 2 relies on nothing under `tests/scenario/` being imported after this task.

- [ ] **Step 0: Record the test ids before the move**

Run:
```bash
uv run pytest -q --collect-only tests/scenario/test_fake_claude.py \
  | grep '::' | sed 's#^tests/scenario/##' > "$TMPDIR/fake_claude_ids_before.txt"
wc -l "$TMPDIR/fake_claude_ids_before.txt"
```
Expected: `151` (105 test functions, 151 ids with parametrize cases; measured while writing this plan). `norecursedirs` does not stop pytest collecting a file named directly. Do not edit `pyproject.toml` in this task. (`$TMPDIR` is the run's temp folder; do not use `/tmp`.)

- [ ] **Step 1: Move the two files**

```bash
git mv tests/scenario/fake_claude.py tests/acceptance/fake_claude.py
git mv tests/scenario/test_fake_claude.py tests/acceptance/test_fake_claude.py
```

- [ ] **Step 2: Repoint the import in the moved test**

In `tests/acceptance/test_fake_claude.py` line 19, replace:
```python
from tests.scenario import fake_claude
```
with:
```python
from tests.acceptance import fake_claude
```

- [ ] **Step 3: Write the failing tests for `_appears`**

In `tests/acceptance/test_fake_claude.py`, directly after the `_arm_targeted` helper (currently ending around line 1842, just before `def _wait_for`), add these four test functions (five ids). They reference `HANG_GUARD` and `_appears`, which do not exist yet:

```python
def test_appears_is_true_for_a_path_that_exists(tmp_path):
    present = tmp_path / "present"
    present.write_text("", encoding="utf-8")

    assert _appears(present) is True


def test_appears_is_false_when_the_path_never_appears(tmp_path, monkeypatch):
    monkeypatch.setattr(sys.modules[__name__], "HANG_GUARD", 0.05)

    assert _appears(tmp_path / "never") is False


def test_appears_is_true_once_another_thread_writes_the_path(tmp_path):
    late = tmp_path / "late"
    writer = threading.Thread(target=late.write_text, args=("",), kwargs={"encoding": "utf-8"})
    writer.start()
    try:
        assert _appears(late) is True
    finally:
        writer.join(HANG_GUARD)


@pytest.mark.parametrize("exists", [True, False])
def test_appears_leaves_no_watcher_running(tmp_path, monkeypatch, exists):
    monkeypatch.setattr(sys.modules[__name__], "HANG_GUARD", 0.05)
    path = tmp_path / "watched"
    if exists:
        path.write_text("", encoding="utf-8")
    before = set(threading.enumerate())

    _appears(path)

    assert set(threading.enumerate()) - before == set()
```

`sys` and `threading` are already imported at the top of the file. Because `_appears` reads the module global `HANG_GUARD` at call time, patching it through `sys.modules[__name__]` takes effect.

- [ ] **Step 4: Run the new tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/acceptance/test_fake_claude.py -k appears`
Expected: FAIL with `NameError: name '_appears' is not defined` (and `HANG_GUARD` for the writer test).

- [ ] **Step 5: Add `HANG_GUARD` and `_appears`, replacing `_wait_for` and the loop in `release_once_held`**

5a. In `tests/acceptance/test_fake_claude.py`, replace the whole `_wait_for` function:
```python
def _wait_for(path, timeout=30.0):
    """Whether `path` appeared within `timeout` seconds."""
    deadline = time.monotonic() + timeout
    while not path.exists() and time.monotonic() < deadline:
        time.sleep(0.01)
    return path.exists()
```
with nothing (delete it), and add the constant and helper directly after the imports block (after `from tests.acceptance import fake_claude`, before `def test_the_stand_in_imports_only_the_standard_library`), so `release_once_held` near line 870 can use it:

```python
HANG_GUARD = 30.0
"""Seconds a wait in these tests may block before it is taken as a hang; it ends a hang, it measures nothing."""


def _appears(path):
    """`True` as soon as `path` exists; `False` if it still does not after `HANG_GUARD` seconds.

    No thread it starts is left running when it returns.
    """
    seen, stop = threading.Event(), threading.Event()

    def watch():
        while not stop.is_set():
            if path.exists():
                seen.set()
                return
            stop.wait(0.01)

    watcher = threading.Thread(target=watch)
    watcher.start()
    try:
        return seen.wait(HANG_GUARD)
    finally:
        stop.set()
        watcher.join()
```

5b. In `test_a_hold_waits_until_its_release_appears` (around line 866), replace:
```python
    def release_once_held():
        deadline = time.monotonic() + 30.0
        while not marker.exists() and time.monotonic() < deadline:
            time.sleep(0.01)
        if marker.exists():
            saw_marker.set()
        (folder / f"{HOLD_SHORT}.release").write_text("", encoding="utf-8")
```
with:
```python
    def release_once_held():
        if _appears(marker):
            saw_marker.set()
        (folder / f"{HOLD_SHORT}.release").write_text("", encoding="utf-8")
```
Every other line of that test stays (`RENDEZVOUS_TIMEOUT` 30.0, `releaser.join(timeout=30.0)`, both asserts).

5c. In `test_a_targeted_hold_waits_only_for_its_pair`, replace:
```python
        reached = _wait_for(folder / f"{HOLD_SHORT}.plan.held")
```
with:
```python
        reached = _appears(folder / f"{HOLD_SHORT}.plan.held")
```
The `time.sleep(0.3)` on the next lines stays.

5d. In `test_two_targeted_holds_in_two_phases`, replace:
```python
        both_held = _wait_for(folder / f"{HOLD_SHORT}.plan.held") and _wait_for(folder / f"{OTHER_SHORT}.implement.held")
```
with:
```python
        both_held = _appears(folder / f"{HOLD_SHORT}.plan.held") and _appears(folder / f"{OTHER_SHORT}.implement.held")
```

5e. Confirm nothing else uses the old helper or the clock:
```bash
grep -n "_wait_for\|time\.monotonic\|deadline" tests/acceptance/test_fake_claude.py
```
Expected: no output. `import time` stays (the `time.sleep(0.3)` uses it).

- [ ] **Step 6: Repoint the four reader constants**

`tests/acceptance/test_card_recovery.py:17`, replace:
```python
STAND_IN = Path(__file__).parents[1] / "scenario" / "fake_claude.py"
```
with:
```python
STAND_IN = Path(__file__).parent / "fake_claude.py"
```

`tests/acceptance/test_workflow_profile.py:22`, replace:
```python
STAND_IN = Path(__file__).parents[1] / "scenario" / "fake_claude.py"
```
with:
```python
STAND_IN = Path(__file__).parent / "fake_claude.py"
```

`tests/acceptance/test_agent_temp.py:13`, replace:
```python
STAND_IN = Path(__file__).parents[1] / "scenario" / "fake_claude.py"
```
with:
```python
STAND_IN = Path(__file__).parent / "fake_claude.py"
```

`tests/acceptance/checker_stand_ins.py:25`, replace:
```python
FAKE_CLAUDE = HERE.parent / "scenario" / "fake_claude.py"
```
with:
```python
FAKE_CLAUDE = HERE / "fake_claude.py"
```

Check each resolves to an existing file:
```bash
uv run python -c "
from tests.acceptance import test_card_recovery, test_workflow_profile, test_agent_temp, checker_stand_ins
for p in (test_card_recovery.STAND_IN, test_workflow_profile.STAND_IN, test_agent_temp.STAND_IN, checker_stand_ins.FAKE_CLAUDE):
    print(p, p.is_file()); assert p.is_file()
"
grep -rn '"scenario"\|tests\.scenario\|tests/scenario' tests/acceptance
```
Expected: four lines ending in `True`; the grep prints nothing. `fake_fixer.py` and `fake_flow_agent.py` are not touched.

- [ ] **Step 7: Run the acceptance tier and the wall-clock guard**

Run:
```bash
timeout 1200 uv run pytest -q -n 4 tests/acceptance
timeout 300 uv run pytest -q tests/architecture/test_no_wall_clock.py
```
Expected: both PASS. The guard still exempts `tests/scenario/` but now scans `tests/acceptance/test_fake_claude.py` and `tests/acceptance/fake_claude.py`; it must report nothing. If it reports a line in a moved file, fix it in that file only (spec "Error paths"); never touch the guard.

- [ ] **Step 8: Check the test ids survived the move**

Run:
```bash
uv run pytest -q --collect-only tests/acceptance/test_fake_claude.py \
  | grep '::' | sed 's#^tests/acceptance/##' | grep -v '::test_appears_' > "$TMPDIR/fake_claude_ids_after.txt"
diff "$TMPDIR/fake_claude_ids_before.txt" "$TMPDIR/fake_claude_ids_after.txt" && echo SAME
```
Expected: `SAME`, 151 lines. (The five new `test_appears_*` ids are filtered out; every old id is present unchanged.)

- [ ] **Step 9: Lint, xarch, rename check**

Run:
```bash
uv run ruff check
uv run xarch check --strict
git diff --cached -M --stat; git add -A tests/acceptance; git diff --cached -M --summary | grep rename
```
Expected: ruff and xarch clean; the summary shows `rename tests/{scenario => acceptance}/fake_claude.py (100%)` and a rename for `test_fake_claude.py`. If xarch reports a moved file, follow the finding's `fix:` line inside the moved file or the four readers only; do not edit the profile in this task. If the fix needs more, stop and report.

- [ ] **Step 10: Commit**

```bash
git add tests/acceptance tests/scenario
git commit -m "tests: the stand-in claude and its tests move to tests/acceptance with a clock-free wait"
```

---

### Task 2: Delete `tests/scenario/`, its CI job, its pytest entry, its guard exemption and its xarch tier

**Files:**
- Delete: `tests/scenario/` (every remaining tracked file: 93 after Task 1)
- Modify: `.github/workflows/ci.yml:40-55`
- Modify: `pyproject.toml:32`
- Modify: `tests/architecture/test_no_wall_clock.py:1,10,197-199`
- Modify: `architecture/unlit/unlit.yaml:289,320-340,346`
- Modify: `tests/modules/workflow/application/logic/test_prompt.py:74`

**Interfaces:**
- Consumes: Task 1's move: nothing under `tests/scenario/` is imported anywhere.
- Produces: no new names. `_scanned() -> dict[str, str]` in the guard keeps its signature.

- [ ] **Step 1: Confirm nothing outside the folder imports it**

Run:
```bash
grep -rn --include='*.py' 'tests\.scenario\|tests/scenario\|"scenario"' tests unlit | grep -v '^tests/scenario/'
```
Expected: only `tests/architecture/test_no_wall_clock.py` (lines 1, 10, 199), `tests/modules/workflow/application/logic/test_prompt.py:74`, and the `"scenario"` parametrize argument names in `tests/modules/runs/adapters/test_grafo_graph_runner.py` and `tests/modules/runstore/adapters/test_recording_loads.py` (the word, not the folder). Anything else: stop and report (spec "Error paths").

- [ ] **Step 2: Make the guard scan every test file (RED for the folder still present)**

In `tests/architecture/test_no_wall_clock.py`:

Line 1, replace:
```python
"""Guard: no test outside `tests/scenario/` asserts on the wall clock, and none waits on it outside `wait_until`."""
```
with:
```python
"""Guard: no test asserts on the wall clock, and none waits on it outside `wait_until`."""
```

Delete line 10:
```python
FROZEN = "tests/scenario/"
```

Replace `_scanned`:
```python
def _scanned() -> dict[str, str]:
    """Every `*.py` file under `tests/` but `tests/scenario/`, keyed by its path from the repository root."""
    paths = ((path.relative_to(PROJECT).as_posix(), path) for path in (PROJECT / "tests").rglob("*.py"))
    return {key: path.read_text() for key, path in paths if not key.startswith(FROZEN)}
```
with:
```python
def _scanned() -> dict[str, str]:
    """Every `*.py` file under `tests/`, keyed by its path from the repository root."""
    paths = ((path.relative_to(PROJECT).as_posix(), path) for path in (PROJECT / "tests").rglob("*.py"))
    return {key: path.read_text() for key, path in paths}
```
No other line of the file changes.

- [ ] **Step 3: Run the guard to see it fail on the old folder**

Run: `timeout 300 uv run pytest -q tests/architecture/test_no_wall_clock.py::test_no_test_asserts_on_the_wall_clock`
Expected: FAIL, listing offences only in `tests/scenario/...` files (the folder about to be deleted). If it lists a file outside `tests/scenario/`, stop: fix that file first (it would be a Task 1 miss).

- [ ] **Step 4: Delete the folder**

```bash
git rm -r -q tests/scenario
rm -rf tests/scenario
git ls-files tests/scenario
test ! -e tests/scenario && echo GONE
```
Expected: `git ls-files` prints nothing; `GONE`. (The `rm -rf` clears untracked leftovers such as `__pycache__`.)

- [ ] **Step 5: Run the guard to see it pass**

Run: `timeout 300 uv run pytest -q tests/architecture/test_no_wall_clock.py`
Expected: PASS (every parametrized case unchanged and green).

- [ ] **Step 6: Remove the CI job**

In `.github/workflows/ci.yml`, delete the blank line 40 and lines 41-55, i.e. this whole block (including the blank line before it):
```yaml

  scenario:
    if: github.event_name == 'workflow_dispatch' || github.base_ref == 'main'
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: astral-sh/setup-uv@v10.3.3
      - run: uv python install 3.13
      - run: uv sync --locked
      - run: uv tool install git+https://github.com/paulomtts/brd@v0.1.0
      - run: echo "$(uv tool dir --bin)" >> "$GITHUB_PATH"
      - run: command -v brd
      - run: sudo apt-get update && sudo apt-get install -y bubblewrap
      - run: if [ -e /proc/sys/kernel/apparmor_restrict_unprivileged_userns ]; then sudo sysctl -w kernel.apparmor_restrict_unprivileged_userns=0; fi
      - run: bwrap --unshare-pid --dev-bind / / true
      - run: uv run pytest tests/scenario -q
```
The file must end with the `check` job's last line `          test "$code" -eq 1` followed by one newline. Check:
```bash
tail -n 2 .github/workflows/ci.yml; tail -c 1 .github/workflows/ci.yml | od -c | head -1
grep -n 'scenario' .github/workflows/ci.yml
uv run python -c "import yaml; d = yaml.safe_load(open('.github/workflows/ci.yml')); print(sorted(d['jobs']))"
```
Expected: the last line is `test "$code" -eq 1`; `od` shows `\n`; grep prints nothing; the job list has no `scenario` and no job has `needs: scenario`.

- [ ] **Step 7: Drop the pytest entry**

`pyproject.toml:32`, replace:
```toml
norecursedirs = ["scenario", "soak"]
```
with:
```toml
norecursedirs = ["soak"]
```

- [ ] **Step 8: Remove the scenario tier from the xarch profile**

In `architecture/unlit/unlit.yaml`:

8a. Git tier litmus (lines 288-289), replace:
```yaml
      acceptance test. If an agent runs as well, it is a scenario test.
```
with:
```yaml
      acceptance test.
```

8b. Delete the whole `scenario:` tier block and the blank line after it, so that the acceptance tier's `data:` line is followed by one blank line and then `  soak:`. The block to delete:
```yaml
  scenario:
    proves: a whole run works through the real wiring, over real git and the real board, with a scripted stand-in for the agent
    litmus: >-
      Does it build the app with `bootstrap/`, run cards over a real git repository and the real board with a scripted
      executable standing in for the agent, and assert what the run left behind (its events, its final statuses, the
      board, the repository)? If yes, it is a scenario test. If it runs one command with no agent and asserts only the
      envelope and the exit code, it is an acceptance test. If it repeats or lengthens the work to look for
      contention or leaks, it is a soak test.
    folder: scenario
    imports: {may: [parts.bootstrap]}
    docs:
      subject: a run, through `bootstrap/`
      may_touch: >-
        the app built by `bootstrap/`; real `git` and the real board in `tmp_path`; a scripted stand-in executable for
        the agent, started as a child process; nothing outside `tmp_path`
      one_file_per: scenario family
      cases_from: >-
        a table of the run's setup (the cards, the stand-in's script) and what it must leave behind, a row for every
        way a run ends
      data: repositories, boards and scripts written into `tmp_path` by the test; never the repository's own files

```

8c. Soak tier litmus, replace:
```yaml
      proves what it asserts, it is a git, scenario or acceptance test.
```
with:
```yaml
      proves what it asserts, it is a git or acceptance test.
```
(Find the exact line with `grep -n 'git, scenario or acceptance' architecture/unlit/unlit.yaml`; keep its indentation and the words before `it is`.)

8d. Do not touch the `scenario-coverage` guard or `architecture/unlit/testing.md`. Check:
```bash
grep -n 'scenario' architecture/unlit/unlit.yaml
sed -n '/^  acceptance:/,/^  soak:/p' architecture/unlit/unlit.yaml | tail -4
uv run xarch profile check
```
Expected: grep prints only lines of the `scenario-coverage` guard; the `sed` shows the acceptance `data:` line, one blank line, then `  soak:`; `xarch profile check` passes.

- [ ] **Step 9: Stop the prompt fixture naming the folder**

`tests/modules/workflow/application/logic/test_prompt.py:74`, replace:
```python
PROTECTED = ["unlit.toml", "tests/scenario/"]
```
with:
```python
PROTECTED = ["unlit.toml", "tests/recordings/"]
```
Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/logic/test_prompt.py`
Expected: PASS.

- [ ] **Step 10: Run the targeted gates**

Run:
```bash
timeout 900 uv run pytest -q -n 4 tests/acceptance tests/architecture tests/modules/workflow/application/logic/test_prompt.py
uv run ruff check
uv run xarch profile check
uv run xarch check --strict
```
Expected: all pass. If xarch reports a moved file, follow its `fix:` line inside the moved file or the four readers; no profile edit beyond Step 8.

- [ ] **Step 11: Run the greps of spec item 9**

Run:
```bash
grep -rn 'tests/scenario' tests unlit .github pyproject.toml architecture
grep -rn '"scenario"' --include='*.py' tests unlit; grep -n '"scenario"' pyproject.toml
```
Expected: the first prints nothing. The second prints only parametrize argument names in `tests/modules/runs/adapters/test_grafo_graph_runner.py` and `tests/modules/runstore/adapters/test_recording_loads.py`; the third prints nothing. The spec's grep had no `--include`: without it, every recording in `tests/recordings/*.json` also matches through its `"scenario": "<name>"` key. That key is recording data (frozen, card 1.1) and the word, not the folder, so the `.py` filter is the check the spec means.

- [ ] **Step 12: Commit**

```bash
git add -A tests/scenario tests/architecture/test_no_wall_clock.py .github/workflows/ci.yml pyproject.toml \
  architecture/unlit/unlit.yaml tests/modules/workflow/application/logic/test_prompt.py
git commit -m "tests: delete tests/scenario, its CI job, its pytest entry, its guard exemption and its xarch tier"
```

---

## Self-review against the spec

- Item 1 (folder gone): Task 2 Steps 4, 11.
- Item 2 (stand-in moved, 100% rename, import changed, waits replaced, same ids): Task 1 Steps 1, 2, 5, 8, 9.
- Item 3 (four readers): Task 1 Step 6.
- Item 4 (CI job): Task 2 Step 6.
- Item 5 (`norecursedirs`): Task 2 Step 7.
- Item 6 (guard has no exemption; `_appears` with `HANG_GUARD = 30.0`, watcher thread with `stop.wait`, caller on `seen.wait(HANG_GUARD)`, watcher joined; both call sites and `release_once_held`; `time.sleep(0.3)` kept): Task 1 Step 5, Task 2 Steps 2-5.
- Item 7 (profile): Task 2 Step 8.
- Item 8 (`PROTECTED`): Task 2 Step 9.
- Item 9 (greps): Task 2 Step 11.
- Item 10 (targeted gates): Task 1 Steps 7, 9; Task 2 Step 10.
- Additions beyond the spec's "no new test": four small tests of `_appears` (Review Focus 1-3). They add to the moved file without changing any existing test id or assertion; Step 8's id diff filters them out.
<!-- task-pipeline: validated -->
