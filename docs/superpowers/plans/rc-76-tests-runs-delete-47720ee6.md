# RC.76 tests(runs): the runs fakes and their port tests go; `LEGACY_RUNS` is empty — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `LEGACY_RUNS` is empty, and the seven runs fakes left in `tests/fakes/`, with the port tests that are their only
users, are deleted.

**Architecture:** the batches before this card moved every runs test onto real code, so the fakes are named only by each
other and by `tests/modules/runs/application/ports/`. One case of those port tests proves a rule of `GraphRunner` no
real-code test proves; it moves to the real runner's test file first. Then the fakes, the port tests, the `LEGACY_RUNS`
names and the rows of the engine test map that name the port tests go in one commit, because the architecture tests bind
them to each other.

**Tech Stack:** Python 3.13, pytest, `uv`, `grafo`, `ruff`, `xarch`.

**Spec:** this flow has no spec file. The card (`47720ee6`, summarized below) is the spec. It binds the milestone's spec and
plan, which are not in this tree: `git show f649c345:docs/superpowers/specs/2026-12-09-real-code-tests-design.md` (sections
4.2, 5, 7, 8) and `git show f649c345:docs/superpowers/plans/2026-12-09-real-code-tests.md` (Story G, Task 76).

The whole change was made in this worktree before the plan was written, then undone: the flipped expectation and a runner
that answers its errors reversed each turn Task 1's test red; after the deletions alone both guards of Task 2 failed, and
after its edits both pass; the scripts of Steps 6, 7 and 8 gave the numbers they name; the two commits were not made. With
the whole change in place `uv run pytest -q` answered 15865 passed in 535 s on a loaded machine, and `ruff check` and
`xarch check --strict` were green. That is over the milestone's budget of 300 s, which RC.79 measures; this card only takes
tests away. The slowest test is `test_every_map_row_names_a_test_that_exists`, 43 s, which this card does not change.

---

## The card (the spec of this plan)

Card RC.76, subtask of story "SG Runs onto real code", milestone M09 Real-code tests. Plan: Story G, Task 76.

**Deliverable:** `LEGACY_RUNS` is empty and the runs fakes, helpers and port tests nothing names are deleted.

**The card's list, against what the tree holds (the code wins):**

| The card names | In the tree | This plan |
|---|---|---|
| `tests/modules/runs/application/helpers.py` | gone (RC.72) | nothing to do |
| `tests/modules/runs/application/services/story_rig.py` | gone (RC.75b) | nothing to do |
| `services/board_seeds.py` "if replaced" | three test files import `PREFIX`, `MILESTONE_TITLE`, `shape_refusal` | stays |
| `tests/modules/runs/graph_works.py` "if unused" | six test files outside `ports/` import it | stays, whole |
| `application/ports/`, 10 files | 7 test files and `__init__.py`; three went with RC.72 | the folder is deleted |
| the ten runs fakes | seven; three went with RC.72 | the seven are deleted |
| `LEGACY_RUNS` | seven names | `()` |

**Port tests (milestone spec, section 7):** they prove a fake alone, so all are removed. Each id that goes is named in the
commit body as `Dropped: <id>: fake-only` or `Dropped: <id>: moved to <test id>`.

**Out of scope:** other modules' tests and fakes; `tests/fakes/edges.py`, `tests/fakes/scripted_agent.py`;
`tests/fakes/fake_board_port.py` (RC.77); `tests/scenario/`, `tests/soak/`, `tests/acceptance/`, `tests/cli/`; any change of
`unlit/`.

## Global Constraints

- Tests run real code and fake only the edges. No fake of `unlit`'s own code, disk or SQLite is added.
- No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only.
- `tests/scenario/`, `tests/soak/`, `architecture/unlit/unlit.yaml` and `tests/architecture/test_rules.py` are not edited;
  no guard, gate or existing test is loosened; `guards.dead-code.known` is not extended.
