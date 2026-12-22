STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

# 2.2 runs: a resume carries the new bounds — design

## 0. Step limit (read first)

STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and
xarch; the verify step runs the gate.

- In every step of this card (spec, plan, implement, review) never run `uv run pytest -q -n 4` and never a whole
  folder such as `tests/` or `tests/modules`. A step has a 30-minute limit, and the whole suite with the run's temp
  folder on disk does not fit in it; steps of two earlier milestones were killed for this.
- Run only the test files this card names (section 7), plus `uv run ruff check` and `uv run xarch check --strict`.
  `tests/modules/runs/application/services/test_milestone_run_service.py` may also be run, since this card changes the
  signatures of that service. The run's own verify step runs the full gate after review. A reviewer does not run the
  suite either.
- The plan written from this spec must open with this exact first line:
  `STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.`
  Implement and review obey that line even where a methodology text says to run the project's whole suite.

## 1. What this card delivers

`unlit resume` (through `ResumeRun` and the controller) applies a resume's `max_concurrent` and
`max_limit_wait_hours`: the values are checked, refused where they do not fit the loaded run, and recorded in the run
row written at the start of the resume. The milestone engine then bounds its lanes with the new concurrency, and the
agent steps read the new limit wait from the record. A later resume that gives neither value keeps the recorded ones.

The rules themselves exist (task 2.1, commit `054e628b`); this card wires them into the controller, `ResumeService`,
`MilestoneRunService` and `MilestonePreflightService`.

Parent: `docs/superpowers/specs/2026-12-16-m08-run-ergonomics-recut-design.md` (branch `docs/m08-recut-spec`),
section 5 "Resume flags", lines 112-126, and section 13, question 14, line 564; plan
`docs/superpowers/plans/2026-12-16-m08-run-ergonomics-recut.md`, Task 2.2, lines 221-246.

## 2. Inherited constraints

From the parent spec section 5:

- `--max-concurrent N`: an integer of 1 or more; applies to a milestone run, one started by a board run included;
  replaces `config.max_concurrent_stories` (table, line 118).
- `--max-limit-wait HOURS`: a number of 0 or more; applies to every run (card, story and milestone); replaces
  `config.max_limit_wait_hours` (line 119).
- Both are recorded in the run row written at the start of the resume, so a later resume without them keeps them
  (line 121).
- `--max-concurrent` on a run of one card or one story is refused after the run is loaded and before anything is held
  or written: `applies only to a milestone run; run <id> drives one card` (or `one story`) (lines 121-123).
- A value below 1 is refused before anything is read: `--max-concurrent must be at least 1, got <n>` (lines 123-124).
- A run recorded with `max_limit_wait_hours: 0.0` keeps 0 on resume unless the option is given (lines 125-126).

From section 13, question 14 (line 564): no recorded run is rewritten; a 0 stays 0 unless the option is given.

From the plan's Global Constraints (lines 20-42), for this card:

- At most about 300 changed lines of code and tests; the card is green on its own.
- No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only; each touched
  docstring is updated to the new contract.
- Tests run real code and fake only the edges (the `claude` CLI and other processes, `git`, the clock, sleeping, ids).
  No new `Fake*` class. `architecture/unlit/unlit.yaml`, the guards and `tests/architecture/` are not edited. Nothing
  under `tests/scenario/` is edited. No workflow digest change. `SCHEMA_VERSION` stays 1.
- Temporary files only through `tempfile`, `tmp_path` or the sandbox of `tests/fakes/edges.py`.
- No test asserts on the wall clock; only `wait_until` waits on a deadline.
- No test is renamed or removed, so no row of `docs/project/engine-test-map/` changes. If one is, its rows change in
  this card.
- No new file is created, so no `xarch where` is needed; if one is, run `uv run xarch where <path>` first.

## 3. Facts from the code this spec relies on

- `with_resume_settings(run, *, max_concurrent, max_limit_wait_hours) -> Run` and
  `refuse_unbounded_run(run, max_concurrent)` are in `unlit/modules/runs/application/logic/resume_settings.py`.
  `with_resume_settings` answers `run` itself when both values are `None`, else a copy; a `None` value keeps the
  recorded one. `refuse_unbounded_run` checks the story (`config.story_id` set) first, then the card
  (`workflow == CARD_WORKFLOW`), and never refuses `None`.
- `RunFlagsService.resume_bounds(max_concurrent, max_limit_wait_hours)`
  (`application/services/run_flags_service.py:54`) raises `RunFlagError` for a concurrency below 1 and for a limit
  wait below 0, NaN or infinite. It reads nothing.
- `ResumeRun` (`contract/commands.py`) has `max_concurrent: int | None = None` and
  `max_limit_wait_hours: float | None = None`. Nothing reads them yet.
- `RunsController.resume` (`application/controller.py:222`) calls `self._flags.resume_flags(...)` inside a `try`
  that maps `RunFlagError` to `RunFlagRefused(option, message)`, then calls `self._resume.resume(...)`.
- `ResumeService.resume` (`application/services/resume_service.py:47`) locates, loads, refuses canceled, live and
  unresumable runs, checks the harness override, decides the launcher, builds `resumed_run(run, ...)`, then sends a
  `task` run to `TaskResumeService.resume(resumed, ...)` (which writes `resumed` as the run row) and a `milestone`
  run to `MilestoneRunService.run(None, ..., resume_run_id=run.id)`.
- `MilestoneRunService.run` forwards to `run_async`, which builds `partial(self._preflight.preflight, ...)`.
- `MilestonePreflightService.preflight` (`application/services/milestone_preflight_service.py:51`), on a resume,
  loads `resumed`, takes `max_concurrent = resumed.config.max_concurrent_stories`, and builds `run_record` from
  `with_harness_override(resumed, harness_override)`. `MilestonePreflight.max_concurrent` bounds the engine's lanes;
  `run_record` is the run row written at the start. `MilestonePreflight.resumed` is the loaded run, unchanged.
- A story run is a `milestone` run with `config.story_id` set; it goes through the milestone services.

## 4. Behavior

### 4.1 The controller

`RunsController.resume(cmd)`:

1. Checks the flags first, before anything is located or read: the suite and harness timeouts (`resume_flags`, as
   today), then `resume_bounds(cmd.max_concurrent, cmd.max_limit_wait_hours)`.
