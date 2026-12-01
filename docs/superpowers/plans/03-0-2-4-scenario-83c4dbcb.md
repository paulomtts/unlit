<!-- The spec this plan implements, prepended verbatim. The plan starts at the next horizontal rule. -->

# 03.0.2.4 scenario: integrate (spec)

Card `83c4dbcb`, story S2 of milestone 0 (Pin `am`) of phase 03. Built on `43705f0`, after card `f72addf9` (the board
form, the `claim-holder` mask, the `brd` shim, the board and comments families).
Parent design: `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md`, cited as *design* with line numbers.
Previous specs: `03-0-2-2-scenario-9b5b2c33.md` (*milestone spec*: the lane form, `milestone_args`, the milestone
families) and `03-0-2-3-scenario-board-f72addf9.md` (*board spec*).
Reference source, read only: `/home/mtts/Code/agent-manager-pin` at `74cc2a0`, cited as *pin*. The `am` test file this
card re-expresses is the pin's `tests/e2e/test_integrate.py`, cited as *integrate*; its board is the pin's
`tests/e2e/conftest.py` `two_story_board` (l. 482-513) and its command `run_milestone_cli` (l. 549-584), cited as
*conftest*.

## Intent

Every test of *integrate* (3 test functions, l. 209-342) gets one row in `tests/scenario/TEST_MAP.md`: the
command-level scenario whose recording proves the same thing. All three are recorded against the pin, in one new
family `integrate_*`, and checked without `am` by `uv run pytest tests/scenario -q`. Nothing is expected in
`NOT_RECORDED.md`; a case that turns out not to pass against `am` goes there with its reason (B6), never forced.

Integrate is `am`'s last step of a clean milestone run: it merges every story tip, in census order, into
`<prefix>-integrate` with `--no-ff`, dispatches a resolver agent only on a textual conflict, and runs one final
verification of the merged branch. The three cases pin its three outcomes: a clean merge with no resolver, a conflict
resolved and verified, and a clean merge whose suite is red, escalated at `integrate`.

The harness needs no new form and no new mask. It needs:

1. **One driving change**: `drive.milestone_args` learns to replace the `--verify` list (B1), because the red case
   runs a suite of its own (*integrate* l. 316, *conftest* l. 574-576).
2. **One family module**, `tests/scenario/integrate.py`, with its case table, checks and three recordings (B2-B5),
   each recorded in the lane form, since stories A and B run at once under `am`'s default four slots.

## Inherited constraints

Everything in the milestone spec's and the board spec's "Inherited constraints" tables holds unchanged. The rows that
shape this card:

| Constraint | Source |
|---|---|
| No engine code: nothing under `unlit/`; nothing imports `agent_manager` or `unlit`; `am` runs only as `uv run --project <UNLIT_PIN_AM> am ...` | design l. 170; card |
| A recording holds the commands with envelope and exit code, the run's events in order, final statuses down to attempts, board changes, git changes (branches created, what was merged where), and the read commands' output at the end | design l. 212-219 |
| Ids, timestamps, paths, pids and host names are masked; the same scenario recorded twice gives identical recordings | design l. 221-224 |
| Masks are named and narrow; a recording never hides a difference behind a placeholder | design l. 267; `tests/scenario/README.md` "Masking" |
| A scenario is recorded only if it passes against `am`; one that cannot, or whose check only `am`'s private tables answer, is listed with the reason | design l. 228-229; card |
| Recordings are committed and change only by a pull request that says why | design l. 230-231 |
| Every `am` and `brd` call runs in the sandbox's data folders; never the real runs, board or this repository's git | design l. 232-233; card |
| Board changes are recorded as board state | design l. 235-237 |
| The format and the layout under `tests/` are the builder's call | design l. 239-240 |
| The test map: each `am` test against the scenario that proves it, or left behind with the reason; a behaviour nothing proves is a finding | design l. 186-191 |
| The paid harness (`test_real_harness*.py`, here `test_real_harness_integrate.py`) is left out | design l. 210; card |
| Everything under `tests/scenario/`; `uv run pytest tests/scenario -q` passes without `am` and without skips; recording is started by the documented command; `UNLIT_PIN_AM` missing fails recording with a clear message | card |
| Where the order between parallel workers is not fixed in `am`, record it in a form that does not depend on it, say how in the README, and do not hide a real difference | card |
| `uv run xarch where tests/scenario/<file>` before creating a file; no `#` comments; contract-only docstrings; never loosen the profile, a guard or a gate | card; `AGENTS.md` |
| Never `pkill`/`killall`/`kill` by pattern; signal only a pid the recorder started and recorded | run brief, "Process safety" |

## Files

`uv run xarch where tests/scenario/integrate.py` gives kind `support`, scenario tier, test code from `tests/scenario/`
only; `test_integrate.py` is kind `test`, same tier. Run it again for each file before creating it.

| File | New? | Holds |
|---|---|---|
| `tests/scenario/drive.py` | modified | `milestone_args` gains `verify` (B1); nothing else changes |
| `tests/scenario/integrate.py` | new | the `integrate_*` family: sources, seeding, the suite probe, checks, scenarios, `CASES`, `SCENARIOS`, `CHECKS` (B2-B5) |
| `tests/scenario/recorder.py` | modified | `SCENARIOS` and `CHECKS` gain `integrate.SCENARIOS` / `integrate.CHECKS`, after `board_comments` (B7) |
| `tests/scenario/test_drive.py` | modified | the `milestone_args` rows (Tests) |
| `tests/scenario/test_integrate.py` | new | the family without `am` (Tests) |
| `tests/scenario/test_recorder.py` | modified | `test_every_scenario_is_registered_in_order_with_its_check` pins the order: `integrate.CASES` joins its families, after `board_comments.CASES` |
| `tests/scenario/test_recordings.py` | modified | `AM_TESTS` gains *integrate*; `LANE_RECORDINGS` gains the three names; the `AM_TESTS` docstring says cards 03.0.2.1 to 03.0.2.4 |
| `tests/scenario/recordings/integrate_clean.json`, `integrate_conflict_resolved.json`, `integrate_red_suite.json` | new | written only by the record command |
| `tests/scenario/TEST_MAP.md`, `tests/scenario/README.md` | modified | B6, README |

`fake_claude.py`, `lanes.py`, `masking.py`, `recording.py`, `sandbox.py` and `milestone_run.py` do not change. The
stand-in already writes the implement-edits marker's files (`fake_claude.implement_edits`, l. 735) and resolves a
conflict by keeping both sides (`keep_both_sides`, l. 772; `check_merge_head`, l. 836). No existing recording is
re-recorded.

## Behaviour

### B1. `drive.milestone_args` takes the verify list

`milestone_args(sandbox, milestone, *options, verify=(VERIFY,))`: `verify` is keyword-only, a sequence of command
strings; the argv carries one `--verify <command>` per item, in order, where `--verify VERIFY` stands today, followed
by `options`. Called without `verify`, the argv is exactly what it is today, so every existing caller and recording is
unchanged. An empty `verify` raises `RecordingError("milestone_args needs at least one verify command")`: `am` refuses a
run with no verification unless told otherwise, and no case here wants that.

### B2. Shared setup of the family (`integrate.py`)

**Board.** Each case builds the two-story board with `milestone_run.build_two_story_board` (union attribute, then
milestone, A, B, a1, b1, as *conftest* l. 482-513). Stories A and B are independent, so both are in the first level
and Integrate merges A's tip, then B's (census order).

**Seeding** (*integrate* l. 156-162). `seed(sandbox, files) -> str` writes each `{relative path: content}` under the
sandbox root, runs `git add -A` and `git commit -m "seed the scenario's base files"` in the root, and returns `main`'s
new tip. Seeding happens after the board is built and before the `before` board and git snapshot is taken, so
`git.before` already holds the seed commit and "`main` unmoved" compares against it.