- A row of `docs/project/engine-test-map/` that names a removed test is updated in this card.
- No test reads or asserts on the wall clock.
- The repository is public: no private name or personal path in code, tests or docs.
- A card starts no run, never calls `unlit run` or `unlit resume` against the real board, and pushes nothing.
- Gates, all green: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Never `pkill`, `killall` or `kill` by pattern; stop a stuck test with `timeout`.
- Every commit carries this card's `Plan-Hash` trailer: the value of the trailer on the commit that adds this plan
  (`git log -1 --format='%(trailers:key=Plan-Hash)' -- docs/superpowers/plans/rc-76-tests-runs-delete-47720ee6.md`).
- Run the tests with temporary files in RAM: `export TMPDIR=/tmp` in each shell, where `/tmp` is a tmpfs. On disk the whole
  suite takes more than 10 minutes.
- Scratch files go in `/tmp`, never in the worktree.

## Review Focus

1. A rule of a port that only its fake's test proved is lost with the fake. `GraphRun.errors` in the order raised is the one
   found: Task 1 moves it onto `GrafoGraphRunner`
   (`test_grafo_graph_runner.py::test_errors_keep_the_order_they_were_raised_in`).
2. A map row of an `am` test keeps its verdict but loses its proof. The five rows concerned keep a real-code test each:
   `test_every_map_row_names_a_test_that_exists`, and the table "Map rows of `am` tests" below for what each proves.
3. A fake file or its `LEGACY` name stays behind alone:
   `test_every_fake_is_an_edge_or_is_listed_as_still_to_remove` compares both sides.
4. A helper whose last user was a port test is left dead: `uv run xarch check --strict` and the `grep` of Task 2 Step 6.
5. An id goes without being named: Task 2 Step 8 builds the `Dropped:` list from the two id lists and counts it.

## Files

| File | Change |
|---|---|
| `tests/modules/runs/adapters/test_grafo_graph_runner.py` | one test added |
| `tests/fakes/fake_{subtask_walker,workflow_steps,graph_runner,subtask_driver,run_records,outbox_records,runs_board}.py` | deleted |
| `tests/modules/runs/application/ports/` | deleted, 8 files |
| `tests/architecture/test_fakes_are_edges.py` | `LEGACY_RUNS = ()` |
| `docs/project/engine-test-map/test_{base_branch,bases,cli,comments,orchestrate}.md` | the rows, abbreviations and notes that name a deleted test or fake |
| `docs/project/engine-test-map/README.md` | the `Added` counts of those five maps |

### Map rows of `am` tests that named a port test

| Map | `am` test | The port test becomes |
|---|---|---|
| `test_cli.md` | `test_run_lease_releases_its_claims_and_lease_when_the_body_raises` | `test_db_run_holds.py::test_release_frees_the_claims_then_the_lease`: the real release, beside `KR`'s drive that raises |
| `test_cli.md` | `test_leaving_recorded_card_run_on_an_error_releases_the_claim_and_lease_before_closing` | the same |
| `test_cli.md` | `test_a_dead_claim_does_not_refuse` | nothing: the row already names `test_a_live_claim_is_the_first_held_key_of_another_run`, which proves the excluded run and the dead claim over real rows |
| `test_cli.md` | `test_release_handed_off_releases_the_claims_and_lease_and_closes` | `test_db_run_holds.py::test_a_handed_off_hold_releases_nothing_until_release_handed_off` |
| `test_orchestrate.md` | `test_the_driver_protocol_mirrors_drive_subtask_async` | nothing: `KD::test_the_drive_walks_task_with_the_gate_parameters` runs the real driver |

The other 65 rows are `## Added` rows whose whole subject is a fake: they are deleted. Findings 9 and 17 of
`test_orchestrate.md` and Finding 35 of `test_cli.md` name two fake files in the history of a merge of cards that is closed;
they stay as written.

---

### Task 1: The order of a graph's errors is proved over the real runner

**Files:**
- Modify: `tests/modules/runs/adapters/test_grafo_graph_runner.py` (before `test_a_node_answering_none_is_not_succeeded`)