2. A `RunFlagError` from either answers `RunFlagRefused(error.option, error.message)`. Examples:
   `RunFlagRefused("'--max-concurrent'", "--max-concurrent must be at least 1, got 0")` and
   `RunFlagRefused("'--max-limit-wait'", "--max-limit-wait must be 0 or more, got -1.0")`. Nothing is located (a
   `repo_dir` that does not exist gives no `RepoDirError`), no agent is launched, nothing is written.
3. Otherwise passes `max_concurrent=cmd.max_concurrent` and `max_limit_wait_hours=cmd.max_limit_wait_hours` to
   `ResumeService.resume`.

The docstring says the flags checked first include the two bounds.

### 4.2 `ResumeService.resume`

New keyword parameters: `max_concurrent: int | None = None`, `max_limit_wait_hours: float | None = None`. The service
does not check the range of the values again; the controller did (`resume_bounds`).

Refusal order, each refusal leaving nothing held, probed or written:

1. records refuse to locate `repo_dir` (`RecordsRefusedError`);
2. unknown run (`UnknownRunError`);
3. canceled run (`NotResumableError`);
4. live lease (`RunIsLiveError`);
5. workflow other than `task` and `milestone` (`NotResumableError`);
6. **new:** `refuse_unbounded_run(run, max_concurrent)`: a concurrency for a story run or a card run raises
   `RunFlagError("'--max-concurrent'", "applies only to a milestone run; run <id> drives one story")` (or
   `one card`);
7. an undispatchable harness phase (`RunFlagError`);
8. the launcher decision (a probe, `IsolationUnavailableError`).

So a concurrency refused for a card or story run probes no launcher, takes no lease, and leaves the run row as it
was.

Then:

- A `task` run: the record handed to `TaskResumeService` is `resumed_run(with_resume_settings(run, ...), ...)`, so
  the card run's row holds the given `max_limit_wait_hours`. (`max_concurrent` is always `None` here, since step 6
  refused any other value.)
- A `milestone` run (a story run included): `MilestoneRunService.run` gets
  `resumed_max_concurrent=max_concurrent` and `resumed_max_limit_wait_hours=max_limit_wait_hours`.
- The `verification: replaced in run record` warning still compares the passed suite with the loaded run's suite;
  the bounds do not change the warnings.

The docstring lists the new refusal in its place and says the resumed record holds the given bounds, the others kept.

### 4.3 `MilestoneRunService`

`run` and `run_async` get `resumed_max_concurrent: int | None = None` and
`resumed_max_limit_wait_hours: float | None = None`. `run` forwards both to `run_async`; `run_async` forwards both to
`preflight`. Docstrings: read only on a resume (`resume_run_id` given), ignored on a fresh run. A fresh run is
unchanged: its `max_concurrent` and `max_limit_wait_hours` keep their present meaning.

### 4.4 `MilestonePreflightService.preflight`

New keyword parameters: `resumed_max_concurrent: int | None = None`,
`resumed_max_limit_wait_hours: float | None = None`; read only on a resume.

On a resume:

- `applied = with_resume_settings(resumed, max_concurrent=resumed_max_concurrent,
  max_limit_wait_hours=resumed_max_limit_wait_hours)`.
- `MilestonePreflight.max_concurrent` is `applied.config.max_concurrent_stories`: the engine bounds its lanes with
  the given concurrency, or the recorded one when none is given.
- `run_record` is built from `with_harness_override(applied, harness_override)`, so the run row written at the start
  holds the given bounds; all else (suite, opt-out, launcher, milestone stamp, status `started`) as today.
- `MilestonePreflight.resumed` is still the loaded run, unchanged (it keeps the recorded bounds).
- The old parameters `max_concurrent` and `max_limit_wait_hours` are still not read on a resume. A call that passes
  `max_limit_wait_hours=6.0` on a resume still keeps the recorded wait (the existing
  `test_a_resume_keeps_the_recorded_limit_wait` stays green unchanged).
- No refusal is added and the order of refusals does not change; the bounds are applied after the run is loaded and
  read nothing else.

On a fresh run both new parameters are ignored.

The docstring names the two new parameters, says what the record and `max_concurrent` hold on a resume, and keeps
"`resumed` is the loaded run, unchanged".

## 5. Error paths, summed up

| Input | Answer | Located? | Held/written? |
|---|---|---|---|
| `ResumeRun(..., max_concurrent=0)` | `RunFlagRefused("'--max-concurrent'", "--max-concurrent must be at least 1, got 0")` | no | no |
| `ResumeRun(..., max_limit_wait_hours=-1.0)` (or NaN, inf) | `RunFlagRefused("'--max-limit-wait'", ...)` from `resume_bounds` | no | no |
| `max_concurrent=4` on a card run | `RunFlagRefused("'--max-concurrent'", "applies only to a milestone run; run <id> drives one card")` | yes, loaded | no |
| `max_concurrent=4` on a story run | same, `... drives one story` | yes, loaded | no |
| `max_limit_wait_hours=8` on a card, story or milestone run | resumes; the run row holds 8.0 | yes | yes |
| neither, on a run recorded with 0.0 | resumes; the row keeps 0.0 | yes | yes |

An unknown, canceled or live run with a concurrency answers the same refusal it does today (those checks come
first).

## 6. Out of scope

- The CLI options `unlit resume --max-concurrent` and `--max-limit-wait` (task 2.3).
- The rules and the `ResumeRun` fields (task 2.1, done).
- Any change to fresh runs, to `board_run_service`, the detach services or `story_run_service` (they pass no new
  parameter; the defaults keep them unchanged).
- Rewriting any recorded run: a run is changed only by a resume that gives a value.
- Task 3.3 also adds rows to `tests/modules/runs/application/test_resume.py` in a parallel story; this card adds rows
  and tests and does not reshape, rename or reorder what is there.
- No engine-test-map row, deviation or README change.

## 7. Tests

All three files are in the wired-application tier (`tests/modules/runs/application/`): real runs code over the real
store in a `tmp_path` sandbox, with only the edges faked (the agent, git, the clock). That tier is right because the
behavior is the run row a resume writes and what the controller answers, which only the wired services together show;
the pure rules are already pinned in task 2.1's logic tests.

### 7.1 `tests/modules/runs/application/test_resume.py` (through `w.runs.resume`, the controller)

Added as new tests (or new rows of a new table) after the existing ones; existing rows untouched:

1. `--max-concurrent 4 on a milestone run recorded with 3`: a resumable milestone run recorded with
   `max_concurrent_stories=3`; `ResumeRun(RUN_ID, REPO, max_concurrent=4)` answers `RunResumed`, and the stored run
   row holds `max_concurrent_stories == 4`.
