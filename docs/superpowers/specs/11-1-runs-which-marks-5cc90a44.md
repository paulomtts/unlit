# 11.1 runs: which marks the board missed, and their repair — design spec

Card `5cc90a44-196c-47c0-8020-4021b08c4ab9`, story 11 (missed marks) of M08 (`72c6f7ce`).
Parent design: `git show docs/m08-recut-spec:docs/superpowers/specs/2026-12-16-m08-run-ergonomics-recut-design.md`
(cited below as "design"). Parent plan: `git show docs/m08-recut-spec:docs/superpowers/plans/2026-12-16-m08-run-ergonomics-recut.md`
(cited as "plan").

## 0. Step limit rule (read first)

In every step of this card (spec, plan, implement, review) **never run the whole suite** (no `uv run pytest -q -n 4`)
and never a whole folder such as `tests/` or `tests/modules/`. A step has a 30-minute limit, and the whole suite with the
run's temp folder on disk does not fit in it; steps of two earlier milestones were killed for this. Run only the two
test files this spec names, plus `uv run ruff check` and `uv run xarch check --strict`. The run's own verify step runs
the full gate after review. The reviewer does not run the suite either.

The plan must open with this exact first line:

```
STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.
```

## 1. What this card delivers

When `mark_done` fails (the board's database locked past its busy timeout, say), the walk goes on: the run record says
a subtask is `done`, the board says `in_progress`, and the next run does the subtask again (design §11, lines 510-512).
This card builds the repair, not its call site:

1. a pure rule, `missing_marks`, that compares the run record's subtask statuses with the board's and answers the marks
   that should be written;
2. a new port method, `RunRecords.record_notice`, and its implementation over `runstore`'s `RecordNotice` (built in 1.1);
3. `MarkRepairService.repair`, which reads the run record and the board, writes each missing mark through
   `WorkflowSteps.set_card_status` (rolled up), records a `warning` notice per mark, and answers one warning line per
   mark.

## 2. The rule: `missing_marks`

File: `unlit/modules/runs/application/logic/missing_marks.py` (pure: no I/O, no clock).

```
Mark(card_id: str, status: str, was: str)          # frozen dataclass
missing_marks(rows: Sequence[tuple[str, str]], board: Mapping[str, str]) -> list[Mark]
```

`rows` is `(card id, run status)` in order; `board` maps each card id to its board status. For each row, in order
(design §11 table, lines 514-520):

| run status (lower case) | board status (lower case) | Mark |
|---|---|---|
| `done` | not `done`, and not a status only a person sets (`merged`, `canceled`, `archived`) | `Mark(card, "done", was)` |
| `started`, `escalated` or `stopped` | `todo` | `Mark(card, "in_progress", was)` |
| anything else | anything | none |

- A row whose card id is not a key of `board` gives no mark.
- Statuses compare in lower case; `was` is the board's status exactly as given (not lowered).
- The answer keeps the order of `rows`; `[]` when nothing is missing.
- "A status only a person sets" is `is_landed` of `unlit/modules/runs/application/logic/card_status.py`
  (`LANDED_STATUSES` = `merged`, `canceled`, `archived`), the same set `RollupService` never writes
  (`unlit/modules/workflow/application/services/rollup.py`, `is_human_terminal`).
- A derived board status such as `blocked` is "not done" and gets `done` when the run says `done`.

### Boundary (owner decision, not this card)

A lost roll-up (every subtask `done` on the board, the story card not closed) is **not** repaired here:
`missing_marks` writes nothing for "done and done". It stays the job of `reroll_stale_stories` at the start of the next
run whose plan holds that story (`milestone_engine_service.py:211`), and a story run blocked by such a story stacks on
its last subtask's branch (`story_blockers.py`, `blocker_tips`, `unlanded_stale_blockers`; `engine-deviations.md`,
"A story run stacks on a blocker left open with every subtask done"). No story-card row is added to `missing_marks`.

## 3. The port: `RunRecords.record_notice`

File: `unlit/modules/runs/application/ports/run_records.py`.

```
def record_notice(self, kind: str, payload: Mapping[str, object], *, story_id: str | None = None,
                  card_id: str | None = None) -> None
```

Contract (plan Task 11.1 "Produces"; design §12, lines 539-541): records one notice event of `kind` with `payload` and
the given coordinates in the run this process holds. A refusal of the store (`RecordRefused`: the store gave up after
its retries, `StoreBusyError`, or no run is held, `NoRunOpenError`) is ignored: nothing is raised, nothing is written.
Any other exception propagates unchanged: `LeaseLostError`, and `ValueError` for a `kind` that is not a notice
(`warning`, `governor_limit`, `step_cost`).