**Interfaces:**
- Consumes: `a_node`, `working`, `setting` of `tests/modules/runs/graph_works.py`; `GrafoGraphRunner().run(nodes) -> GraphRun`;
  `GraphRun(succeeded: frozenset[str], errors: tuple[BaseException, ...])`. All are imported by the file today.
- Produces: the test id `tests/modules/runs/adapters/test_grafo_graph_runner.py::test_errors_keep_the_order_they_were_raised_in`,
  which Task 2 names in the test map and in its `Dropped:` list.

The code under test exists, so the test is seen red first with its expectation flipped.

- [ ] **Step 1: Record the ids before any change**

```bash
uv run pytest --collect-only -q tests/modules/runs tests/architecture > /tmp/rc76-before.txt
tail -1 /tmp/rc76-before.txt
```

Expected: `3138 tests collected`.

- [ ] **Step 2: Write the test with its expectation flipped**

Insert before `def test_a_node_answering_none_is_not_succeeded():`, two blank lines on each side:

```python
def test_errors_keep_the_order_they_were_raised_in():
    timeline: list[tuple] = []
    b_raised = asyncio.Event()
    first, second = RuntimeError("b failed first"), RuntimeError("a failed second")
    nodes = [
        a_node("a", working(timeline, "a", b_raised.wait, raises=second)),
        a_node("b", working(timeline, "b", setting(b_raised), raises=first)),
    ]

    run = asyncio.run(GrafoGraphRunner().run(nodes))

    assert run == GraphRun(frozenset(), (second, first))
```

- [ ] **Step 3: See it fail for the right reason**

Run: `uv run pytest -q tests/modules/runs/adapters/test_grafo_graph_runner.py`
Expected: `1 failed, 22 passed`; the failure differs in `errors` alone, the real run answering `b failed first` before
`a failed second`.

- [ ] **Step 4: Put the expectation right**

The last line becomes:

```python
    assert run == GraphRun(frozenset(), (first, second))
```

- [ ] **Step 5: See it pass**

Run: `uv run pytest -q tests/modules/runs/adapters/test_grafo_graph_runner.py; echo $?`
Expected: exit 0, 23 tests pass. After its dots the file prints `Task exception was never retrieved` tracebacks ending in
`KeyboardInterrupt` or `Killed`, at exit; it did so before this card, and they are no failure.

- [ ] **Step 6: Commit**

```bash
H=$(git log -1 --format='%(trailers:key=Plan-Hash)' -- docs/superpowers/plans/rc-76-tests-runs-delete-47720ee6.md)
git add tests/modules/runs/adapters/test_grafo_graph_runner.py
git commit -m "tests(runs): the order of a graph's errors is proved over the real runner" \
  -m "Only the fake runner's port test asserted it; RC.76 deletes that test with its fake." \
  -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
$H"
```

---

### Task 2: The seven runs fakes and their port tests go

**Files:**
- Modify: `tests/architecture/test_fakes_are_edges.py:28-36`
- Delete: the seven fakes and `tests/modules/runs/application/ports/` (see Files)
- Modify: the five maps and `README.md` of `docs/project/engine-test-map/`

**Interfaces:**
- Consumes: the test id Task 1 added; `/tmp/rc76-before.txt` of Task 1 Step 1.
- Produces: `LEGACY_RUNS: tuple = ()`, still a member of `_LEGACY_TUPLES`.

- [ ] **Step 1: Check that nothing but the port tests names the fakes**

```bash
grep -rlwE "Fake(SubtaskWalker|WorkflowSteps|GraphRunner|SubtaskDriver|RunRecords|OutboxRecords|RunsBoard)" tests --include='*.py'
```

Expected: the seven fakes, the seven files of `tests/modules/runs/application/ports/` and
`tests/architecture/test_fakes_are_edges.py`. Any other file is a user a batch left: stop and report it.

- [ ] **Step 2: Empty `LEGACY_RUNS`**