2. `--max-limit-wait 8 on a milestone run`: `ResumeRun(RUN_ID, REPO, max_limit_wait_hours=8.0)` on a resumable
   milestone run recorded with 0.0; the stored row holds `max_limit_wait_hours == 8.0`.
3. `--max-limit-wait 8 on a card run`: the same on a resumable card run; the stored row holds 8.0.
4. `a later resume with neither keeps both`: after a resume with `max_concurrent=4, max_limit_wait_hours=8.0` that
   ends escalated (or is set back to resumable), a second `ResumeRun(RUN_ID, REPO)` leaves the row with 4 and 8.0.
5. `zero stories is refused with nothing located`: `ResumeRun(RUN_ID, NOWHERE, max_concurrent=0)` answers
   `RunFlagRefused("'--max-concurrent'", "--max-concurrent must be at least 1, got 0")`, not `RepoDirError`, and
   launches no agent.
6. `a concurrency on a card run`: `ResumeRun(RUN_ID, REPO, max_concurrent=4)` on an escalated card run answers
   `RunFlagRefused("'--max-concurrent'", f"applies only to a milestone run; run {RUN_ID} drives one card")`; no agent
   launched, no live lease, the stored row equal to the seeded one.
7. `a concurrency on a story run`: the same on an escalated story run (`a_milestone_run` with
   `RunConfig(story_id=...)`), text `... drives one story`.

Fails before the change with
`TypeError: resume() got an unexpected keyword argument 'max_concurrent'` (rows 1-4, once the controller forwards) or
with a wrong answer (rows 5-7: the controller ignores the fields).

### 7.2 `tests/modules/runs/application/services/test_milestone_preflight_service.py`

`test_a_resume_with_a_new_bound_plans_with_it`, next to `test_a_resume_keeps_the_recorded_limit_wait`: an escalated
run recorded with `max_concurrent_stories=3` and `max_limit_wait_hours=0.0`; `preflight(None, root=..., resume_run_id=
RUN_ID, resumed_max_concurrent=4, resumed_max_limit_wait_hours=8.0)` answers `pre.max_concurrent == 4`,
`pre.run_record.config.max_concurrent_stories == 4`, `pre.run_record.config.max_limit_wait_hours == 8.0`, and
`pre.resumed.config` still 3 and 0.0. Service tier: the preflight is the one place that decides the lane bound, and
the controller tests cannot see `pre.max_concurrent`.

Fails before the change with `TypeError: preflight() got an unexpected keyword argument 'resumed_max_concurrent'`.

### 7.3 `tests/modules/runs/application/services/test_resume_service.py`

- `test_a_concurrency_for_one_card_or_story_is_refused_before_anything_is_probed`: rows `card` (`a_task_resume`) and
  `story` (`a_milestone_resume(story_id=...)`), each with a `bwrap` launcher recorded so a probe would show;
  `resume(RUN_ID, REPO, max_concurrent=4)` raises `RunFlagError` with option `"'--max-concurrent'"` and the card or
  story text; `probed(w) == []`, no lease, stored run unchanged.
- `test_a_resume_records_the_given_bounds`: rows `task` and `milestone`; `resume(RUN_ID, REPO,
  max_limit_wait_hours=8.0)` (plus `max_concurrent=4` for the milestone row) and the stored run holds the values.

Service tier: the order "after the workflow check, before the launcher probe" is visible only here, where the probe
edge is observed.

### 7.4 Commands

```
timeout 900 uv run pytest -q tests/modules/runs/application/test_resume.py \
  tests/modules/runs/application/services/test_milestone_preflight_service.py \
  tests/modules/runs/application/services/test_resume_service.py
uv run ruff check
uv run xarch check --strict
```

## 8. Review focus (inputs no row above pins, most likely first)

1. A board run's resume: a milestone run started by a board run takes `--max-concurrent` (it is a milestone run);
   `refuse_unbounded_run` must not refuse it.