Implementation in `unlit/bootstrap/runstore_run_records.py`: `_Runstore` gains
`record_notice(self, cmd: RecordNotice) -> RecordRowResult`; `RunstoreRunRecords.record_notice` sends
`RecordNotice(kind, dict(payload), story_id, card_id)` and drops a `RecordRefused` result. It must **not** use
`_written` (which raises `RecordsRefusedError`). No other implementation of `RunRecords` exists (no fake), so nothing
else changes. The dead-code guard is satisfied because `MarkRepairService` names the method in the same card.

## 4. The service: `MarkRepairService`

File: `unlit/modules/runs/application/services/mark_repair_service.py`.

```
MarkRepairService(records: RunRecords, board: RunsBoard, steps: WorkflowSteps)
repair(story_id: str, subtask_ids: Sequence[str], root: Path, *, run_id: str) -> list[str]
```

### Deviation from the card's signature: `run_id`

The card gives `repair(story_id, subtask_ids, root)`. The run record can only be read with a run id
(`RunRecords.load_run(run_id)`); `RunRecords` has no read of "the held run's rows", and 11.2 builds
`MarkRepairService` once in `unlit/bootstrap/app.py`, not per run, so a constructor argument cannot carry it. `repair`
therefore takes a required keyword `run_id`. The lane of 11.2 has it as `self._comments.run_id`
(`lane_service.py`, used at lines 195, 231, 237) and calls
`marks.repair(story.id, ids, repo_dir, run_id=self._comments.run_id)`. The note of the result names this deviation so
11.2 is cut against it.

### Behavior

1. `records.load_run(run_id)`. When the run is `None`, or has no story whose `card_id == story_id`: answer `[]`, read
   no card, write nothing. The records must already be located (`records.locate`), as the lane's are; a
   `RecordsRefusedError` of `load_run` propagates.
2. The rows: for each id of `subtask_ids`, in that order, the story's `SubtaskRun` with that `card_id`, as
   `(card_id, status)`. An id with no row in the record is skipped (no board read for it). A subtask row of the story
   not named in `subtask_ids` is ignored.
3. The board: each row's card read with `board.show(card_id, repo_dir=root)`. A `BoardError` whose `error_type` is
   `"CardNotFoundError"` leaves that card out of the board mapping (so it gets no mark); any other `BoardError`
   propagates.
4. `missing_marks(rows, board)`; for each mark, in order:
   - `steps.set_card_status(root, mark.card_id, mark.status)` (it rolls up the ancestors);
   - on success, the warning `re-applied the mark '<status>' on <card_id>: the board said '<was>'` and
     `records.record_notice("warning", {"code": "mark_repaired", "text": <warning>}, story_id=story_id,
     card_id=mark.card_id)`;
   - on `CardStatusError`, the warning `could not re-apply the mark '<status>' on <card_id>: <str(error)>` and the
     notice with code `mark_not_repaired`; the next mark is still tried;
   - any other exception (`ValueError` for a relative `root`, `BoardLockError`, `LeaseLostError`) propagates; marks
     written before it stay.
5. Answers the warnings in mark order; `[]` when nothing was missing. Safe to repeat: a second call after a successful
   one reads the same board, finds nothing, writes nothing and records nothing.

Texts are exact (design §11, lines 524-528). Payload shape is `{"code", "text"}` (design §12, line 541).

## 5. Inherited constraints

From plan "Global Constraints" (plan lines 20-42) and the card:

- At most about 300 changed lines of code and tests; the card is green on its own.
- `uv run xarch where <path>` before creating each new file (explore: logic file is pure logic with a unit test, the
  service file has an integration test).
- No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only; the touched
  docstrings (`RunRecords`, `RunstoreRunRecords`) are updated to the new contract.
- Tests run real code and fake only the edges. No new `Fake*` class; `architecture/unlit/unlit.yaml`, the guards and
  `tests/architecture/` are not edited. Nothing under `tests/scenario/`. No workflow digest change. `SCHEMA_VERSION`
  stays 1.
- Temporary files only through `tmp_path` or the sandbox of `tests/fakes/edges.py`.
- No test asserts on the wall clock.
- Commit: `feat(runs): the marks the board missed, found from the run record and applied again`.

## 6. Tests

Fails first with: `ModuleNotFoundError: ...missing_marks`.

### 6.1 `tests/modules/runs/application/logic/test_missing_marks.py` — unit tier

Why unit: `missing_marks` is pure logic (no I/O); a parametrized table pins the whole decision table cheaply.

One parametrized test, `test_missing_marks`, ids and cases (card `c` unless noted):