In `tests/architecture/test_fakes_are_edges.py` replace

```python
LEGACY_RUNS = (
    "FakeSubtaskWalker",
    "FakeWorkflowSteps",
    "FakeGraphRunner",
    "FakeSubtaskDriver",
    "FakeRunRecords",
    "FakeOutboxRecords",
    "FakeRunsBoard",
)
```

with

```python
LEGACY_RUNS = ()
```

- [ ] **Step 3: See the guard fail**

Run: `uv run pytest -q tests/architecture/test_fakes_are_edges.py`
Expected: `test_every_fake_is_an_edge_or_is_listed_as_still_to_remove` FAILS, its left side holding the seven fakes.

- [ ] **Step 4: Delete the fakes and the port tests**

```bash
git rm -rq tests/modules/runs/application/ports \
  tests/fakes/fake_{subtask_walker,workflow_steps,graph_runner,subtask_driver,run_records,outbox_records,runs_board}.py
rm -rf tests/modules/runs/application/ports
```

The second command removes what is left of the folder, its `__pycache__`.

- [ ] **Step 5: See the fakes guard pass and the map guard fail**

Run: `uv run pytest -q tests/architecture/test_fakes_are_edges.py tests/architecture/test_map_rows_name_real_tests.py`
Expected: one failure, `test_every_map_row_names_a_test_that_exists`, with 70 lines, each naming a file of
`tests/modules/runs/application/ports/`.

- [ ] **Step 6: Check that no helper lost its last user**

```bash
grep -rlE "runs\.graph_works|services\.board_seeds" tests --include='*.py'
for name in Killed a_node working setting yielding blocked starts calls events; do
  grep -rlE "runs\.graph_works import .*\b$name\b" tests --include='*.py' | head -1 | sed "s/^/$name: /"
done
uv run xarch check --strict | head -1
```

Expected: eight files import one of the two helper modules; each of the nine names of `graph_works.py` has a user;
`OK: no violations`.

- [ ] **Step 7: Update the test map**

Write this script to `/tmp/rc76_map.py` and run it once from the root of the worktree: `python3 /tmp/rc76_map.py`. It asserts
each text it replaces and the number of rows it deletes. On an assertion error, run
`git checkout -- docs/project/engine-test-map`, correct the text from the file, and run it again.

```python
import re
from pathlib import Path

MAPS = Path("docs/project/engine-test-map")
HOLDS = "tests/modules/runstore/adapters/test_db_run_holds.py"


def edit(name: str, deleted: str, rows: int, swaps: list[tuple[str, str, int]]) -> None:
    """Write map `name` with each (old, new, count) of `swaps` done, then without the `## Added` rows of the aliases `deleted`."""
    path = MAPS / name
    text = path.read_text()
    for old, new, count in swaps:
        assert text.count(old) == count, (name, text.count(old), old)
        text = text.replace(old, new)
    if deleted:
        text, gone = re.subn(rf"^\| `(?:{deleted})::[^`]+` \| [^\n]*\n", "", text, flags=re.MULTILINE)
        assert gone == rows, (name, gone)
        assert not re.search(rf"`(?:{deleted})(?:::|`)", text), name
    path.write_text(text)


edit("test_base_branch.md", "WS", 4, [
    ("""test_base_branch.py`, `WS` is
`tests/modules/runs/application/ports/test_workflow_steps.py`, `RE` is""", """test_base_branch.py`, `RE` is""", 1),
    ("""3. Every base-branch row scripts git's answers through `FakeWorkflowSteps`; that real git answers those commands as
   scripted (exit 1 for a missing ref, `origin/<name>` from `symbolic-ref --short`) is proved by
""", """3. Every base-branch row reads a repository of real git. What git answers to each command the resolution sends (exit 1
   for a missing ref, `origin/<name>` from `symbolic-ref --short`) is also proved by
""", 1),
])