2. A story run with only `--max-limit-wait`: accepted, and the row holds the wait (story runs go through the
   preflight's resume branch).
3. A resume with a harness override and a new bound: the row holds both (the override is applied to `applied`, not
   to `resumed`).
4. A concurrency on an unknown or live run: the existing refusal (`UnknownRunError`, `RunIsLiveError`) wins, as the
   order in 4.2 says.
5. The engine's lane bound: `MilestonePreflight.max_concurrent` must follow the new value, not just the record.

## 9. Size

About 40 changed lines of source and 150-200 of tests: inside the 300-line rule.

## 10. Commit

`feat(runs): a resume can replace the recorded concurrency and limit wait`

---

# 2.2 runs: a resume carries the new bounds — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `unlit resume` (through `ResumeRun` and the controller) checks, refuses where they do not fit, and records a
resume's `max_concurrent` and `max_limit_wait_hours`, and the milestone engine bounds its lanes with the new
concurrency.

**Architecture:** The rules exist already (`resume_bounds` in `RunFlagsService`, `with_resume_settings` and
`refuse_unbounded_run` in `application/logic/resume_settings.py`, commit `054e628b`). This card wires them: the
controller calls `resume_bounds` before anything is located; `ResumeService` calls `refuse_unbounded_run` after the
workflow check and before the harness and launcher checks, applies `with_resume_settings` to a card run's record and
forwards the values to `MilestoneRunService`; `MilestoneRunService` forwards them to
`MilestonePreflightService.preflight`, which applies them to the loaded run before it builds the run row and takes the
lane bound from the result.

**Tech Stack:** Python 3, pydantic models, pytest (`tests/modules/runs/application/` wired tier: real runs code over the
real store in a `tmp_path` sandbox, only the edges faked), `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/2-2-runs-a-resume-c1659681.md` (prepended above, verbatim).

## Global Constraints

- STEP LIMIT: never run `uv run pytest -q -n 4` and never a whole folder such as `tests/` or `tests/modules`; run only
  the three test files named here (plus, if wanted,
  `tests/modules/runs/application/services/test_milestone_run_service.py`), `uv run ruff check` and
  `uv run xarch check --strict`. The run's verify step runs the full gate.
- At most about 300 changed lines of code and tests; the card is green on its own.
- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` stay). Docstrings state the contract only;
  each touched docstring is updated to the new contract.
- Tests run real code and fake only the edges (the `claude` CLI and other processes, `git`, the clock, sleeping, ids).
  No new `Fake*` class. `architecture/unlit/unlit.yaml`, the guards and `tests/architecture/` are not edited. Nothing
  under `tests/scenario/` is edited. No workflow digest change. `SCHEMA_VERSION` stays 1.
- Temporary files only through `tempfile`, `tmp_path` or the sandbox of `tests/fakes/edges.py`.
- No test asserts on the wall clock; only `wait_until` waits on a deadline.
- No test is renamed or removed, so no row of `docs/project/engine-test-map/` changes. Existing rows of
  `tests/modules/runs/application/test_resume.py` are not reshaped, renamed or reordered: new tests go after them.
- No new file is created (no `xarch where` needed).
- Out of scope: the CLI options (task 2.3), fresh runs, `board_run_service`, the detach services, `story_run_service`,
  engine-test-map rows, deviations, README.
- Commit message of the card: `feat(runs): a resume can replace the recorded concurrency and limit wait`.

## Review Focus

1. A board run's resume: a milestone run a board run started records workflow `milestone` and no `story_id`, so it is a
   milestone run and `refuse_unbounded_run` must not refuse `--max-concurrent` for it. Pinned by the `milestone` rows of
   Task 2 and Task 3 (a plain milestone run has the same shape).
2. A story run given only `--max-limit-wait`: accepted, and the row holds the wait. Pinned by
   `test_a_resumed_story_run_takes_a_new_limit_wait` (Task 1).
3. A resume with a harness override and a new bound: the row holds both, because the override is applied to `applied`,
   not to `resumed`. Pinned by `test_a_resume_with_a_harness_override_and_a_new_bound_records_both` (Task 1).
4. A concurrency on an unknown or live run: the existing refusal (`UnknownRunError`, `RunIsLiveError`) wins. Pinned by
   `test_an_unknown_or_live_run_is_refused_before_the_concurrency_is_judged` (Task 2).
5. The engine's lane bound: `MilestonePreflight.max_concurrent` follows the new value, not just the record. Pinned by
   `test_a_resume_with_a_new_bound_plans_with_it` (Task 1).

---

## File Structure

- Modify `unlit/modules/runs/application/services/milestone_preflight_service.py` — `preflight` takes
  `resumed_max_concurrent` and `resumed_max_limit_wait_hours` and applies them on a resume.
- Modify `unlit/modules/runs/application/services/milestone_run_service.py` — `run` and `run_async` take and forward the
  two parameters.
- Modify `unlit/modules/runs/application/services/resume_service.py` — `resume` takes the two values, refuses a
  concurrency for a card or story run, records the limit wait of a card run, forwards both for a milestone run.
- Modify `unlit/modules/runs/application/controller.py` — `RunsController.resume` checks `resume_bounds` and forwards
  the two values.
- Test `tests/modules/runs/application/services/test_milestone_preflight_service.py` (Task 1).
- Test `tests/modules/runs/application/services/test_resume_service.py` (Task 2).
- Test `tests/modules/runs/application/test_resume.py` (Task 3).

---

### Task 1: The milestone preflight and run service take a resume's bounds

**Files:**
- Modify: `unlit/modules/runs/application/services/milestone_preflight_service.py:1-175` (import at line 10 area,
  signature 51-70, docstring 71-100, resume branch 111-115 and 151-161)
- Modify: `unlit/modules/runs/application/services/milestone_run_service.py:24-135`
- Test: `tests/modules/runs/application/services/test_milestone_preflight_service.py` (add after
  `test_a_resume_keeps_the_recorded_limit_wait`, which ends at line 326)

**Interfaces:**
- Consumes: `with_resume_settings(run: Run, *, max_concurrent: int | None, max_limit_wait_hours: float | None) -> Run`
  from `unlit.modules.runs.application.logic.resume_settings`.
- Produces:
  - `MilestonePreflightService.preflight(..., resumed_max_concurrent: int | None = None,
    resumed_max_limit_wait_hours: float | None = None) -> MilestonePreflight`
  - `MilestoneRunService.run(..., resumed_max_concurrent: int | None = None,
    resumed_max_limit_wait_hours: float | None = None) -> dict[str, Any]`
  - `MilestoneRunService.run_async(..., resumed_max_concurrent: int | None = None,
    resumed_max_limit_wait_hours: float | None = None, slots: asyncio.Semaphore | None = None) -> dict[str, Any]`

- [ ] **Step 1: Write the failing tests**

In `tests/modules/runs/application/services/test_milestone_preflight_service.py`, insert right after
`test_a_resume_keeps_the_recorded_limit_wait` (after line 326). `partial`, `RunConfig`, `a_board`, `story`,
`a_chained_milestone`, `an_escalated_run`, `resumed`, `accepted` and `MILESTONE_TITLE` already exist in this file.

```python
def test_a_resume_with_a_new_bound_plans_with_it():
    w = a_chained_milestone()
    loaded = an_escalated_run(w, max_limit_wait_hours=0.0)

    pre = accepted(w, partial(resumed, resumed_max_concurrent=4, resumed_max_limit_wait_hours=8.0))

    assert (
        pre.max_concurrent, pre.run_record.config.max_concurrent_stories, pre.run_record.config.max_limit_wait_hours,
        pre.resumed, (loaded.config.max_concurrent_stories, loaded.config.max_limit_wait_hours),
    ) == (4, 4, 8.0, loaded, (3, 0.0))


def test_a_resumed_story_run_takes_a_new_limit_wait():
    w = a_board(story(1))
    an_escalated_run(w, story_id=w.ids["Story 1"])

    pre = resumed(w, resumed_max_limit_wait_hours=8.0)

    assert (pre.run_record.config, pre.max_concurrent) == (
        RunConfig(max_concurrent_stories=3, story_id=w.ids["Story 1"], max_limit_wait_hours=8.0), 3,
    )


def test_a_resume_with_a_harness_override_and_a_new_bound_records_both():
    w = a_chained_milestone()
    loaded = an_escalated_run(w, harness_timeout=600.0)

    pre = resumed(w, harness_override=(None, {"implement": 1200.0}), resumed_max_concurrent=5)

    config = pre.run_record.config
    assert (config.harness_timeout, config.harness_timeouts, config.max_concurrent_stories, pre.max_concurrent,
            pre.resumed) == (None, {"implement": 1200.0}, 5, 5, loaded)


def test_a_fresh_run_ignores_a_resume_s_bounds():
    pre = fresh(a_chained_milestone(), max_concurrent=2, resumed_max_concurrent=4, resumed_max_limit_wait_hours=8.0)

    assert (pre.max_concurrent, pre.run_record.config.max_concurrent_stories,
            pre.run_record.config.max_limit_wait_hours) == (2, 2, 0.0)
```

- [ ] **Step 2: Run the tests to verify they fail**

Run:
`timeout 900 uv run pytest -q tests/modules/runs/application/services/test_milestone_preflight_service.py -k "new_bound or new_limit_wait or a_resume_s_bounds"`
Expected: 4 FAIL with `TypeError: MilestonePreflightService.preflight() got an unexpected keyword argument 'resumed_max_concurrent'`
(or `'resumed_max_limit_wait_hours'`).

- [ ] **Step 3: Implement in `milestone_preflight_service.py`**

Add the import after line 10
(`from unlit.modules.runs.application.logic.harness_override import HarnessOverride, with_harness_override`), keeping
the imports sorted (ruff checks it; `resume_settings` sorts after `plan_levels`, so put it between the `plan_levels`
and `run_id` imports):

```python
from unlit.modules.runs.application.logic.resume_settings import with_resume_settings
```

In the signature of `preflight`, after `harness_override: HarnessOverride | None = None,` (line 69) add:

```python
        resumed_max_concurrent: int | None = None,
        resumed_max_limit_wait_hours: float | None = None,
```

Replace the second docstring paragraph (lines 91-99, from `A fresh run then refreshes git once` to
``resumed` is the loaded run, unchanged.`) with:

```python
        A fresh run then refreshes git once, its only side effect, letting `RepositoryBusyError` and
        `WorkflowStepError` propagate with the clock unread, then reads the clock once for its id and its record:
        `started`, with the given suite, opt-out, launcher (`direct` when `None`), warning, harness timeouts, limit
        wait, checker (`None` when `checks` is not given) and task edits (a `dict` equal to `task_edits`, `None` when
        it is not given); `harness_override`, `resumed_max_concurrent` and `resumed_max_limit_wait_hours` are not read.
        A resume refreshes no git here and reads no clock: its record is the loaded run with
        `resumed_max_concurrent` and `resumed_max_limit_wait_hours` applied (`with_resume_settings`: each given one
        replaces the recorded concurrency or limit wait, a `None` keeping it), then `harness_override` applied,
        `started`, stamped with its milestone's id, the given suite and opt-out, and the given launcher and warning only
        when `launcher` is not `None`; `max_concurrent`, `max_limit_wait_hours`, `checks` and `task_edits` are not read
        on a resume, the loaded run's checker and task edits are kept. On a resume `max_concurrent` (the engine's lane
        bound) is the record's `max_concurrent_stories`: `resumed_max_concurrent` when given, else the recorded one.
        `resumed` is the loaded run, unchanged.
