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