edit("test_bases.md", "WS|SW|RR", 8, [
    ("""`DE` is `tests/modules/runs/domain/test_errors.py`, `WS` is
`tests/modules/runs/application/ports/test_workflow_steps.py`, `SW` is
`tests/modules/runs/application/ports/test_subtask_walker.py`, `RR` is
`tests/modules/runs/application/ports/test_run_records.py`, `VS` is
""", """`DE` is `tests/modules/runs/domain/test_errors.py`, `VS` is
""", 1),
])

edit("test_comments.md", "", 0, [
    ("""`W` is `tests/modules/runs/application/logic/test_outbox_warning.py`, `B` is
`tests/modules/runs/application/ports/test_runs_board.py`, `K` is
`tests/modules/runs/application/ports/test_outbox_records.py`, `O` is `tests/modules/runs/domain/test_outbox.py`, `G` is
""", """`W` is `tests/modules/runs/application/logic/test_outbox_warning.py`, `O` is
`tests/modules/runs/domain/test_outbox.py`, `G` is
""", 1),
    ("are proved over `FakeOutboxRecords` and `FakeRunsBoard` (`F`).", "are proved over the real store and the real board (`F`).", 1),
    ("""- The in-file `FakeBoard` (`down`, `fail_cards`, `lock_timeout`) → `FakeRunsBoard` (`down`, `failing`, `lock_error`) in
  `tests/fakes/fake_runs_board.py`.
- `_Crash`, `CrashOnFirstMark` → `FakeOutboxRecords`' scripted `mark_comment_posted` error
  (`tests/fakes/fake_outbox_records.py`).
""", """- The in-file `FakeBoard` (`down`, `fail_cards`, `lock_timeout`) → the real board in the state that refuses (`F`: a folder
  the board refuses, a card gone from it, a lock file that is a folder).
- `_Crash`, `CrashOnFirstMark` → the state the crash leaves (`F`: the comment on the board, its row still pending).
""", 1),
    ("""- `B::test_a_scripted_failure_reaches_nothing`, `B::test_a_scripted_lock_error_raises_on_entry_and_holds_nothing`, and
  the rest of `B`: `FakeRunsBoard` against `RunsBoard`'s contract.
- `K::test_a_key_already_queued_in_any_state_is_left_as_it_was`, `K::test_the_filters`, and the rest of `K`:
  `FakeOutboxRecords` against `OutboxRecords`' contract.
""", "", 1),
])

edit("test_cli.md", "RB|PR|PW", 19, [
    ("""test_card_preflight_service.py`; `RB` is
`tests/modules/runs/application/ports/test_runs_board.py`; `DE` is `tests/modules/runs/domain/test_errors.py`; `DP` is
`tests/modules/runs/domain/test_preflight.py`.
""", """test_card_preflight_service.py`; `DE` is
`tests/modules/runs/domain/test_errors.py`; `DP` is `tests/modules/runs/domain/test_preflight.py`.
""", 1),
    ("""`DS` is `tests/modules/runs/domain/test_steps.py`; `PR` is `tests/modules/runs/application/ports/test_run_records.py`;
`PW` is `tests/modules/runs/application/ports/test_subtask_walker.py`.
""", """`DS` is `tests/modules/runs/domain/test_steps.py`.
""", 1),
    ("`PR::test_hold_releases_on_an_exception_and_lets_it_through` | claims",
     f"`{HOLDS}::test_release_frees_the_claims_then_the_lease` | claims", 2),
    (", `PR::test_live_claim_skips_the_excluded_runs_holders_and_is_none_with_no_claims` |", " |", 1),
    ("`PR::test_release_handed_off_is_journalled` | claims",
     f"`{HOLDS}::test_a_handed_off_hold_releases_nothing_until_release_handed_off` | claims", 1),
    ("the rows are written through `RunRecords` over `FakeRunRecords`; the replay compares them over the real store",
     "the rows are read back from the real store; the replay compares them with `am`'s", 1),
    ("`_plant_lease` is `FakeRunRecords(claims=...)`; `_claim_rows` unchanged is the fake keeping its holders",
     "`_plant_lease` is a claim another live run holds in the store; `_claim_rows` unchanged is the store left as it was", 1),
])