```

Also, in the first docstring paragraph, change `takes its base, prefix and bound from it, whatever was passed,` (line
74) to `takes its base and prefix from it, whatever was passed, and its bound from it unless
`resumed_max_concurrent` is given,`. Keep the line length at 120 or less (re-wrap the paragraph as needed).

Replace the resume branch at lines 111-115:

```python
        else:
            resumed = self._resume.resumable_milestone_run(resume_run_id, root)
            base_branch = resumed.base_branch
            branch_prefix = resumed.branch_prefix
            max_concurrent = resumed.config.max_concurrent_stories
```

with:

```python
        else:
            resumed = self._resume.resumable_milestone_run(resume_run_id, root)
            applied = with_resume_settings(
                resumed, max_concurrent=resumed_max_concurrent, max_limit_wait_hours=resumed_max_limit_wait_hours,
            )
            base_branch = resumed.base_branch
            branch_prefix = resumed.branch_prefix
            max_concurrent = applied.config.max_concurrent_stories
```

Replace line 153:

```python
            overridden = with_harness_override(resumed, harness_override)
```

with:

```python
            overridden = with_harness_override(applied, harness_override)
```

`applied` is only bound in the resume branch and only read in the resume branch (`else:` of `if resumed is None:`),
so the type checker and ruff are content; if a checker complains that `applied` may be unbound, declare
`applied: Run | None = None` next to `resumed: Run | None = None` (line 103) and keep the two branches as they are.
Prefer not to add it unless needed.

- [ ] **Step 4: Implement in `milestone_run_service.py`**

In `run`'s signature, after `harness_override: HarnessOverride | None = None,` (line 42) add:

```python
        resumed_max_concurrent: int | None = None,
        resumed_max_limit_wait_hours: float | None = None,
```

Replace `run`'s docstring sentence `A resume skips both checks: its bound, base and prefix are the recorded run's.`
(line 49) with:

```python
        any of the three is `None`. A resume skips both checks: its base and prefix are the recorded run's, and its
        bound and limit wait the recorded ones unless `resumed_max_concurrent` or `resumed_max_limit_wait_hours` is
        given, which are read only on a resume (`resume_run_id` given) and ignored on a fresh run.
```

(the sentence before it, which ends `when any of the three is `None`.`, is re-wrapped so the paragraph stays at 120
columns; keep its wording.)

In `run`'s call to `self.run_async(...)`, after `harness_override=harness_override,` (line 73) add:

```python
            resumed_max_concurrent=resumed_max_concurrent,
            resumed_max_limit_wait_hours=resumed_max_limit_wait_hours,
```

In `run_async`'s signature, after `harness_override: HarnessOverride | None = None,` (line 94) and before
`slots: asyncio.Semaphore | None = None,` add:

```python
        resumed_max_concurrent: int | None = None,
        resumed_max_limit_wait_hours: float | None = None,
```

In `run_async`'s docstring, replace `else by `max_concurrent` (the recorded bound on a resume), and the run row records
`max_concurrent` whether or not `slots` is given.` with:

```python
        else by `max_concurrent` (on a resume, `resumed_max_concurrent` when given, else the recorded bound), and the
        run row records that bound whether or not `slots` is given. `resumed_max_concurrent` and
        `resumed_max_limit_wait_hours` are read only on a resume (`resume_run_id` given), each replacing the recorded
        value in the run row, and are ignored on a fresh run.
```

(re-wrap the paragraph to 120 columns.)

In the `partial(self._preflight.preflight, ...)` call, after `harness_override=harness_override,` (line 127) add:

```python
            resumed_max_concurrent=resumed_max_concurrent,
            resumed_max_limit_wait_hours=resumed_max_limit_wait_hours,