**Implement edits** (*integrate* l. 165-171). `write_edits(sandbox, cards, edits)` writes
`<root>/.git/<fake_claude.IMPLEMENT_EDITS_MARKER>` as JSON: for each story name (`"A"`, `"B"`) in `edits`, the key is
`milestone_run.planned_branch(cards, TWO_STORY_SLUGS, <its subtask>)` (a1 for A, b1 for B) and the value is that
story's `{path: content}`. The marker stays in place for the whole run.

**The suite and its command.** The red case's repository carries its own suite, `check.py`, with `CHECK_SOURCE`
copied byte for byte from *integrate* l. 66-98 (it is file content held in a string, so the repo's "no `#` comments"
rule does not reach into it; it holds none anyway). `CALC_SOURCE`, `TEST_CALC_SOURCE`, `RENAMED_CALC_SOURCE`,
`RENAMED_TEST_SOURCE` and `EXTRA_TEST_SOURCE` are copied byte for byte from l. 35-63. The verify command is
`CHECK_COMMAND = "python3 -B check.py"`, not `am`'s `shlex.join([sys.executable, ...])` (l. 102): `sys.executable` is a
machine path that would reach the argv, the `run_upsert` config and the escalation detail. `am` splits it with `shlex`
and runs it without a shell in the worktree. The `python3` found need not be the same file for `am` and for the probe
below (`uv run --project <pin>` puts the pin's `.venv/bin` first on `am`'s `PATH`; the probe uses the sandbox's
`PATH`); `check.py` is stdlib-only and the lines a check reads do not depend on which one runs.

**The suite probe.** `suite(env, cwd) -> dict` runs `python3 -B check.py` in `cwd` with the sandbox env (timeout
`drive.AM_TIMEOUT`) and returns `{"exit_code": int, "stdout": <last non-empty stdout line or "">, "stderr": <last
non-empty stderr line or "">}`. It never raises on a non-zero exit; a missing `check.py` is an ordinary non-zero
result that the check then rejects. A `python3` that cannot be started, or a timeout, raises `RecordingError`.

**Merge state.** `merge_in_progress(env, worktree) -> bool`: `git rev-parse --git-path MERGE_HEAD` in the worktree
(relative paths resolved against the worktree), then whether that file exists. Not `rev-parse --verify`, whose
non-zero exit `sandbox.git` turns into an error.

**Base untouched** (*integrate* l. 187-192), kept by every case: `main` unmoved (`milestone_run.main_unmoved`); the
root worktree, `git.after.worktrees[0]`, on branch `main`; `observed.remotes`, the lines of `git remote`, is `[]`;
`observed.remote_refs`, the lines of `git for-each-ref refs/remotes`, is `[]`.

**Running.** Each case runs one `am run --milestone` built by `milestone_args(sandbox, cards["milestone"])` (or with
`verify=(CHECK_COMMAND,)`), without `--max-concurrent`, exactly the argv shape of *conftest* l. 563-576. Then the body
is read as the milestone families read it: `milestone_run.sides`, `recorded_runs(..., logs=False)`, `listing` from
`am runs --repo-dir`, `observed.launches` from `drive.launches_by_card`.

**Order.** With four slots A's and B's lanes interleave differently on every pass, so every case is recorded in the
lane form: `lanes.lane_form(body, [cards["A"], cards["B"]])`, `observed.properties` from
`milestone_run.run_properties(runs, blockers)`, and its check includes `lane_order_failures` and
`properties_failures`. `blockers` is `{}`, except in the conflict case (B4). The merge order A then B is fixed by `am`
and is not touched by the lane form: it is in `data.integrated.merged` and in the graph-ordered log of `m3-integrate`.
`--max-concurrent 1` is not used: it would change what is recorded.

Each scenario ends in `milestone_run.checked(lane_form(body, ...), <case>_failures)`, so it raises `RecordingError` on
the first failure and is recorded only when it passes.

### B3. `integrate_clean` (*integrate* l. 209-245)

Setup: no seed. Edits: A writes `a.txt` = `"written by story A\n"`, B writes `b.txt` = `"written by story B\n"`.
Command: `milestone_args(sandbox, cards["milestone"])`.

`observed` holds, besides `launches`, `properties`, `remotes`, `remote_refs`: `files`, the content of `a.txt` and
`b.txt` on `m3-integrate` (`git show m3-integrate:<path>` in the root), and `merge_in_progress` for the integration
worktree.

The check, one failure per clause:

| Clause | Passes when |
|---|---|
| run | `commands[0]` exit 0, envelope ok, `data.done` true, no `escalated` key |
| integrated | `data.integrated` equals `{"branch": "m3-integrate", "worktree": worktree_of(git.after, "m3-integrate"), "merged": [A, B], "resolved": []}` |
| files | `observed.files` is `{"a.txt": "written by story A\n", "b.txt": "written by story B\n"}` |
| launches | `observed.launches[0]` is non-empty, and no entry of any card has phase `resolve` |
| run status | `runs[0].final_status.run` is `done` |
| no integrate story | no story of `runs[0].final_status` has card id `integrate`; no story of `runs[0].reads.status`'s data has title `Integrate` |
| no resolve phase | no phase of any subtask in `runs[0].final_status` is named `resolve` |
| contained | a1's and b1's branches are in `m3-integrate`'s `contains` |
| merge | `observed.merge_in_progress` is false |
| base | `main` unmoved; root worktree on `main`; `remotes` and `remote_refs` empty |
| order | `lane_order_failures`; `properties_failures` |

### B4. `integrate_conflict_resolved` (*integrate* l. 248-293)

Setup: seed `shared.txt` = `"the line both stories rewrite\n"`. Edits: A writes `shared.txt` =
`"story A rewrote this line\n"`, B writes `"story B rewrote this line\n"`. Command: `milestone_args(sandbox,
cards["milestone"])`. Blockers for the properties: `{"integrate": [cards["A"], cards["B"]]}`, so
`stories_after_blockers` keeps, as a property, that the synthetic `integrate` story starts only after both lanes end
(the lane form places its events after A's and B's lanes by first appearance, which alone would not show this order).
The literal id `integrate` is not a uuid and survives masking.

`observed` holds `launches`, `properties`, `remotes`, `remote_refs`, `merge_in_progress`, and:
`shared` = `{"worktree": <shared.txt read from the integration worktree>, "branch": <git show m3-integrate:shared.txt>}`;
`worktree_status` = `git status --porcelain` of the integration worktree.