edit("test_orchestrate.md", "RP|WS|RB|SD|GR", 34, [
    ("""test_stale_story_anchors.py`, `RP` is
`tests/modules/runs/application/ports/test_run_records.py`, `WS` is
`tests/modules/runs/application/ports/test_workflow_steps.py`, `MR` is""", """test_stale_story_anchors.py`, `MR` is""", 1),
    ("""test_story_census_service.py`, `RB` is
`tests/modules/runs/application/ports/test_runs_board.py`, `SY` is""", """test_story_census_service.py`, `SY` is""", 1),
    ("""test_lane_service.py`, `SD` is
`tests/modules/runs/application/ports/test_subtask_driver.py`, `GR` is
`tests/modules/runs/application/ports/test_graph_runner.py`, `GG` is""", """test_lane_service.py`, `GG` is""", 1),
    ("""    `control_interval`) is not built, for `test_runs.md` Finding 4's import cycle; its fake is proved by
    `RP::test_controlled_async_applies_its_controls_in_order_then_awaits_the_work`. Closed by card `67fd98f3`:
""", """    `control_interval`) is not built, for `test_runs.md` Finding 4's import cycle. Closed by card `67fd98f3`:
""", 1),
    ("""are not built; the engine is proved over `FakeRunRecords`
    and `IntegrationService` on `FakeSubtaskWalker`. Closed by card `67fd98f3`:
""", """are not built; the engine and
    `IntegrationService` are now proved over the real store and the real walker. Closed by card `67fd98f3`:
""", 1),
    ("`release_handed_off` have a fake and no adapter (`RP`);", "`release_handed_off` have no adapter;", 1),
    ("`SD::test_a_drive_is_journalled_and_answers_the_scripted_drive`, `KD::", "`KD::", 1),
    ("the fake board's `failing` fails the milestone's own `tree` read",
     "the milestone gains an unordered subtask after the board's preflight, so its own preflight refuses it", 1),
    ("the fake board's `calls` are unchanged by `engine`", "a milestone added after the preflight is never run", 1),
    ("| `GG::test_a_killed_run_has_cancelled_every_other_running_node_when_it_raises` |",
     "| `GG::test_errors_keep_the_order_they_were_raised_in` | errors in the order raised, not the order of the nodes |\n"
     "| `GG::test_a_killed_run_has_cancelled_every_other_running_node_when_it_raises` |", 1),
])

edit("README.md", "", 0, [
    ("| `7cccc24d`, `76c49443` | 8 | 8 | 0 | 16 |", "| `7cccc24d`, `76c49443` | 8 | 8 | 0 | 12 |", 1),
    ("| `b97774ca` | 38 | 32 | 6 | 28 |", "| `b97774ca` | 38 | 32 | 6 | 20 |", 1),
    ("| 415 | 394 | 21 | 107 |", "| 415 | 394 | 21 | 88 |", 1),
    ("with 107 `## Added`", "with 88 `## Added`", 1),
    ("| `96279f00`, `bf93cdf1` | 61 | 61 | 0 | 17 |", "| `96279f00`, `bf93cdf1` | 61 | 61 | 0 | 15 |", 1),
    ("| 376 | 371 | 5 | 212 |", "| 376 | 371 | 5 | 179 |", 1),
])
```

Then:

Run: `uv run pytest -q tests/architecture`
Expected: 147 passed.

Run: `git diff --stat docs/project/engine-test-map`
Expected: six files.

Run:

```bash
for map in base_branch bases cli orchestrate; do
  awk -v m=$map '/^## /{s=$0} /^\| `/&&s=="## Added"{n++} END{print m, n-1}' docs/project/engine-test-map/test_$map.md