```

- [ ] **Step 5: Run the tests to verify they pass**

Run:
`timeout 900 uv run pytest -q tests/modules/runs/application/services/test_milestone_preflight_service.py tests/modules/runs/application/services/test_milestone_run_service.py`
Expected: all PASS (the existing `test_a_resume_keeps_the_recorded_limit_wait` and
`test_a_resume_keeps_its_recorded_stacked_base_and_ignores_the_passed_inputs` stay green unchanged).

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/application/services/milestone_preflight_service.py \
  unlit/modules/runs/application/services/milestone_run_service.py \
  tests/modules/runs/application/services/test_milestone_preflight_service.py
git commit -m "feat(runs): a milestone resume plans and records the bounds it is given"
```

---

### Task 2: `ResumeService` refuses, records and forwards a resume's bounds

**Files:**
- Modify: `unlit/modules/runs/application/services/resume_service.py:1-120`
- Test: `tests/modules/runs/application/services/test_resume_service.py` (append at the end, after line 351)

**Interfaces:**
- Consumes: `refuse_unbounded_run(run: Run, max_concurrent: int | None) -> None` and `with_resume_settings(...)` from
  `unlit.modules.runs.application.logic.resume_settings`; `MilestoneRunService.run(...,
  resumed_max_concurrent: int | None = None, resumed_max_limit_wait_hours: float | None = None)` from Task 1.
- Produces: `ResumeService.resume(run_id: str, repo_dir: Path, *, commands: Sequence[str] = (),
  allow_no_verification: bool = False, isolation: Literal["none"] | None = None,
  harness_override: HarnessOverride | None = None, max_concurrent: int | None = None,
  max_limit_wait_hours: float | None = None) -> dict[str, Any]` (Task 3 calls it with both new keywords).

- [ ] **Step 1: Write the failing tests**

Append to `tests/modules/runs/application/services/test_resume_service.py` (all names used are already imported or
defined in the file: `a_task_resume`, `a_milestone_resume`, `recorded`, `a_live`, `a_stored_run`, `resumed`,
`stored`, `probed`, `events`, `RunFlagError`, `UnknownRunError`, `RunIsLiveError`, `RunConfig`, `S`, `REPO`, `RUN_ID`,
`UNKNOWN_TEXT`, `LIVE_TEXT`, `Callable`, `Wired`):

```python
@pytest.mark.parametrize("build, drives", [
    pytest.param(a_task_resume, "one card", id="card"),
    pytest.param(lambda **settings: a_milestone_resume(story_id=S, **settings), "one story", id="story"),
])
def test_a_concurrency_for_one_card_or_story_is_refused_before_anything_is_probed(
    build: Callable[..., Wired], drives: str,
):
    w = build(launcher="bwrap")
    before, written, launched = stored(w), events(w), len(w.agent.launches)

    with pytest.raises(RunFlagError) as caught:
        resumed(w, max_concurrent=4)

    assert (caught.value.option, caught.value.message, probed(w), stored(w), events(w), len(w.agent.launches)) == (
        "'--max-concurrent'", f"applies only to a milestone run; run {RUN_ID} drives {drives}", [], before, written,
        launched,
    )


@pytest.mark.parametrize("build, given, bounds", [
    pytest.param(a_task_resume, {"max_limit_wait_hours": 8.0}, (RunConfig().max_concurrent_stories, 8.0), id="task"),
    pytest.param(a_milestone_resume, {"max_concurrent": 4, "max_limit_wait_hours": 8.0}, (4, 8.0), id="milestone"),
])
def test_a_resume_records_the_given_bounds(build, given, bounds):
    w = build(verify=["old"])

    resumed(w, **given)

    config = stored(w).config
    assert (config.max_concurrent_stories, config.max_limit_wait_hours) == bounds


@pytest.mark.parametrize("given, error, message", [
    pytest.param(recorded, UnknownRunError, UNKNOWN_TEXT, id="unknown-run"),
    pytest.param(lambda: a_live(a_stored_run("stopped")), RunIsLiveError, LIVE_TEXT, id="live"),
])
def test_an_unknown_or_live_run_is_refused_before_the_concurrency_is_judged(given, error, message):
    w = given()

    with pytest.raises(error) as caught:
        w.resumes().resume("r1", REPO, max_concurrent=4)

    assert str(caught.value) == message
```

(`a_stored_run("stopped")` is a `task` run, so reaching `refuse_unbounded_run` would raise `RunFlagError`; the test
proves the live check comes first.)

- [ ] **Step 2: Run the tests to verify they fail**

Run:
`timeout 900 uv run pytest -q tests/modules/runs/application/services/test_resume_service.py -k "concurrency or given_bounds"`
Expected: FAIL with `TypeError: ResumeService.resume() got an unexpected keyword argument 'max_concurrent'` (or
`'max_limit_wait_hours'`).

- [ ] **Step 3: Implement in `resume_service.py`**

Add the import, keeping the import block sorted (after the `resume_refusals` import line):

```python
from unlit.modules.runs.application.logic.resume_settings import refuse_unbounded_run, with_resume_settings
```

In `resume`'s signature, after `harness_override: HarnessOverride | None = None,` add:

```python
        max_concurrent: int | None = None,
        max_limit_wait_hours: float | None = None,
```

Replace the docstring of `resume` with:

```python
        """Resume the run `run_id` of the repository `repo_dir` (as typed) and answer its report.

        Refused before anything is held or written, in this order: the records' refusal to locate `repo_dir`
        (`RecordsRefusedError`, nothing else read); a run the records do not hold (`UnknownRunError`, naming the located
        repository); a canceled run, either spelling (`NotResumableError`); a run whose lease is live
        (`RunIsLiveError`); a workflow other than `task` and `milestone` (`NotResumableError`); a `max_concurrent` for
        a run that drives one story or one card (`RunFlagError` with the option `'--max-concurrent'`, as
        `refuse_unbounded_run` words it); when `harness_override` is given, a phase of its map the run cannot dispatch
        (`RunFlagError`; a `task` run and a story run dispatch only the task phases). Then the launcher is decided:
        `isolation="none"` is `direct` with no warning and probes nothing; a recorded `bwrap` or `unshare` is probed
        again, and one this host cannot start is `IsolationUnavailableError`, nothing written; any other recorded
        launcher is kept with its recorded warning. The range of `max_concurrent` and `max_limit_wait_hours` is not
        checked here (`RunFlagsService.resume_bounds` does, before).

        The run then goes on with its record (`resumed_run`): a non-empty `commands` replaces the recorded suite,
        `allow_no_verification` can only add the opt-out, the launcher and warning are the decided ones,
        `harness_override` replaces both recorded timeouts, and a given `max_concurrent` or `max_limit_wait_hours`
        replaces the recorded concurrency or limit wait, the other kept. A `task` run is resumed by `TaskResumeService`
        (`commands` as passed); a `milestone` run is run by `MilestoneRunService` as a resume of `run_id`, in one event
        loop of its own, with both bounds. What either raises propagates unchanged. The report's `warnings` end with
        the decided isolation warning, when there is one, then `verification: replaced in run record: [...]` when a
        passed suite differs from the recorded one; the key is created when missing. No profile and no other setting is
        read.
        """
```