| Clause | Passes when |
|---|---|
| run | `commands[0]` exit 0, envelope ok, `data.done` true, no `escalated` key |
| integrated | `data.integrated` equals `{"branch": "m3-integrate", "worktree": <the integration worktree>, "merged": [A, B], "resolved": [B]}` |
| shared | both values of `observed.shared` equal `"story A rewrote this line\nstory B rewrote this line\n"` (A's side first, as A merged first; no conflict markers) |
| clean worktree | `observed.merge_in_progress` false and `observed.worktree_status` empty |
| contained | a1's and b1's branches are in `m3-integrate`'s `contains` |
| one resolve | across all cards of `observed.launches[0]`, exactly one entry has phase `resolve`, and its `cwd` is the integration worktree (`worktree_of(git.after, "m3-integrate")`) |
| run status | `runs[0].final_status.run` is `done` |
| integrate story | exactly one story of `runs[0].final_status` has card id `integrate`, with status `done`; its title in `runs[0].reads.status` is `Integrate`; it has exactly one subtask, whose card id is B, whose phase names are `[resolve, verify]`, each `done` |
| base | as in B3 |
| order | `lane_order_failures`; `properties_failures` |

The resolve launch is grouped by `launches_by_card` under the name of the card whose id names its result folder; the
check does not depend on which name that is, only on there being one resolve launch in the run, in the integration
worktree.

### B5. `integrate_red_suite` (*integrate* l. 296-342)

Setup: seed `calc.py` = `CALC_SOURCE`, `test_calc.py` = `TEST_CALC_SOURCE`, `check.py` = `CHECK_SOURCE`; then
`observed.base_suite = suite(env, root)`, and when its `exit_code` is not 0 the scenario raises `RecordingError` naming
it before running `am` (*integrate* l. 307: the base is green). Edits: A writes `calc.py` = `RENAMED_CALC_SOURCE` and
`test_calc.py` = `RENAMED_TEST_SOURCE`; B writes `test_calc_extra.py` = `EXTRA_TEST_SOURCE`. Command:
`milestone_args(sandbox, cards["milestone"], verify=(CHECK_COMMAND,))`.

After the run, `observed.suites` = `{"a1": suite(<a1's worktree>), "b1": suite(<b1's worktree>), "integrate":
suite(<integration worktree>)}`, each worktree found by `worktree_of(git.after, <branch>)`; a worktree that is gone
raises `RecordingError` naming it. Plus `launches`, `properties`, `remotes`, `remote_refs`, `merge_in_progress`.

| Clause | Passes when |
|---|---|
| run | `commands[0]` exit 1 (`am`'s escalated exit), envelope ok |
| escalation | `data.escalated` true, `data.phase` `integrate`, `data.story` null, `data.files` `[]`, no `integrated` key |
| detail | `data.detail` contains `check.py` and `test_calc_extra.py` |
| merge | `observed.merge_in_progress` false |
| contained | a1's and b1's branches are in `m3-integrate`'s `contains` |
| base suite | `observed.base_suite.exit_code` 0 |
| green alone | `observed.suites.a1.exit_code` and `observed.suites.b1.exit_code` are 0 |
| red together | `observed.suites.integrate.exit_code` is not 0 and its `stderr` contains `test_calc_extra.py` |
| no resolve | no launch of any card has phase `resolve` |
| run status | `runs[0].final_status.run` is `escalated` |
| base | as in B3 |
| order | `lane_order_failures`; `properties_failures` |

`data.detail` and the suites' last lines may hold sandbox paths; the `tmp` mask replaces them. If the two passes
still differ (for example in a Python version string), the difference is reported, and the fix is a narrower read
(keep a different line), never a wider mask.

### B6. `TEST_MAP.md`, `NOT_RECORDED.md`

`TEST_MAP.md` gains a section `## tests/e2e/test_integrate.py` with the shared header, three rows in file order, each
matching `MAP_ROW`:

| `am` test | Scenario | Proof names |
|---|---|---|
| `test_stories_that_touch_different_files_integrate_with_no_resolver` | `integrate_clean` | B3's clauses; `am status` (`final_status`, the status read's titles) stands in for `_load_run`; the stand-in's log (`observed.launches`) for `read_fake_log` |
| `test_a_same_line_conflict_is_resolved_verified_and_left_on_the_integration_branch` | `integrate_conflict_resolved` | B4's clauses; `git.after.contains` for `_is_ancestor`; `am status` for `_load_run`; `stories_after_blockers` keeping the integrate story after both lanes |
| `test_a_clean_merge_that_breaks_the_suite_escalates_at_integrate` | `integrate_red_suite` | B5's clauses; the verify command is `python3 -B check.py`, not `am`'s interpreter path, so no machine path reaches the recording |

Every row says the case is in the lane form. `NOT_RECORDED.md` and `UNRECORDED` do not change. If, while recording,
a case cannot be made to pass against `am`, its row becomes `not recorded`, it gets a `NOT_RECORDED.md` entry with the
reason and an `UNRECORDED` key, and its scenario stays out of `SCENARIOS`; say so in the commit message.

### B7. Registry

`recorder.SCENARIOS` and `recorder.CHECKS` spread `integrate.SCENARIOS` and `integrate.CHECKS` after
`board_comments`'. The record command for this card:

```
UNLIT_PIN_AM=/home/mtts/Code/agent-manager-pin uv run python -m tests.scenario.recorder integrate_clean integrate_conflict_resolved integrate_red_suite
```

It records each case twice and writes the recording only when the two masked passes are identical.

### B8. Errors

Nothing new: a scenario that departs from its check, a missing worktree, a red base or a suite probe that cannot run
raises `drive.RecordingError`; `sandbox.SandboxError` and `masking.MaskError` keep their meaning. `UNLIT_PIN_AM` missing fails
recording with the recorder's existing message, never a skip.

## Tests

All new and changed tests are in the **scenario tier** (`tests/scenario/`), because `xarch where` places every file
there in that tier and they check the scenario harness and its committed recordings; none of them runs `am`, so
`uv run pytest tests/scenario -q` passes without `am` and without skips.

`test_drive.py` (scenario tier, a pure helper of the harness):
- `milestone_args` without `verify` gives today's argv exactly (one `--verify`, `VERIFY`), options after it.
- `milestone_args(..., verify=("x", "y"))` carries `--verify x --verify y` in place of `--verify VERIFY`, options after.
- `milestone_args(..., verify=())` raises `RecordingError`.

`test_integrate.py` (scenario tier: checks the family's checks and helpers on hand-built values, as
`test_milestone_resume.py` does):
- For each case, a hand-built passing value (cards as fake uuids, a `/tmp/unlit-integrate-...` root, worktrees under
  it, shas, the lane-form `observed.order`) passes its check raw and after `masking.mask`.
- One parametrized row per check clause of each case (B3-B5 tables), each with an `id`, breaking exactly that clause
  and asserting the failure names it (by its message prefix). Every clause is broken by some row, including each side
  of a two-sided clause (for example `remotes` and `remote_refs`; `a1` and `b1` green alone; `worktree` and `branch` of
  `shared`).
- `seed` on a temp git repository commits the files on `main` and returns the new tip (scenario tier may touch real
  git in `tmp_path`).
- `write_edits` writes the marker keyed by the planned branches of a1 and b1 with the given files.
- `suite` returns exit 0 and `check.py: 1 passed` as `stdout` for `CHECK_SOURCE` with `CALC_SOURCE` and
  `TEST_CALC_SOURCE` in a temp folder, and a non-zero exit with `test_calc_extra.py` in `stderr` once
  `RENAMED_CALC_SOURCE` and `EXTRA_TEST_SOURCE` are written there.
- `merge_in_progress` is false in a fresh temp repository and true while a conflicting `git merge` is stopped.
- `CASES` names are exactly the three, in order; `SCENARIOS` and `CHECKS` have the same keys.

`test_recorder.py` (scenario tier, the registry):
- `test_every_scenario_is_registered_in_order_with_its_check` lists `integrate.CASES` last.

`test_recordings.py` (scenario tier, the committed recordings):
- The existing parametrized tests pick up the three recordings: well formed, canonical, no raw varying value,
  registered, passing their check.
- `AM_TESTS` gains *integrate*'s three names, so the map's section is checked row by row.
- `LANE_RECORDINGS` gains the three names, so each holds `observed.order == "lanes"`, no `<time:` placeholder, and
  only true properties.

## README

`tests/scenario/README.md`:
- the module list names `integrate.py`;
- the Families table gains a row: `integrate.py`: `am`'s two-story board, A (a1) and B (b1) independent, with files
  seeded on `main` and the implement-edits marker; cases `integrate_clean`, `integrate_conflict_resolved`,
  `integrate_red_suite`; `observed`: `launches`, `properties`, `files`, `shared`, `worktree_status`,
  `merge_in_progress`, `base_suite`, `suites`, `remotes`, `remote_refs`;
- "Order between processes": the three integrate cases are in the lane form, two lanes at once under the default four
  slots; the merge order A then B is fixed by `am` and kept in `integrated.merged` and the graph-ordered log; in the
  conflict case `stories_after_blockers` is given the synthetic `integrate` story as blocked by A and B;
- "The test map": card 03.0.2.4 added `test_integrate.py`;
- one sentence that the red case's verify command is `python3 -B check.py` and why (no machine path in a recording).

## Out of scope

- `test_real_harness_integrate.py` and every `test_real_harness*.py` (paid agent; design l. 210; card).
- The resolver's refusal mode (`FAKE_CLAUDE_RESOLVER=refuse`): no test of *integrate* uses it.
- `am logs` reads for the resolver (`logs=False`, as the milestone families).
- Any other `am` test file: later sibling cards of story S2 re-express them.
- Seam recordings of the steps or the launcher (design l. 193-199), replay against `unlit`, and any engine code under
  `unlit/`.
- Changes to the stand-in, the lane form, the masks, the recording format or any existing recording.

## Verification before finishing

- `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`: all clean.
- `uv run pytest tests/scenario -q`: passes without `am`, no skips.
- The record command of B7, which writes the three recordings after two identical passes; then
  `uv run pytest tests/scenario -q` again.
- The commit message says what was recorded: `integrate_clean`, `integrate_conflict_resolved`, `integrate_red_suite`,
  against `am` at `74cc2a0`.

## Notes for the planner

- Tasks: (1) `milestone_args(verify=...)` with its `test_drive.py` rows; (2) `integrate.py` helpers, sources and the
  three checks with `test_integrate.py` (all runnable without `am`); (3) the three scenarios, the registry, the map,
  `test_recordings.py`, the README, and recording. A reviewer could reject (1) alone; (2) and (3) split where the
  `am`-free part ends.
- Follow `milestone_run.py` / `parallel_milestone.py` for the module's shape: module docstring naming the `am` file,
  `MilestoneCase` rows (`name`, `runs`, `leaves`, `scenario`, `check`), `SCENARIOS` and `CHECKS` dicts.
- Reuse, do not copy: `build_two_story_board`, `TWO_STORY_SLUGS`, `TWO_STORY_ORDER`, `planned_branch`, `sides`,
  `recorded_runs`, `run_properties`, `checked`, `run_id_of`, `contained`, `main_unmoved`, `worktree_of`,
  `lane_order_failures`, `properties_failures` from `milestone_run.py`; `INTEGRATION_BRANCH` from `story_run.py`;
  `IMPLEMENT_EDITS_MARKER` from `fake_claude.py`.
- Each clause's failure message starts with a stable prefix (`run:`, `integrated:`, `files:`, ...), as the other
  families do, so `test_integrate.py` rows can match on it.
- If a recording differs between passes, find the one value that varies and read it more narrowly; do not widen a
  mask. If `am` behaves differently from *integrate*'s assertions, stop and list the case (B6) rather than bend the
  check.

---

# 03.0.2.4 Integrate, recorded: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Record the three `integrate_*` scenarios (`integrate_clean`, `integrate_conflict_resolved`, `integrate_red_suite`) against the pinned `am`, and map the three tests of `am`'s `tests/e2e/test_integrate.py` in `tests/scenario/TEST_MAP.md`.

**Architecture:** `drive.milestone_args` gains a keyword-only `verify` list so the red case can run its own suite. A new family module `tests/scenario/integrate.py` holds the sources copied from `am`'s test, the seeding, the implement-edits marker writer, two probes (`suite`, `merge_in_progress`), one check per case, the three scenarios and the case table. Every case runs one `am run --milestone` on the two-story board under the default four slots and is recorded in the lane form. The family is registered after `board_comments` in `recorder.py`. Recordings are written only by the record command.

**Tech Stack:** Python 3.13, pytest, the standard library; `git`, `brd`, `uv` and `python3` on `PATH`; the pinned `am` at `/home/mtts/Code/agent-manager-pin` (`74cc2a0`), run only as `uv run --project <pin> am ...`.

**Spec:** `docs/superpowers/specs/03-0-2-4-scenario-83c4dbcb.md` (prepended above). Before you start, read `tests/scenario/README.md`, `tests/scenario/milestone_run.py` and `tests/scenario/parallel_milestone.py`. This plan reuses their helpers by name.

## Global Constraints

- No engine code: nothing under `unlit/`. Nothing imports `agent_manager` or `unlit`. `am` runs only as `uv run --project <UNLIT_PIN_AM> am ...`. The pin is never edited.
- Everything new lives under `tests/scenario/`. `fake_claude.py`, `lanes.py`, `masking.py`, `recording.py`, `sandbox.py`, `milestone_run.py`, every existing recording, `pyproject.toml`, the profile, the guards and CI do not change.
- `uv run pytest tests/scenario -q` passes without `am` and without `UNLIT_PIN_AM`, with no skips and no xfails.
- Run `uv run xarch where tests/scenario/<file>` before you create each new file. It must say kind `support` (or `test` for `test_*.py`), scenario tier, and `test code: from tests/scenario/ only`.
- No `#` comments in code. Docstrings say the contract only. Line length is 140 (`ruff.toml`). Imports are absolute (`from tests.scenario...`). Pytest tables follow `ruff.toml`: names as one `"a, b"` string, rows as a list.
- When `ruff check` reports `E501`, wrap the line without changing what it does. When it reports `I001`, run `uv run ruff check --fix tests/scenario`.
- Masks are named and narrow. A recording never hides a difference behind a placeholder, and no existing mask is widened.
- A scenario is recorded only if it passes against `am`. When one cannot pass, its map row becomes `not recorded`, it gets an entry in `NOT_RECORDED.md` under the scenario's name and an `UNRECORDED` key, it stays out of `SCENARIOS`, and the commit says why. Its check is never weakened.
- Never run `pkill`, `killall`, or `kill` with a pattern. Signal only a pid you started and recorded yourself.
- The red case's verify command is exactly `python3 -B check.py`. The other cases use `drive.VERIFY` (`git rev-parse --verify HEAD`). No case passes `--max-concurrent`.
- Record with: `UNLIT_PIN_AM=/home/mtts/Code/agent-manager-pin uv run python -m tests.scenario.recorder integrate_clean integrate_conflict_resolved integrate_red_suite`. It must exit 0.
- The gates before every commit are `uv run pytest tests/scenario -q`, `uv run pytest -q`, `uv run ruff check` and `uv run xarch check --strict` (no new `enforcement` finding).

## Deviations from the spec's wording, decided here

- `milestone_args` also refuses a bare string as `verify`: `verify="python3 -B check.py"` would otherwise iterate it character by character. The error is `RecordingError("milestone_args takes a sequence of verify commands, not one string")`.
- `write_edits` returns `None`, as the spec gives it. The test reads the marker from `<root>/.git/fake-claude-implement-edits`.
- The `suite` probe looks up `python3` on the env's `PATH` with `shutil.which`. When none is found it raises `RecordingError("python3 must be on PATH to run check.py")`. An `OSError` while starting it is also turned into a `RecordingError`.
- Each check also prefixes the reused `contained` and `main_unmoved` messages with its own clause (`contained: ...`, `base: ...`), so a row of `test_integrate.py` matches on its clause.
- B3's "no integrate story" clause has the prefix `integrate story:`, and B3's "no resolve phase" clause has `resolve phase:`. B5's "no resolve" clause has `no resolve:`, and B4's "clean worktree" clause has `clean worktree:`.
- Task 2 ships the helpers and the three checks, with their tests, but not `CASES`. `CASES`, `SCENARIOS` and `CHECKS` need the scenario functions, so they arrive in Task 3, with the registry.

## Review Focus

1. **The merge probe in a linked worktree.** The integration worktree is a linked worktree, where `MERGE_HEAD` lives under `<root>/.git/worktrees/<name>/`, not under `<worktree>/.git`. Expected: `merge_in_progress` is true there while a conflicting merge is stopped, and false in the root at the same time. Pinned in Task 2 (`test_merge_in_progress_reads_a_linked_worktree_s_own_merge`).
2. **`suite` in a folder with no `check.py`** (a worktree `am` left without the seeded files). Expected: a non-zero `exit_code` and no exception, so the check, not the probe, rejects it. Pinned in Task 2 (`test_suite_without_check_py_is_a_non_zero_result`).
3. **`suite` with no `python3` on `PATH`.** Expected: `RecordingError` naming `python3`, never a bare `FileNotFoundError` or a skip. Pinned in Task 2 (`test_suite_without_python3_raises`).
4. **`milestone_args(..., verify="python3 -B check.py")`** (a string, not a tuple). Expected: `RecordingError`, not twenty `--verify` flags of one character each. Pinned in Task 1 (`test_milestone_args_refuse_a_verify_that_is_not_a_list_of_commands`).
5. **The red suite probe writing bytecode into a worktree** (`__pycache__`). This would turn the next `git status` dirty and change a recording. Expected: running `suite` leaves no `__pycache__` in the folder, because `-B` and `check.py`'s `sys.dont_write_bytecode` cover the imports. Pinned in Task 2 (`test_suite_reads_check_py_green_then_red`, last assert).

---

### Task 1: `drive.milestone_args` takes the verify list

**Files:**
- Modify: `tests/scenario/drive.py` (the function `milestone_args`, near the end of the `Holds` class)
- Test: `tests/scenario/test_drive.py` (after `test_milestone_args_are_the_conftest_s`, the last test of the file)

**Interfaces:**
- Consumes: `drive.VERIFY`, `drive.MILESTONE_PREFIX`, `drive.RecordingError`, `sandbox.Sandbox` (all existing).
- Produces: `milestone_args(sandbox: Sandbox, milestone: str, *options: str, verify: Sequence[str] = (VERIFY,)) -> tuple[str, ...]`. Task 3 calls `milestone_args(sandbox, cards["milestone"], verify=(CHECK_COMMAND,))`.

- [ ] **Step 1: Write the failing tests**

Append to `tests/scenario/test_drive.py`. It already imports `pytest`, `RecordingError`, `milestone_args` and `build_sandbox`:

```python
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
```

- [ ] **Step 2: Run them to verify they fail**

Run: `uv run pytest tests/scenario/test_drive.py -q -k milestone_args`
Expected: the first test and `test_milestone_args_are_the_conftest_s` pass. The other three fail with `TypeError: milestone_args() got an unexpected keyword argument 'verify'`.

- [ ] **Step 3: Write the implementation**

In `tests/scenario/drive.py`, replace the whole `milestone_args` function with:

```python
def milestone_args(sandbox: Sandbox, milestone: str, *options: str, verify: Sequence[str] = (VERIFY,)) -> tuple[str, ...]:
    """`am run --milestone` as `am`'s conftest runs it (`run_milestone_cli`): one `--verify` per command of `verify`, in
    order, followed by `options`.

    An empty `verify`, or a bare string, raises `RecordingError`.
    """
    if isinstance(verify, str):
        raise RecordingError("milestone_args takes a sequence of verify commands, not one string")
    if not verify:
        raise RecordingError("milestone_args needs at least one verify command")
    checks = [part for command in verify for part in ("--verify", command)]
    return (
        "run", "--milestone", milestone, "--repo-dir", str(sandbox.root), "--base-branch", "main",
        "--branch-prefix", MILESTONE_PREFIX, *checks, *options,
    )
```

`Sequence` is already imported from `collections.abc` in `drive.py`, and `RecordingError` is defined above this function in the same module.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/scenario/test_drive.py -q -k milestone_args`
Expected: 5 passed.

Run: `uv run pytest tests/scenario -q`
Expected: everything passes. No recording changes, because every existing caller passes no `verify`.

- [ ] **Step 5: Run the gates**

Run: `uv run ruff check && uv run xarch check --strict && uv run pytest -q`
Expected: all clean.

- [ ] **Step 6: Commit**

```bash
git add tests/scenario/drive.py tests/scenario/test_drive.py
git commit -m "test: milestone_args takes the verify commands a run is given"
```

---

### Task 2: `integrate.py`: sources, helpers, probes and the three checks

**Files:**
- Create: `tests/scenario/integrate.py`
- Create: `tests/scenario/test_integrate.py`

Run `uv run xarch where tests/scenario/integrate.py` and `uv run xarch where tests/scenario/test_integrate.py` first. Expect `support, scenario tier` and `test, scenario tier`, each with `test code: from tests/scenario/ only`.

**Interfaces:**
- Consumes (existing):
  - `drive.AM_TIMEOUT`, `drive.RecordingError`, `drive.answered_ok(entry) -> bool`, `drive.data_of(entry) -> dict`, `drive.printed(entry) -> str`
  - `fake_claude.IMPLEMENT_EDITS_MARKER` (`"fake-claude-implement-edits"`)
  - `milestone_run.TWO_STORY_SLUGS`, `milestone_run.planned_branch(cards, slugs, name) -> str`, `milestone_run.contained(value, pairs) -> list[str]`, `milestone_run.main_unmoved(value) -> list[str]`, `milestone_run.worktree_of(state, branch) -> str | None`, `milestone_run.lane_order_failures(value) -> list[str]`, `milestone_run.properties_failures(value, extra=()) -> list[str]`
  - `sandbox.Sandbox`, `sandbox.git(env, cwd, *args) -> str`
  - `story_run.INTEGRATION_BRANCH` (`"m3-integrate"`)
- Produces (Task 3 relies on these names):
  - Constants: `SHARED`, `BASE_LINE`, `A_LINE`, `B_LINE`, `BOTH_LINES`, `CALC_SOURCE`, `TEST_CALC_SOURCE`, `RENAMED_CALC_SOURCE`, `RENAMED_TEST_SOURCE`, `EXTRA_TEST_SOURCE`, `CHECK_SOURCE`, `CHECK_FILE`, `EXTRA_TEST_FILE`, `CHECK_COMMAND`, `SEED_SUBJECT`, `STORY_SUBTASKS`, `INTEGRATE_STORY`, `INTEGRATE_TITLE`, `RESOLVE_PHASE`, `CLEAN_FILES`, `CLEAN_EDITS`, `CONFLICT_EDITS`, `RED_SEED`, `RED_EDITS`
  - `seed(sandbox: Sandbox, files: Mapping[str, str]) -> str`
  - `write_edits(sandbox: Sandbox, cards: Mapping[str, str], edits: Mapping[str, Mapping[str, str]]) -> None`
  - `suite(env: Mapping[str, str], cwd: Path) -> dict` returning `{"exit_code": int, "stdout": str, "stderr": str}`
  - `merge_in_progress(env: Mapping[str, str], worktree: Path) -> bool`
  - `base_untouched(value: dict) -> list[str]`
  - `integrate_clean_failures(value: dict) -> list[str]`, `integrate_conflict_resolved_failures(value: dict) -> list[str]`, `integrate_red_suite_failures(value: dict) -> list[str]`

- [ ] **Step 1: Write the failing tests**

Create `tests/scenario/test_integrate.py`:

```python
"""The `integrate_*` family without `am`: each check passes a hand-built passing value, raw and masked, and names each
broken part of it; the seeding, the implement-edits marker, the suite probe and the merge probe on real temporary
folders."""

import json
import os
from pathlib import Path

import pytest

from tests.scenario.drive import RecordingError
from tests.scenario.fake_claude import IMPLEMENT_EDITS_MARKER
from tests.scenario.integrate import (
    A_LINE,
    B_LINE,
    BASE_LINE,
    BOTH_LINES,
    CALC_SOURCE,
    CHECK_SOURCE,
    EXTRA_TEST_SOURCE,
    RENAMED_CALC_SOURCE,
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
```

Notes for this step:
- The cards of `_cards()` are `01ffffff-...` (milestone), `02ffffff-...` (A), `03ffffff-...` (B), `04ffffff-...` (a1), `05ffffff-...` (b1). That is why the marker's keys end in `04ffffff` and `05ffffff`.
- The `sandbox` fixture comes from `tests/scenario/conftest.py`. It needs `git` and `brd` on `PATH`, as every scenario-tier test already does. The autouse `isolated_git_config` fixture gives `os.environ` a git identity, so the `_repo` commits work.
- `"two integrate stories fail"` appends a shallow copy of the integrate story. The check must report one failure for it (the count), not one per story.

- [ ] **Step 2: Run them to verify they fail**

Run: `uv run pytest tests/scenario/test_integrate.py -q`
Expected: a collection error, `ModuleNotFoundError: No module named 'tests.scenario.integrate'`.

- [ ] **Step 3: Write the implementation**

Create `tests/scenario/integrate.py`. `CHECK_SOURCE` and the five Python sources are copied byte for byte from the pin's `tests/e2e/test_integrate.py` l. 35-98. After you paste them, compare with `diff <(sed -n 35,98p /home/mtts/Code/agent-manager-pin/tests/e2e/test_integrate.py) <(...)` by eye, or with the snippet in Step 4.

```python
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
from collections.abc import Mapping
from pathlib import Path

from tests.scenario.drive import AM_TIMEOUT, RecordingError, answered_ok, data_of, printed
from tests.scenario.fake_claude import IMPLEMENT_EDITS_MARKER
from tests.scenario.milestone_run import (
    TWO_STORY_SLUGS,
    contained,
    lane_order_failures,
    main_unmoved,
    planned_branch,
    properties_failures,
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
```

Check every row of Step 1 against this code by hand before running. Each row must produce exactly one failure:
- "a run that exits 1 fails" (clean): `_run_done` fails, and nothing else reads the exit code.
- "an integrated key fails" (red): only `escalation` reads `"integrated" in data`.
- "a root worktree off main fails" sets the root's branch to `None`. `worktree_of(..., "m3-integrate")` still finds the integration worktree, so only `base:` fails.
- "no launch at all fails" (clean) empties `launches[0]`. Then `_resolves` is empty too, and only `launches:` fails.

- [ ] **Step 4: Run the tests to verify they pass, and that the sources are byte for byte**

Run: `uv run pytest tests/scenario/test_integrate.py -q`
Expected: all pass (6 passing-value rows, 76 failure rows (8 shared rows for each of the three cases, plus 14, 20 and 18 of their own), and 8 helper tests).

Run this to compare the copied sources with the pin's:

```bash
uv run python - <<'EOF'
import ast
from pathlib import Path
from tests.scenario import integrate
tree = ast.parse(Path("/home/mtts/Code/agent-manager-pin/tests/e2e/test_integrate.py").read_text(encoding="utf-8"))
pin = {node.targets[0].id: ast.literal_eval(node.value) for node in tree.body if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name) and node.targets[0].id.endswith("_SOURCE")}
for name, text in pin.items():
    assert getattr(integrate, name) == text, name
for name in ("SHARED", "BASE_LINE", "A_LINE", "B_LINE"):
    node = next(node for node in tree.body if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", None) == name)
    assert getattr(integrate, name) == ast.literal_eval(node.value), name
print("same:", sorted(pin))
EOF
```
Expected: `same: ['CALC_SOURCE', 'CHECK_SOURCE', 'EXTRA_TEST_SOURCE', 'RENAMED_CALC_SOURCE', 'RENAMED_TEST_SOURCE', 'TEST_CALC_SOURCE']`. This only reads the pin's file. It never imports `am`.

Run: `uv run pytest tests/scenario -q`
Expected: all pass.

- [ ] **Step 5: Run the gates**

Run: `uv run ruff check && uv run xarch check --strict && uv run pytest -q`
Expected: all clean. `--strict` must not report `integrate.py` as a file no test reaches, because `test_integrate.py` imports it. If it reports a `weak` finding for a helper that only forwards, fold that helper into its caller.

- [ ] **Step 6: Commit**

```bash
git add tests/scenario/integrate.py tests/scenario/test_integrate.py
git commit -m "test: the integrate family's sources, probes and checks, without am"
```

---

### Task 3: The three scenarios, the registry, the recordings, the map and the README

**Files:**
- Modify: `tests/scenario/integrate.py` (imports; scenario functions and the case table at the end)
- Modify: `tests/scenario/test_integrate.py` (one registry test at the end)
- Modify: `tests/scenario/recorder.py` (import and the two registries)
- Modify: `tests/scenario/test_recorder.py` (`test_every_scenario_is_registered_in_order_with_its_check` and its import)
- Modify: `tests/scenario/test_recordings.py` (`AM_TESTS`, its docstring, `LANE_RECORDINGS`)
- Modify: `tests/scenario/TEST_MAP.md` (a new section at the end)
- Modify: `tests/scenario/README.md` (module list, Families, Order between processes, The test map)
- Create (by the record command only): `tests/scenario/recordings/integrate_clean.json`, `integrate_conflict_resolved.json`, `integrate_red_suite.json`

**Interfaces:**
- Consumes: everything Task 2 produces, `drive.milestone_args(..., verify=...)` from Task 1, and these existing names: `drive.Pin`, `drive.board_state`, `drive.git_state`, `drive.launches_by_card`, `drive.run_am`; `lanes.lane_form`; `milestone_run.MilestoneCase`, `milestone_run.TWO_STORY_ORDER`, `milestone_run.build_two_story_board`, `milestone_run.checked`, `milestone_run.recorded_runs`, `milestone_run.run_id_of`, `milestone_run.run_properties`, `milestone_run.sides`.
- Produces: `integrate_clean(sandbox: Sandbox, pin: Pin) -> dict`, `integrate_conflict_resolved(sandbox: Sandbox, pin: Pin) -> dict`, `integrate_red_suite(sandbox: Sandbox, pin: Pin) -> dict`, and `CASES: tuple[MilestoneCase, ...]`, `SCENARIOS: dict[str, Callable]`, `CHECKS: dict[str, Callable]`, registered in `recorder.SCENARIOS` / `recorder.CHECKS` after `board_comments`.

- [ ] **Step 1: Write the failing registry tests**

Append to `tests/scenario/test_integrate.py`, and add `from tests.scenario import recorder` and `CASES, CHECKS, SCENARIOS` to the imports (keep them sorted; `uv run ruff check --fix tests/scenario` sorts them):

```python
def test_the_cases_are_registered_in_order_with_their_checks():
    names = [case.name for case in CASES]

    assert names == ["integrate_clean", "integrate_conflict_resolved", "integrate_red_suite"]
    assert list(SCENARIOS) == names
    assert list(CHECKS) == names
    assert [CHECKS[name] for name in names] == [FAILURES[name] for name in names]
    assert [name for name in names if recorder.SCENARIOS.get(name) is not SCENARIOS[name]] == []
    assert [name for name in names if recorder.CHECKS.get(name) is not CHECKS[name]] == []
```

In `tests/scenario/test_recorder.py`, add `integrate` to the `from tests.scenario import (...)` block, in alphabetical order after `feed_contract`. Then add `integrate.CASES,` as the last item of `families` in `test_every_scenario_is_registered_in_order_with_its_check`:

```python
    families = [
        production_wiring.CASES,
        story_run.CASES,
        feed_contract.CASES,
        milestone_run.CASES,
        milestone_resume.CASES,
        parallel_milestone.CASES,
        board_run.CASES,
        board_comments.CASES,
        integrate.CASES,
    ]
```

- [ ] **Step 2: Run them to verify they fail**

Run: `uv run pytest tests/scenario/test_integrate.py tests/scenario/test_recorder.py -q`
Expected: a collection error, `ImportError: cannot import name 'CASES' from 'tests.scenario.integrate'`. `test_recorder.py` fails with `AttributeError: module 'tests.scenario.integrate' has no attribute 'CASES'`.

- [ ] **Step 3: Write the scenarios and the case table**

In `tests/scenario/integrate.py`, replace the import block with:

```python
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
```

Then append to the end of `tests/scenario/integrate.py`:

```python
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
```

In `tests/scenario/recorder.py`, add `integrate,` to the `from tests.scenario import (...)` block after `feed_contract,`. Then add one line at the end of each registry:

```python
SCENARIOS: dict[str, Callable[[Sandbox, Pin], dict]] = {
    "one_card_run": one_card_run,
    **production_wiring.SCENARIOS,
    **story_run.SCENARIOS,
    **feed_contract.SCENARIOS,
    **milestone_run.SCENARIOS,
    **milestone_resume.SCENARIOS,
    **parallel_milestone.SCENARIOS,
    **board_run.SCENARIOS,
    **board_comments.SCENARIOS,
    **integrate.SCENARIOS,
}
```

```python
CHECKS: dict[str, Callable[[dict], list[str]]] = {
    "one_card_run": one_card_run_failures,
    **production_wiring.CHECKS,
    **story_run.CHECKS,
    **feed_contract.CHECKS,
    **milestone_run.CHECKS,
    **milestone_resume.CHECKS,
    **parallel_milestone.CHECKS,
    **board_run.CHECKS,
    **board_comments.CHECKS,
    **integrate.CHECKS,
}
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/scenario -q`
Expected: all pass. The registry tests pass, and no recording exists yet for the new names, which is allowed.

Run: `uv run ruff check && uv run xarch check --strict`
Expected: clean.

- [ ] **Step 5: Record the three scenarios against the pin**

Run (it takes several minutes; each case runs a whole milestone twice):

```bash
UNLIT_PIN_AM=/home/mtts/Code/agent-manager-pin timeout 3000 uv run python -m tests.scenario.recorder integrate_clean integrate_conflict_resolved integrate_red_suite
```

Expected: exit 0, and three lines `recorded integrate_clean -> .../recordings/integrate_clean.json` (and the other two).

While writing this plan, each of the three scenarios, exactly as written here, was run once against the pin and passed its check. The red case's `data.detail` read `the integrated branch failed its final verification in <tmp>/...: verification failed: python3 -B check.py — exit 1 — check.py: FAILED test_calc_extra.py (ImportError)`. Only the recorder's two-pass identity was not tried.

If a case fails, read its `<name>: <reason>` line and act by the kind of reason:
- **`the two passes differ`**: find the one value in the diff that varies. If it is an order between the two lanes that the lane form missed, it is a real gap: stop and report it. If it is a value in `data.detail` or a suite's last line (for example a Python version string), read that probe more narrowly (keep a different line), never widen a mask. Say what you changed in the commit.
- **A check clause fails** (for example `one resolve: ... expected one in ...` because the stand-in logged a different spelling of the same path): first confirm with a one-off print of the raw value in a scratch copy, then decide. If `am` truly behaves differently from *integrate*'s assertion, do not bend the check. Leave the case unrecorded (B6): drop it from `CASES`, give its map row `not recorded`, add a `NOT_RECORDED.md` entry `## <name>` with the reason, and add an `UNRECORDED` key in `test_recordings.py`. Say so in the commit.
- **`no worktree is on m3-integrate after ...`**: the run did not integrate. Read the printed envelope. It names why `am` stopped.

Never kill a stuck recorder by pattern. Let `timeout` end it.

- [ ] **Step 6: Check the recordings without `am`**

Run: `uv run pytest tests/scenario/test_recordings.py -q`
Expected: the parametrized tests pick up the three files and pass, except `test_every_scenario_the_map_names_is_recorded_and_every_recording_is_mapped`. It fails with the three names in `recorded - named`, because the map has no rows for them yet. Steps 7-8 fix that.

Look at one recording's top: `observed.order` is `"lanes"`, and no `/tmp/` or raw uuid appears. The test file checks both.

- [ ] **Step 7: Add the map section**

Append to `tests/scenario/TEST_MAP.md` (after the `test_board_comments.py` section, with one blank line before it):

```markdown
## tests/e2e/test_integrate.py

| `am` test | Scenario | What in its recording proves it |
|---|---|---|
| `test_stories_that_touch_different_files_integrate_with_no_resolver` | `integrate_clean` | In the lane form, two lanes at once under the default four slots. `commands[0]` exits 0, done, not escalated, with `data.integrated` `{"branch": "m3-integrate", "worktree": <the integration worktree>, "merged": [A, B], "resolved": []}`; `observed.files` holds `a.txt` and `b.txt` as each story wrote them on `m3-integrate`; `observed.launches` (the stand-in's log, for `read_fake_log`) is non-empty with no `resolve` launch; `am status` stands in for `_load_run`: `runs[0].final_status.run` is `done`, no story has card id `integrate`, no story of the status read is titled `Integrate`, and no phase is named `resolve`; a1's and b1's branches are in `git.after.contains["m3-integrate"]`; `observed.merge_in_progress` false; `main` unmoved, the root worktree on `main`, `observed.remotes` and `observed.remote_refs` empty; `observed.properties` all true |
| `test_a_same_line_conflict_is_resolved_verified_and_left_on_the_integration_branch` | `integrate_conflict_resolved` | In the lane form. `commands[0]` exits 0, done, with `data.integrated.resolved` [B] and `merged` [A, B]; `observed.shared` holds A's line then B's, with no markers, both in the integration worktree and on `m3-integrate`; `observed.merge_in_progress` false and `observed.worktree_status` empty; `git.after.contains` puts a1's and b1's branches in `m3-integrate`, for `_is_ancestor`; exactly one `resolve` launch in `observed.launches`, its `cwd` the integration worktree; `am status` for `_load_run`: the run `done`, one story with card id `integrate`, titled `Integrate`, `done`, whose one row is B's with phases `resolve` then `verify`, each `done`; the base untouched as above; `stories_after_blockers` is given the `integrate` story as blocked by A and B, so it keeps that the Integrate story starts only after both lanes end |
| `test_a_clean_merge_that_breaks_the_suite_escalates_at_integrate` | `integrate_red_suite` | In the lane form. The verify command is `python3 -B check.py`, not `am`'s `shlex.join([sys.executable, ...])`, so no machine path reaches the recording. `observed.base_suite` exits 0 on the seeded `main`; `commands[0]` exits 1 with `data.escalated` true, `phase` `integrate`, `story` null, `files` [], no `integrated`, and a `detail` naming `check.py` and `test_calc_extra.py`; `observed.merge_in_progress` false; a1's and b1's branches in `m3-integrate`; `observed.suites.a1` and `observed.suites.b1` exit 0 (green alone), `observed.suites.integrate` exits non-zero with `test_calc_extra.py` in its last stderr line; no `resolve` launch; `runs[0].final_status.run` is `escalated`; the base untouched as above |
```

Each row must match `MAP_ROW`: it starts with ``| `test_``, its second column is a backticked scenario name, and it ends with ` |`.

- [ ] **Step 8: Update `test_recordings.py`**

In `tests/scenario/test_recordings.py`, add this as the last entry of `AM_TESTS`, after `"tests/e2e/test_board_comments.py": [...]`:

```python
    "tests/e2e/test_integrate.py": [
        "test_stories_that_touch_different_files_integrate_with_no_resolver",
        "test_a_same_line_conflict_is_resolved_verified_and_left_on_the_integration_branch",
        "test_a_clean_merge_that_breaks_the_suite_escalates_at_integrate",
    ],
```

Change the `AM_TESTS` docstring to:

```python
"""The test functions of the `am` files cards 03.0.2.1 to 03.0.2.4 re-express, by file, in each file's order."""
```

Add the three names at the end of `LANE_RECORDINGS`:

```python
LANE_RECORDINGS = (
    "milestone_parked_continues",
    "resume_killed_milestone",
    "parallel_two_lanes",
    "parallel_relaunch_after_escalation",
    "board_two_independent",
    "board_escalated_blocks_dependent",
    "board_one_slot",
    "integrate_clean",
    "integrate_conflict_resolved",
    "integrate_red_suite",
)
```

`UNRECORDED` does not change, unless Step 5 left a case unrecorded.

Run: `uv run pytest tests/scenario -q`
Expected: all pass, no skips.

- [ ] **Step 9: Update the README**

In `tests/scenario/README.md`:

1. In the module list, replace the families bullet with:

```markdown
- `production_wiring.py`, `story_run.py`, `feed_contract.py`, `milestone_run.py`, `milestone_resume.py`,
  `parallel_milestone.py`, `board_run.py`, `board_comments.py`, `integrate.py`: the scenario families (see Families).
  `milestone_run.py` also holds what the milestone and board families share; `board_comments.py` also holds the `brd`
  shim (see The brd shim).
```

2. In the Families table, add this row after the `board_comments.py` row:

```markdown
| `integrate.py`: `am`'s two-story board, A (a1) and B (b1) independent, with files seeded on `main` and the implement-edits marker | `integrate_clean`, `integrate_conflict_resolved`, `integrate_red_suite` | `launches`, `properties`, `files` (the clean case's files on `m3-integrate`), `shared` (`shared.txt` in the integration worktree and on the branch), `worktree_status` (the integration worktree's), `merge_in_progress`, `base_suite` (`check.py` on the seeded `main`), `suites` (`check.py` in a1's, b1's and the integration worktree), `remotes`, `remote_refs` |
```

3. Right after the Families table's paragraph that begins `A board case takes well under a minute per pass`, add:

```markdown
The red integrate case verifies with `python3 -B check.py`, not `am`'s own `shlex.join([sys.executable, ...])`: an
interpreter path is a machine path, and it would reach the argv, the run's config and the escalation detail.
```

4. In "Order between processes", after the paragraph that ends `` `parallel_one_lane` runs one lane at a time and is recorded plainly, keeping `a_before_b` (story A ends before story B starts) as its property. ``, add:

```markdown
The three integrate cases are in the lane form too: their two lanes, A and B, run at once under the default four
slots, and no case passes `--max-concurrent`, since that would change what is recorded. The merge order, A then B, is
fixed by `am` and is not touched by the lane form: it is kept in `integrated.merged` and in the graph-ordered log of
`m3-integrate`. In `integrate_conflict_resolved`, `stories_after_blockers` is given the synthetic `integrate` story as
blocked by A and B, so the property keeps that the resolver's story starts only after both lanes end; the lane form
alone, which places its events after A's and B's, would not show it.
```

5. In "The test map", after the sentence `Card 03.0.2.3 added `test_run_board.py` and `test_board_comments.py`.`, add the sentence:

```markdown
Card 03.0.2.4 added `test_integrate.py`.
```

- [ ] **Step 10: Run every gate**

Run: `uv run pytest tests/scenario -q`
Expected: all pass, no skips.

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all clean, with no new `enforcement` finding.

Run: `git status --short`
Expected: only the files of this task's **Files** list, the three new recordings, and (only if Step 5 left a case unrecorded) `NOT_RECORDED.md`. No existing recording changed.

- [ ] **Step 11: Commit**

```bash
git add tests/scenario/integrate.py tests/scenario/test_integrate.py tests/scenario/recorder.py tests/scenario/test_recorder.py \
  tests/scenario/test_recordings.py tests/scenario/TEST_MAP.md tests/scenario/README.md \
  tests/scenario/recordings/integrate_clean.json tests/scenario/recordings/integrate_conflict_resolved.json \
  tests/scenario/recordings/integrate_red_suite.json
git commit -m "test: the integrate family, a clean merge, a resolved conflict and a red suite, recorded

Recorded integrate_clean, integrate_conflict_resolved and integrate_red_suite against am at 74cc2a0, each in the lane
form; the three tests of am's tests/e2e/test_integrate.py are mapped in TEST_MAP.md."
```

If Step 5 left a case unrecorded, add `tests/scenario/NOT_RECORDED.md` to the `git add`, leave that recording out, and replace the message's first paragraph with what was recorded and which case was not, and why.

---

## Self-review against the spec

- **B1** (`milestone_args` with `verify`): Task 1. This covers the default argv unchanged, the order of several commands, and the refusal of an empty list (plus a bare string, see Deviations).
- **B2** (shared setup): the board is `build_two_story_board` (Task 3). `seed` comes before the `before` snapshot (Task 3 scenarios; test in Task 2). `write_edits` is keyed by `planned_branch` of a1/b1 (Task 2). `CHECK_SOURCE` and the five sources are byte for byte, checked by Task 2 Step 4. `CHECK_COMMAND = "python3 -B check.py"` is in Task 2. The `suite` probe (Task 2, tests for green, red, a missing `check.py` and a missing `python3`) never raises on a non-zero exit. `merge_in_progress` uses `--git-path` (Task 2, tests in a fresh repo, during a conflict, and in a linked worktree). Base untouched is `base_untouched` (Task 2). Running is one `am run --milestone` without `--max-concurrent`, read as the milestone families read it (`_body`, Task 3). Order is `lane_form` with `[A, B]`, plus `run_properties`, `lane_order_failures` and `properties_failures` (Tasks 2-3). Each scenario ends in `checked(lane_form(...), ...)`: `_body` returns the lane form, and `checked` wraps it.
- **B3/B4/B5** clause tables: every clause is one prefixed failure in its check (Task 2). Every clause and each side of a two-sided clause is broken by a row of `test_each_case_check_names_each_failure`: remotes and remote_refs; a1 and b1 contained; a1 and b1 green alone; worktree and branch of `shared`; merge and status of `clean worktree`; final_status and status-read title for "no integrate story". The conflict case's blockers are `{"integrate": [A, B]}`.
- **B6** (map): Task 3 Step 7 adds three rows in file order, each saying lane form, plus `AM_TESTS`. The unrecorded path is spelled out in Task 3 Step 5.
- **B7** (registry): Task 3 Step 3. The record command is in Step 5.
- **B8** (errors): only `RecordingError` is raised (missing worktree, red base, a probe that cannot run). `SandboxError` comes from `git`. Nothing is skipped.
- **Tests section**: `test_drive.py` rows (Task 1). `test_integrate.py`: passing values raw and masked, one row per clause, `seed`, `write_edits`, `suite`, `merge_in_progress`, and `CASES`/`SCENARIOS`/`CHECKS` (Tasks 2-3). `test_recorder.py` order (Task 3). `test_recordings.py` `AM_TESTS`, docstring and `LANE_RECORDINGS` (Task 3).
- **README**: module list, Families row, Order between processes, the test map sentence, and the verify-command sentence (Task 3 Step 9).
- **Verification**: gates in every task. The record command and the commit message naming the three recordings and `74cc2a0` are in Task 3.
- Type consistency: `suite(env, cwd) -> dict`, `merge_in_progress(env, worktree) -> bool`, `seed(sandbox, files) -> str`, `write_edits(sandbox, cards, edits) -> None`, and the `*_failures(value) -> list[str]` signatures are used with the same names in Tasks 2 and 3. `FAILURES` in the test file maps to the same functions `CHECKS` holds.
<!-- task-pipeline: validated -->