done
```

Expected, the `Added` counts of the README: `base_branch 12`, `bases 20`, `cli 88`, `orchestrate 179`. (`comments` counts its
`## Added` bullets: 15.)

- [ ] **Step 8: Build the `Dropped:` list**

```bash
uv run pytest --collect-only -q tests/modules/runs tests/architecture > /tmp/rc76-after.txt
diff /tmp/rc76-before.txt /tmp/rc76-after.txt | sed -n 's/^< \(tests.*\)/\1/p' > /tmp/rc76-gone.txt
wc -l < /tmp/rc76-gone.txt; grep -vc '^tests/modules/runs/application/ports/' /tmp/rc76-gone.txt
diff /tmp/rc76-before.txt /tmp/rc76-after.txt | grep '^> tests'
python3 - <<'EOF'
from pathlib import Path

GRAPH = "tests/modules/runs/adapters/test_grafo_graph_runner.py::test_errors_keep_the_order_they_were_raised_in"
STEPS = "tests/acceptance/test_composition.py::test_the_steps_adapter_answers_the_workflows_its_fake_answers"


def reason(test_id: str) -> str:
    name = test_id.split("::", 1)[1]
    if name == "test_errors_keep_the_order_they_were_raised_in":
        return f"moved to {GRAPH}"
    if name.startswith("test_the_fake_answers_the_workflows_the_adapter_answers["):
        return f"moved to {STEPS}{name[name.index('['):]}"
    return "fake-only"


gone = Path("/tmp/rc76-gone.txt").read_text().splitlines()
Path("/tmp/rc76-dropped.txt").write_text("".join(f"Dropped: {each}: {reason(each)}\n" for each in gone))
EOF
grep -c 'fake-only$' /tmp/rc76-dropped.txt; grep 'moved to' /tmp/rc76-dropped.txt
```

Expected: 165 ids gone, 0 of them outside `ports/`; one id added, Task 1's; 160 lines `fake-only`; 5 lines `moved to`, the
order of the errors and the four cases of the workflows the steps answer, which
`tests/acceptance/test_composition.py` already runs over the real adapter under the same row ids.

- [ ] **Step 9: Run the gates**

```bash
uv run ruff check
uv run xarch check --strict | head -1
TMPDIR=/tmp timeout 1700 uv run pytest -q --durations=10 > /tmp/rc76-suite.txt 2>&1; echo $?
grep -E '[0-9]+ passed|^FAILED|^ERROR' /tmp/rc76-suite.txt
```

Expected: `All checks passed!`; `OK: no violations`; exit 0 and no `FAILED` line. The whole suite takes 5 to 15 minutes by the
load of the machine: run it in the background, once.

- [ ] **Step 10: Commit**

```bash
H=$(git log -1 --format='%(trailers:key=Plan-Hash)' -- docs/superpowers/plans/rc-76-tests-runs-delete-47720ee6.md)
cat > /tmp/rc76-message.txt <<'EOF'
tests(runs): the seven runs fakes and their port tests go; LEGACY_RUNS is empty

Every runs test runs the real code, so FakeSubtaskWalker, FakeWorkflowSteps, FakeGraphRunner, FakeSubtaskDriver,
FakeRunRecords, FakeOutboxRecords and FakeRunsBoard were named only by their port tests. Both go.

The code wins over the card's list: helpers.py, story_rig.py and three of the ten fakes went with RC.72 and RC.75b;
board_seeds.py and graph_works.py stay, since other tests import them.

Map: the 65 rows about a fake go; five rows of am tests name the real-code test alone; the notes that named a fake say what
proves them now; the Added counts of the README are the rows the maps hold.

EOF
cat /tmp/rc76-dropped.txt >> /tmp/rc76-message.txt
printf '\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\n%s\n' "$H" >> /tmp/rc76-message.txt
git add -A tests docs/project/engine-test-map
git commit -q --cleanup=whitespace -F /tmp/rc76-message.txt
git status --short; git show --stat --format=%s HEAD | tail -3
```

Expected: a clean tree; 22 files changed.