| id | rows | board | answer |
|---|---|---|---|
| `done in the run and in_progress on the board` | `[(c, done)]` | `{c: in_progress}` | `[Mark(c, done, in_progress)]` |
| `done and todo` | `[(c, done)]` | `{c: todo}` | `[Mark(c, done, todo)]` |
| `done and done` | `[(c, done)]` | `{c: done}` | `[]` |
| `done and merged is left` | `[(c, done)]` | `{c: merged}` | `[]` |
| `started and todo` | `[(c, started)]` | `{c: todo}` | `[Mark(c, in_progress, todo)]` |
| `started and in_progress` | `[(c, started)]` | `{c: in_progress}` | `[]` |
| `pending and todo` | `[(c, pending)]` | `{c: todo}` | `[]` |
| `a card the board lacks` | `[(c, done)]` | `{}` | `[]` |
| `escalated and stopped with todo keep their order` | `[(a, stopped), (b, escalated)]` | `{a: todo, b: todo}` | `[Mark(a, in_progress, todo), Mark(b, in_progress, todo)]` |
| `statuses compare in lower case` | `[(c, done)]` | `{c: "TODO"}` | `[Mark(c, done, "TODO")]` |

### 6.2 `tests/modules/runs/application/services/test_mark_repair_service.py` — integration tier

Why integration: the service's worth is the real round trip: the run record read back from the real `runstore`, the
real board read and written through `WorkflowSteps` with its roll-up, and the notice landing in the real `events`
table. Rig: `tests/modules/runs/application/wired.py` (`wired`, `CardSeed`, `RunSeed`, `events`), builders
`a_run`, `a_story_run`, `a_subtask_run` of `tests/modules/runs/builders.py`, the service built over
`w.app.ports.runs.records`, `.board`, `.steps`, with `records.locate(w.repository)` first. Model:
`tests/modules/runs/application/services/test_repository_upkeep_service.py`.

- `test_a_missed_done_mark_is_written_rolled_up_and_recorded`: board story `1` (`in_progress`) with subtasks `11`
  (`done`) and `12` (`in_progress`); the run recorded (`RunSeed`) with story `1`, subtask `11` `done`, `12` `started`;
  inside `records.hold(run_id, ())`, `records.record_subtask` writes `12` as `done` (the row is fresh in the same hold,
  as the lane's would be), then `repair(story 1, [11, 12], REPO, run_id=...)`. Answers
  `[f"re-applied the mark 'done' on {id12}: the board said 'in_progress'"]`; the board says `done` for `1`, `11`, `12`
  (the story rolled up); the store holds exactly one `warning` event of the run, whose payload code is
  `mark_repaired` (read from `events` through `w.app.run_store.connect()`).
- `test_a_second_repair_writes_nothing`: as above, `repair` twice in the hold; the second answers `[]`, the board is
  unchanged, and the store still holds one `warning` event.
- `test_a_board_that_refuses_again_is_a_warning`: a real board refusal, no fake: a chain of 17 ancestor cards
  (`MAX_ANCESTRY_DEPTH = 16`, `workflow/application/logic/rollup.py:6`) above subtask `S` (`in_progress`), its story
  the nearest ancestor; the run says `S` `done`. `repair` answers
  `[f"could not re-apply the mark 'done' on {idS}: exceeded maximum ancestry depth"]` and the store holds one `warning`
  event with code `mark_not_repaired`. (The card's own write stays, by `set_card_status`'s contract.) The planner checks
  in its first step that the board accepts such a chain through `CardSeed`; if it refuses, the plan names the real-edge
  refusal it uses instead, never a fake.
- Review focus tests (section 7): `test_a_repair_with_no_run_held_still_writes_and_warns`,
  `test_a_card_gone_from_the_board_is_left_out`, `test_a_story_the_record_lacks_reads_and_writes_nothing`.

## 7. Review focus (for the planner)

1. **No run held** (repair called outside a `hold`): the marks are still written and the warnings answered; the notice
   is refused by the store and ignored, no exception, no event.
2. **A subtask card deleted from the board** mid-run: `CardNotFoundError` leaves it out; the other subtasks are still
   repaired; no exception.
3. **A run or story the record does not hold** (wrong `run_id`, or a story with no row yet): `[]`, no card read, no
   write.
4. **A board status in another case** (`TODO`, `Done`): compared in lower case; `was` printed as the board gave it.
5. **A row written moments earlier in the same hold**: `load_run` sees it (covered by the first service test).

## 8. Out of scope

- Calling the repair from the lane, and joining its warnings to the lane outcome (Task 11.2, `lane_service.py`,
  `bootstrap/app.py`); wiring `MarkRepairService` in bootstrap.
- The proof at the real edge with a locked board database (Task 11.3).
- `RepositoryUpkeepService.reroll_stale_stories` is not changed; no story-card row in `missing_marks` (section 2).
- `RecordNotice`, the `warning` event kind and its storage (Task 1.1, already built).
- The deviations list and the test map (Task 12.1); the `run_id` keyword is a deviation from the plan's interface,
  not from `am`, so it is noted in the result, not in `engine-deviations.md`.