In the body, after `refuse_unresumable_workflow(run)` add:

```python
        refuse_unbounded_run(run, max_concurrent)
```

Replace:

```python
        resumed = resumed_run(
            run,
            commands=commands,
```

with:

```python
        resumed = resumed_run(
            with_resume_settings(run, max_concurrent=max_concurrent, max_limit_wait_hours=max_limit_wait_hours),
            commands=commands,
```

In the `self._milestones.run(...)` call, after `harness_override=harness_override,` add:

```python
                resumed_max_concurrent=max_concurrent,
                resumed_max_limit_wait_hours=max_limit_wait_hours,
```

`replaced_suite_warning(commands, run.config.verify)` stays as it is (it compares with the loaded run).

- [ ] **Step 4: Run the tests to verify they pass**

Run: `timeout 900 uv run pytest -q tests/modules/runs/application/services/test_resume_service.py`
Expected: all PASS.

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean.

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/runs/application/services/resume_service.py \
  tests/modules/runs/application/services/test_resume_service.py
git commit -m "feat(runs): a resume refuses a concurrency for one card or story and records the bounds it is given"
```

---

### Task 3: The controller checks a resume's bounds first and passes them on

**Files:**
- Modify: `unlit/modules/runs/application/controller.py:222-258` (`RunsController.resume`)
- Test: `tests/modules/runs/application/test_resume.py` (append at the end, after line 319; existing tests untouched)

**Interfaces:**
- Consumes: `RunFlagsService.resume_bounds(max_concurrent: int | None, max_limit_wait_hours: float | None) -> None`
  (raises `RunFlagError`); `ResumeService.resume(..., max_concurrent=..., max_limit_wait_hours=...)` from Task 2;
  `ResumeRun.max_concurrent: int | None`, `ResumeRun.max_limit_wait_hours: float | None` (exist).
- Produces: `RunsController.resume(cmd: ResumeRun) -> ResumeResult`, now answering `RunFlagRefused` for out-of-range or
  unfitting bounds.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/runs/application/test_resume.py`, change the import line 13 to add `events`:

```python
from tests.modules.runs.application.wired import (
    VERIFIED_PROFILE,
    CardSeed,
    RunSeed,
    Wired,
    a_repository,
    events,
    wired,
)
```

Append at the end of the file:

```python
def a_milestone_run_of_three(*, keeps_garbling: bool = False) -> Wired:
    """A real milestone run of `M` started with three lanes and a limit wait of 0, escalated at `review`; the agent's
    next plays all pass, unless `keeps_garbling`, when `review` keeps answering garbage."""
    w = wired(
        cards=CARDS, repository=a_repository(profile=VERIFIED_PROFILE), plays={"review": [Garbles("not json")]},
        directories=[str(WORKTREE), str(INTEGRATE_WORKTREE)],
    )
    started(
        w, SettleRun(REPO, milestone=M, branch_prefix=PREFIX, base_branch="main", isolation="none"),
        RunMilestone(M, PREFIX, max_concurrent=3),
    )
    if not keeps_garbling:
        w.agent.plays = {}
    return w


def bounds(w: Wired) -> tuple[int, float] | None:
    """The concurrency and limit wait the store records for `RUN_ID`, or `None` when it holds no such run."""
    run = w.run(RUN_ID)
    return None if run is None else (run.config.max_concurrent_stories, run.config.max_limit_wait_hours)


@pytest.mark.parametrize("given, when, then", [
    pytest.param(
        a_milestone_run_of_three, ResumeRun(RUN_ID, REPO, max_concurrent=4), (4, 0.0),
        id="max-concurrent 4 on a milestone run recorded with 3",
    ),
    pytest.param(
        a_milestone_run_of_three, ResumeRun(RUN_ID, REPO, max_limit_wait_hours=8.0), (3, 8.0),
        id="max-limit-wait 8 on a milestone run",
    ),
    pytest.param(
        a_resumable_card, ResumeRun(RUN_ID, REPO, max_limit_wait_hours=8.0), (RunConfig().max_concurrent_stories, 8.0),
        id="max-limit-wait 8 on a card run",
    ),
])
def test_a_resume_records_the_bounds_it_is_given(given: Callable[[], Wired], when: ResumeRun, then: tuple[int, float]):
    w = given()

    answer = w.runs.resume(when)

    assert (type(answer), bounds(w)) == (RunResumed, then)


def test_a_later_resume_with_neither_bound_keeps_both():
    w = a_milestone_run_of_three(keeps_garbling=True)
    first = w.runs.resume(ResumeRun(RUN_ID, REPO, max_concurrent=4, max_limit_wait_hours=8.0))
    w.agent.plays = {}

    second = w.runs.resume(ResumeRun(RUN_ID, REPO))

    stored = w.run(RUN_ID)
    assert (type(first), type(second), stored and stored.status, bounds(w)) == (
        RunResumed, RunResumed, "done", (4, 8.0),
    )


def test_zero_stories_is_refused_with_nothing_located():
    w = wired()

    answer = w.runs.resume(ResumeRun(RUN_ID, NOWHERE, max_concurrent=0))

    assert (answer, w.agent.launches) == (
        RunFlagRefused("'--max-concurrent'", "--max-concurrent must be at least 1, got 0"), [],
    )


def test_a_negative_limit_wait_is_refused_with_nothing_located():
    w = wired()

    answer = w.runs.resume(ResumeRun(RUN_ID, NOWHERE, max_limit_wait_hours=-1.0))

    assert (answer, w.agent.launches) == (
        RunFlagRefused("'--max-limit-wait'", "--max-limit-wait must be 0 or more, got -1.0"), [],
    )


def a_recorded_story_run() -> Wired:
    return wired(cards=CARDS, recorded=[RunSeed(a_milestone_run(RUN_ID, milestone_id=M).model_copy(
        update={"repo_dir": REPO, "branch_prefix": PREFIX, "config": RunConfig(story_id=S)},
    ))])


@pytest.mark.parametrize("given, drives", [
    pytest.param(a_task_run, "one card", id="a concurrency on a card run"),
    pytest.param(a_recorded_story_run, "one story", id="a concurrency on a story run"),
])
def test_a_concurrency_for_one_card_or_story_is_refused_with_nothing_held(given: Callable[[], Wired], drives: str):
    w = given()
    before, written = w.run(RUN_ID), events(w)

    answer = w.runs.resume(ResumeRun(RUN_ID, REPO, max_concurrent=4))

    records = w.app.ports.runs.records
    records.locate(REPO)
    assert (answer, w.agent.launches, records.live_lease(RUN_ID), w.run(RUN_ID), events(w)) == (
        RunFlagRefused("'--max-concurrent'", f"applies only to a milestone run; run {RUN_ID} drives {drives}"), [],
        None, before, written,
    )
```

