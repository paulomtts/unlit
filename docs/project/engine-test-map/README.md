# The engine test map

This folder lists every `am` test of the code a milestone brings over, each against the `unlit` test or table row
that proves the same thing, or as `left` with the reason. A behaviour that no `unlit` test proves is a finding, not a
footnote. The maintainer reads the map to land each milestone.

- **Source.** `am` at commit `74cc2a0`.
- **Layout.** There is one file per `am` test file, named after it (`tests/test_census.py` is `test_census.md`). Each
  file has a `Source:` line (the `am` path and the card), `## Findings`, `## Where each class went` (or `name`),
  `## Tests` (columns `am test | verdict | unlit test | note`), and sometimes `## Added` or, in `test_reducers.md`,
  `## Carried from test_results.py`.
- **Verdicts.**
  - `moved`: the `unlit` test proves the same thing in the same shape, renamed at most.
  - `reshaped`: the same thing is proved in another shape, for example as a row of a table test or as two tests.
  - `carried`: the test comes over as it is, with its name and assertions kept.
  - `left`: nothing in this milestone proves it. The note gives the reason and, if it has one, the milestone that
    brings it.
  - `added`: an `unlit` test with no `am` test behind it.
- **Growth.** Milestone 1 wrote the rows below. Each of milestones 2 to 5 adds one file for each `am` test file it
  brings over, plus its own section like the next one.

## Milestone 1: the files mapped

`Tests` counts the test functions in the `am` file, not lines, so a `def test_` inside a string is not counted.
`Mapped` counts the rows whose verdict is not `left`. A `left` row that still names an `unlit` test proves the test
only in part, so it counts as `Left`. Each `am` test counts once, even when its row names several `unlit` tests. The
five rows of `test_reducers.md`'s `## Carried from test_results.py` count once, as tests of `test_results.py`.
`Added` counts the rows with the verdict `added`.

| Map | `am` test file | Card | Tests | Mapped | Left | Added |
|---|---|---|---|---|---|---|
| [test_errors.md](test_errors.md) | `tests/test_errors.py` | `2ce44800` | 3 | 1 | 2 | 6 |
| [test_stop.md](test_stop.md) | `tests/runtime/test_stop.py` | `2ce44800` | 9 | 9 | 0 | 2 |
| [test_limits.md](test_limits.md) | `tests/harness/test_limits.py` | `2ce44800` | 3 | 1 | 2 | 1 |
| [test_models.md](test_models.md) | `tests/test_models.py` | `bf3ca092` | 87 | 85 | 2 | 3 |
| [test_census.md](test_census.md) | `tests/test_census.py` | `18f9fc75` | 77 | 74 | 3 | 4 |
| [test_dag.md](test_dag.md) | `tests/test_dag.py` | `1608463b` | 101 | 101 | 0 | 8 |
| [test_phases.md](test_phases.md) | `tests/workflow/test_phases.py` | `a7d41c09` | 21 | 20 | 1 | 3 |
| [test_declared.md](test_declared.md) | `tests/workflow/test_declared.py` | `a7d41c09` | 10 | 0 | 10 | 0 |
| [test_integrate.md](test_integrate.md) | `tests/workflow/test_integrate.py` | `a7d41c09` | 10 | 0 | 10 | 0 |
| [test_task.md](test_task.md) | `tests/workflow/test_task.py` | `a7d41c09` | 30 | 0 | 30 | 0 |
| [test_results.md](test_results.md) | `tests/test_results.py` | `c21cfc5c` | 55 | 55 | 0 | 4 |
| [test_reducers.md](test_reducers.md) | `tests/steps/test_reducers.py` | `c386b8bf` | 100 | 98 | 2 | 9 |
| [test_loader.md](test_loader.md) | `tests/roles/test_loader.py` | `364e862b` | 37 | 37 | 0 | 0 |
| [test_critic_briefs.md](test_critic_briefs.md) | `tests/roles/test_critic_briefs.py` | `999747c8` | 6 | 6 | 0 | 0 |
| [test_document_briefs.md](test_document_briefs.md) | `tests/roles/test_document_briefs.py` | `999747c8` | 4 | 4 | 0 | 0 |
| [test_one_shot_briefs.md](test_one_shot_briefs.md) | `tests/roles/test_one_shot_briefs.py` | `999747c8` | 6 | 6 | 0 | 0 |
| [test_reviewer_brief.md](test_reviewer_brief.md) | `tests/roles/test_reviewer_brief.py` | `999747c8` | 6 | 6 | 0 | 0 |
| [test_prompt.md](test_prompt.md) | `tests/test_prompt.py` | `d461183c` | 87 | 82 | 5 | 0 |
| **Total** | | | 652 | 585 | 67 | 40 |

`test_declared.md`, `test_integrate.md` and `test_task.md` are `left` as a whole, for milestone 4. The code they test,
`workflow/task.py` and `workflow/integrate.py`, comes over with the steps and the runtime.

The brief maps (`test_critic_briefs.md`, `test_document_briefs.md`, `test_one_shot_briefs.md` and
`test_reviewer_brief.md`) prove text that the role files carry.

`test_loader.md` and `test_prompt.md` list their new tests as prose, with no `added` verdict, so the `Added` column
does not count them.

## Findings

Each entry gives the finding in short, then the milestone that should close it, then a link to the full text. "None,
by design" means the finding records a choice and leaves nothing to close.

**test_census.md**