Notes for the engineer:
- `a_recorded_story_run` is a new local helper; it is not named `a_story_run`, because that name is the builder
  imported at line 14 and used by `a_recorded_task_run`.
- `RunConfig().max_concurrent_stories` is the default a card run records (`DEFAULT_MAX_CONCURRENT`); it keeps the test
  free of the literal.
- In `test_a_later_resume_with_neither_bound_keeps_both`, the first resume escalates again at `review` (the agent still
  garbles), which leaves the run resumable; the second, with no plays, ends `done`.

- [ ] **Step 2: Run the tests to verify they fail**

Run:
`timeout 900 uv run pytest -q tests/modules/runs/application/test_resume.py -k "bounds or zero_stories or negative_limit_wait or one_card_or_story"`
Expected: FAIL. The record tests fail on the stored bounds (`(3, 0.0) != (4, 0.0)` and alike: the controller does not
forward the fields); `test_zero_stories_is_refused_with_nothing_located` and the limit-wait one answer
`ResumeRefused('RepoDirError', ...)`; the card and story rows answer `RunResumed`/`ResumeRefused` instead of
`RunFlagRefused`.

- [ ] **Step 3: Implement in `controller.py`**

In `RunsController.resume`, replace the docstring sentence

```
        The flags are checked first (the suite, then the `--harness-timeout` values against every agent phase a run can
        dispatch), before anything is located or read.
```

with

```
        The flags are checked first (the suite, then the `--harness-timeout` values against every agent phase a run can
        dispatch, then the `--max-concurrent` and `--max-limit-wait` values with `resume_bounds`), before anything is
        located or read; a `--max-concurrent` for a run that drives one card or one story is refused once the run is
        loaded, before anything is held or written. A given `max_concurrent` or `max_limit_wait_hours` replaces the
        recorded value in the resumed run's row; one not given keeps the recorded value.
```

Replace the body's `try` block start:

```python
        try:
            commands, override = self._flags.resume_flags(
                cmd.verify, from_env=cmd.verify_from_env, verify_json=cmd.verify_json,
                harness_timeouts=cmd.harness_timeouts,
            )
            return RunResumed(self._resume.resume(
                cmd.run_id,
                cmd.repo_dir,
                commands=commands,
                allow_no_verification=cmd.allow_no_verification,
                isolation=cmd.isolation,
                harness_override=override,
            ))
```

with:

```python
        try:
            commands, override = self._flags.resume_flags(
                cmd.verify, from_env=cmd.verify_from_env, verify_json=cmd.verify_json,
                harness_timeouts=cmd.harness_timeouts,
            )
            self._flags.resume_bounds(cmd.max_concurrent, cmd.max_limit_wait_hours)
            return RunResumed(self._resume.resume(
                cmd.run_id,
                cmd.repo_dir,
                commands=commands,
                allow_no_verification=cmd.allow_no_verification,
                isolation=cmd.isolation,
                harness_override=override,
                max_concurrent=cmd.max_concurrent,
                max_limit_wait_hours=cmd.max_limit_wait_hours,
            ))
```

The `except RunFlagError as error: return RunFlagRefused(error.option, error.message)` clause already maps both the
range refusal and `refuse_unbounded_run`'s refusal.

- [ ] **Step 4: Run the three named test files and the checks**

Run:

```
timeout 900 uv run pytest -q tests/modules/runs/application/test_resume.py \
  tests/modules/runs/application/services/test_milestone_preflight_service.py \
  tests/modules/runs/application/services/test_resume_service.py
uv run ruff check
uv run xarch check --strict
```

Expected: all PASS; ruff and xarch clean. Do not run the whole suite (STEP LIMIT).

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/runs/application/controller.py tests/modules/runs/application/test_resume.py
git commit -m "feat(runs): a resume can replace the recorded concurrency and limit wait"
```

---

## Self-review against the spec

- 4.1 controller (bounds checked first, `RunFlagRefused`, nothing located, values forwarded, docstring): Task 3.
- 4.2 `ResumeService` (new parameters, refusal 6 between workflow and harness checks, card record via
  `with_resume_settings`, milestone forwarding, warnings unchanged, docstring): Task 2.
- 4.3 `MilestoneRunService` (`run`/`run_async` forward, docstrings, fresh run unchanged): Task 1, Step 4.
- 4.4 preflight (`applied`, lane bound, record from `with_harness_override(applied, ...)`, `resumed` unchanged, old
  parameters unread on resume, fresh run ignores the new ones): Task 1, Steps 1 and 3; the fresh-run case by
  `test_a_fresh_run_ignores_a_resume_s_bounds`.
- Section 5 table: rows 1-2 → `test_zero_stories_is_refused_with_nothing_located`,
  `test_a_negative_limit_wait_is_refused_with_nothing_located`; rows 3-4 → the card/story refusal tests (Tasks 2 and
  3); row 5 → `test_a_resume_records_the_bounds_it_is_given` (card and milestone), story via
  `test_a_resumed_story_run_takes_a_new_limit_wait`; row 6 → `test_a_later_resume_with_neither_bound_keeps_both` and
  `test_a_resume_keeps_the_recorded_limit_wait` (existing).
- Section 7.1 rows 1-7, 7.2 and 7.3 each map to a test above; 7.4 commands are Task 3 Step 4.
- Section 8 review focus: listed above, each pinned.
<!-- task-pipeline: validated -->