1. `MilestoneNotFoundError`, `CensusOrderError`, `StoryNotFoundError` and `StoryBlockedError` reaching a command's
   `ok: false` envelope through `cli.HANDLED` is not proved. `unlit` proves only that each is a `ValueError`.
   Milestone 5. [test_census.md, Finding 1](test_census.md#findings)

**test_dag.md**

2. `DependencyCycleError` reaching a command's `ok: false` envelope is not proved. `am` did not prove it either.
   Milestone 5. [test_dag.md, Finding 1](test_dag.md#findings)

**test_models.md**

3. A new `RunConfig` no longer picks up the CLI's `--max-limit-wait` by itself, because the context variable did not
   come over. A config built without a value records `0.0`, and no test proves that the CLI default reaches a new run.
   Milestone 5. [test_models.md, Finding 1](test_models.md#findings)

**test_limits.md**

4. `read_tail` has no `unlit` test. Milestone 3. [test_limits.md, Finding 1](test_limits.md#findings)

**test_phases.md**

5. `Workflow.validate()` takes `role_errors` from its caller and no longer loads roles. No test proves that a real
   missing or broken bundle is refused, or that a `role_root` is honoured. Milestone 4.
   [test_phases.md, Finding 1](test_phases.md#findings)
6. `Workflow.validate()` takes `input_names` from its caller. `INPUT_NAMES` now exists, but no caller passes it yet,
   so no test proves that the real resolver table is the one checked. Milestone 4.
   [test_phases.md, Finding 2](test_phases.md#findings)

**test_results.md**

7. Closed by 03.1.4.3 (`c386b8bf`). The five tests showing that dumped results pass or fail the real gates are carried;
   see [test_reducers.md, `## Carried from test_results.py`](test_reducers.md#carried-from-test_resultspy).
   [test_results.md, Finding 1](test_results.md#findings)
8. The class docstrings were rewritten to state the contract, so each model's JSON Schema `description` differs from
   `am`'s, and no test pins the class descriptions. None, by design.
   [test_results.md, Finding 2](test_results.md#findings)
9. `resolve_result_model` lives in `application/logic/` with a type parameter, because `domain/` holds classes only.
   None, by design. [test_results.md, Finding 3](test_results.md#findings)

**test_reducers.md**

10. The placeholder words cannot be reached at the shipped floor of 60. Deleting the placeholder half of the check
    would fail no `unlit` test. None, by design (`unlit` does not rewrite a module's constants in a test).
    [test_reducers.md, Finding 1](test_reducers.md#findings)
11. An infinite count renders as `inf`, not `Infinity`. It is carried as it is and pinned. None, by design.
    [test_reducers.md, Finding 2](test_reducers.md#findings)
12. `review_blockers_gate` renders non-string blockers with Python `str`. It is carried as it is and pinned. None, by
    design. [test_reducers.md, Finding 3](test_reducers.md#findings)
13. The five tests that `test_results.md` left are carried here, and `test_results.md` now points to them. None,
    because this records a carry. [test_reducers.md, Finding 4](test_reducers.md#findings)
14. `review_blockers_gate` raises `TypeError` on a truthy `unresolved_blockers` with no iteration. It is carried as it
    is and pinned. None, by design. [test_reducers.md, Finding 5](test_reducers.md#findings)

**test_loader.md**

15. The role files are 27 data files, not 29, and they were copied byte for byte. None, by design (see milestone-wide
    finding 1). [test_loader.md, Finding 1](test_loader.md#findings)
16. The entry points are renamed to methods of `PackagedRoleFiles`. None, by design.
    [test_loader.md, Finding 2](test_loader.md#findings)
17. `RoleFiles` has no use case yet, so its port test proves the fake and not the adapter. The map names no milestone:
    whichever milestone first gives `RoleFiles` a use case closes it.
    [test_loader.md, Finding 3](test_loader.md#findings)
18. Packaging and byte identity are proved by a command (`uv build --wheel`, `diff -r`), not by a test. None, by
    design. [test_loader.md, Finding 4](test_loader.md#findings)
19. The loader's callers in `am` are not rows of this map. `prompt.py` and the brief tests came over with `d461183c`
    and `999747c8`. `dispatch.py` and `workflow/phases.py`'s loading belong to milestone 4, and `harness/claude.py`
    belongs to milestone 3. [test_loader.md, Finding 5](test_loader.md#findings)
20. A missing file's `RoleBundleError` has no `__cause__`. None, by design.
    [test_loader.md, Finding 6](test_loader.md#findings)

**test_critic_briefs.md**

21. No needle names a tool, and the bundles are unchanged. None, by design.
    [test_critic_briefs.md, Finding 1](test_critic_briefs.md#findings)
22. `VALIDATED_MARKER` is a literal in the test until `plan_check` comes over. Then the test should import it.
    Milestone 4. [test_critic_briefs.md, Finding 2](test_critic_briefs.md#findings)
23. The critics are told to fold fixes into the file, but their policy grants no `Edit` or `Write`. This is an open
    point that is pinned, not resolved. The map names no milestone.
    [test_critic_briefs.md, Finding 3](test_critic_briefs.md#findings)
24. The policy test overlaps the loader's model test and is carried. None, by design.
    [test_critic_briefs.md, Finding 4](test_critic_briefs.md#findings)

**test_document_briefs.md**

25. No needle names a tool, and the bundles are unchanged. None, by design.
    [test_document_briefs.md, Finding 1](test_document_briefs.md#findings)

**test_one_shot_briefs.md**

26. No needle names a tool, and the bundles are unchanged. None, by design.
    [test_one_shot_briefs.md, Finding 1](test_one_shot_briefs.md#findings)
27. One `am` test is split in two, one per role, and a duplicated assertion is dropped. None, by design.
    [test_one_shot_briefs.md, Finding 2](test_one_shot_briefs.md#findings)
28. The helpers `normalised` and `rule_span` are public. None, by design.
    [test_one_shot_briefs.md, Finding 3](test_one_shot_briefs.md#findings)

**test_reviewer_brief.md**

29. No needle names a tool, and the bundles are unchanged. None, by design.
    [test_reviewer_brief.md, Finding 1](test_reviewer_brief.md#findings)
30. One test is renamed so that its name does not name the tool. None, by design.
    [test_reviewer_brief.md, Finding 2](test_reviewer_brief.md#findings)
31. The policy test overlaps the loader's model test and is carried. None, by design.
    [test_reviewer_brief.md, Finding 3](test_reviewer_brief.md#findings)
32. Needle loops are list comprehensions that must come out empty. None, by design.
    [test_reviewer_brief.md, Finding 4](test_reviewer_brief.md#findings)

**test_prompt.md**

33. No caller fills `repo_documents` from `RepoDocReader` yet, so no test proves the read and the formatting
    together. Milestone 4. [test_prompt.md, Finding 1](test_prompt.md#findings)
34. An unreadable document's `EngineError` has no `__cause__`. None, by design.
    [test_prompt.md, Finding 2](test_prompt.md#findings)
35. `RenderedPrompt.write` and its three tests are left, so no test proves that the prompt reaches disk. Milestone 4.
    [test_prompt.md, Finding 3](test_prompt.md#findings)
36. No test proves that the stem a caller passes to `expand_writes` is `task_stem(card)`. The map names no milestone:
    the milestone that brings the caller closes it. [test_prompt.md, Finding 4](test_prompt.md#findings)
37. `dispatch`'s reuse of `FEEDBACK_HEADING` and its `_append_feedback` are left. Milestone 4.
    [test_prompt.md, Finding 5](test_prompt.md#findings)
38. That the real `review` phase declares `plan_hash` is left, together with `TASK`. Milestone 4.
    [test_prompt.md, Finding 6](test_prompt.md#findings)
39. "Composing a contract creates no file" is not a test. A reviewer reads `brief.py` to check it. None, by design.
    [test_prompt.md, Finding 7](test_prompt.md#findings)
40. No `pygents` import is held by `xarch check --strict`, not by a test. None, by design.
    [test_prompt.md, Finding 8](test_prompt.md#findings)
41. `compose_brief`'s `result_model` is typed as the `ResultSchema` protocol. None, by design.
    [test_prompt.md, Finding 9](test_prompt.md#findings)
42. No text that an agent sees changed. None, by design. [test_prompt.md, Finding 10](test_prompt.md#findings)
43. The resolvers take `(phase, name, context)`, not a request record. None, by design.
    [test_prompt.md, Finding 11](test_prompt.md#findings)
44. Needle loops became rows or columns. None, by design. [test_prompt.md, Finding 12](test_prompt.md#findings)
45. The closing paragraph records that `INPUT_NAMES` and the embedded result schemas now exist, which
    `test_phases.md` Finding 2, `test_loader.md` Finding 5 and `test_results.md` Finding 2 were waiting for. None,
    because this records a fact. [test_prompt.md, closing paragraph of Findings](test_prompt.md#findings)

`test_errors.md`, `test_stop.md`, `test_declared.md`, `test_integrate.md` and `test_task.md` have no findings.

### Milestone-wide findings

1. The design says the role files are 29 data files (design l. 118). The `am` pin's `src/agent_manager/roles/bundles/`
   holds 27 files, and `unlit` carries those 27 (`test_loader.md`, Finding 1).
2. The design puts the board interface and its in-memory fake in milestone 1 (design l. 171, l. 155-158). This
   milestone's tree declares no engine board port: that is card 03.1.2.1 (`41de951f`), which is not merged into this
   tree, and its map (`test_fake_board.md`) is not in this folder. The milestone cannot land until that map is here and
   has its row in the table above.
3. The `am` meta tests (the last group of `## Not yet brought over`) have no milestone. The design's table (l. 142-148)
   does not name them.

Here "design" means `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md`.

## Milestone 2: the files mapped

Counted as in milestone 1. Later milestone-2 cards add their rows to this table.

| Map | `am` test file | Card | Tests | Mapped | Left | Added |
|---|---|---|---|---|---|---|
| [test_paths.md](test_paths.md) | `tests/test_paths.py` | `182836c9` | 57 | 33 | 24 | 4 |
| [test_projects.md](test_projects.md) | `tests/store/test_projects.py` | `182836c9` | 11 | 8 | 3 | 1 |
| [test_db.md](test_db.md) | `tests/store/test_db.py` | `37cf6efa`, `36516290` | 79 | 60 | 19 | 21 |
| [test_contention.md](test_contention.md) | `tests/store/test_contention.py` | `36516290` | 6 | 6 | 0 | 0 |
| [test_journal.md](test_journal.md) | `tests/store/test_journal.py` | `0a1acfbb` | 39 | 21 | 18 | 10 |
| [test_events.md](test_events.md) | `tests/store/test_events.py` | `3a2200ef`, `957604eb` | 67 | 64 | 3 | 7 |
| [test_leases.md](test_leases.md) | `tests/store/test_leases.py` | `67ce9cf4`, `0eefeca7`, `8842d47a`, `ec1565e2` | 28 | 22 | 6 | 21 |
| [test_checkpoints.md](test_checkpoints.md) | `tests/store/test_checkpoints.py` | `2e6e336b`, `8842d47a` | 9 | 4 | 5 | 16 |
| [test_outbox.md](test_outbox.md) | `tests/store/test_outbox.py` | `2e6e336b`, `8842d47a` | 14 | 9 | 5 | 10 |
| [test_writer.md](test_writer.md) | `tests/store/test_writer.py` | `0eefeca7`, `fcd8d458`, `8842d47a`, `ec1565e2`, `599ac420` | 85 | 77 | 8 | 32 |
| [test_store.md](test_store.md) | `tests/test_store.py` | `0eefeca7`, `fcd8d458`, `8842d47a`, `ec1565e2`, `599ac420` | 234 | 222 | 12 | 0 |
| [test_control.md](test_control.md) | `tests/test_control.py` | `ec1565e2` | 40 | 38 | 2 | 2 |
| [test_replay.md](test_replay.md) | `tests/store/test_replay.py` | `9273e8a7` | 5 | 1 | 4 | 21 |
| [test_queries.md](test_queries.md) | `tests/store/test_queries.py` | `4f9f6e54`, `301fb10c`, `957604eb` | 27 | 22 | 5 | 19 |
| [test_cli.md](test_cli.md) | `tests/test_cli.py` | `67137ec6`, `301fb10c`, `957604eb`, `d47a4cd8`, `81e48b56` | 648 | 231 | 417 | 0 |
| [test_cli_read_only.md](test_cli_read_only.md) | `tests/test_cli_read_only.py` | `67137ec6`, `301fb10c`, `957604eb`, `d47a4cd8`, `81e48b56` | 32 | 26 | 6 | 0 |
| [test_backup.md](test_backup.md) | `tests/store/test_backup.py` | `c9e05028` | 17 | 17 | 0 | 4 |
| [test_cli_backup.md](test_cli_backup.md) | `tests/test_cli_backup.py` | `c9e05028` | 5 | 5 | 0 | 0 |
| [outside_proof.md](outside_proof.md) | — (the recordings of milestone 0) | `f2717cab` | — | 309 | 81 | 0 |

The `outside_proof.md` row counts reads, not tests: it maps no `am` test file, so `Tests` is `—`; `Mapped` is its 309
driven reads and `Left` its 81 reads not proved (69 `NOT_PROVED` entries).

### Milestone 2 findings

**test_paths.md**

1. `project_digest` no longer resolves its argument, and no `unlit` caller exists yet to prove a caller resolves
   first. Milestones 3 and 5. [test_paths.md, Finding 1](test_paths.md#findings)
2. No `unlit` code yet builds `StoreLayout(settings.data_dir)`, so `runs.db` beside `unlit.db` in the built app is not
   proved. Carried to test_db.md Finding 5 (item 14 below). [test_paths.md, Finding 2](test_paths.md#findings)
3. The data folder is `unlit` and the default backup `unlit-<stamp>.db`; milestone 0's recordings show the `am` names,
   which the milestone-2 outside proof must map. None, by design. [test_paths.md, Finding 3](test_paths.md#findings)
4. `highest_attempt` creates the run's folder and counts a plain file; `recorded_attempts` does neither. Carried and
   pinned. None, by design. [test_paths.md, Finding 4](test_paths.md#findings)
5. A naive `now` is read as local time; not pinned. None, by design. [test_paths.md, Finding 5](test_paths.md#findings)
6. `data_dir()` is split between `Settings` and `LocalRunTree`. None, by design.
   [test_paths.md, Finding 6](test_paths.md#findings)

**test_projects.md**

7. `resolve` is renamed `register`. None, by design. [test_projects.md, Finding 1](test_projects.md#findings)
8. `DbProjects` takes the `SqliteClient` and joins the caller's transaction; alone, its insert is rolled back. None, by
   design. [test_projects.md, Finding 2](test_projects.md#findings)
9. The tests open `runs.db` with `RUN_PROJECTS` only; the real schema is `RunsDatabase`'s `SCHEMA`, and joining
   `DbProjects` to it is item 13 below. [test_projects.md, Finding 3](test_projects.md#findings)

**test_db.md**

10. `_ADDED_COLUMNS` is not brought over: a `runs.db` lacking `phases.detail` or `runs.milestone_id` would not gain
    them. Flagged for the maintainer; none if accepted. [test_db.md, Finding 1](test_db.md#findings)
11. `RunsDatabase` is given the file; `open_db` has no `root`. None, by design.
    [test_db.md, Finding 2](test_db.md#findings)
12. The WAL retry's clock and sleep are injected; the tests count pauses. None, by design.
    [test_db.md, Finding 3](test_db.md#findings)
13. `DbProjects` on a `RunsDatabase` file is proved through `DbRunStore.open`. Closed by card `0eefeca7`.
    [test_db.md, Finding 4](test_db.md#findings)
14. No `bootstrap/` code opens `runs.db` beside `unlit.db`. The first card whose application code opens the store.
    [test_db.md, Finding 5](test_db.md#findings)
15. `StoreBusyError` is raised by `BusyRetry.run`. Closed by card 03.2.1.3.
    [test_db.md, Finding 6](test_db.md#findings)
16. `StoreSchemaError` takes the known version as an argument. None, by design.
    [test_db.md, Finding 7](test_db.md#findings)
17. The retry budget, clock, sleep and draw are given to `BusyRetry`; `StoreBusyError` names the budget it is given.
    None, by design. [test_db.md, Finding 8](test_db.md#findings)
18. Closed by card 03.2.2.3. [test_db.md, Finding 9](test_db.md#findings)
19. `iso` lives in `kernel/logic/`; `DbLeases`, `DbCheckpoints` and `DbOutbox` are its production callers, the others
    come later. None, by design. [test_db.md, Finding 10](test_db.md#findings)
20. `DbRunStore` uses `BusyRetry` and `immediate` (card `0eefeca7`); `read_snapshot` has no user yet, and no
    `bootstrap/` code builds `BusyRetry`: the first card whose application code opens the store. None, by design.
    [test_db.md, Finding 11](test_db.md#findings)

**test_contention.md**

21. The contention tests run on raw SQL, not the store; through the store, `run_seq` and the event line after a
    busy re-run, a failed row write or under concurrent callers (card `fcd8d458`), and `load_run` and
    `replay_events` after a retry or an abandoned store (card `599ac420`), are proved. Closed by card `599ac420`.
    [test_contention.md, Finding 1](test_contention.md#findings)
22. The soak tests are outside `uv run pytest -q`; they are run with `uv run pytest tests/soak -q`. None, by design.
    [test_contention.md, Finding 2](test_contention.md#findings)
23. The test sets the write connection's `PRAGMA busy_timeout`; `RunsDatabase`'s 30 s against the 10 s retry deadline
    is the parent story's. Flagged for the maintainer. [test_contention.md, Finding 3](test_contention.md#findings)
24. A soak test may import only `adapters/` and `bootstrap/`, so the soak file writes its own `BEGIN IMMEDIATE` job
    and busy check; `immediate` and `is_busy` are proved by the unit tests. Flagged for the maintainer; none if
    accepted. [test_contention.md, Finding 4](test_contention.md#findings)

**test_journal.md**

25. No production code reads a journal file yet, so `JournalFile` has no port. The card that first uses it adds the
    port; if none does, the parent story decides whether it stays. Flagged for the maintainer.
    [test_journal.md, Finding 1](test_journal.md#findings)
26. The envelope's users (`store/events.py`, `store/replay.py`, `store/writer.py`, the CLI's read side, `dispatch.py`)
    come with later cards; until then the frozen line is proved by the unit tests only, and against `am`'s real output
    by the milestone's outside proof. None, by design. [test_journal.md, Finding 2](test_journal.md#findings)
27. The decision whether a decoded line is kept, skipped or an error moved onto `JournalLine.from_record`, because an
    adapter may not import `pydantic`. None, by design. [test_journal.md, Finding 3](test_journal.md#findings)
28. The reader reads the file whole through `LocalFiles.read_text` and cuts it at `\n` only, as `readlines()` did.
    None, by design. [test_journal.md, Finding 4](test_journal.md#findings)
29. Four source-scan tests are left; `xarch check --strict` holds what they held. None, by design.
    [test_journal.md, Finding 5](test_journal.md#findings)
30. The fourteen `read_verbatim` tests are left: `migrate` is not brought over. None, by design.
    [test_journal.md, Finding 6](test_journal.md#findings)
31. `ts_text` is `JournalLine.ts_text`, a static method, because `domain/` holds no top-level function. None, by
    design. [test_journal.md, Finding 7](test_journal.md#findings)

**test_events.md**

32. No production code uses `DbEvents` yet, so it has no port. The card that first uses it adds one. None, by design.
    [test_events.md, Finding 1](test_events.md#findings)
33. `DbEvents` takes the `SqliteClient` and joins the caller's transaction; alone, its insert is rolled back. Flagged
    for the maintainer. [test_events.md, Finding 2](test_events.md#findings)
34. `SqliteClient` enforces `events.project_id`'s foreign key, which `am` never did: an event naming no `projects` row
    is refused. Flagged for the maintainer. [test_events.md, Finding 3](test_events.md#findings)
35. `DbEvents` on the writer's connection is proved through `record_*` (card `fcd8d458`); this joins item 13 above.
    `load_run` and `replay_events` are proved on the read connection by card `599ac420`. Closed by card `599ac420`.
    [test_events.md, Finding 4](test_events.md#findings)
36. `journal_line` is `EventRow.journal_line`, a method, because `domain/` holds no top-level function. None, by
    design. [test_events.md, Finding 5](test_events.md#findings)
37. Three source-scan tests are left; `xarch check --strict` holds what they held. None, by design.
    [test_events.md, Finding 6](test_events.md#findings)

**test_leases.md**

38. No production code uses `DbLeases` yet, so it has no port. The card that first uses it adds one. None, by design.
    [test_leases.md, Finding 1](test_leases.md#findings)
39. `DbLeases` takes the `SqliteClient` and joins the caller's transaction; alone, its write is rolled back. Flagged
    for the maintainer. [test_leases.md, Finding 2](test_leases.md#findings)
40. `SqliteClient` enforces the `project_id` foreign key of `run_leases`, `run_claims` and `run_controls`, which `am`
    never did: a lease or a control request naming no `projects` row is refused. Flagged for the maintainer.
    [test_leases.md, Finding 3](test_leases.md#findings)
41. `Store`'s `pending_controls` comparison and the lease ids among its eighteen delegations are proved by behaviour through `DbRunStore` (card `ec1565e2`), as the checkpoint and outbox ids were (card `8842d47a`). Closed by card `ec1565e2`.
    [test_leases.md, Finding 4](test_leases.md#findings)
42. `LeaseLostError` is raised by `DbRunStore`'s fence. Closed by card `0eefeca7`.
    [test_leases.md, Finding 5](test_leases.md#findings)
43. `is_live` stays injected in `DbLeases`; `control.lease_is_live` is `LeaseRow.is_live`, wired by `Lease`. Closed by card `ec1565e2`.
    [test_leases.md, Finding 6](test_leases.md#findings)
44. Five source-scan tests are left; `xarch check --strict` holds what they held. None, by design.
    [test_leases.md, Finding 7](test_leases.md#findings)

**test_checkpoints.md**

45. No production code uses `DbCheckpoints` yet, so it has no port. The card that first uses it adds one. None, by
    design. [test_checkpoints.md, Finding 1](test_checkpoints.md#findings)
46. `DbCheckpoints` takes the `SqliteClient` and joins the caller's transaction; alone, its write is rolled back.
    Flagged for the maintainer. [test_checkpoints.md, Finding 2](test_checkpoints.md#findings)
47. `SqliteClient` enforces the `project_id` foreign key of `checkpoints` and `checkpoint_floors`, which `am` never
    did: a checkpoint naming no `projects` row is refused. Flagged for the maintainer.
    [test_checkpoints.md, Finding 3](test_checkpoints.md#findings)
48. `Store`'s checkpoint readers answer as `DbCheckpoints`'s. Closed by card `8842d47a`.
    [test_checkpoints.md, Finding 4](test_checkpoints.md#findings)
49. `latest_open_checkpoint`'s canceled-run checks, in both spellings, had no `am` test; they are added. None.
    [test_checkpoints.md, Finding 5](test_checkpoints.md#findings)
50. Five source-scan tests are left; `xarch check --strict` holds what they held. None, by design.
    [test_checkpoints.md, Finding 6](test_checkpoints.md#findings)

**test_outbox.md**

51. No production code uses `DbOutbox` yet, so it has no port. The card that first uses it adds one. None, by design.
    [test_outbox.md, Finding 1](test_outbox.md#findings)
52. `DbOutbox` takes the `SqliteClient` and joins the caller's transaction; alone, its write is rolled back. Flagged
    for the maintainer. [test_outbox.md, Finding 2](test_outbox.md#findings)
53. `SqliteClient` enforces `board_comments.project_id`'s foreign key, which `am` never did: a comment naming no
    `projects` row is refused. Flagged for the maintainer. [test_outbox.md, Finding 3](test_outbox.md#findings)
54. `Store.pending_comments` answers as `DbOutbox`'s. Closed by card `8842d47a`.
    [test_outbox.md, Finding 4](test_outbox.md#findings)
55. "Never queries" with an empty `card_ids` is proved as written, on a closed given connection, and without one as
    "never opens the database". None. [test_outbox.md, Finding 5](test_outbox.md#findings)
56. An `abandoned` row can still be posted, and failures keep counting on `posted` and `abandoned` rows, as in `am`;
    whether a late post should win is `comments.py`'s question (milestone 5). Flagged for the maintainer.
    [test_outbox.md, Finding 6](test_outbox.md#findings)
57. Five source-scan tests are left; `xarch check --strict` holds what they held. None, by design.
    [test_outbox.md, Finding 7](test_outbox.md#findings)

**test_writer.md**

58. No application code uses `DbRunStore`, so it has no port; the first card whose application code uses it adds `RunStore`. None, by design.
    [test_writer.md, Finding 1](test_writer.md#findings)
59. `submit`, `read`, `waiting` and `inherit_across_fork` are public, so tests reach no private name. Flagged for the maintainer.
    [test_writer.md, Finding 2](test_writer.md#findings)
60. `bind_lease` comes with this card, because the fence cannot be proved without a bound token. Flagged for the maintainer.
    [test_writer.md, Finding 3](test_writer.md#findings)
61. The writing connection is the store's `SqliteClient` connection on the writer thread, with `RunsDatabase`'s 30 s busy wait set on it and foreign keys on; no `connection` property. Flagged for the maintainer.
    [test_writer.md, Finding 4](test_writer.md#findings)
62. No in-memory store can be built, so `am:851` and `_main_file` are left. Flagged for the maintainer.
    [test_writer.md, Finding 5](test_writer.md#findings)
63. A failed `COMMIT` leaves its transaction open, as in `am`; reported, not fixed. Flagged for the maintainer.
    [test_writer.md, Finding 6](test_writer.md#findings)
64. The at-fork hook is proved by a forked-child test in the default gate, not an opt-in soak test; `inherit_across_fork` and weak tracking are proved without a fork. Flagged for the maintainer.
    [test_writer.md, Finding 7](test_writer.md#findings)
65. `_log` came with card `ec1565e2`; `_node_lines` is `DbRunStore._node_lines`. Closed by card `599ac420`.
    [test_writer.md, Finding 8](test_writer.md#findings)
66. The writer thread is named `unlit-store-writer-<run_id>`. None, by design.
    [test_writer.md, Finding 9](test_writer.md#findings)
67. `open` takes `now` and `projects` instead of reading the clock and resolving the path itself. None, by design.
    [test_writer.md, Finding 10](test_writer.md#findings)
68. Seven source-scan tests are left; `xarch check --strict` holds what they held. None, by design.
    [test_writer.md, Finding 11](test_writer.md#findings)
69. Three rows were `left` for card 03.2.5.1; card `599ac420` mapped them. Closed by card `599ac420`.
    [test_writer.md, Finding 12](test_writer.md#findings)
70. `DbRunStore` takes `leases`, `retry` and, in `open`, `projects` as parameters, because only `bootstrap/` may build an adapter; `retry` has no default. Flagged for the maintainer.
    [test_writer.md, Finding 13](test_writer.md#findings)
71. A child forked while the parent's writer is inside a transaction can never write the parent's `runs.db`; the forked-child test writes the child's own store to a second file. Flagged for the maintainer.
    [test_writer.md, Finding 14](test_writer.md#findings)
72. `_insert_event` stamps the event with an injected `Clock`, read inside the job, so a busy re-run reads it again. Flagged for the maintainer.
    [test_writer.md, Finding 15](test_writer.md#findings)
73. The five row writers are a sibling adapter, `DbRunRows`, with public `write_*`; `_text` is its private helper; the SQL is `am`'s. Flagged for the maintainer.
    [test_writer.md, Finding 16](test_writer.md#findings)
74. `DbRunStore` and `open` take `events`, `rows` and `clock` after `leases`; `open` keeps `now` for the `projects` row. Flagged for the maintainer.
    [test_writer.md, Finding 17](test_writer.md#findings)
75. A failing row write and a busy re-run are forced through public input (a `RAISE(ABORT)` trigger, a `DbEvents` subclass), not by monkeypatching private writers. Flagged for the maintainer.
    [test_writer.md, Finding 18](test_writer.md#findings)
76. `_record` is inlined into each `record_*`'s job, because `guards.no-callbacks` refuses a call of a callable parameter; behaviour unchanged. Flagged for the maintainer.
    [test_writer.md, Finding 19](test_writer.md#findings)
77. The five readers of `DbCheckpoints` and `DbOutbox` take a keyword-only `connection`, so the store reads on its read connection; without it they read as before. Flagged for the maintainer.
    [test_writer.md, Finding 20](test_writer.md#findings)
78. `DbRunStore` and `open` take `checkpoints` and `outbox` after `rows`, both over the store's `client`. Flagged for the maintainer.
    [test_writer.md, Finding 21](test_writer.md#findings)
79. `am:670`'s read delegations are proved by behaviour (a read during a held write, a read inside a job, reads beside a busy writer), not a spy. Flagged for the maintainer.
    [test_writer.md, Finding 22](test_writer.md#findings)

**test_store.md**

80. The fence, the closed store and the writer thread are proved through `submit`, `record_*`, the checkpoint and comment writers and `rebuild_from_events`. Closed by card `599ac420`.
    [test_store.md, Finding 1](test_store.md#findings)
81. `:2105`'s spy on `Store._conn.close` is replaced by a closed-connection check after the writer thread ends. None, by design.
    [test_store.md, Finding 2](test_store.md#findings)
82. No row is `left` for a card of milestone 2. Closed by card `599ac420`.
    [test_store.md, Finding 3](test_store.md#findings)
83. No `store/db.py`, `leases.py` or `checkpoints.py` test is wholly unproved; the `store/queries.py` reads of the four proved in part are proved through the store and `RunQueries`. Closed by card `599ac420`.
    [test_store.md, Finding 4](test_store.md#findings)

**test_writer.md (card `ec1565e2`)**

84. The lease methods are unfenced, as in `am`: a stale token writes nothing, silently. None, by design.
    [test_writer.md, Finding 23](test_writer.md#findings)
85. `_record_claim_conflict` warns on `unlit.modules.runstore.adapters.db_run_store`. None, by design.
    [test_writer.md, Finding 24](test_writer.md#findings)

**test_control.md**

86. The live control is an adapter, not a service; the `runs` module reaches it through a port its card adds. Flagged
    for the maintainer. [test_control.md, Finding 1](test_control.md#findings)
87. No port; the process probe is `LocalProcesses` in `infra/` (an adapter must reach `infra/` or a `contract/`), proved
    through `Lease`. Flagged for the maintainer. [test_control.md, Finding 2](test_control.md#findings)
88. `lease_is_live` is `LeaseRow.is_live`; `Lease` asks the probe first, also for another host's row. Flagged for the
    maintainer. [test_control.md, Finding 3](test_control.md#findings)
89. `clock`, `ids` and `processes` are required, never defaulted to the real ones. Flagged for the maintainer.
    [test_control.md, Finding 4](test_control.md#findings)
90. `DbLeases.pending_controls` takes a keyword-only `connection`. Flagged for the maintainer.
    [test_control.md, Finding 5](test_control.md#findings)
91. `apply_pending`, `watch`, `controlled` are methods of `LiveControl` (`parts.adapters.holds`). Flagged for the
    maintainer. [test_control.md, Finding 6](test_control.md#findings)
92. `card_claim`, `branch_claim` are static methods of `ClaimRow` (`parts.domain.holds`). Flagged for the maintainer.
    [test_control.md, Finding 7](test_control.md#findings)
93. `am`'s proxies are reshaped into `DbLeases` and `DbRunStore` subclasses through the real retry; `threading.excepthook`
    is the one hook replaced. Flagged for the maintainer. [test_control.md, Finding 8](test_control.md#findings)
94. `:356`'s no-`sqlite3` scan is left; no rule pins it. Flagged for the maintainer.
    [test_control.md, Finding 9](test_control.md#findings)
95. The heartbeat thread and the logger are named for `unlit`. None, by design.
    [test_control.md, Finding 10](test_control.md#findings)

**test_replay.md**

96. `am`'s `test_replay.py` proves no replay behaviour; `am` proves it through `Store` in `tests/test_store.py`, which
    is not brought over. This card proves `replay` and `diverging` directly; the `test_store.py` rows belong to the
    card that brings over `store/writer.py`. The `test_store.py` rows are mapped by card `599ac420`. Closed by card
    `599ac420`. [test_replay.md, Finding 1](test_replay.md#findings)
97. `replay` and `diverging` are pure, yet sit in `adapters/`, the only runstore part that may import `runs`' contract;
    moving `runs`' records to `kernel/` is the maintainer's call. Flagged for the maintainer.
    [test_replay.md, Finding 2](test_replay.md#findings)
98. No application code uses `RunReplay`; its first user is `DbRunStore`, an adapter, so it has no port. None, by design.
    [test_replay.md, Finding 3](test_replay.md#findings)
99. `_NODE_MODELS` lost its `pydantic.BaseModel` annotation; a `ValidationError` still propagates, caught as
    `ValueError`. None, by design. [test_replay.md, Finding 4](test_replay.md#findings)
100. A non-node line handed to `replay` is read as an attempt line; `DbRunStore` filters by `NODE_KINDS` first. Closed by
    card `599ac420`. [test_replay.md, Finding 5](test_replay.md#findings)
101. `ProjectionDivergedError`'s message names `rebuild_from_events(..., force=True)`, which `DbRunStore` has. Closed by
    card `599ac420`. [test_replay.md, Finding 6](test_replay.md#findings)
102. Four source-scan tests are left; `xarch check --strict` holds what they held. None, by design.
    [test_replay.md, Finding 7](test_replay.md#findings)

**test_queries.md**

103. `am`'s `test_queries.py` proves `list_runs`' paging and scoping but not `progress`, `card_id`, `story_id`,
    `load_run`, `run_status`, `run_config` or most of `latest_run_id`, which `am` proves through `Store` in
    `tests/test_store.py`; this card proves them directly, and the `test_store.py` rows belong to the card that brings
    over `store/writer.py`. Flagged for the maintainer. The `test_store.py` rows are mapped by card `599ac420`. Closed by card
    `599ac420`. [test_queries.md, Finding 1](test_queries.md#findings)
104. `RunSummary.status` is typed by `RunStatus`, a copy of `runs`' `Status` in runstore's `domain/`, pinned equal by a
    test; moving `Status` to `kernel/` is the maintainer's call, with finding 97. Flagged for the maintainer.
    [test_queries.md, Finding 2](test_queries.md#findings)
105. No application code uses `RunQueries`; its first user is `DbRunStore`, an adapter, so it has no port, and `RunLease` is
    never filled here. None, by design. [test_queries.md, Finding 3](test_queries.md#findings)
106. `SqliteClient` enforces `runs.project_id`'s foreign key, so a run naming no `projects` row is pinned with foreign
    keys off. None, by design. [test_queries.md, Finding 4](test_queries.md#findings)
107. `RunQueries` joins the caller's `connect()` block where `am` took a connection; `load_run` runs on a
    `RunsDatabase` read connection through `DbRunStore` and on any given connection. Closed by card `599ac420`. [test_queries.md, Finding 5](test_queries.md#findings)
108. Five tests are left: three source scans, which `xarch check --strict` holds, and two patch seams, which go with
    `store/writer.py`, `cli.py` and `orchestrate.py`. None, by design. [test_queries.md, Finding 6](test_queries.md#findings)

**test_writer.md (card `599ac420`)**

109. `DbEvents.run_lines` and `RunQueries.load_run` take a keyword-only `connection`. Flagged for the maintainer.
    [test_writer.md, Finding 25](test_writer.md#findings)
110. `DbRunStore` and `open` take `queries` and `replay` after `outbox`. Flagged for the maintainer.
    [test_writer.md, Finding 26](test_writer.md#findings)

**test_store.md (card `599ac420`)**

111. `_delete_run` is `DbRunRows.delete_run`, so `DbRunStore` holds no projection SQL. Flagged for the maintainer.
    [test_store.md, Finding 5](test_store.md#findings)
112. The store's two new parameters, as item 110. Flagged for the maintainer.
    [test_store.md, Finding 6](test_store.md#findings)
113. `am`'s spies and saboteur are collaborator subclasses handed to the store. None, by design.
    [test_store.md, Finding 7](test_store.md#findings)
114. `:519`'s journal file is the `StoreLayout` path. None, by design. [test_store.md, Finding 8](test_store.md#findings)
115. "Creates no run directory" is `_files` unchanged under `tmp_path`. None, by design.
    [test_store.md, Finding 9](test_store.md#findings)
116. A rebuild returns attempts in journal order, `load_run` by `n`. Flagged for the maintainer.
    [test_store.md, Finding 10](test_store.md#findings)

**test_cli.md (card `67137ec6`)**

117. The two refusal texts that named `agent-manager runs` name `unlit runs`. None, by design.
    [test_cli.md, Finding 1](test_cli.md#findings)
118. `DbStatusReader` hands the application `run.model_dump()`; the logic works over plain dicts. None, by design.
    [test_cli.md, Finding 2](test_cli.md#findings)
119. `now` is read once, before the snapshot. None, by design. [test_cli.md, Finding 3](test_cli.md#findings)
120. Liveness reaches the adapter as a predicate. None, by design. [test_cli.md, Finding 4](test_cli.md#findings)
121. The adapter catches `ValueError` for pydantic's `ValidationError`. None, by design.
    [test_cli.md, Finding 5](test_cli.md#findings)
122. `MigrationRequiredError` rows are left. None, by design. [test_cli.md, Finding 6](test_cli.md#findings)
123. No acceptance test shows a recorded run through the real wiring. Story S6.
    [test_cli.md, Finding 7](test_cli.md#findings)
124. "Never opens a journal" is "no file under the data folder is read or created". None, by design.
    [test_cli.md, Finding 8](test_cli.md#findings)
125. `render`, `ok_envelope`, `error_envelope` and `resolve_repo_dir`'s tests are mapped with `status`. None, by
    design. [test_cli.md, Finding 9](test_cli.md#findings)
126. The folder port's method is `locate`, not `resolve`, because the profile bans a `.resolve()` call by name in a test
    of `adapters/`. Flagged for the maintainer. [test_cli.md, Finding 10](test_cli.md#findings)

**test_cli_read_only.md (card `67137ec6`)**

127. `migrate`, the migration marker and `export` rows are left. None, by design.
    [test_cli_read_only.md, Finding 1](test_cli_read_only.md#findings)
128. As item 123. [test_cli_read_only.md, Finding 2](test_cli_read_only.md#findings)

**test_cli.md (card `301fb10c`)**

129. `--before`'s scoped refusal names `unlit runs`. None, by design. [test_cli.md, Finding 11](test_cli.md#findings)
130. `runs` reads `now` once in the service, before the snapshot. None, by design.
    [test_cli.md, Finding 12](test_cli.md#findings)
131. `CliError` is defined in `runstore` with `am`'s class name, because the envelope's `type` is the class name.
    Flagged for the maintainer. [test_cli.md, Finding 13](test_cli.md#findings)
132. No acceptance test lists a recorded run through the real wiring. Story S6.
    [test_cli.md, Finding 14](test_cli.md#findings)

**test_cli_read_only.md (card `301fb10c`)**

133. As item 132. [test_cli_read_only.md, Finding 3](test_cli_read_only.md#findings)

**test_cli.md (card `957604eb`)**

134. `events`' unknown-run text names `unlit runs --all-projects`. None, by design.
    [test_cli.md, Finding 15](test_cli.md#findings)
135. `--project` is located by `RepoFolders.locate` in the service; a missing path or a file is never refused. None, by
    design. [test_cli.md, Finding 16](test_cli.md#findings)
136. `events`' checks all run in the service, in `am`'s order, before any port. None, by design.
    [test_cli.md, Finding 17](test_cli.md#findings)
137. No acceptance test lists a recorded event through the real wiring. Story S6.
    [test_cli.md, Finding 18](test_cli.md#findings)

**test_cli_read_only.md (card `957604eb`)**

138. As item 137. [test_cli_read_only.md, Finding 4](test_cli_read_only.md#findings)

**test_cli.md (card `d47a4cd8`)**

139. `logs`' texts name `unlit status`/`unlit runs`; the stderr prefix is `unlit logs:`. None, by design.
    [test_cli.md, Finding 19](test_cli.md#findings)
140. A `LogsSelection` with neither an attempt row nor a step folder cannot be built; `am`'s two errors for it are gone.
    Flagged for the maintainer. [test_cli.md, Finding 20](test_cli.md#findings)
141. The poll bound is the `Polls` port; `POLL_SECONDS` stays 0.25. None, by design.
    [test_cli.md, Finding 21](test_cli.md#findings)
142. A closed pipe is proved by the lines iterator raising `BrokenPipeError`. None, by design.
    [test_cli.md, Finding 22](test_cli.md#findings)
143. No acceptance test shows a recorded attempt or a stream through the real wiring. Story S6.
    [test_cli.md, Finding 23](test_cli.md#findings)
144. `step_end_status`'s two tests, once `milestone 5`, are mapped. None, by design.
    [test_cli.md, Finding 24](test_cli.md#findings)

**test_cli_read_only.md (card `d47a4cd8`)**

145. As item 143. [test_cli_read_only.md, Finding 5](test_cli_read_only.md#findings)

**test_cli.md (card `81e48b56`)**

146. `watch`'s "exactly one" text names `unlit watch`; its stderr prefix is `unlit watch:`. None, by design.
    [test_cli.md, Finding 25](test_cli.md#findings)
147. The hello keeps the key `am`, its value `unlit`'s installed version. Flagged for the maintainer.
    [test_cli.md, Finding 26](test_cli.md#findings)
148. The polls are counted through `Polls`; the reads `am` spied on are `FakeWatchReader`'s recorded calls. None, by
    design. [test_cli.md, Finding 27](test_cli.md#findings)
149. No acceptance test shows a recorded event or a stream through the real wiring. Story S6.
    [test_cli.md, Finding 28](test_cli.md#findings)
150. `--project` is located once, before the stream. None, by design.
    [test_cli.md, Finding 29](test_cli.md#findings)

**test_cli_read_only.md (card `81e48b56`)**

151. As item 149. [test_cli_read_only.md, Finding 6](test_cli_read_only.md#findings)

**test_backup.md (card `c9e05028`)**

152. The text names `runs.db` and starts `unlit backup refused`, not a word-for-word `unlit.db`. Flagged for the
    maintainer. [test_backup.md, Finding 1](test_backup.md#findings)
153. The default file is `backups/unlit-<stamp>.db`. None, by design. [test_backup.md, Finding 2](test_backup.md#findings)
154. The unmigrated machine has no counterpart; a foreign table and a newer `user_version` prove no schema is
    refused. None, by design. [test_backup.md, Finding 3](test_backup.md#findings)
155. The restore property is proved on `runs.db`, but `unlit` has no written restore procedure. Flagged for the
    maintainer. [test_backup.md, Finding 4](test_backup.md#findings)
156. A test-local `RunsDatabase` subclass replaces the patched `store_db.open_reader`. None, by design.
    [test_backup.md, Finding 5](test_backup.md#findings)

**test_cli_backup.md (card `c9e05028`)**

157. The patched `cli._utcnow` is the `Clock` port; three tests share the stamp's proof. None, by design.
    [test_cli_backup.md, Finding 1](test_cli_backup.md#findings)
158. As item 152. [test_cli_backup.md, Finding 2](test_cli_backup.md#findings)

**outside_proof.md (card `f2717cab`)**

159. `resume_killed_milestone`'s story order across a resume came from rows `am`'s live run wrote, not from events, so
     the read is not proved. Flagged for the maintainer. [outside_proof.md, Finding 1](outside_proof.md#findings)
160. The outside proof is two tests chained through the recorded view, not one. Flagged for the maintainer.
     [outside_proof.md, Finding 2](outside_proof.md#findings)
161. A read that shows a lease or a control request is not proved: neither row is an event. Flagged for the
     maintainer. [outside_proof.md, Finding 3](outside_proof.md#findings)
162. Reads made before a scenario's last event, and lane-form listings of two runs, are not proved. None, by design.
     [outside_proof.md, Findings 4 and 5](outside_proof.md#findings)
163. The attempt paths keep `am`'s data folder, as the events hold it. None, by design.
     [outside_proof.md, Finding 7](outside_proof.md#findings)

## Not yet brought over

The owner is a milestone (design l. 171-175) and its module (design l. 142-148). It can also be "not brought over"
(design l. 100-101) or, for the meta tests only, "none". Source paths are relative to the `am` pin's
`src/agent_manager/`. A file milestone 1 brought over in part is listed under its owner with the part that is left.

**Source files**

| Owner | `am` source files |
|---|---|
| 2, `runstore` | the read side of `cli.py` (`watch`, `logs`) |
| 3, `harness` | `harness/{base,claude,claude_limits,launcher,registry}.py`, the rest of `harness/limits.py` (`read_tail`, `TAIL_BYTES`), `argv_guard.py`, `detach.py`, `locks.py`, `paths.py`'s `project_lock_path` |
| 4, `workflow` | `steps/{docs_commit,integrate,plan_check,rollup,verify,worktree}.py`, `runtime/{bridge,checkpoint,compile,context,engine,state,walk}.py`, `dispatch.py`, `workflow/{task,integrate}.py`, the rest of `prompt.py` (`RenderedPrompt.write`, and the parts named by `test_prompt.md`'s findings 1, 3, 5 and 6) |
| 5, `runs` | `bases.py`, `paths.py`'s `boards_dir`, `comments.py`, `integration.py`, `orchestrate.py`, `runs.py`, the write side of `cli.py` (`run`, `resume`, `pause`, `cancel`, `reset`) and its error envelope (`HANDLED`), the rest of `models.py` (`DEFAULT_MAX_LIMIT_WAIT_HOURS`, `max_limit_wait_default`, `_default_max_limit_wait`), `board.py` (not carried, but replaced by adapters over the board's controller, design l. 155-158) |
| not brought over | `export.py`, `migrate.py`, `store/legacy.py`, `store/writer.py`'s `connection` and `_main_file` ([test_writer.md](test_writer.md#findings) Findings 4, 5), `paths.py`'s `_projects_dir`, `project_db_path`, `project_db_location`, `legacy_project_dbs`, `store/db.py`'s migration marker code (`MIGRATED_KEY`, `MigrationRequiredError`, `migration_marker`, `_refuse_unmigrated`, `open_db_for_migration`) and `_ADDED_COLUMNS`, `store/journal.py`'s verbatim reader (`_ENVELOPE_KEYS`, `VerbatimLine`, `VerbatimJournal`, `UnimportableLineError`, `_is_int`, `_verbatim`, `read_verbatim`) (design l. 100-101) |

Every `__init__.py` of the `am` package holds a docstring and no code, except `__init__.py` at the top, which reads
`__version__` from the installed package metadata. That belongs to the package, not the engine, and its owner is
none. The other `__init__.py` files (`harness/`, `roles/`, `runtime/`, `steps/`, `store/`, `workflow/`) are not
listed. Milestone 1 brought over `census.py`, `dag.py`, `errors.py`, `runtime/errors.py`, `runtime/stop.py`,
`results.py`, `steps/reducers.py`, `workflow/phases.py` and `roles/loader.py` in full, and `models.py`, `prompt.py`
and `harness/limits.py` in part. Milestone 2 brought over `store/projects.py` in full, `store/db.py` (all but the migration marker code, which is not
brought over), `store/journal.py` (all but its verbatim reader, which is not brought over), `store/events.py` in full, `store/leases.py` in full, `store/checkpoints.py` in full, `store/outbox.py` in full, `store/replay.py` in full, `store/queries.py` in full, `store/backup.py` in full (the page copy as `infra/`'s `copy_database`), `store/writer.py` in full but `connection` and `_main_file` (the row writers and `_text` in `DbRunRows`, `_delete_run` as `DbRunRows.delete_run`, `_record` inlined into each record's job), `control.py` in full (with `pid_alive` in `infra/`), `cli.py`'s `status` (with `status_rows`, `status_payload`, `RUN_IDENTITY`, `control_view`,
`_lease_fields`, `integrity_view`, `status_for`, `_project_run`, `render`, `ok_envelope`, `error_envelope`,
`EXIT_ERROR`), `cli.py`'s `backup`, `runs.py`'s `resolve_repo_dir`, `RepoDirError` and `UnknownRunError`, and `paths.py`
in part.

**Test files**

| Owner | `am` test files |
|---|---|
| 1, card 03.1.2.1 (`41de951f`) | `tests/test_fake_board.py` (its map lands with that card) |
| 2 | `tests/store/test_writer.py`, `tests/store/conftest.py` (helper), `tests/storehelpers.py` (helper; in part: its holder is reshaped in [test_contention.md](test_contention.md)), `tests/test_store.py`, `tests/test_cli_read_only.py`, `tests/eventlines.py` (helper) |
| 3 | `tests/harness/test_{base,claude,claude_limits,launcher,registry}.py`, `tests/test_argv_guard.py`, `tests/test_detach.py`, `tests/test_locks.py`, `tests/lockhelpers.py` (helper) |
| 4 | `tests/steps/test_{docs_commit,integrate,plan_check,rollup,stale_base,verify,worktree}.py`, `tests/runtime/test_{bridge,cancellation,checkpoint,compile,context,engine_registry,exactly_once,resume,state,stop_bridge,walk}.py`, `tests/runtime/conftest.py` (helper), `tests/test_dispatch.py`, `tests/test_engine.py`, `tests/test_integrate_workflow.py` |
| 5 | `tests/test_bases.py`, `tests/test_base_branch.py`, `tests/test_comments.py`, `tests/test_integration.py`, `tests/test_orchestrate.py`, `tests/test_runs.py`, `tests/test_board.py` (reshaped into tests of the board adapters, design l. 159-160) |
| 2 and 5, split by command | `tests/test_cli.py` (milestone 0 already maps its command-contract subset, in `tests/scenario/TEST_MAP.md`) |
| not brought over | `tests/test_export.py`, `tests/test_cli_export.py`, `tests/test_cli_migrate.py`, `tests/test_migrate.py`, `tests/store/test_legacy.py`, `tests/legacyhelpers.py` (helper; its `journal_line` and `write_journal` are reshaped in [test_journal.md](test_journal.md)) |
| none | `tests/conftest.py` (helper), `tests/test_architecture_md.py`, `tests/test_audit_suite.py`, `tests/test_claude_md.py`, `tests/test_conftest_tiers.py`, `tests/test_package.py`, `tests/test_readme.py`, `tests/test_spelling.py`, `tests/test_tier_guards.py` |

The "none" row holds `am`'s meta tests: tests of its own documents and test tiers. The design's table (l. 142-148)
names none of them. In this repository, the `xarch` guard and `docs/project/testing.md` cover the same ground. This
README sets them aside as a judgement call (milestone-wide finding 3). `tests/conftest.py` also holds `am`'s fake
board, and that half goes with card 03.1.2.1.

The `am` pin's `tests/e2e/` is not listed. Milestone 0 carried it as recordings or left it as the paid harness
(`tests/scenario/TEST_MAP.md`).
