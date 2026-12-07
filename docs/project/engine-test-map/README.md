# The engine test map

This folder lists every `am` test of the code a milestone brings over, each against the `unlit` test or table row
that proves the same thing, or as `left` with the reason. A behaviour that no `unlit` test proves is a finding, not a
footnote. The maintainer reads the map to land each milestone.

- **Source.** `am` at commit `74cc2a0`.
- **Layout.** There is one file per `am` test file, named after it (`tests/test_census.py` is `test_census.md`). Each
  file has a `Source:` line (the `am` path and the card), `## Findings`, `## Where each class went` (or `name`),
  `## Tests` (columns `am test | verdict | unlit test | note`), and sometimes `## Added` or, in `test_reducers.md`,
  `## Carried from test_results.py`. Two `am` files named `test_integrate.py` exist; `tests/steps/test_integrate.py` is
  `test_integrate_step.md`.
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
| [test_errors.md](test_errors.md) | `tests/test_errors.py` | `2ce44800` | 3 | 2 | 1 | 6 |
| [test_stop.md](test_stop.md) | `tests/runtime/test_stop.py` | `2ce44800` | 9 | 9 | 0 | 2 |
| [test_limits.md](test_limits.md) | `tests/harness/test_limits.py` | `2ce44800`, `54029bf4` | 3 | 2 | 1 | 1 |
| [test_models.md](test_models.md) | `tests/test_models.py` | `bf3ca092`, `579575a7` | 87 | 86 | 1 | 5 |
| [test_census.md](test_census.md) | `tests/test_census.py` | `18f9fc75` | 77 | 74 | 3 | 4 |
| [test_dag.md](test_dag.md) | `tests/test_dag.py` | `1608463b` | 101 | 101 | 0 | 8 |
| [test_phases.md](test_phases.md) | `tests/workflow/test_phases.py` | `a7d41c09` | 21 | 20 | 1 | 3 |
| [test_declared.md](test_declared.md) | `tests/workflow/test_declared.py` | `a7d41c09`, `6eaf7a21`, `b71967cd` | 10 | 8 | 2 | 5 |
| [test_integrate.md](test_integrate.md) | `tests/workflow/test_integrate.py` | `a7d41c09`, `6eaf7a21`, `b71967cd` | 10 | 7 | 3 | 0 |
| [test_task.md](test_task.md) | `tests/workflow/test_task.py` | `a7d41c09`, `6eaf7a21` | 30 | 29 | 1 | 0 |
| [test_results.md](test_results.md) | `tests/test_results.py` | `c21cfc5c` | 55 | 55 | 0 | 4 |
| [test_reducers.md](test_reducers.md) | `tests/steps/test_reducers.py` | `c386b8bf` | 100 | 98 | 2 | 9 |
| [test_loader.md](test_loader.md) | `tests/roles/test_loader.py` | `364e862b` | 37 | 37 | 0 | 0 |
| [test_critic_briefs.md](test_critic_briefs.md) | `tests/roles/test_critic_briefs.py` | `999747c8` | 6 | 6 | 0 | 0 |
| [test_document_briefs.md](test_document_briefs.md) | `tests/roles/test_document_briefs.py` | `999747c8` | 4 | 4 | 0 | 0 |
| [test_one_shot_briefs.md](test_one_shot_briefs.md) | `tests/roles/test_one_shot_briefs.py` | `999747c8` | 6 | 6 | 0 | 0 |
| [test_reviewer_brief.md](test_reviewer_brief.md) | `tests/roles/test_reviewer_brief.py` | `999747c8` | 6 | 6 | 0 | 0 |
| [test_prompt.md](test_prompt.md) | `tests/test_prompt.py` | `d461183c`, `6eaf7a21` | 87 | 86 | 1 | 0 |
| **Total** | | | 652 | 636 | 16 | 47 |

`test_declared.md`, `test_integrate.md` and `test_task.md` are mapped by card `6eaf7a21`, which builds the declared
workflows in `DeclaredWorkflowsService`; card `b71967cd` maps two more of their rows, the launcher timeout and the
card `verify` binds. What they leave is four binding rows that whole walks prove only in part (`test_task.md` and
`test_integrate.md`, Findings 1), and two source scans, one held by `xarch check --strict` and one made moot by
construction.

The brief maps (`test_critic_briefs.md`, `test_document_briefs.md`, `test_one_shot_briefs.md` and
`test_reviewer_brief.md`) prove text that the role files carry.

`test_loader.md` and `test_prompt.md` list their new tests as prose, with no `added` verdict, so the `Added` column
does not count them.

## Findings

Each entry gives the finding in short, then the milestone that should close it, then a link to the full text. "None,
by design" means the finding records a choice and leaves nothing to close.

**test_census.md**

1. `MilestoneNotFoundError`, `CensusOrderError`, `StoryNotFoundError` and `StoryBlockedError` reaching a command's `ok:
   false` envelope through `cli.HANDLED` is not proved. `unlit` proves only that each is a `ValueError`. Closed by card
   `76c49443`: `tests/cli/commands/test_run.py::test_a_refusal_is_its_envelope_at_exit_3_with_no_argv_warning` (rows
   `story-not-found`, `story-blocked`, `milestone-not-found`, `siblings-unordered`) renders each as its `ok: false`
   envelope, over `tests/modules/runs/application/test_run.py::test_run`'s mapping of each error to its result (card
   `87bdacd7`). [test_census.md, Finding 1](test_census.md#findings)

**test_dag.md**

2. `DependencyCycleError` reaching a command's `ok: false` envelope is not proved. `am` did not prove it either. Closed
   by card `76c49443`: `tests/cli/commands/test_run.py::test_a_refusal_is_its_envelope_at_exit_3_with_no_argv_warning`
   row `blocker-cycle`, over `tests/modules/runs/application/test_run.py::test_run` row `milestones that block each
   other` (card `87bdacd7`). [test_dag.md, Finding 1](test_dag.md#findings)

**test_models.md**

3. A new `RunConfig` no longer picks up the CLI's `--max-limit-wait` by itself, because the context variable did not
   come over. The default and the precedence are proved by `new_run_settings` (card `579575a7`); what remains is the
   `run` command building `RunConfig` from `RecordedSettings`, so that the flag reaches a new run. Closed by card
   `76c49443`: `tests/modules/runs/application/test_run.py::test_the_limit_wait_reaches_the_recorded_run` and
   `tests/cli/commands/test_run.py::test_the_flags_reach_settle_as_typed` row `max-limit-wait`. [test_models.md, Finding
   1](test_models.md#findings)

**test_limits.md**

4. `read_tail` is now `LocalLogTail.tail`, proved by `tests/modules/harness/adapters/test_local_log_tail.py`. Closed
   by card `54029bf4`. [test_limits.md, Finding 1](test_limits.md#findings)

**test_phases.md**

5. `Workflow.validate()` takes `role_errors` from its caller and no longer loads roles. `DeclaredWorkflowsService.check`
   loads every role through `RoleFiles` and passes the errors as `role_errors`, so a missing or broken bundle is
   refused; `PackagedRoleFiles` raising `RoleBundleError` and honouring a root is proved by
   `test_packaged_role_files.py`. Closed by card `6eaf7a21`. [test_phases.md, Finding 1](test_phases.md#findings)
6. `Workflow.validate()` takes `input_names` from its caller. `DeclaredWorkflowsService.check` passes `INPUT_NAMES`,
   and an input only the real table holds (`merge_tip`) passes. Closed by card `6eaf7a21`.
   [test_phases.md, Finding 2](test_phases.md#findings)

**test_results.md**

7. The five tests showing that dumped results pass or fail the real gates are carried;
   see [test_reducers.md, `## Carried from test_results.py`](test_reducers.md#carried-from-test_resultspy).
   Closed by card `c386b8bf` (03.1.4.3). [test_results.md, Finding 1](test_results.md#findings)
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
12. `review_blockers_gate` renders non-string blockers with Python `str`. Closed by `8e5f470`: it renders them
    JSON-style like `critic_blockers_gate`; see [engine-deviations.md](../engine-deviations.md). [test_reducers.md, Finding 3](test_reducers.md#findings)
13. The five tests that `test_results.md` left are carried here, and `test_results.md` now points to them. None, by
    design: this records a carry. [test_reducers.md, Finding 4](test_reducers.md#findings)
14. `review_blockers_gate` raises `TypeError` on a truthy `unresolved_blockers` with no iteration. Closed by
    `31d6921`: it is one blocker and the gate blocks; see [engine-deviations.md](../engine-deviations.md). [test_reducers.md, Finding 5](test_reducers.md#findings)

**test_loader.md**

15. The role files are 27 data files, not 29, and they were copied byte for byte. None, by design (see milestone-wide
    finding 1). [test_loader.md, Finding 1](test_loader.md#findings)
16. The entry points are renamed to methods of `PackagedRoleFiles`. None, by design.
    [test_loader.md, Finding 2](test_loader.md#findings)
17. `RoleFiles`' port test proves the fake and not the adapter; `RoleFiles` has its first user,
    `DeclaredWorkflowsService.check`. Closed by card `6eaf7a21`. [test_loader.md, Finding 3](test_loader.md#findings)
18. Packaging and byte identity are proved by a command (`uv build --wheel`, `diff -r`), not by a test. None, by
    design. [test_loader.md, Finding 4](test_loader.md#findings)
19. The loader's callers in `am` are not rows of this map. `prompt.py` and the brief tests came over with `d461183c`
    and `999747c8`, `harness/claude.py` with milestone 3, and `dispatch.py` and `workflow/phases.py`'s loading with
    cards `d0d50a8e` and `6eaf7a21`. Closed by card `d0d50a8e`, with card `6eaf7a21`.
    [test_loader.md, Finding 5](test_loader.md#findings)
20. A missing file's `RoleBundleError` has no `__cause__`. None, by design.
    [test_loader.md, Finding 6](test_loader.md#findings)

**test_critic_briefs.md**

21. No needle names a tool, and the bundles are unchanged. None, by design.
    [test_critic_briefs.md, Finding 1](test_critic_briefs.md#findings)
22. `VALIDATED_MARKER` stays a literal in the test: the adapters tier may not import `application/logic/`, where
    `plan_check` brought it, and the logic tier's own test pins the same literal. None, by design.
    [test_critic_briefs.md, Finding 2](test_critic_briefs.md#findings)
23. The critics are told to fold fixes into the file, but their policy grants no `Edit` or `Write`. This is an open
    point that is pinned, not resolved. Milestone 1, the maintainer's call.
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

33. No caller fills `repo_documents` from `RepoDocReader`: the walk takes it from its context, so no test proves the
    read and the formatting together. Closed by card `67fd98f3`:
    `tests/acceptance/test_composition.py::test_a_walk_reads_the_repositorys_documents_through_the_reader`.
    [test_prompt.md, Finding 1](test_prompt.md#findings)
34. An unreadable document's `EngineError` has no `__cause__`. None, by design.
    [test_prompt.md, Finding 2](test_prompt.md#findings)
35. `RenderedPrompt.write` is `AttemptService.write_prompt`, and its three tests are mapped to its tests. Closed by card
    `d0d50a8e` (03.4.4.2). [test_prompt.md, Finding 3](test_prompt.md#findings)
36. No test proved that the stem a caller passes to `expand_writes` is `task_stem(card)`. Closed by card `c4d3cf88`:
    `tests/modules/workflow/application/logic/test_document_paths.py::test_document_paths_are_expanded_from_the_writes_templates`
    proves the stem is `task_stem(card)`. [test_prompt.md, Finding 4](test_prompt.md#findings)
37. `dispatch`'s reuse of `FEEDBACK_HEADING` and its `_append_feedback` are proved by `append_feedback`'s tests.
    Closed by card `d0d50a8e` (03.4.4.2). [test_prompt.md, Finding 5](test_prompt.md#findings)
38. That the real `review` phase declares `plan_hash` is proved by rendering `DeclaredWorkflowsService.task()`'s
    `review` phase. Closed by card `6eaf7a21`. [test_prompt.md, Finding 6](test_prompt.md#findings)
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
    `test_phases.md` Finding 2, `test_loader.md` Finding 5 and `test_results.md` Finding 2 were waiting for. None, by
    design: this records a fact. [test_prompt.md, closing paragraph of Findings](test_prompt.md#findings)

**test_declared.md**

46. `LAUNCHER_TIMEOUT` was declared as 1800 s; it is now derived from dispatch's `DEFAULT_TIMEOUT`, and
    `tests/modules/workflow/application/logic/test_agent_timeout.py::test_the_launcher_timeout_is_dispatchs_default_timeout`
    proves the two agree. Closed by card `b71967cd`. [test_declared.md, Finding 1](test_declared.md#findings)
47. No single test checks `task()` and `integrate()` against the shipped bundles through `PackagedRoleFiles`, because no
    tier may import both a service and an adapter; two tests sharing a literal are its halves. Closed by card
    `7cdbb736`: the replay row `integrate_conflict_resolved` (deviation) loads the eight shipped roles of `task()` and
    `integrate()` through the `PackagedRoleFiles` that `_workflow` in `unlit/bootstrap/app.py` builds.
    [test_declared.md, Finding 2](test_declared.md#findings)
48. The workflows are built by a service from bound methods, not declared as module constants, so the digest names
    `<module>.<Class>.<method>` and differs from `am`'s; no recording stores a workflow digest. None, by design.
    [test_declared.md, Finding 3](test_declared.md#findings)

**test_task.md**

49. That the table the engine builds holds every parameter `task()`'s gates take is proved by a whole walk, which
    binds every gate from it and ends done (`tests/modules/workflow/application/test_walk_task.py::test_a_task_walk_runs_every_phase_in_order_and_ends_done`).
    Closed by card `c4d3cf88`, with card `ce03275f`. [test_task.md, Finding 1](test_task.md#findings)
50. The critic-brief check is split in two tests, one per tier. None, by design.
    [test_task.md, Finding 2](test_task.md#findings)

**test_integrate.md**

51. That `resolve`'s inputs are no reserved key, that every gate binds, that the merge gate binds the integration
    worktree and that `verify` runs as the walked card are proved through whole `integrate` walks, the last by
    `tests/modules/workflow/application/test_walk_integrate.py::test_the_integrate_verify_runs_only_the_cards_commands_as_the_walked_card`. Closed by card
    `b71967cd`. [test_integrate.md, Finding 1](test_integrate.md#findings)

`test_errors.md` and `test_stop.md` have no findings.

### Milestone-wide findings

1. The design says the role files are 29 data files (design l. 118). The `am` pin's `src/agent_manager/roles/bundles/`
   holds 27 files, and `unlit` carries those 27 (`test_loader.md`, Finding 1). None, by design.
2. The design puts the board interface and its in-memory fake in milestone 1 (design l. 171, l. 155-158). This
   milestone's tree declares no engine board port: that is card 03.1.2.1 (`41de951f`), which is not merged into this
   tree, and its map (`test_fake_board.md`) is not in this folder. The milestone cannot land until that map is here and
   has its row in the table above. Milestone 1, the maintainer's call.
3. The `am` meta tests (the last group of `## Not yet brought over`) have no milestone. The design's table (l. 142-148)
   does not name them. Milestone 1, the maintainer's call.

Here "design" means `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md`.

## Milestone 2: the files mapped

Counted as in milestone 1 (the rules above milestone 1's table), with one difference: milestone 2's maps list their
new `unlit` tests in each map's `## Added` section, one bullet each, so `Added` counts the rows with the verdict
`added` in `## Tests` plus the bullets of `## Added`.

| Map | `am` test file | Card | Tests | Mapped | Left | Added |
|---|---|---|---|---|---|---|
| [test_paths.md](test_paths.md) | `tests/test_paths.py` | `182836c9`, `1d7a9b7a` | 57 | 41 | 16 | 4 |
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
| [test_cli_read_only.md](test_cli_read_only.md) | `tests/test_cli_read_only.py` | `67137ec6`, `301fb10c`, `957604eb`, `d47a4cd8`, `81e48b56` | 32 | 28 | 4 | 0 |
| [test_backup.md](test_backup.md) | `tests/store/test_backup.py` | `c9e05028` | 17 | 17 | 0 | 4 |
| [test_cli_backup.md](test_cli_backup.md) | `tests/test_cli_backup.py` | `c9e05028` | 5 | 5 | 0 | 0 |
| **Total** | | | 1403 | 876 | 527 | 168 |
| [outside_proof.md](outside_proof.md) | — (the recordings of milestone 0) | `f2717cab` | — | 309 | 81 | 0 |

The `outside_proof.md` row counts reads, not tests, and is not summed in the total: it maps no `am` test file, so
`Tests` is `—`; `Mapped` is its 309 driven reads and `Left` its 81 reads not proved (69 `NOT_PROVED` entries).

The `test_cli.md` row is the file as milestone 2 left it. Of its 417 `left` rows, 415 are the write commands (`run`,
`resume`, `pause`, `cancel`, `reset`) and their error envelope, left for milestone 5, whose table counts what became of
them; the other two give their own reasons.

The `left` rows of `test_store.md`, `test_db.md`, `test_journal.md` and `test_cli_read_only.md` that test migration,
the migration marker, the verbatim reader or `export` are left because that code is not brought over (design
l. 100-101).

The source-scan rows `left` across the store maps are held by `xarch check --strict`.

`test_contention.md`'s rows run in the soak tier (`uv run pytest tests/soak -q`), outside the gate.

## Milestone 2: findings

Each entry gives the finding in short, then what closes it, then a link to the full text. The list gathers every finding
of every milestone-2 map, one entry each, including those already closed. "Closed by card" names the card of this
milestone that proves or removes it; "Milestone 3", "Milestone 4" or "Milestone 5" named the later milestone whose code
would prove or remove it; after milestone 5 each such entry names the card that did, or ends "Milestone 5, the
maintainer's call" with the gap stated; "Milestone 2, the maintainer's call" marks a choice a card of this milestone
flagged for the maintainer, which landing the milestone settles; "None, by design" marks a choice or a fact that leaves
nothing to close.

**test_paths.md**

1. `project_digest` no longer resolves its argument: its callers must pass a resolved path (for example from
   `LocalFiles.real_path`). `harness`'s `ProcessLocks.lock` resolves the root through `LocalFiles.real_path` first,
   pinned by `test_one_object_per_real_path` and `test_a_relative_spelling_names_the_same_file` of
   `tests/modules/harness/adapters/test_process_lock.py` (card `1d7a9b7a`), and the board log is named for the
   repository a symlinked `--repo-dir` links to, run as its own process by
   `tests/acceptance/test_engine_commands.py::test_a_board_log_of_a_symlinked_repo_dir_is_named_for_the_repository_it_links_to`.
   None, by design (both callers are proved). [test_paths.md, Finding 1](test_paths.md#findings)
2. `_runstore` in `unlit/bootstrap/app.py` builds `StoreLayout(settings.data_dir)`, and
   `tests/acceptance/test_status.py`'s `newer-runs-db` row proves through the built app that `runs.db` is opened
   beside `unlit.db`. Closed by card `67137ec6`. [test_paths.md, Finding 2](test_paths.md#findings)
3. The data folder is `unlit` and the default backup `backups/unlit-<stamp>.db`; milestone 0's recordings show the `am`
   names, which the outside proof keeps as the events hold them. None, by design.
   [test_paths.md, Finding 3](test_paths.md#findings)
4. `highest_attempt` creates the run's folder and counts a plain file; `recorded_attempts` does neither. Closed by
   `6e3be04`: both agree now; see [engine-deviations.md](../engine-deviations.md). [test_paths.md, Finding 4](test_paths.md#findings)
5. A naive `now` is read as local time. Closed by `a375939`: it is read as UTC; see
   [engine-deviations.md](../engine-deviations.md). [test_paths.md, Finding 5](test_paths.md#findings)
6. `data_dir()` is split between `Settings` and `LocalRunTree`. None, by design.
   [test_paths.md, Finding 6](test_paths.md#findings)

**test_projects.md**

7. `resolve` is renamed `register`. None, by design. [test_projects.md, Finding 1](test_projects.md#findings)
8. `DbProjects` takes the `SqliteClient` and joins the caller's transaction; alone, its insert is rolled back. None, by
   design. [test_projects.md, Finding 2](test_projects.md#findings)
9. The `DbProjects` tests open `runs.db` with `RUN_PROJECTS` only; `DbProjects` on the file `RunsDatabase` creates is
   proved through `DbRunStore.open` (`test_db_run_store.py::test_open_registers_the_project_once_per_repo`). Closed by
   card `0eefeca7`. [test_projects.md, Finding 3](test_projects.md#findings)

**test_db.md**

10. `_ADDED_COLUMNS` is not brought over: a `runs.db` lacking `phases.detail` or `runs.milestone_id` is refused with
    `StoreColumnsError` instead of gaining them. None, by design: `open_db`'s column check refuses it. [test_db.md, Finding 1](test_db.md#findings)
11. `RunsDatabase` is given the file; `open_db` has no `root`. None, by design.
    [test_db.md, Finding 2](test_db.md#findings)
12. The WAL retry's clock and sleep are injected; the tests count pauses. None, by design.
    [test_db.md, Finding 3](test_db.md#findings)
13. `DbProjects` on a `RunsDatabase` file is proved through `DbRunStore.open`
    (`test_db_run_store.py::test_open_registers_the_project_once_per_repo`). Closed by card `0eefeca7`.
    [test_db.md, Finding 4](test_db.md#findings)
14. `_runstore` in `unlit/bootstrap/app.py` opens `RunsDatabase` on `StoreLayout(settings.data_dir).db_path`, the folder
    of `unlit.db`, and `tests/acceptance/test_status.py`'s `newer-runs-db` row proves that file is the one the built
    app opens. Closed by card `67137ec6`. [test_db.md, Finding 5](test_db.md#findings)
15. `StoreBusyError` is raised by `BusyRetry.run` (`test_busy_retry.py::test_run_gives_up_after_the_attempt_budget`, and
    the soak `test_a_foreign_hold_ends_in_exactly_one_write`). Closed by card `36516290`.
    [test_db.md, Finding 6](test_db.md#findings)
16. `StoreSchemaError` takes the known version as an argument. None, by design.
    [test_db.md, Finding 7](test_db.md#findings)
17. The retry budget, clock, sleep and draw are given to `BusyRetry`; `StoreBusyError` names the budget it is given.
    None, by design. [test_db.md, Finding 8](test_db.md#findings)
18. `BusyRetry.run` lets `LeaseLostError` and other base exceptions through
    (`test_busy_retry.py::test_run_lets_base_exceptions_through`, row `LeaseLostError`). Closed by card `67ce9cf4`.
    [test_db.md, Finding 9](test_db.md#findings)
19. `iso` lives in `kernel/logic/`; `DbLeases`, `DbCheckpoints` and `DbOutbox` are among its production callers. None,
    by design. [test_db.md, Finding 10](test_db.md#findings)
20. `read_snapshot` is used by the read side's adapters, but no `bootstrap/` code builds `BusyRetry` or `DbRunStore`:
    the wiring builds the read side only, and their first application user is the write side (`run`, `resume`). Closed
    by card `67fd98f3`: `_runstore` in `unlit/bootstrap/app.py` builds `DbRunHolds`, which opens each `DbRunStore` with
    a `BusyRetry`, and `tests/acceptance/test_composition.py::test_a_lost_lease_crosses_the_records_adapter_untouched`
    holds a run through it. [test_db.md, Finding 11](test_db.md#findings)

**test_contention.md**

21. The contention tests run on raw SQL, not the store; through the store, `run_seq` and the event line after a busy
    re-run, a failed row write or concurrent callers, and `load_run` and `replay_events` after a retry or an abandoned
    store, are proved in `test_db_run_store.py`. Closed by card `599ac420`.
    [test_contention.md, Finding 1](test_contention.md#findings)
22. The soak tests are outside `uv run pytest -q`; they are run with `uv run pytest tests/soak -q`. None, by design.
    [test_contention.md, Finding 2](test_contention.md#findings)
23. The test sets the write connection's `PRAGMA busy_timeout`. Closed by `78fa7bf`: the writer's busy timeout
    is 250 ms, so the retry budget fires on lock contention (`am` waited about 30 s in SQLite and raised
    `StoreBusyError` after one attempt), a deliberate deviation from `am` that differs from the recording
    `store_busy_exit_3`; see [engine-deviations.md](../engine-deviations.md).
    [test_contention.md, Finding 3](test_contention.md#findings)
24. A soak test may import only `adapters/` and `bootstrap/`, so the soak file writes its own `BEGIN IMMEDIATE` job and
    busy check; `immediate` and `is_busy` are proved by the unit tests. Milestone 2, the maintainer's call.
    [test_contention.md, Finding 4](test_contention.md#findings)

**test_journal.md**

25. Nothing in the tree reads a journal file, so `JournalFile` has no user and no port; in `am` only `migrate`, not
    brought over, read one, so no later milestone brings a user. Whether it stays is the maintainer's. Milestone 2,
    the maintainer's call. [test_journal.md, Finding 1](test_journal.md#findings)
26. The frozen journal line, once proved by the unit tests only, is now used by `DbEvents`, `RunReplay` and the read
    side, and the outside proof checks the recorded `events` reads against what `am` printed (`outside_proof.md`).
    Closed by card `f2717cab`. [test_journal.md, Finding 2](test_journal.md#findings)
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

32. `DbEvents` has no port of its own: its users are `DbRunStore` and the read side's adapters, which the application
    reaches through the readers' ports. None, by design. [test_events.md, Finding 1](test_events.md#findings)
33. `DbEvents` takes the `SqliteClient` and joins the caller's transaction; alone, its insert is rolled back.
    Milestone 2, the maintainer's call. [test_events.md, Finding 2](test_events.md#findings)
34. `SqliteClient` enforces `events.project_id`'s foreign key, which `am` never did: an event naming no `projects` row
    is refused. Milestone 2, the maintainer's call. [test_events.md, Finding 3](test_events.md#findings)
35. `DbEvents` on the writer's connection is proved through `record_*`, and `load_run` and `replay_events` on the read
    connection, also after a retry or an abandoned store, in `test_db_run_store.py`. Closed by card `599ac420`.
    [test_events.md, Finding 4](test_events.md#findings)
36. `journal_line` is `EventRow.journal_line`, a method, because `domain/` holds no top-level function. None, by
    design. [test_events.md, Finding 5](test_events.md#findings)
37. Three source-scan tests are left; `xarch check --strict` holds what they held. None, by design.
    [test_events.md, Finding 6](test_events.md#findings)

**test_leases.md**

38. `DbLeases` has no port of its own: its users are `DbRunStore` and the `status` and `runs` readers, which the
    application reaches through the readers' ports. None, by design. [test_leases.md, Finding 1](test_leases.md#findings)
39. `DbLeases` takes the `SqliteClient` and joins the caller's transaction; alone, its write is rolled back.
    Milestone 2, the maintainer's call. [test_leases.md, Finding 2](test_leases.md#findings)
40. `SqliteClient` enforces the `project_id` foreign key of `run_leases`, `run_claims` and `run_controls`, which `am`
    never did: a lease or a control request naming no `projects` row is refused. Milestone 2, the maintainer's call.
    [test_leases.md, Finding 3](test_leases.md#findings)
41. `Store.pending_controls`' comparison and the lease ids among `am`'s eighteen delegations are proved by behaviour
    through `DbRunStore`, as the checkpoint and outbox ids were. Closed by card `ec1565e2`.
    [test_leases.md, Finding 4](test_leases.md#findings)
42. `LeaseLostError` is raised by `DbRunStore`'s fence. Closed by card `0eefeca7`.
    [test_leases.md, Finding 5](test_leases.md#findings)
43. `is_live` stays injected in `DbLeases`; `control.lease_is_live` is `LeaseRow.is_live`, wired by `Lease`. Closed by
    card `ec1565e2`. [test_leases.md, Finding 6](test_leases.md#findings)
44. Five source-scan tests are left; `xarch check --strict` holds what they held. None, by design.
    [test_leases.md, Finding 7](test_leases.md#findings)

**test_checkpoints.md**

45. No production code uses `DbCheckpoints` directly: the store's checkpoint write is reached through `runstore`'s
    `RunJournal.save_checkpoint` over `DbRunStore.save_checkpoint` (card `3a6bd80f`), and `DbCheckpoints` has no port
    of its own. None, by design. [test_checkpoints.md, Finding 1](test_checkpoints.md#findings)
46. `DbCheckpoints` takes the `SqliteClient` and joins the caller's transaction; alone, its write is rolled back.
    Milestone 2, the maintainer's call. [test_checkpoints.md, Finding 2](test_checkpoints.md#findings)
47. `SqliteClient` enforces the `project_id` foreign key of `checkpoints` and `checkpoint_floors`, which `am` never
    did: a checkpoint naming no `projects` row is refused. Milestone 2, the maintainer's call.
    [test_checkpoints.md, Finding 3](test_checkpoints.md#findings)
48. `Store`'s checkpoint readers answer as `DbCheckpoints`'s (`S::test_the_store_readers_answer_as_the_adapters`).
    Closed by card `8842d47a`. [test_checkpoints.md, Finding 4](test_checkpoints.md#findings)
49. `latest_open_checkpoint`'s canceled-run checks, in both spellings, had no `am` test; they are added. None, by
    design. [test_checkpoints.md, Finding 5](test_checkpoints.md#findings)
50. Five source-scan tests are left; `xarch check --strict` holds what they held. None, by design.
    [test_checkpoints.md, Finding 6](test_checkpoints.md#findings)

**test_outbox.md**

51. `DbOutbox` has no port: its only user is `DbRunStore`, which no application code uses before the write side and
    `comments.py`; `runs` names its need as `OutboxRecords`, whose adapter waits on the import cycle of test_runs.md
    Finding 4. Closed by card `67fd98f3`: `OutboxRecords` is `RunstoreOutboxRecords` in `unlit/bootstrap/`, over
    `runstore`'s outbox use cases and `DbOutbox`, and
    `tests/acceptance/test_composition.py::test_a_queued_comment_is_pending_with_the_fields_it_was_queued_with` queues
    one through the real wiring. [test_outbox.md, Finding 1](test_outbox.md#findings)
52. `DbOutbox` takes the `SqliteClient` and joins the caller's transaction; alone, its write is rolled back. Milestone
    2, the maintainer's call. [test_outbox.md, Finding 2](test_outbox.md#findings)
53. `SqliteClient` enforces `board_comments.project_id`'s foreign key, which `am` never did: a comment naming no
    `projects` row is refused. Milestone 2, the maintainer's call. [test_outbox.md, Finding 3](test_outbox.md#findings)
54. `Store.pending_comments` answers as `DbOutbox`'s (`S::test_the_store_readers_answer_as_the_adapters`). Closed by
    card `8842d47a`. [test_outbox.md, Finding 4](test_outbox.md#findings)
55. "Never queries" with an empty `card_ids` is proved as written, on a closed given connection, and without one as
    "never opens the database". None, by design. [test_outbox.md, Finding 5](test_outbox.md#findings)
56. An `abandoned` row can still be posted, and failures keep counting on `posted` and `abandoned` rows, as in `am`;
    the flush reads only `pending` rows, so it never posts an abandoned comment, and a late post of one ends `posted`.
    None, by design. [test_outbox.md, Finding 6](test_outbox.md#findings)
57. Five source-scan tests are left; `xarch check --strict` holds what they held. None, by design.
    [test_outbox.md, Finding 7](test_outbox.md#findings)

**test_writer.md**

58. No application code uses `DbRunStore`, so it has no port; its first application user, which adds `RunStore`, is the
    write side (`run`, `resume`). Closed by card `67fd98f3`: `DbRunStore` is reached through the ports `RunHolds` and
    `RunJournal`, implemented by `DbRunHolds` and built in `_runstore`
    (`tests/modules/runstore/adapters/test_db_run_holds.py::test_a_hold_opens_the_journal_of_its_run`). [test_writer.md,
    Finding 1](test_writer.md#findings)
59. `submit`, `read`, `waiting` and `inherit_across_fork` are public, so tests reach no private name. Milestone 2, the
    maintainer's call. [test_writer.md, Finding 2](test_writer.md#findings)
60. `bind_lease` came with card `0eefeca7`, because the fence cannot be proved without a bound token; the other lease
    methods came with card `ec1565e2`. Closed by card `ec1565e2`. [test_writer.md, Finding 3](test_writer.md#findings)
61. The writing connection is the store's `SqliteClient` connection on the writer thread, with `RunsDatabase`'s 30 s
    busy wait and foreign keys on; `am`'s `connection` property is not brought over. Milestone 2, the maintainer's
    call. [test_writer.md, Finding 4](test_writer.md#findings)
62. No in-memory store can be built, so `am:851` and `_main_file` are left. Milestone 2, the maintainer's call.
    [test_writer.md, Finding 5](test_writer.md#findings)
63. A failed `COMMIT` leaves its transaction open, as in `am`; `immediate` rolls back when its commit fails. Closed by
    `test_immediate_rolls_back_when_the_commit_itself_fails`; see [engine-deviations.md](../engine-deviations.md).
    [test_writer.md, Finding 6](test_writer.md#findings)
64. The at-fork hook is proved by a forked-child test in the default gate, not an opt-in soak test;
    `inherit_across_fork` and weak tracking are proved without a fork. Milestone 2, the maintainer's call.
    [test_writer.md, Finding 7](test_writer.md#findings)
65. `_log` came with card `ec1565e2`; `_node_lines` is `DbRunStore._node_lines`. Closed by card `599ac420`.
    [test_writer.md, Finding 8](test_writer.md#findings)
66. The writer thread is named `unlit-store-writer-<run_id>`. None, by design.
    [test_writer.md, Finding 9](test_writer.md#findings)
67. `open` takes `now` and `projects` instead of reading the clock and resolving the path itself. None, by design.
    [test_writer.md, Finding 10](test_writer.md#findings)
68. Seven source-scan tests are left; `xarch check --strict` holds what they held. None, by design.
    [test_writer.md, Finding 11](test_writer.md#findings)
69. Three rows were left for a later card of this milestone; card `599ac420` mapped them. Closed by card `599ac420`.
    [test_writer.md, Finding 12](test_writer.md#findings)
70. `DbRunStore` takes `leases`, `retry` and, in `open`, `projects` as parameters, because only `bootstrap/` may build
    an adapter; no `bootstrap/` code builds them before the write side. Closed by card `67fd98f3`: `_runstore` in
    `unlit/bootstrap/app.py` builds the leases, the projects and `BusyRetry` and hands them to `DbRunHolds`, which opens
    each `DbRunStore` with them
    (`tests/acceptance/test_composition.py::test_a_lost_lease_crosses_the_records_adapter_untouched`). [test_writer.md,
    Finding 13](test_writer.md#findings)
71. A child forked while the parent's writer is inside a transaction can never write the parent's `runs.db`, as in
    `am`; the forked-child test writes the child's own store to a second file. Milestone 2, the maintainer's call.
    [test_writer.md, Finding 14](test_writer.md#findings)
72. `_insert_event` stamps the event with an injected `Clock`, read inside the job, so a busy re-run reads it again.
    Milestone 2, the maintainer's call. [test_writer.md, Finding 15](test_writer.md#findings)
73. The five row writers are a sibling adapter, `DbRunRows`, with public `write_*`; `_text` is its private helper; the
    SQL is `am`'s. Milestone 2, the maintainer's call. [test_writer.md, Finding 16](test_writer.md#findings)
74. `DbRunStore` and `open` take `events`, `rows` and `clock` after `leases`; `open` keeps `now` for the `projects`
    row. Milestone 2, the maintainer's call. [test_writer.md, Finding 17](test_writer.md#findings)
75. A failing row write and a busy re-run are forced through public input (a `RAISE(ABORT)` trigger, a `DbEvents`
    subclass), not by monkeypatching private writers. Milestone 2, the maintainer's call.
    [test_writer.md, Finding 18](test_writer.md#findings)
76. `_record` is inlined into each `record_*`'s job, because `guards.no-callbacks` refuses a call of a callable
    parameter; behaviour unchanged. Milestone 2, the maintainer's call.
    [test_writer.md, Finding 19](test_writer.md#findings)
77. The five readers of `DbCheckpoints` and `DbOutbox` take a keyword-only `connection`, so the store reads on its read
    connection; without it they read as before. Milestone 2, the maintainer's call.
    [test_writer.md, Finding 20](test_writer.md#findings)
78. `DbRunStore` and `open` take `checkpoints` and `outbox` after `rows`, both over the store's `client`. Milestone 2,
    the maintainer's call. [test_writer.md, Finding 21](test_writer.md#findings)
79. `am:670`'s read delegations are proved by behaviour (a read during a held write, a read inside a job, reads beside
    a busy writer), not a spy. Milestone 2, the maintainer's call. [test_writer.md, Finding 22](test_writer.md#findings)
80. The lease methods are unfenced, as in `am`: a stale token writes nothing, silently. None, by design.
    [test_writer.md, Finding 23](test_writer.md#findings)
81. `_record_claim_conflict` warns on `unlit.modules.runstore.adapters.db_run_store`. None, by design.
    [test_writer.md, Finding 24](test_writer.md#findings)
82. `DbEvents.run_lines` and `RunQueries.load_run` take a keyword-only `connection`, so the store's reads run on its
    read connection. Milestone 2, the maintainer's call. [test_writer.md, Finding 25](test_writer.md#findings)
83. `DbRunStore` and `open` take `queries` and `replay` after `outbox`; only `bootstrap/` builds them. Milestone 2, the
    maintainer's call. [test_writer.md, Finding 26](test_writer.md#findings)

**test_store.md**

84. The fence, the closed store and the writer thread are proved through `submit`, `record_*`, the checkpoint and
    comment writers and `rebuild_from_events`. Closed by card `599ac420`. [test_store.md, Finding 1](test_store.md#findings)
85. `:2105`'s spy on `Store._conn.close` is replaced by a closed-connection check after the writer thread ends. None,
    by design. [test_store.md, Finding 2](test_store.md#findings)
86. No row of `test_store.md` is `left` for a card of milestone 2. Closed by card `599ac420`.
    [test_store.md, Finding 3](test_store.md#findings)
87. No `store/db.py`, `leases.py` or `checkpoints.py` test is wholly unproved; the `store/queries.py` reads of the four
    proved in part are proved through the store and `RunQueries`. Closed by card `599ac420`.
    [test_store.md, Finding 4](test_store.md#findings)
88. `_delete_run` is `DbRunRows.delete_run`, so `DbRunStore` holds no projection SQL. Milestone 2, the maintainer's
    call. [test_store.md, Finding 5](test_store.md#findings)
89. `DbRunStore` and `open` take `queries` and `replay` after `outbox`, the parameters of `test_writer.md` Finding 26.
    Milestone 2, the maintainer's call. [test_store.md, Finding 6](test_store.md#findings)
90. `am`'s spies and saboteur are collaborator subclasses handed to the store. None, by design.
    [test_store.md, Finding 7](test_store.md#findings)
91. `:519`'s journal file is the `StoreLayout` path. None, by design. [test_store.md, Finding 8](test_store.md#findings)
92. "Creates no run directory" is `_files` unchanged under `tmp_path`. None, by design.
    [test_store.md, Finding 9](test_store.md#findings)
93. A rebuild returns attempts in journal order, `load_run` by `n`, in `am` and here. Milestone 2, the maintainer's
    call. [test_store.md, Finding 10](test_store.md#findings)

**test_control.md**

94. The live control is an adapter, not a service; the `runs` module will reach it through a port that its first use
    adds. Closed by card `67fd98f3`: `runs` reaches `LiveControl` through `RunRecords.controlled`, over `runstore`'s
    `ApplyControls` and `DbRunHolds`
    (`tests/modules/runstore/adapters/test_db_run_holds.py::test_controlled_applies_a_pending_request_and_answers_the_work`).
    [test_control.md, Finding 1](test_control.md#findings)
95. The process probe is `LocalProcesses` in `infra/`; the application now reaches it through the `Processes` port
    (`unlit/modules/runstore/application/ports/processes.py`), which the wiring fills with `LocalProcesses`. Closed by
    card `67137ec6`. [test_control.md, Finding 2](test_control.md#findings)
96. `lease_is_live` is `LeaseRow.is_live`; `Lease` asks the probe first, also for another host's row. Milestone 2, the
    maintainer's call. [test_control.md, Finding 3](test_control.md#findings)
97. `clock`, `ids` and `processes` are required, never defaulted to the real ones. Milestone 2, the maintainer's call.
    [test_control.md, Finding 4](test_control.md#findings)
98. `DbLeases.pending_controls` takes a keyword-only `connection`. Milestone 2, the maintainer's call.
    [test_control.md, Finding 5](test_control.md#findings)
99. `apply_pending`, `watch`, `controlled` are methods of `LiveControl` (`parts.adapters.holds`). Milestone 2, the
    maintainer's call. [test_control.md, Finding 6](test_control.md#findings)
100. `card_claim`, `branch_claim` are static methods of `ClaimRow` (`parts.domain.holds`). Milestone 2, the
     maintainer's call. [test_control.md, Finding 7](test_control.md#findings)
101. `am`'s proxies are reshaped into `DbLeases` and `DbRunStore` subclasses through the real retry;
     No hook is replaced. Milestone 2, the maintainer's call.
     [test_control.md, Finding 8](test_control.md#findings)
102. `:356`'s no-`sqlite3` scan is left; no rule pins it. Milestone 2, the maintainer's call.
     [test_control.md, Finding 9](test_control.md#findings)
103. The heartbeat thread and the logger are named for `unlit`. None, by design.
     [test_control.md, Finding 10](test_control.md#findings)

**test_replay.md**

104. `am`'s `test_replay.py` proves no replay behaviour, which `am` proves through `Store` in `tests/test_store.py`;
     `unlit` proves `replay` and `diverging` directly, and the `test_store.py` rows are mapped. Closed by card
     `599ac420`. [test_replay.md, Finding 1](test_replay.md#findings)
105. `replay` and `diverging` are pure, yet sit in `adapters/`, the only runstore part that may import `runs`' contract;
     moving `runs`' records to `kernel/` is the maintainer's. Milestone 2, the maintainer's call.
     [test_replay.md, Finding 2](test_replay.md#findings)
106. `RunReplay` has no port: its users are `DbRunStore` and `DbStatusReader`, both adapters. None, by design.
     [test_replay.md, Finding 3](test_replay.md#findings)
107. `_NODE_MODELS` lost its `pydantic.BaseModel` annotation; a `ValidationError` still propagates, caught as
     `ValueError`. None, by design. [test_replay.md, Finding 4](test_replay.md#findings)
108. A non-node line handed to `replay` is read as an attempt line; `DbRunStore` filters by `NODE_KINDS` first. Closed
     by card `599ac420`. [test_replay.md, Finding 5](test_replay.md#findings)
109. `ProjectionDivergedError`'s message names `rebuild_from_events(..., force=True)`, which `DbRunStore` has. Closed
     by card `599ac420`. [test_replay.md, Finding 6](test_replay.md#findings)
110. Four source-scan tests are left; `xarch check --strict` holds what they held. None, by design.
     [test_replay.md, Finding 7](test_replay.md#findings)

**test_queries.md**

111. `am`'s `test_queries.py` proves `list_runs`' paging and scoping but not `progress`, `card_id`, `story_id`,
     `load_run`, `run_status`, `run_config` or most of `latest_run_id`; `unlit` proves them directly, and the
     `test_store.py` rows that prove them in `am` are mapped. Closed by card `599ac420`.
     [test_queries.md, Finding 1](test_queries.md#findings)
112. `RunSummary.status` is typed by `RunStatus`, a copy of `runs`' `Status` in runstore's `domain/`, pinned equal by a
     test; moving `Status` to `kernel/` goes with `test_replay.md` Finding 2. Milestone 2, the maintainer's call.
     [test_queries.md, Finding 2](test_queries.md#findings)
113. `RunQueries` has no port: its users are `DbRunStore` and the read side's adapters; `RunLease` is filled by the
     `runs` read side (`application/logic/runs.py`). None, by design. [test_queries.md, Finding 3](test_queries.md#findings)
114. `SqliteClient` enforces `runs.project_id`'s foreign key, so a run naming no `projects` row is pinned with foreign
     keys off. None, by design. [test_queries.md, Finding 4](test_queries.md#findings)
115. `RunQueries` joins the caller's `connect()` block where `am` took a connection; `load_run` runs on a
     `RunsDatabase` read connection through `DbRunStore` and on any given connection. Closed by card `599ac420`.
     [test_queries.md, Finding 5](test_queries.md#findings)
116. Five tests are left: three source scans, which `xarch check --strict` holds, and two patch seams of `Store`,
     `cli.py` and `orchestrate.py`, which `unlit` tests do not patch. None, by design.
     [test_queries.md, Finding 6](test_queries.md#findings)

**test_cli.md**

117. The two refusal texts that named `agent-manager runs` name `unlit runs`. None, by design.
     [test_cli.md, Finding 1](test_cli.md#findings)
118. `DbStatusReader` hands the application `run.model_dump()`; the logic works over plain dicts. None, by design.
     [test_cli.md, Finding 2](test_cli.md#findings)
119. `status` reads `now` once, before the snapshot. None, by design. [test_cli.md, Finding 3](test_cli.md#findings)
120. Liveness reaches the status reader as a predicate. None, by design. [test_cli.md, Finding 4](test_cli.md#findings)
121. The status reader catches `ValueError` for pydantic's `ValidationError`. None, by design.
     [test_cli.md, Finding 5](test_cli.md#findings)
122. `MigrationRequiredError` rows are left: no legacy database exists in `unlit`. None, by design.
     [test_cli.md, Finding 6](test_cli.md#findings)
123. No acceptance test shows a recorded run through the real wiring, since nothing writes `runs.db` before milestone
     5. Card `f2717cab` proves 82 recorded `status` reads in two tests chained through the recorded view, the load and
     the print; that they are not one test through the wiring is `outside_proof.md` Finding 2, the open part.
     Milestone 2, the maintainer's call. [test_cli.md, Finding 7](test_cli.md#findings)
124. "Never opens a journal" is "no file under the data folder is read or created". None, by design.
     [test_cli.md, Finding 8](test_cli.md#findings)
125. `render`, `ok_envelope`, `error_envelope` and `resolve_repo_dir`'s tests are mapped with `status`. None, by
     design. [test_cli.md, Finding 9](test_cli.md#findings)
126. The folder port's method is `locate`, not `resolve`, because the profile bans a `.resolve()` call by name in a
     test of `adapters/`. Milestone 2, the maintainer's call. [test_cli.md, Finding 10](test_cli.md#findings)
127. `--before`'s scoped refusal names `unlit runs`. None, by design. [test_cli.md, Finding 11](test_cli.md#findings)
128. `runs` reads `now` once in the service, before the snapshot. None, by design.
     [test_cli.md, Finding 12](test_cli.md#findings)
129. `CliError` is defined in `runstore` with `am`'s class name, because the envelope's `type` is the class name.
     Milestone 2, the maintainer's call. [test_cli.md, Finding 13](test_cli.md#findings)
130. No acceptance test lists a recorded run through the real wiring. Card `f2717cab` proves 50 recorded `runs`
     listings in two tests chained through the recorded view; that they are not one test through the wiring is
     `outside_proof.md` Finding 2, the open part. Milestone 2, the maintainer's call.
     [test_cli.md, Finding 14](test_cli.md#findings)
131. `events`' unknown-run text names `unlit runs --all-projects`. None, by design.
     [test_cli.md, Finding 15](test_cli.md#findings)
132. `--project` is located by `RepoFolders.locate` in the service; a missing path or a file is never refused. None,
     by design. [test_cli.md, Finding 16](test_cli.md#findings)
133. `events`' checks all run in the service, in `am`'s order, before any port. None, by design.
     [test_cli.md, Finding 17](test_cli.md#findings)
134. No acceptance test lists a recorded event through the real wiring. Card `f2717cab` proves 97 recorded `events`
     reads in two tests chained through the recorded view; that they are not one test through the wiring is
     `outside_proof.md` Finding 2, the open part. Milestone 2, the maintainer's call.
     [test_cli.md, Finding 18](test_cli.md#findings)
135. `logs`' texts name `unlit status`/`unlit runs`; the stderr prefix is `unlit logs:`. None, by design.
     [test_cli.md, Finding 19](test_cli.md#findings)
136. A `LogsSelection` with neither an attempt row nor a step folder cannot be built; `am`'s two errors for it are
     gone. Milestone 2, the maintainer's call. [test_cli.md, Finding 20](test_cli.md#findings)
137. The poll bound is the `Polls` port; `POLL_SECONDS` stays 0.25. None, by design.
     [test_cli.md, Finding 21](test_cli.md#findings)
138. A closed pipe is proved by the lines iterator raising `BrokenPipeError`. None, by design.
     [test_cli.md, Finding 22](test_cli.md#findings)
139. No acceptance test shows a recorded attempt or a stream through the real wiring. Card `f2717cab` proves 80
     recorded `logs` reads in two tests chained through the recorded view, and no `logs --follow` stream; that the
     reads are not one test through the wiring is `outside_proof.md` Finding 2, the open part. Milestone 2, the
     maintainer's call. [test_cli.md, Finding 23](test_cli.md#findings)
140. `step_end_status`'s two tests, once marked for milestone 5, are mapped. None, by design.
     [test_cli.md, Finding 24](test_cli.md#findings)
141. `watch`'s "exactly one" text names `unlit watch`; its stderr prefix is `unlit watch:`. None, by design.
     [test_cli.md, Finding 25](test_cli.md#findings)
142. The hello keeps the key `am`, its value `unlit`'s installed version, which the replay expects where the recordings
     hold `0.2.0`. Closed by [the hello's version](../engine-deviations.md#the-followers-hello-carries-unlits-version-under-the-key-am).
     [test_cli.md, Finding 26](test_cli.md#findings)
143. The polls are counted through `Polls`; the reads `am` spied on are `FakeWatchReader`'s recorded calls. None, by
     design. [test_cli.md, Finding 27](test_cli.md#findings)
144. No acceptance test shows a recorded event or a stream through the real wiring, and the recordings hold no
     driven `watch` read: card `f2717cab` sets `watch` and its streams aside, so `watch` is proved against `am`'s
     output nowhere; the open part is `outside_proof.md` Finding 2. Milestone 2, the maintainer's call.
     [test_cli.md, Finding 28](test_cli.md#findings)
145. `--project` is located once, before the stream. None, by design.
     [test_cli.md, Finding 29](test_cli.md#findings)

**test_cli_read_only.md**

146. `migrate`, the migration marker and `export` rows are left: that code is not brought over. None, by design.
     [test_cli_read_only.md, Finding 1](test_cli_read_only.md#findings)
147. No acceptance test shows a recorded run through the real wiring; card `f2717cab` proves 82 recorded `status`
     reads in two chained tests, not one through the wiring (`outside_proof.md` Finding 2). Milestone 2, the
     maintainer's call. [test_cli_read_only.md, Finding 2](test_cli_read_only.md#findings)
148. No acceptance test lists a recorded run through the real wiring; card `f2717cab` proves 50 recorded `runs`
     listings in two chained tests, not one through the wiring (`outside_proof.md` Finding 2). Milestone 2, the
     maintainer's call. [test_cli_read_only.md, Finding 3](test_cli_read_only.md#findings)
149. No acceptance test lists a recorded event through the real wiring; card `f2717cab` proves 97 recorded `events`
     reads in two chained tests, not one through the wiring (`outside_proof.md` Finding 2). Milestone 2, the
     maintainer's call. [test_cli_read_only.md, Finding 4](test_cli_read_only.md#findings)
150. No acceptance test shows a recorded attempt or a stream through the real wiring; card `f2717cab` proves 80
     recorded `logs` reads in two chained tests and no stream (`outside_proof.md` Finding 2). Milestone 2, the
     maintainer's call. [test_cli_read_only.md, Finding 5](test_cli_read_only.md#findings)
151. No acceptance test shows a watch stream through the real wiring, and the recordings hold no driven `watch` read
     (`outside_proof.md` Finding 2). Milestone 2, the maintainer's call.
     [test_cli_read_only.md, Finding 6](test_cli_read_only.md#findings)

**test_backup.md**

152. The text names `runs.db` and starts `unlit backup refused`, not a word-for-word `unlit.db`. Milestone 2, the
     maintainer's call. [test_backup.md, Finding 1](test_backup.md#findings)
153. The default file is `backups/unlit-<stamp>.db`. None, by design. [test_backup.md, Finding 2](test_backup.md#findings)
154. The unmigrated machine has no counterpart; a foreign table and a newer `user_version` prove no schema is
     refused. None, by design. [test_backup.md, Finding 3](test_backup.md#findings)
155. The restore property is proved on `runs.db`, but `unlit` has no written restore procedure. Milestone 2, the
     maintainer's call. [test_backup.md, Finding 4](test_backup.md#findings)
156. A test-local `RunsDatabase` subclass replaces the patched `store_db.open_reader`. None, by design.
     [test_backup.md, Finding 5](test_backup.md#findings)

**test_cli_backup.md**

157. The patched `cli._utcnow` is the `Clock` port; three tests share the stamp's proof. None, by design.
     [test_cli_backup.md, Finding 1](test_cli_backup.md#findings)
158. The help text differs from `am`'s: it names `runs.db` and `unlit-<UTC stamp>.db`, as `test_backup.md` Finding 1
     says. Milestone 2, the maintainer's call. [test_cli_backup.md, Finding 2](test_cli_backup.md#findings)

**outside_proof.md**

159. `resume_killed_milestone`'s story order across a resume came from rows `am`'s live run wrote, not from events, so
     the read is not proved; milestone 5's replay of the run is where `unlit`'s live order can be held to `am`'s. Closed
     by card `3c8f5d48`: the replay row `resume_killed_milestone` (deviation). [outside_proof.md, Finding
     1](outside_proof.md#findings)
160. The outside proof is two tests chained through the recorded view, the load and the print, not one test through
     the wiring. Milestone 2, the maintainer's call. [outside_proof.md, Finding 2](outside_proof.md#findings)
161. A read that shows a lease or a control request is not proved: neither row is an event. Milestone 2, the
     maintainer's call. [outside_proof.md, Finding 3](outside_proof.md#findings)
162. Reads made before a scenario's last event (34 reads) are not proved: a store holding every event answers with a
     later head. None, by design. [outside_proof.md, Finding 4](outside_proof.md#findings)
163. A lane-form recording leaves every time unranked, so the order of a listing of two runs is not proved (10
     listings). None, by design. [outside_proof.md, Finding 5](outside_proof.md#findings)
164. `contract_reset` is driven: its runs' events together hold one sequence, so every read but one is proved. None, by
     design. [outside_proof.md, Finding 6](outside_proof.md#findings)
165. The attempt paths keep `am`'s data folder, as the events hold it. None, by design.
     [outside_proof.md, Finding 7](outside_proof.md#findings)
166. No driven read holds `am`, `AM_X` or `am-key:`, so no rename beyond `as_unlit` was needed. None, by design.
     [outside_proof.md, Finding 8](outside_proof.md#findings)
167. `read_only_uri` picked `immutable=1` after checking that no `-wal` or `-shm` existed, so a writer that started
     right after the check checkpointed under a reader that took no lock, and the reader saw none of its commits.
     `open_read_only` now opens such a file `mode=rw` with `PRAGMA query_only=ON` when the file and its folder can be
     written, which locks as every connection does and removes the two files again on close; it reads `immutable` only
     where they cannot be written, so a reader needs no write access it did not have
     (`tests/modules/runstore/adapters/test_runs_database.py::test_a_reader_opened_before_a_writers_first_write_sees_it`,
     `::test_reading_a_settled_file_in_a_folder_that_cannot_be_written_creates_nothing`). Closed by the deviation in
     [engine-deviations.md](../engine-deviations.md#a-reader-of-a-settled-run-database-takes-sqlites-locks).
     [test_db.md, Finding 12](test_db.md#findings)
168. In `am`, a heartbeat error other than `StoreBusyError` ended the heartbeat thread silently and the lease went
    stale under a live run; `Lease` now logs it as an error naming the token and keeps beating, and only a
    `LeaseLostError` ends the thread. Changes a log line only, no recorded output. Closed by
    `L::test_a_raw_error_is_logged_and_the_next_beat_moves_the_heartbeat`; see
    [engine-deviations.md](../engine-deviations.md). [test_control.md, Finding
    11](test_control.md#findings)
169. In `am`, `apply_pending` and the close of the window ran synchronously on the event loop, so a busy database
    stalled the run's own tasks. `LiveControl.watch` and `controlled` now run every database call in a worker thread
    (`apply_pending_off_loop`, `asyncio.to_thread`) and keep the order: request then mark each row, watcher stopped,
    window closed, one final sweep; the `StopSignal` is still called on the loop. Closed by
    `L::test_controls_touch_the_database_off_the_event_loop_thread`; see
    [engine-deviations.md](../engine-deviations.md). [test_control.md, Finding
    12](test_control.md#findings)
170. `RunstoreController._REFUSED` caught every `ValueError`, so a programming error read as a refusal. It now catches
     the module's own `RefusedValueError`, which carries the class name and text of the error first raised and is
     raised where a value is refused: reading the database, replaying or rendering its events, taking or adopting a
     lease, recording a control and checking its command. Every refusal keeps its `type` and message; any other
     `ValueError` propagates
     (`tests/modules/runstore/application/test_runs.py::test_a_value_error_that_is_no_refusal_propagates`). Closed by
     the deviation in [engine-deviations.md](../engine-deviations.md#only-a-refused-value-is-a-refusal). [test_cli.md,
     Finding 30](test_cli.md#findings)
171. In `am`, `replay` folded any line that was not a run, story, subtask or phase upsert as an attempt; its callers
    pass only `NODE_KINDS` lines, so no recorded output depended on it. `unlit`'s `replay` and `diverging` now skip a
    line outside `NODE_KINDS` (`lease_acquired`, `control_handled`, and the rest), so a caller that passes every
    event of a run gets the same tree. Closed by `test_replay_skips_the_events_that_are_not_nodes_of_the_tree` and
    `test_diverging_skips_the_events_that_are_not_nodes_of_the_tree`; see
    [engine-deviations.md](../engine-deviations.md). [test_replay.md, Finding
    8](test_replay.md#findings)
172. The envelope printed a datetime with `str()` (space separator, `2026-10-07 05:48:08+00:00`) while the lease and
     control fields printed `.isoformat()` (`T`). A deliberate deviation from `am` that differs from the recordings'
     `status` tree `started_at` and `ended_at` and `runs` `started_at` (the space form). Closed by `265c5ed`: every
     datetime prints `.isoformat()`; see [engine-deviations.md](../engine-deviations.md). [test_cli.md, Finding 31](test_cli.md#findings)
173. In `am`, `Store.read` ran multi-statement reads on an autocommit connection, so `load_run` could return a tree
    that matched no committed state while the writer committed. `DbRunStore.read` now runs its query inside one
    `read_snapshot`, so `load_run`, `latest_open_checkpoint` and every reader built on it see one state. Closed by
    `S::test_one_read_sees_one_committed_state_whatever_the_writer_commits_meanwhile`; see
    [engine-deviations.md](../engine-deviations.md). [test_store.md, Finding
    11](test_store.md#findings)

### Milestone-wide findings

1. The wiring builds the read side only. `_runstore` in `unlit/bootstrap/app.py:251-343` builds `RunsDatabase`,
   `RunQueries`, `DbEvents`, `DbLeases`, `DbProjects`, `RunReplay`, the five readers, `LocalAttemptFiles`,
   `SqliteBackups` and the six services; it builds no `DbRunStore`, `BusyRetry`, `DbRunRows`, `DbCheckpoints`,
   `DbOutbox`, `LiveControl` or `JournalFile`. The store's write side, its writer thread, its leases, checkpoints,
   outbox and control requests are proved by adapter tests only (`tests/modules/runstore/adapters/`), and reached the
   running app with the write commands in milestone 5. Only `JournalFile`, which no code reads, stays unbuilt. Closed by
   card `67fd98f3`: `_runstore` in `unlit/bootstrap/app.py` builds `DbRunHolds` and `DbRunReads` over `DbRunRows`,
   `DbCheckpoints`, `DbOutbox`, `BusyRetry`, `LiveControl` and the journal, and the write commands reach them through
   the real wiring (`tests/acceptance/test_engine_commands.py`,
   `tests/scenario/test_bootstrap_card_run.py::test_a_card_run_drives_the_subtask_to_done_through_the_real_wiring`).
2. Design l. 144 gives `runstore` `store/*` except `legacy`. `store/db.py`'s migration marker code and
   `store/journal.py`'s verbatim reader are not brought over either, because they serve `migrate` (design l. 100-101),
   nor are `store/writer.py`'s `connection` and `_main_file` ([test_writer.md](test_writer.md#findings) Findings 4 and
   5). None, by design.
3. Design l. 172 asks for a first outside proof in which a recording's events are loaded into the new store and the
   read commands' output is compared with what `am` printed. Card `f2717cab` does it in two tests chained through the
   recorded view, not one ([outside_proof.md](outside_proof.md#findings) Finding 2), and its driven reads cover
   `status`, `runs`, `events` and `logs`, none of `watch`. Every command of l. 172 has an acceptance test through the
   wiring: `tests/acceptance/test_{status,runs,events,logs,watch,backup}.py`. Milestone 2, the maintainer's call.

Here "design" means `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md`.

## Milestone 3: the files mapped

Counted as in milestone 2 (the rules above milestone 2's table): `Added` counts the rows with the verdict `added` in
`## Tests` plus the bullets of `## Added`. `test_argv_guard.md`, `test_detach.md` and `test_locks.md` have no
`## Added` section, so for them this rule gives the same numbers as milestone 1's.

| Map | `am` test file | Card | Tests | Mapped | Left | Added |
|---|---|---|---|---|---|---|
| [test_argv_guard.md](test_argv_guard.md) | `tests/test_argv_guard.py` | `1270a6ee` | 20 | 19 | 1 | 4 |
| [test_detach.md](test_detach.md) | `tests/test_detach.py` | `780ba591` | 15 | 14 | 1 | 26 |
| [test_locks.md](test_locks.md) | `tests/test_locks.py` | `1d7a9b7a` | 21 | 21 | 0 | 4 |
| [test_claude_limits.md](test_claude_limits.md) | `tests/harness/test_claude_limits.py` | `54029bf4`, `07d3f60d` | 10 | 10 | 0 | 5 |
| [test_base.md](test_base.md) | `tests/harness/test_base.py` | `07d3f60d` | 9 | 8 | 1 | 1 |
| [test_claude.md](test_claude.md) | `tests/harness/test_claude.py` | `07d3f60d` | 17 | 13 | 4 | 2 |
| [test_registry.md](test_registry.md) | `tests/harness/test_registry.py` | `07d3f60d` | 3 | 3 | 0 | 0 |
| [test_launcher.md](test_launcher.md) | `tests/harness/test_launcher.py` | `6d5a7649`, `1d1405df` | 61 | 58 | 3 | 10 |
| **Total** | | | 156 | 146 | 10 | 52 |
| [launcher_seam.md](launcher_seam.md) | — (the launcher's seam recording) | `5b8bca8a` | — | 68 | 4 | 0 |

The `launcher_seam.md` row counts recorded cases, not tests, and is not summed in the total: it maps no `am` test file,
so `Tests` is `—`; `Mapped` is its 68 replayed cases and `Left` its 4 cases under the real `bwrap` and `unshare` (its
`## Not replayed`).

Milestone 3's cards also changed two earlier maps, which stay counted in their own milestone's table:
[test_limits.md](test_limits.md) in milestone 1's and [test_paths.md](test_paths.md) in milestone 2's.

Each of the 10 `left` rows and each of the 4 cases not replayed gives its reason in its map, and none waits for a later
milestone. The import-guard rows `left` in `test_argv_guard.md`, `test_detach.md` and `test_claude.md` (four) are held
by `xarch check --strict`; the 4 cases not replayed are `launcher_seam.md`'s Finding 1.

## Milestone 3: findings

Each entry gives the finding in short, then what closes it, then a link to the full text. The list gathers every finding
of every milestone-3 map, one entry each, including those already closed. "Closed by card" names the card of this
milestone that proves or removes it; "Milestone 4", "Milestone 5" or "Milestones 4 and 5" named the later milestone
whose code would prove or remove it; after milestone 5 each such entry names the card that did, or ends "Milestone 5,
the maintainer's call" with the gap stated; "Milestone 3, the maintainer's call" marks a choice a card of this milestone
flagged for the maintainer, which landing the milestone settles; "None, by design" marks a choice or a fact that leaves
nothing to close.

**test_argv_guard.md**

1. Nothing reads `UNLIT_VERIFY_JSON` back under `--verify-from-env` yet, and no command calls the guard first:
   `bootstrap/` builds `HarnessController.reexec_neutral` and nothing calls it. Closed by card `76c49443`:
   `tests/acceptance/test_app.py::test_a_failed_reexec_leaves_the_argv_warning_on_the_app` (`main` runs the guard before
   any command) and `tests/cli/commands/test_run.py::test_the_flags_reach_settle_as_typed` row `verify-from-env`.
   [test_argv_guard.md, Finding 1](test_argv_guard.md#findings)
2. A `--` taken as another option's value (`unlit run --card -- --verify x`) is read as the terminator, so the guard
   leaves that `--verify` in argv; this fails safe and is `am`'s behaviour. None, by design.
   [test_argv_guard.md, Finding 2](test_argv_guard.md#findings)

**test_detach.md**

3. Nothing calls the detach use cases yet: the `--detach` hand-off, the lease hand-off, the board stem and the
   `BoardLogExistsError` message live in `am`'s `cli.py` and `orchestrate.py`. `runs` carries them now. Closed by card
   `bfe79a91`. [test_detach.md, Finding 1](test_detach.md#findings)
4. `am`'s caller rule that no sqlite connection and no heartbeat thread is alive at the fork is a docstring obligation
   on the port `Detacher`; `HandOffService` detaches only after the hold closed its records. Closed by card
   `bfe79a91`. [test_detach.md, Finding 2](test_detach.md#findings)
5. The bootstrap wiring of `HarnessController`'s detach use cases to `runstore` has no test, since no command calls
   them yet. Closed by card `67fd98f3`: `tests/acceptance/test_composition.py::test_a_detached_runs_log_lands_in_runstores_run_folder`. [test_detach.md, Finding 3](test_detach.md#findings)

**test_locks.md**

6. The lock had no port, fake, bootstrap wiring or mapping of `LockTimeoutError` to a result; the `harness` use case
   `HoldProjectLock` brings them, its timeout `LockTimedOut` and its refusals `LockRefused`. Closed by card `5c5fda84`.
   [test_locks.md, Finding 1](test_locks.md#findings) The `workflow` board adapter now takes the lock and its acceptance
   test exercises the bootstrap wiring (card `3f7d3404`); the git lock did not, since no adapter implemented
   `RepositoryLock`, nor did the outbox flush. Closed by card `67fd98f3`:
   `tests/acceptance/test_composition.py::test_a_worktree_step_holds_the_repositorys_git_lock_across_processes` for the
   git lock, and `_runs` gives the flush `BoardModuleRunsBoard`, whose `write_lock` is the board's cross-process lock
   (`tests/acceptance/test_workflow_board.py::test_the_write_lock_is_the_projects_cross_process_board_lock`), though no
   test of its own names `BoardModuleRunsBoard`. [test_locks.md, Finding 4](test_locks.md#findings)
7. The lock files live in `<data dir>/locks/`, not in `am`'s `~/.local/share/agent-manager/projects/`, so `am` and
   `unlit` driving one repository at once do not exclude each other. None, by design.
   [test_locks.md, Finding 2](test_locks.md#findings)
8. A positive in-process wait is a real `threading.RLock` wait, not injectable; it is proved without a clock by
   `test_two_threads_serialise_on_the_in_process_layer` and `test_the_flock_gets_only_what_the_in_process_wait_left`.
   None, by design. [test_locks.md, Finding 3](test_locks.md#findings)

**test_claude_limits.md**

9. `ClaudeAdapter.limit_hit` is the `claude` adapter's `limit_hit(text, now)`, proved by
   `tests/modules/harness/application/logic/test_claude.py`, and a missing log by `test_read_limit`'s `unreadable-log`
   row. Closed by card `07d3f60d`. [test_claude_limits.md, Finding 1](test_claude_limits.md#findings)

**test_launcher.md**

10. `kill_tree`'s `PermissionError` branch has no test: Linux's `getpgid` does not refuse a pid of the same user; the
    `ProcessLookupError` branch, which takes the same path, is proved. None, by design.
    [test_launcher.md, Finding 1](test_launcher.md#findings)
11. `IsolationService.probe`'s refusal of a mode other than `bwrap` or `unshare` cannot be reached through the
    controller; the service's replay of `probe_refuses_direct`, `probe_refuses_container` and `probe_refuses_docker`
    proves it. Closed by card `5b8bca8a`. [test_launcher.md, Finding 2](test_launcher.md#findings)

**launcher_seam.md**

12. The isolated runs under the real `bwrap` and `unshare` (the log, the ready file and the tree kill of four cases)
    are proved by no gate test; the wrapped argv is. Milestone 3, the maintainer's call.
    [launcher_seam.md, Finding 1](launcher_seam.md#findings)

**test_limits.md**

13. No gate test or guard checks that only the `claude` adapter's files name `claude_limits` or quote `hit your`:
    `application/logic/claude.py` and `application/services/limit_service.py` both import `parse_limit`, and a
    `harness` file or `README.md` quoting the wording would pass every gate. Milestone 3, the maintainer's call.
    [test_limits.md, Finding 2](test_limits.md#findings)

`test_base.md`, `test_claude.md` and `test_registry.md` have no findings.

## Milestone 4: the files mapped

Counted as in milestones 2 and 3 (the rules above milestone 2's table): `Added` counts the rows with the verdict
`added` in `## Tests` plus the new tests listed under `## Added`, one bullet or one `added` table row each
(eight maps list theirs as a table: `test_worktree.md`, `test_stale_base.md`, `test_docs_commit.md`,
`test_integrate_step.md`, `test_rollup.md`, `test_board.md`, `test_fake_board.md` and `test_walk.md`).

| Map | `am` test file | Card | Tests | Mapped | Left | Added |
|---|---|---|---|---|---|---|
| [test_worktree.md](test_worktree.md) | `tests/steps/test_worktree.py` | `175188b8` | 44 | 41 | 3 | 26 |
| [test_stale_base.md](test_stale_base.md) | `tests/steps/test_stale_base.py` | `217474fe`, `9f7e3355` | 9 | 9 | 0 | 15 |
| [test_plan_check.md](test_plan_check.md) | `tests/steps/test_plan_check.py` | `b0619ec5` | 41 | 41 | 0 | 10 |
| [test_docs_commit.md](test_docs_commit.md) | `tests/steps/test_docs_commit.py` | `3429c885`, `9f7e3355` | 37 | 36 | 1 | 24 |
| [test_integrate_step.md](test_integrate_step.md) | `tests/steps/test_integrate.py` | `6f22906b` | 39 | 39 | 0 | 11 |
| [test_verify.md](test_verify.md) | `tests/steps/test_verify.py` | `b17113d5`, `4ecbfcef`, `b71967cd` | 87 | 87 | 0 | 17 |
| [test_rollup.md](test_rollup.md) | `tests/steps/test_rollup.py` | `6cd37fc7` | 35 | 35 | 0 | 7 |
| [test_board.md](test_board.md) | `tests/test_board.py` | `3f7d3404` | 70 | 42 | 28 | 17 |
| [test_fake_board.md](test_fake_board.md) | `tests/test_fake_board.py` | `6cd37fc7` | 33 | 27 | 6 | 18 |
| [test_dispatch.md](test_dispatch.md) | `tests/test_dispatch.py` | `d0d50a8e`, `bc8bb7ca`, `cc440b98` | 138 | 129 | 9 | 20 |
| [test_integrate_workflow.md](test_integrate_workflow.md) | `tests/test_integrate_workflow.py` | `6eaf7a21`, `6215a331` | 6 | 6 | 0 | 0 |
| [test_state.md](test_state.md) | `tests/runtime/test_state.py` | `efdcbfa8` | 5 | 5 | 0 | 1 |
| [test_context.md](test_context.md) | `tests/runtime/test_context.py` | `efdcbfa8` | 6 | 5 | 1 | 8 |
| [test_bridge.md](test_bridge.md) | `tests/runtime/test_bridge.py` | `da7f6748` | 6 | 6 | 0 | 3 |
| [test_checkpoint.md](test_checkpoint.md) | `tests/runtime/test_checkpoint.py` | `3a6bd80f` | 22 | 22 | 0 | 12 |
| [test_compile.md](test_compile.md) | `tests/runtime/test_compile.py` | `5334e07d` | 34 | 34 | 0 | 10 |
| [test_walk.md](test_walk.md) | `tests/runtime/test_walk.py` | `c4d3cf88`, `ce03275f` | 30 | 29 | 1 | 45 |
| [test_engine.md](test_engine.md) | `tests/test_engine.py` | `e12a99f9`, `6215a331` | 91 | 91 | 0 | 10 |
| [test_engine_registry.md](test_engine_registry.md) | `tests/runtime/test_engine_registry.py` | `5334e07d` | 6 | 6 | 0 | 1 |
| [test_stop_bridge.md](test_stop_bridge.md) | `tests/runtime/test_stop_bridge.py` | `da7f6748`, `6215a331` | 10 | 10 | 0 | 0 |
| [test_cancellation.md](test_cancellation.md) | `tests/runtime/test_cancellation.py` | `da7f6748`, `6215a331` | 7 | 7 | 0 | 0 |
| [test_resume.md](test_resume.md) | `tests/runtime/test_resume.py` | `6215a331` | 36 | 36 | 0 | 0 |
| [test_exactly_once.md](test_exactly_once.md) | `tests/runtime/test_exactly_once.py` | `6215a331` | 15 | 15 | 0 | 2 |
| **Total** | | | 807 | 758 | 49 | 257 |
| [steps_seam_verify.md](steps_seam_verify.md) | — (the steps' seam recording, step `verify`) | `b17113d5`, `4ecbfcef` | — | 119 | 0 | 0 |
| [steps_seam_docs_commit.md](steps_seam_docs_commit.md) | — (the steps' seam recording, step `docs_commit`) | `3429c885`, `9f7e3355` | — | 30 | 30 | 0 |
| [steps_seam_integrate.md](steps_seam_integrate.md) | — (the steps' seam recording, step `integrate`) | `6f22906b` | — | 23 | 34 | 0 |
| [steps_seam_worktree.md](steps_seam_worktree.md) | — (the steps' seam recording, step `worktree`) | `175188b8` | — | 21 | 27 | 0 |
| [steps_seam_plan_check.md](steps_seam_plan_check.md) | — (the steps' seam recording, step `plan_check`) | `b0619ec5` | — | 41 | 0 | 0 |
| [steps_seam_rollup.md](steps_seam_rollup.md) | — (the steps' seam recording, step `rollup`) | `6cd37fc7` | — | 37 | 0 | 0 |
| [steps_seam_stale_base.md](steps_seam_stale_base.md) | — (the steps' seam recording, step `stale_base`) | `217474fe`, `9f7e3355` | — | 0 | 9 | 0 |

The seven `steps_seam_*.md` rows count recorded cases of `tests/scenario/recordings/seams/steps.json`, not tests, and
are not summed in the total: they map no `am` test file, so `Tests` is `—`; `Mapped` is each map's replayed cases and
`Left` its cases left. Together they are 271 replayed and 100 left, the recording's 371 cases (milestone design §1),
each case `left` with its reason in its map.

Milestone 4's cards also changed earlier maps, which stay counted in their own milestone's table:
[test_dag.md](test_dag.md), [test_declared.md](test_declared.md), [test_integrate.md](test_integrate.md),
[test_loader.md](test_loader.md), [test_phases.md](test_phases.md), [test_prompt.md](test_prompt.md) and
[test_task.md](test_task.md) in milestone 1's, [test_checkpoints.md](test_checkpoints.md) in milestone 2's and
[test_locks.md](test_locks.md) in milestone 3's.

Each of the 49 `left` rows and each of the 100 left cases gives its reason in its map, and none waits for a later
milestone. `test_board.md`'s 28 rows and `test_fake_board.md`'s 6 test the `brd` binary's argv, envelope, payload and
process, which an in-process board does not have. `test_dispatch.md`'s 9 are a frozen settings value and an unknown
keyword, the `on_spawn` hook a launch no longer has, a result-model table by name that does not exist, and a runner
built without a recorded run, which cannot be built. `test_worktree.md`'s 3 are threads on real git (its Finding 5).
The source scans `left` in `test_context.md` and `test_walk.md` are held by `xarch check --strict`, and
`test_docs_commit.md`'s one is the real symlinked worktree, proved in halves. The 100 left cases build real
repositories or run real threads and record their final state, not the calls the step made, so each is proved in two
halves, as its row says.

## Milestone 4: findings

Each entry gives the finding in short, then what closes it, then a link to the full text. The list gathers every finding
of every milestone-4 map, one entry each, including those already closed, then the finding milestone 4 added to an
earlier map. "Closed by card" names the card of this milestone that proves or removes it; "Milestone 5" named the later
milestone whose code would prove or remove it, and after milestone 5 each such entry names the card that did, or ends
"Milestone 5, the maintainer's call" with the gap stated; "Milestone 4, the maintainer's call" marks a choice a card of
this milestone flagged for the maintainer, which landing the milestone settles; "Milestone 5, the maintainer's call"
marks such a choice, or a gap no card of milestone 5 closed, left to the maintainer; "None, by design" marks a choice or
a fact that leaves nothing to close.

**test_worktree.md**

1. `ensure` is proved in two halves, never on real git end to end: the git tier proves what each command does to a real
   repository, the services tier that `WorktreeService` issues the right commands in the right order over `FakeGitPort`
   and `FakeFiles`. The other states of `ensure` stay proved in two halves. Closed by card `67fd98f3`:
   `tests/acceptance/test_composition.py::test_a_worktree_step_holds_the_repositorys_git_lock_across_processes` runs
   `ensure` through the real composition on a real repository. [test_worktree.md, Finding 1](test_worktree.md#findings)
2. `am`'s `git_runner=` parameter is the `GitPort` port, its recorders are `FakeGitPort.calls`, and the missing-git
   test points `GitCli` at a missing file. None, by design. [test_worktree.md, Finding 2](test_worktree.md#findings)
3. `ensure` holds the port `RepositoryLock`, but no adapter implements it over `harness`'s `HoldProjectLock` (card
   `5c5fda84`) and nothing outside the tests builds the workflow controller. Closed by card `67fd98f3`: `_workflow` in
   `unlit/bootstrap/app.py` builds `HarnessRepositoryLock` over `harness`'s `HoldProjectLock`
   (`tests/modules/workflow/adapters/test_harness_repository_lock.py`,
   `tests/acceptance/test_composition.py::test_a_worktree_step_holds_the_repositorys_git_lock_across_processes`).
   [test_worktree.md, Finding 3](test_worktree.md#findings)
4. `os.path.realpath` and `Path.is_dir` are `Files.same_place` and `Files.is_folder`; a symlinked spelling is proved
   on real disk only. None, by design. [test_worktree.md, Finding 4](test_worktree.md#findings)
5. Threads on real git are proved in halves: the services tier holds the re-check and the add under the lock, the lock's
   own tests serialise two threads on one lock. The re-check finding a worktree another writer added is still proved
   only over fakes. Closed by card `67fd98f3`:
   `tests/acceptance/test_composition.py::test_a_worktree_step_holds_the_repositorys_git_lock_across_processes` shows on
   real git that a second process cannot take the lock while the step adds its worktree. [test_worktree.md, Finding
   5](test_worktree.md#findings)

**test_stale_base.md**

6. **The stale base was proved in two halves, never on real git end to end.** Card runs in a clone one commit behind
   its origin now fast-forward a checked-out base and one checked out nowhere, and leave a base with local-only commits
   (checked out or not) and a dirty checkout alone, through the built app
   (`tests/scenario/test_bootstrap_stale_base.py::test_a_stale_checked_out_base_is_fast_forwarded_and_the_card_is_cut_from_it`
   and its four neighbours). None, by design (the git tier still proves each command and the services their order).
   [test_stale_base.md, Finding 1](test_stale_base.md#findings)
7. Both services hold `RepositoryLock`, which no adapter implements over `harness`'s `HoldProjectLock` (card
   `5c5fda84`), and nothing outside the tests builds the workflow controller. Closed by card `67fd98f3`: `_workflow` in
   `unlit/bootstrap/app.py` gives `WorktreeService` and `StaleBaseService` one `HarnessRepositoryLock`
   (`tests/modules/workflow/adapters/test_harness_repository_lock.py`,
   `tests/acceptance/test_composition.py::test_a_worktree_step_holds_the_repositorys_git_lock_across_processes`).
   [test_stale_base.md, Finding 2](test_stale_base.md#findings)
8. A checked-out base is re-checked under the lock for cleanliness, not for its tip, so a writer that moves it
   meanwhile can leave the step reporting `True` without having moved it; no commit can be lost. Milestone 4, the
   maintainer's call. [test_stale_base.md, Finding 3](test_stale_base.md#findings)

**test_plan_check.md**

9. The step on a real file system is proved in two halves: `DiskFiles` on real files, `PlanCheckService` and the
   recording's replay over `FakeFiles`, whose error texts are pinned equal to the real ones. Closed by card `77cfa7d5`:
   the replay row `one_card_run` (deviation) runs `plan_check` on disk. [test_plan_check.md, Finding
   1](test_plan_check.md#findings)
10. `am`'s `list=` and `read=` callables are the `Files` port; the tests that injected `read=` put the error in
    `FakeFiles.refused`. None, by design. [test_plan_check.md, Finding 2](test_plan_check.md#findings)

**test_docs_commit.md**

11. The step is proved in two halves, never on real git end to end: the git tier proves each command, the services tier
    `DocsCommitService` and `DocsBackfillService` over fakes, and the symlinked worktree on real paths. No recording has
    a stale branch or a later commit to backfill, so `retire_stale_branch` and a non-empty backfill stay proved in two
    halves. Closed by card `77cfa7d5`: the replay row `one_card_run` (deviation) runs `docs_commit` on real git.
    [test_docs_commit.md, Finding 1](test_docs_commit.md#findings)
12. **A commit whose raw object is not UTF-8 text** made `cat-file`'s decoding raise `UnicodeDecodeError` out of the
    step, as in `am`. It no longer does: git's output is decoded with surrogate escapes and the rebuilt commit is
    written back byte for byte, pinned on real git by
    `tests/git/modules/workflow/adapters/test_git_cli.py::test_a_commit_in_another_encoding_comes_back_as_the_bytes_it_was`
    and through the step by `tests/modules/workflow/application/services/test_docs_backfill_service.py::test_backfill`.
    Closed by the deviation in
    [engine-deviations.md](../engine-deviations.md#output-that-is-not-utf-8-is-carried-as-surrogate-escapes).
    [test_docs_commit.md, Finding 2](test_docs_commit.md#findings)

**test_integrate_step.md**

13. The step is proved in two halves, never on real git end to end: the git tier proves each command and that `main` did
    not move, the services tier `IntegrateService` and `MergeGateService` over fakes. Closed by card `7cdbb736`: the
    replay rows `integrate_clean` and `integrate_conflict_resolved` (deviation) run `IntegrateService` and
    `MergeGateService` on real git. [test_integrate_step.md, Finding 1](test_integrate_step.md#findings)
14. **`dirty_paths` stripped each porcelain line**, so a staged and an unstaged modification (`M  b.js`, ` M b.js`)
    differed in the verdict only by a second space. A change that is only staged now reads `M b.js (staged)`; an
    unstaged one reads as the recording pins
    (`tests/modules/workflow/application/logic/test_merge_gate.py::test_dirty_paths_say_which_changes_are_only_staged`).
    Closed by the deviation in
    [engine-deviations.md](../engine-deviations.md#a-staged-change-says-so-in-the-merge-verdict).
    [test_integrate_step.md, Finding 2](test_integrate_step.md#findings)
15. **A touched file that cannot be read** (permissions) raises its `OSError` out of `measure_merge` and the gate, as
    in `am`, and so the gate never passes over it: the walk judges a gate that raises `broken`, naming the file, and
    fails the phase
    (`tests/modules/workflow/application/services/test_merge_gate_service.py::test_a_touched_file_that_cannot_be_read_breaks_the_gate_naming_it`).
    None, by design (it fails closed). [test_integrate_step.md, Finding 3](test_integrate_step.md#findings)

**test_verify.md**

16. An Explore command whose program resolves to nothing is skipped, and the card's own commands are never checked.
    Closed by card `4ecbfcef`. [test_verify.md, Finding 1](test_verify.md#findings)
17. A real child sees `UNLIT_RUN_ID` and `UNLIT_CARD_ID` from the overlay laid on the parent environment
    `SubprocessCommandRunner` is given, never a stale inherited one. Closed by card `4ecbfcef`.
    [test_verify.md, Finding 2](test_verify.md#findings)
18. `is_none_like` also matches a real program named `none`, `null`, `nil` or `n/a` followed by a non-word character,
    so Explore naming one sees it skipped; this is `am`'s behaviour, and a user's `--verify` command is never
    filtered. Milestone 4, the maintainer's call. [test_verify.md, Finding 3](test_verify.md#findings)
19. The planning `ValueError`s say `verify.run_suite` though the planners raise them, because the seam recording's
    raised messages carry that text. None, by design. [test_verify.md, Finding 4](test_verify.md#findings)
20. `VerifyService` and the real adapters are proved in two halves joined by `RUNS`, never in one test, since no tier
    may hold a service and an adapter together. Closed by card `77cfa7d5`: the replay row `one_card_run` (deviation)
    runs `VerifyService` over the real `SubprocessCommandRunner`. [test_verify.md, Finding 5](test_verify.md#findings)

**test_rollup.md**

21. The rollup runs over `FakeBoardPort`, whose lock is one in-process `RLock`; the wired board's cross-process write
    lock is proved over the real board module by the lock tests of `tests/acceptance/test_workflow_board.py`. Closed
    by card `3f7d3404`. [test_rollup.md, Finding 1](test_rollup.md#findings)

**test_board.md**

22. The fake and the real board share one contract by case, not by code: the same case ids run over the fake and over
    the wired adapter, and a case added to one side only is caught only in review. Milestone 4, the maintainer's
    call. [test_board.md, Finding 1](test_board.md#findings)
23. No workflow controller use case writes a card's status and rolls it up, so the rollup runs over the real board in no
    test; its use of the lock is proved over the fake and the adapter's lock over the real board.
    `WorkflowController.set_card_status` (card `8742a042`) is now that use case. Closed by card `77cfa7d5`: the replay
    row `one_card_run` (deviation) rolls the subtask's `done` up to its story and milestone on the real board.
    [test_board.md, Finding 2](test_board.md#findings)
24. `show` of an issue's or a document's id is refused as `CardNotFoundError`, where `am` answered the issue as a
    card; see [engine-deviations.md](../engine-deviations.md). None, by design.
    [test_board.md, Finding 3](test_board.md#findings)
25. A comment body holding `[[card-id]]` also makes a link ref on the real board; the port's records carry no refs and
    no engine code reads them. None, by design. [test_board.md, Finding 4](test_board.md#findings)
26. The wired adapter waits the harness's default ten minutes for the lock and no setting changes it, so a zero wait is
    proved only over a stub harness. None, by design (`am`'s zero wait was only a test's monkeypatch, and the
    composition root wires the default wait as `am` does). [test_board.md, Finding 5](test_board.md#findings)
27. The fake's release rule is narrower than the board's (it releases a blocker only on `done` and ignores a blocker
    id it does not hold); no shared case depends on the difference. Milestone 4, the maintainer's call.
    [test_board.md, Finding 6](test_board.md#findings)

**test_fake_board.md**

28. The fake is held to the real board case by case: every case the real board can be seeded for runs again under the
    same id over the wired adapter. Closed by card `3f7d3404`. [test_fake_board.md, Finding 1](test_fake_board.md#findings)
29. The fake now refuses a status outside the board's vocabulary and answers `blocked_by` ascending by id, as the
    board does. Closed by card `3f7d3404`. [test_fake_board.md, Finding 2](test_fake_board.md#findings)

**test_dispatch.md**

30. The harness names and the default harness come from the launcher, which reads them from `harness`'s
    `ListHarnesses`. None, by design. [test_dispatch.md, Finding 1](test_dispatch.md#findings)
31. The runner opens its attempts in the run folder it is given; that this is the folder `runstore`'s `OpenRunFolder`
    answers is the composition root's. Closed by card `67fd98f3`: `_runs` in `unlit/bootstrap/app.py` gives
    `WorkflowSubtaskWalker` the run folder `StoreLayout.run_path` names, the one `OpenRunFolder` answers, and the replay
    row `one_card_run` (deviation, card `77cfa7d5`) finds every attempt's files there. [test_dispatch.md, Finding
    2](test_dispatch.md#findings)
32. `classify` takes the limit hit `harness` already read, so `am`'s `clock` and `adapter.limit_hit` parameters are
    gone. None, by design. [test_dispatch.md, Finding 3](test_dispatch.md#findings)
33. `ProcessEnd` carries no log path, so `classify` cannot read the log as a result. None, by design.
    [test_dispatch.md, Finding 4](test_dispatch.md#findings)
34. `next_attempt` counts attempt folders only, a deviation recorded in [engine-deviations.md](../engine-deviations.md).
    None, by design. [test_dispatch.md, Finding 5](test_dispatch.md#findings)
35. `adopt` reads another run through the `RecordedRuns` port, which no adapter implements: only `FakeRecordedRuns`
    does. Closed by card `67fd98f3`: `RunstoreRecordedRuns`, built once in `_workflow`
    (`tests/modules/workflow/adapters/test_runstore_recorded_runs.py::test_a_recorded_run_is_its_subtasks_phases_and_attempts`).
    [test_dispatch.md, Finding 6](test_dispatch.md#findings)
36. The journal port `PhaseJournal` has no adapter: `RunstoreJournal` does not record attempts, and the walk tests hand
    the runner a mock. Closed by card `67fd98f3`: `RunstoreJournal` records attempts
    (`tests/modules/workflow/adapters/test_runstore_journal.py::test_record_attempt_sends_the_attempt_as_json`), and
    `_workflow` hands it to the agent and step runners. [test_dispatch.md, Finding 7](test_dispatch.md#findings)
37. A running attempt could not be cancelled, since each launch had a fresh `LaunchHandle` nothing outside the adapter
    reached. Closed by card `da7f6748` (03.4.6.2). [test_dispatch.md, Finding 8](test_dispatch.md#findings)
38. `adopt` had no caller in `am`; in `unlit` the agent tool calls it when a resume carries a floor, and the walk's
    exactly-once tests prove a finished phase is adopted once across a crash. Closed by card `5334e07d`, with card
    `6215a331`. [test_dispatch.md, Finding 9](test_dispatch.md#findings)

**test_integrate_workflow.md**

39. The conflict is not made by a real git: the walk reads scripted answers, the shapes the merge gate's own tests
    pin. None, by design. [test_integrate_workflow.md, Finding 1](test_integrate_workflow.md#findings)

**test_state.md**

40. That `Adoption`'s fields are `runstore`'s `TurnFloor`'s is proved through `runstore`'s published `FloorEntry`,
    pinned on both sides. Closed by card `3a6bd80f`. [test_state.md, Finding 1](test_state.md#findings)
41. `RunDeps` and `current_run` are in `domain/`, not `adapters/`: they import no outside package, and
    `take_adoption` is a state transition. None, by design. [test_state.md, Finding 2](test_state.md#findings)

**test_context.md**

42. A `$model` tag names `unlit`'s module path, so a checkpoint `unlit` writes differs in text from `am`'s and `unlit`
    cannot decode a model `am` tagged. None, by design (no recording holds a stored checkpoint's text, so no replay
    compares one, and `unlit` decodes only the checkpoints it wrote). [test_context.md, Finding
    1](test_context.md#findings)
43. `decode` imports nothing: a model whose module the engine has not loaded is refused; see
    [engine-deviations.md](../engine-deviations.md#a-model-tag-that-names-no-loaded-model-is-an-engineerror). None,
    by design. [test_context.md, Finding 2](test_context.md#findings)
44. The codec and the pool helpers are static methods of `ContextCodec` and `PoolCodec`, since a file of `domain/` or
    `adapters/` defines no public top-level function. None, by design. [test_context.md, Finding 3](test_context.md#findings)

**test_checkpoint.md**

45. `WalkService` gives `RunDeps.checkpoints` a `CheckpointService` over its `CheckpointJournal`; composing it with
    `RunstoreJournal` and `SystemClock` is the composition root's. Closed by card `67fd98f3`: `_workflow` builds
    `CheckpointService` over `RunstoreJournal` and the `SystemClock` of `build_app`, and
    `tests/scenario/test_bootstrap_card_run.py::test_a_card_run_drives_the_subtask_to_done_through_the_real_wiring`
    walks a card through it. [test_checkpoint.md, Finding 1](test_checkpoint.md#findings)
46. `StoreRunJournal.save_checkpoint` is tested against a mock store; no test saves a checkpoint end to end into a real
    run database. Closed by card `3c8f5d48`:
    `tests/acceptance/test_composition.py::test_a_run_checkpoint_saved_under_a_hold_is_read_back_with_nothing_held`
    saves checkpoints into a real `runs.db` and reads them back. [test_checkpoint.md, Finding
    2](test_checkpoint.md#findings)

**test_compile.md**

47. `RunDeps.store`, `story_id` and `clock` are read by no tool; `store` stays `None` for the positional order a test
    pins. None, by design. [test_compile.md, Finding 1](test_compile.md#findings)
48. `clear_cache` is not brought over: no test needs it. None, by design. [test_compile.md, Finding 2](test_compile.md#findings)
49. The exact prompt text of a looped-back phase is `render_prompt`'s, proved by the `feedback` rows of its own tests.
    None, by design. [test_compile.md, Finding 3](test_compile.md#findings)

**test_walk.md**

50. "Importing the module loads no `pygents`" is held by `xarch check --strict` (`pygents-only-in-workflow`), not by a
    test. None, by design. [test_walk.md, Finding 1](test_walk.md#findings)
51. `am`'s private alias `_gate_values` is not carried. None, by design. [test_walk.md, Finding 2](test_walk.md#findings)
52. `subtask_context` takes the `SubtaskFacts` Protocol, not `runs`' `SubtaskRun`, and no test proves `SubtaskRun`
    satisfies it. Closed by card `67fd98f3`: `WorkflowSubtaskWalker` passes `runs`' `SubtaskRun` as the walk's subtask,
    and `tests/scenario/test_bootstrap_card_run.py::test_a_card_run_drives_the_subtask_to_done_through_the_real_wiring`
    walks one to done. [test_walk.md, Finding 3](test_walk.md#findings)
53. The real recording path from `RunstoreJournal` to `DbRunStore` is proved link by link, not end to end. Closed by
    card `67fd98f3`:
    `tests/scenario/test_bootstrap_card_run.py::test_a_card_run_drives_the_subtask_to_done_through_the_real_wiring`
    reads back, through `unlit events` and `unlit status`, what the walk recorded into `runs.db`. [test_walk.md, Finding
    4](test_walk.md#findings)

**test_engine.md**

54. The walk's real composition (`RunstoreJournal`, `SystemClock`, `HarnessLauncher`, the git adapter) is not built.
    Closed by card `67fd98f3`: `_workflow` builds `WalkService` over `RunstoreJournal`, `SystemClock`, `HarnessLauncher`
    and `GitCli`
    (`tests/acceptance/test_composition.py::test_a_walk_reads_the_repositorys_documents_through_the_reader`).
    [test_engine.md, Finding 1](test_engine.md#findings)
55. `SavedCheckpoint.kept_commands` has no caller outside tests: the resume report reads the kept suite with `runs`'
    `kept_suite`, the same rule, because `runs` may not import `workflow`'s domain. None, by design.
    [test_engine.md, Finding 2](test_engine.md#findings)
56. `am`'s default clock is not brought over: the walk is always given its `Clock`. Closed by card `67fd98f3`:
    `build_app` makes one `SystemClock` and `_workflow` gives it to the walk
    (`tests/acceptance/test_composition.py::test_a_walk_reads_the_repositorys_documents_through_the_reader`).
    [test_engine.md, Finding 3](test_engine.md#findings)

**test_cancellation.md**

57. An `asyncio` cancel of the walk and the kill of its turn's process were not driven end to end. Ctrl-C through the
    real composition now kills the agent before the run's lease is released
    (`tests/scenario/test_interrupted_run.py::test_ctrl_c_kills_the_agent_and_then_releases_the_run`), and a killed
    walk's resumable turn is proved by the resume tests. Closed by the deviation
    [An interrupted run kills its agents](../engine-deviations.md#an-interrupted-run-kills-its-agents-and-keeps-its-lease-until-its-threads-return).
    [test_cancellation.md, Finding 1](test_cancellation.md#findings)

**test_resume.md**

58. `am`'s five-step and loop workflows are not built: every resume row walks the declared `task` workflow. None, by
    design. [test_resume.md, Finding 1](test_resume.md#findings)
59. A fresh process is not simulated: a newly built controller over the same compiled `task` stands in for it. None,
    by design. [test_resume.md, Finding 2](test_resume.md#findings)

**test_exactly_once.md**

60. Orphaned `started` attempts are marked `harness_error` on resume, by the task resume and by the milestone resume's
    `reopen_rows`; a `started` attempt is proved never adopted. Closed by card `37e1719b`.
    [test_exactly_once.md, Finding 1](test_exactly_once.md#findings)
61. The source run is read through a fake `RecordedRuns` folded from the earlier walks' journal writes; whether the
    journal file or the events are read is the adapter's. None, by design.
    [test_exactly_once.md, Finding 2](test_exactly_once.md#findings)

**steps_seam_verify.md**

62. `verify.run_suite_leaves_the_worktree_and_the_repo_untouched` observes a real repository, which no tier builds
    around the service; the adapters tier runs that case's command for real. None, by design.
    [steps_seam_verify.md, Finding 1](steps_seam_verify.md#findings)
63. The real-runner cases are proved in two halves joined by `RUNS`, never in one test. Closed by card `77cfa7d5`: the
    replay row `one_card_run` (deviation), whose `verify` phase runs the suite through the real
    `SubprocessCommandRunner`. [steps_seam_verify.md, Finding 2](steps_seam_verify.md#findings)

**steps_seam_docs_commit.md**

64. The real-repository cases are not replayed: each records a real repository's final state, not the git calls, and is
    proved in two halves. Closed by card `77cfa7d5`: the replay row `one_card_run` (deviation), whose `docs_commit`
    phase commits on a real repository. [steps_seam_docs_commit.md, Finding 1](steps_seam_docs_commit.md#findings)

**steps_seam_integrate.md**

65. The real-repository cases are not replayed: each records a real repository's final state, not every git call, and is
    proved in two halves. Closed by card `7cdbb736`: the replay rows `integrate_clean`, `integrate_conflict_resolved`
    and `integrate_red_suite` (deviation) merge on a real repository. [steps_seam_integrate.md, Finding
    1](steps_seam_integrate.md#findings)

**steps_seam_worktree.md**

66. The 21 real-git cases are not replayed: `ensure` is a service and no tier runs it over the real adapter, so each is
    proved in two halves. The 21 cases are still not replayed one by one. Closed by card `67fd98f3`:
    `tests/acceptance/test_composition.py::test_a_worktree_step_holds_the_repositorys_git_lock_across_processes` runs
    `ensure` over the real `GitCli`, and every replay row's `worktree` phase does too. [steps_seam_worktree.md, Finding
    1](steps_seam_worktree.md#findings)
67. Of the 8 lock cases, 2 are replayed over `FakeRepositoryLock`; the 6 others observe real threads and the real lock
    and are proved in halves. Closed by card `67fd98f3`:
    `tests/acceptance/test_composition.py::test_a_worktree_step_holds_the_repositorys_git_lock_across_processes` holds
    the real git lock across processes. [steps_seam_worktree.md, Finding 2](steps_seam_worktree.md#findings)

**steps_seam_plan_check.md**

68. The cases are replayed over `FakeFiles`, not on real files. Closed by card `77cfa7d5`: the replay row `one_card_run`
    (deviation), whose `plan_check` phase runs on disk. [steps_seam_plan_check.md, Finding
    1](steps_seam_plan_check.md#findings)

**steps_seam_rollup.md**

69. The recorded lock was a real `flock`; the replay runs against the fake's in-process lock, and that the wired
    board's lock keeps another process out is proved over the real board module. Closed by card `3f7d3404`.
    [steps_seam_rollup.md, Finding 1](steps_seam_rollup.md#findings)

**steps_seam_stale_base.md**

70. **The real-git cases are not replayed.** Each case builds real repositories (a bare origin, a seed, a clone) and
    records their final state, not the git calls, so the step cannot be replayed over `FakeGitPort`. The four `ensure`
    cases that fast-forward are driven over real repositories by `tests/scenario/test_bootstrap_stale_base.py`
    ([test_stale_base.md, Finding 1](test_stale_base.md#findings)); `without_the_flag_the_base_never_moves` and the
    four document-commit cases stay proved as their rows say. None, by design (the recording stays as `am` made it).
    [steps_seam_stale_base.md, Finding 1](steps_seam_stale_base.md#findings)

**test_locks.md** (milestone 3's map, changed by milestone 4)

71. The board adapter takes the project lock through `HoldProjectLock` (card `3f7d3404`); the git lock did not, since no
    adapter implemented `RepositoryLock`, nor did the outbox flush. Closed by card `67fd98f3`:
    `tests/acceptance/test_composition.py::test_a_worktree_step_holds_the_repositorys_git_lock_across_processes` for the
    git lock, and `_runs` gives the flush `BoardModuleRunsBoard`, whose `write_lock` is the board's cross-process lock
    (`tests/acceptance/test_workflow_board.py::test_the_write_lock_is_the_projects_cross_process_board_lock`), though no
    test of its own names `BoardModuleRunsBoard`. [test_locks.md, Finding 4](test_locks.md#findings)

`test_bridge.md`, `test_engine_registry.md` and `test_stop_bridge.md` have no findings.

### Milestone-wide findings

1. The workflow controller's use cases, checked against what `runs` will call (milestone design §3): "walk a subtask" is
   `WorkflowController.walk_subtask` with `workflow="task"`, and "run the integrate workflow" is the same use case with
   `workflow="integrate"`, one use case for both. "Write a card's status and roll it up" has none: the rollup is
   `RollupService`, a step the walk calls, and `BoardModuleBoard` is built in `bootstrap/`, but no use case reaches it
   from outside the module. Closed by card `8742a042`: `WorkflowController.set_card_status`, which `runs` reaches
   through `WorkflowSteps` (`tests/modules/workflow/application/test_set_card_status.py::test_set_card_status`).

Here "milestone design" means `docs/superpowers/specs/2026-12-03-phase-03-milestone-4-workflow-design.md`.

## Milestone 4: left for the composition root, milestone 5

What no milestone-4 test could prove, because nothing outside the tests built the workflow controller; each entry was
the wiring milestone 5's composition root owed, and card `67fd98f3` paid it.

- The composition root passes `cancelled=ThreadBridge.cancelled` to both `AgentRunnerService` and `StepRunnerService`, so
  a cancelled step or agent call opens no folder, launches nothing and writes nothing
  ([engine-deviations.md](../engine-deviations.md#a-cancelled-step-turn-kills-its-command-and-the-abandoned-worker-writes-nothing)).
  Closed by card `67fd98f3`: the wiring is `_workflow` in `unlit/bootstrap/app.py` (both runners get `ThreadBridge.cancelled`), the behaviour is pinned by the runners' own tests, and `tests/scenario/test_bootstrap_card_run.py::test_a_cancelled_run_launches_nothing_after_the_cancel` runs a cancel through the real composition (it also passes without the argument, since the cancel is applied at a phase boundary, so only the runners' tests pin it).
- The composition root gives `CheckpointService` the same `RecordedRuns` as the agent runner, so a carried floor is kept
  only while its source run can still be adopted from
  ([engine-deviations.md](../engine-deviations.md#a-phase-finished-in-a-relaunch-is-adopted-from-the-relaunch)).
  Closed by card `67fd98f3`: `_workflow` builds one `RunstoreRecordedRuns` and gives it to `CheckpointService` and the agent runner; the floor behaviour is pinned by the deviation's tests, and the relaunch case runs in milestone 5's replay (story S9).
- The composition root builds `WalkService` with the `RepoDocReader` adapter, so the walk seeds `repo_documents` through
  the reader ([engine-deviations.md](../engine-deviations.md#the-walk-seeds-repo_documents-through-the-reader)).
  Closed by card `67fd98f3`: `tests/acceptance/test_composition.py::test_a_walk_reads_the_repositorys_documents_through_the_reader`.
- The composition root supplies the adapters no milestone-4 card wrote: the one implementing `RepositoryLock` over
  `harness`'s `HoldProjectLock`, the one implementing `RecordedRuns`, and the one implementing `PhaseJournal`.
  Closed by card `67fd98f3`: `tests/modules/workflow/adapters/test_harness_repository_lock.py`, `tests/modules/workflow/adapters/test_runstore_recorded_runs.py`, `tests/modules/workflow/adapters/test_runstore_journal.py::test_record_attempt_sends_the_attempt_as_json` and `tests/acceptance/test_composition.py::test_a_worktree_step_holds_the_repositorys_git_lock_across_processes`.

## Milestone 5: the files mapped

Counted as in milestone 2 (`Added` counts the `added` rows of `## Tests` plus the rows of `## Added`). Each later
milestone-5 card that maps an `am` test file adds its row here, or updates the row of a file it maps in part.

| Map | `am` test file | Card | Tests | Mapped | Left | Added |
|---|---|---|---|---|---|---|
| [test_runs.md](test_runs.md) | `tests/test_runs.py` | `7cccc24d`, `ad21bc77`, `37e1719b`, `76c49443`, `67fd98f3` | 32 | 26 | 6 | 9 |
| [test_base_branch.md](test_base_branch.md) | `tests/test_base_branch.py` | `7cccc24d`, `76c49443` | 8 | 8 | 0 | 16 |
| [test_bases.md](test_bases.md) | `tests/test_bases.py` | `b97774ca` | 38 | 32 | 6 | 29 |
| [test_integration.md](test_integration.md) | `tests/test_integration.py` | `da5cbc72` | 13 | 12 | 1 | 12 |
| [test_cli.md](test_cli.md) | `tests/test_cli.py`, its milestone-5 rows | `7cccc24d`, `ad21bc77`, `0a562e16`, `bfe79a91`, `f809f3cb`, `2dbf639c`, `625b4209`, `37e1719b`, `6770729a`, `76c49443`, `67fd98f3` | 415 | 395 | 20 | 111 |
| [test_comments.md](test_comments.md) | `tests/test_comments.py` | `96279f00`, `bf93cdf1` | 61 | 61 | 0 | 19 |
| [test_orchestrate.md](test_orchestrate.md) | `tests/test_orchestrate.py` | `74a873fc`, `8742a042`, `977475a8`, `2fe248df`, `736d7362`, `75120e02`, `87bdacd7`, `bfe79a91`, `625b4209`, `6770729a`, `76c49443`, `67fd98f3` | 376 | 371 | 5 | 222 |
| [replay.md](replay.md) | — (the 70 scenario recordings of milestone 0) | `77cfa7d5`, `39a191fc`, `7cdbb736`, `3c8f5d48`, `5ca8f66f`, `4b324ec4`, `4bde458b` | — | 53 | 17 | 0 |

The `test_runs.md` row was 24 mapped and 8 left before this count; the map file holds 26 mapped and 6 left, and the
row now gives the file's numbers.

The `test_cli.md` row counts the `test_cli` rows milestone 2 left to milestone 5: the 415 write-command rows of the
417 `left` rows it ended with. Over milestones 2 and 5 together the file's 648 `am` tests are 626 mapped (231 by
milestone 2's cards, 395 by milestone 5's) and 22 `left` (the 20 above and 2 of milestone 2's own), with 111 `## Added`
rows, all of milestone 5; each `left` row gives its reason in the map.

The `replay.md` row counts scenarios, not tests, and is not summed: `Mapped` is its 3 `replayed` and 50 `deviation`
rows, `Left` its 17 `left` rows. The `left` rows give their reasons in [replay.md](replay.md#findings):

- `contract_resume`, `milestone_review_fail_relaunch`, `milestone_parked_continues` and
  `parallel_relaunch_after_escalation` (Findings 1 and 3): a relaunched or resumed card finds its own validated plan
  and skips to the plan check, the
  [plan check](../engine-deviations.md#the-plan-check-looks-in-the-worktree-the-plan-phase-writes-to) deviation, in
  ways no rewrite of the recording expresses; their own checks run against `unlit`.
- `contract_backup` (Finding 2): the backup's size follows the length of the replay's temporary folder; its own checks
  run against `unlit`.
- `parallel_one_lane`, `board_blocked_pair`, `board_stacks_on_blocker`, `board_three_chain`, `detached_board`,
  `detached_milestone`, `detached_milestone_pause_resume`, `multi_claimed_card_refused`,
  `multi_prefix_in_use_refused` and `multi_resume_takes_over` (Finding 4): the order of commits landing in the same
  second makes the masked form differ from replay to replay; their own checks run against `unlit`.
- `store_busy_exit_3` (Finding 6): how many `missed a heartbeat` lines it prints follows the heartbeat's timing; its own
  checks run against `unlit`.
- `board_down_comments` (Finding 5) runs neither its form nor its checks: `unlit` reaches its board in process, so the
  failing `brd` shim is never called. What it records is proved against `FakeBoardPort` by
  `tests/modules/runs/application/services/test_comment_outbox_service.py`.

## Milestone 5: use cases added to workflow

`runs` reaches git, worktrees and merges only through `workflow`'s controller. Each git call of `am`'s `bases.py`,
`integration.py`, `runs.py` and `orchestrate.py` and the `workflow` use case that carries it. The behaviors are already
mapped by milestone 4's `worktree`, `integrate` and merge-gate rows, so this list names no test.

- `runs.py:109` `_git_out` (callers `_branch_exists` l. 117, `_branch_candidates` l. 124, `resolve_base_branch` l. 129):
  `rev-parse --verify --quiet refs/heads/<n>` and `refs/remotes/origin/<n>`, `for-each-ref --format=%(refname:short)
  refs/heads`, `symbolic-ref --quiet --short refs/remotes/origin/HEAD`, `symbolic-ref --quiet --short HEAD` →
  `RunGit` (the caller strips and decides what a failure means).
- `orchestrate.py:571` `refresh_git`: under the repository's git lock, `remote`, `fetch origin` only when `origin` is an
  exact entry, `worktree prune` → `RefreshRepository`.
- `orchestrate.py:2884` `_local_branch_exists`: `rev-parse --verify --quiet refs/heads/<branch>`, exit 1 is absent, no
  lock → `CheckRef`.
- `bases.py:105` `_missing_tips` → `steps/integrate.py:205` `_ref_exists`: `rev-parse --verify --quiet <tip>`, exit 1 is
  absent → `CheckRef`.
- `bases.py:115` `_in_progress_tip`: `rev-parse --verify --quiet MERGE_HEAD`, then per tip `rev-parse --verify
  <tip>^{commit}` → `RunGit` (both commands; a failure's exit code is in the result).
- `bases.py:~325` `worktree.ensure(branch, base, worktree, repo_dir)` → `EnsureWorktree` over `WorktreeService.ensure`.
- `bases.py:336`, `integration.py:224` `integrate.merge_tip(...)` → `MergeTip` over `IntegrateService.merge_tip`.
- `bases.py:132` `_verify`, `integration.py:100` `_final_verification`: `verification_gate` with the caller-provided
  wording, then `run_suite` judged by `verification_passed_gate` → `VerifySuite` over `SuiteVerdictService.judge`.
- None of the four files → `MeasureMerge` over `MergeGateService.measure_merge`: kept because the milestone-5 design lists
  "measure a merge" among the `WorkflowSteps` operations.
- `DescribeWorkflows` (`WorkflowController.describe_workflows`), added for card 03.5.8.6, its caller the composition
  root's `_runs`: each declared workflow's name, current digest and agent phase names, so `runs` takes the digests and
  the `AgentPhases` without reading `workflow`'s domain. Proved by
  `tests/modules/workflow/application/test_describe_workflows.py`.

## Milestone 5: use cases added to runstore

`runs` reaches the run database only through `runstore`'s controller. The `runstore` use cases added for it, and the `am`
function each carries:

- `RequestControl` (`RunstoreController.request_control`), carrying `am`'s `request_control` (`cli.py` l. 4312), for
  `runs`' `Pause` and `Cancel`: the refusals, the no-op rule, the `run_controls` row and its `control_requested` event
  in one `BEGIN IMMEDIATE` transaction. Proved by `tests/modules/runstore/adapters/test_db_control_requests.py` and
  `tests/modules/runstore/application/test_request_control.py` ([test_cli.md](test_cli.md), Finding 40).
- Added for card 03.5.8.6, their caller `RunstoreRunRecords` in `unlit/bootstrap/` (`RunstoreOutboxRecords` for the four
  outbox ones, `RunstoreRecordedRuns` for `ReadRecordedRun`, `RunstoreJournal` for `RecordAttempt` too): `HoldRun`,
  `AdoptRun`, `ReleaseRun`, `HandOffRun`, `ShowTakeover`, `SetLeaseHolder`, `ReleaseHandedOff`, `ApplyControls`,
  `ApplyControlsAsync`, `RecordRun`, `RecordStory`, `RecordSubtaskRow`, `RecordAttempt`, `ShowCheckpoint`,
  `ShowOpenCheckpoint`, `ListCheckpointCards`, `LocateRepo`, `LoadRun`, `ReadRecordedRun`, `FindLiveClaim`,
  `ShowLiveLease`, `EnqueueComment`, `MarkCommentPosted`, `RecordCommentFailure`, `PendingComments`. Proved by the files
  of `tests/modules/runstore/application/` named for each (`test_hold_run.py`, `test_adopt_run.py`, `test_held_run.py`,
  `test_record_row.py`, `test_show_checkpoint.py`, `test_show_open_checkpoint.py`,
  `test_list_checkpoint_cards.py`, `test_locate_repo.py`, `test_load_run.py`, `test_read_recorded_run.py`,
  `test_find_live_claim.py`, `test_show_live_lease.py`, `test_pending_comments.py`,
  `test_record_comment_failure.py`) and by `tests/modules/runstore/adapters/test_db_run_holds.py` and `test_db_run_reads.py`.

## Milestone 5: findings

This section gathers only the findings of the milestone-5 maps that are still open. Every other finding of those maps
is closed, or marked "None, by design", in the map itself. The open `test_cli.md` Finding 30 is milestone 2's and is
listed in its section above. Each entry gives the finding in short, then what closes it, then a link to the full text.

**test_bases.md**

1. A relaunch re-merging nothing, a removed worktree re-added, a sha tip, a conflict left in progress for a person and
   a resumed resolver are driven end to end by no test. Milestone 5, the maintainer's call.
   [test_bases.md, Finding 2](test_bases.md#findings)
2. A `parked` or `escalated` resolver checkpoint, and two bases in one run leaving one `bases` story, are proved only
   in halves. Milestone 5, the maintainer's call. [test_bases.md, Finding 3](test_bases.md#findings)
3. The resume refusal kept `am`'s words "needs a store, a story id and a runner factory", though `unlit` has no runner
   factory. It now says no resolver is available
   (`tests/modules/runs/application/logic/test_merged_base.py::test_each_text_is_whole`). Closed by the deviation in
   [engine-deviations.md](../engine-deviations.md#a-resolver-that-cannot-be-continued-is-refused-in-unlits-words).
   [test_bases.md, Finding 6](test_bases.md#findings)

**test_integration.md**

4. `MERGE_HEAD` left in place by a resolver that does not finish, and a person's commit kept on relaunch, are driven
   end to end by no test. Milestone 5, the maintainer's call. [test_integration.md, Finding 2](test_integration.md#findings)
5. That a run holding an Integrate story rebuilds from its events is proved only in halves. Milestone 5, the
   maintainer's call. [test_integration.md, Finding 3](test_integration.md#findings)
6. A story whose tip did not exist surfaced as the workflow's `WorkflowStepError` from its merge, after earlier tips
   were merged, where bases refuses up front with `ref_exists`; carried from `am` (spec D3). `integrate` now looks
   every tip up first and escalates, naming each missing tip, with nothing merged
   (`tests/modules/runs/application/services/test_integration_service.py::test_integrate`). Closed by the deviation in
   [engine-deviations.md](../engine-deviations.md#a-missing-story-tip-escalates-before-anything-is-merged).
   [test_integration.md, Finding 4](test_integration.md#findings)

**test_orchestrate.md**

7. A cancelled story run's subtask comment and the run-end comment's next command named `unlit run --milestone
   <milestone id>`, as `am` names `am run --milestone`. Both now name `unlit run --story <story id>`
   (`tests/modules/runs/application/services/test_milestone_engine_service.py::test_a_story_run_ends`). Closed by the
   deviation in [engine-deviations.md](../engine-deviations.md#a-run-that-cannot-be-resumed-is-told-its-own-relaunch).
   [test_orchestrate.md, Finding 40](test_orchestrate.md#findings)

**test_cli.md**

8. `resumed_run_settings` has no caller, and whether a run should record `RecordedSettings` is open. Milestone 5, the
   maintainer's call. [test_cli.md, Finding 56](test_cli.md#findings)
9. A canceled run was refused with `unlit run --milestone` whatever its workflow, as `am` and five recordings word it.
   The refusal now names the run's own relaunch (`relaunch_command`): `unlit run --card` for a `task` run, `unlit run
   --story` for a story run, whose finished and changed-workflow refusals name it too; the replay expects the `task`
   form (`tests/modules/runs/application/logic/test_relaunch_command.py::test_relaunch_command`). Closed by the
   deviation in [engine-deviations.md](../engine-deviations.md#a-run-that-cannot-be-resumed-is-told-its-own-relaunch).
   [test_cli.md, Finding 57](test_cli.md#findings)
10. A resumed `task` run posted no outcome comment on its card, as in `am`. `TaskResumeService.resume` now queues and
    posts the same comment a fresh card run does (`card_outcome_comment`) while it holds the run
    (`tests/modules/runs/application/services/test_task_resume_service.py::test_the_outcome_comment_is_posted_after_the_walk`).
    Closed by the deviation in
    [engine-deviations.md](../engine-deviations.md#a-resumed-card-run-leaves-its-outcome-comment). [test_cli.md,
    Finding 58](test_cli.md#findings)

**replay.md**

11. `contract_resume` is not compared: a resumed card finds its own validated plan. Milestone 5, the maintainer's call.
    [replay.md, Finding 1](replay.md#findings)
12. `contract_backup` is not compared: the backup's size follows the length of the temporary folder. Milestone 5, the
    maintainer's call. [replay.md, Finding 2](replay.md#findings)
13. Three relaunch scenarios are not compared: a relaunched card skips to the plan check. Milestone 5, the maintainer's
    call. [replay.md, Finding 3](replay.md#findings)
14. Ten scenarios are not compared: commits landing in the same second change the masked form. Milestone 5, the
    maintainer's call. [replay.md, Finding 4](replay.md#findings)
15. `board_down_comments` runs neither its form nor its checks: `unlit` calls no `brd`. Milestone 5, the maintainer's
    call. [replay.md, Finding 5](replay.md#findings)
16. `store_busy_exit_3` is not compared: its heartbeat lines follow the timing. Milestone 5, the maintainer's call.
    [replay.md, Finding 6](replay.md#findings)

## Not yet brought over

The owner is a milestone (design l. 171-175) and its module (design l. 142-148). It can also be "not brought over"
(design l. 100-101) or, for the meta tests only, "none". Source paths are relative to the `am` pin's
`src/agent_manager/`. A file milestone 1 brought over in part is listed under its owner with the part that is left.
After milestone 5 no part of `am` is owned by a later milestone: what is not listed below as "not brought over" or
"none" is brought over, and the lists after the table say where it went.

**Source files**

| Owner | `am` source files |
|---|---|
| not brought over | `export.py`, `migrate.py`, `store/legacy.py`, `store/writer.py`'s `connection` and `_main_file` ([test_writer.md](test_writer.md#findings) Findings 4, 5), `paths.py`'s `_projects_dir`, `project_db_path`, `project_db_location`, `legacy_project_dbs`, `store/db.py`'s migration marker code (`MIGRATED_KEY`, `MigrationRequiredError`, `migration_marker`, `_refuse_unmigrated`, `open_db_for_migration`) and `_ADDED_COLUMNS`, `store/journal.py`'s verbatim reader (`_ENVELOPE_KEYS`, `VerbatimLine`, `VerbatimJournal`, `UnimportableLineError`, `_is_int`, `_verbatim`, `read_verbatim`), `runs.py`'s `RunnerFactory` (l. 187; the phase runner is built inside `workflow`, [test_runs.md](test_runs.md#findings) Finding 5), `models.py`'s `max_limit_wait_default` and `_default_max_limit_wait` (the context variable and its getter: a new run's limit wait is `new_run_settings`'s, [test_models.md](test_models.md#findings) Finding 1) (design l. 100-101) |

Every `__init__.py` of the `am` package holds a docstring and no code, except `__init__.py` at the top, which reads
`__version__` from the installed package metadata. That belongs to the package, not the engine, and its owner is
none. The other `__init__.py` files (`harness/`, `roles/`, `runtime/`, `steps/`, `store/`, `workflow/`) are not
listed. Milestone 1 brought over `census.py`, `dag.py`, `errors.py`, `runtime/errors.py`, `runtime/stop.py`,
`results.py`, `steps/reducers.py`, `workflow/phases.py` and `roles/loader.py` in full, and `models.py`, `prompt.py`
and `harness/limits.py` in part.

Milestone 2 brought over:

- `store/projects.py`, `store/events.py`, `store/leases.py`, `store/checkpoints.py`, `store/outbox.py`,
  `store/replay.py` and `store/queries.py` in full;
- `store/db.py`, all but the migration marker code, and `store/journal.py`, all but its verbatim reader (neither is
  brought over);
- `store/backup.py` in full, the page copy as `infra/`'s `copy_database`;
- `store/writer.py` in full but `connection` and `_main_file` (the row writers and `_text` in `DbRunRows`, `_delete_run`
  as `DbRunRows.delete_run`, `_record` inlined into each record's job);
- `control.py` in full, with `pid_alive` in `infra/`;
- the read sides of `cli.py`, each with its part of `HANDLED`: `status` (with `status_rows`, `status_payload`,
  `RUN_IDENTITY`, `control_view`, `_lease_fields`, `integrity_view`, `status_for`, `_project_run`, `render`,
  `ok_envelope`, `error_envelope`, `EXIT_ERROR`), `runs` (with `runs_for`, `_runs_before`, `CliError`), `events` (with
  `events_for`, `escalations_for`, `_event_line`, `_check_event_values`, `_check_events_form`, `_refuse_unknown_run`,
  `unknown_run`), `logs` (with `select_logs`, `logs_for`, `logs_follow_for`, `logs_end_status`, `_follow_logs`,
  `_stream_logs`, `find_subtask`, `select_attempt`, `select_step_attempt`, `step_end_status`, `logs_payload`,
  `step_logs_payload`, `read_artifact`, `_read_log_bytes`, `_utf8_complete_length`, `_logs_hello`, `_emit_stream_line`,
  `_silence_stdout`, `LogsSelection`, `UnknownCardError`, `UnknownPhaseError`, `UnknownAttemptError`), `watch` (with
  `watch_for`, `_watch_hello`, `_watch_start`, `_poll_watch`, `_WatchCursor`, `_follow_watch`, `_stream_watch`,
  `_check_watch_form`, `WATCH_POLL_SECONDS`, `WATCH_MAX_POLLS`, `_watch_sleep`) and `backup` (`backup_command`);
- `runs.py`'s `resolve_repo_dir`, `RepoDirError` and `UnknownRunError`, and `paths.py` in part.

Milestone 3 brought over:

- `argv_guard.py` in full, with its tests `tests/test_argv_guard.py` ([test_argv_guard.md](test_argv_guard.md)): the
  rewrite as `harness`'s `application/logic/argv_guard.py`, and `reexec_neutral` as `ReexecNeutralService`,
  `HarnessController.reexec_neutral`, the port `Reexec`, the adapter `InterpreterReexec` and `infra/`'s
  `replace_process`.
- `detach.py` in full, with its tests `tests/test_detach.py` ([test_detach.md](test_detach.md)): the file names as
  `harness`'s `application/logic/detach_files.py`, the log and report files as the port `DetachFiles`, the adapter
  `LocalDetachFiles` and `infra/`'s `private_files.py`, `fork_detacher` as the port `Detacher`, the adapter
  `ForkDetacher` and `infra/`'s `process_fork.py`, `Spawned` in `domain/published.py`, and the four use cases
  `OpenRunLog`, `OpenBoardLog`, `WriteReport` and `Detach` of `HarnessController`.
- `paths.py`'s `boards_dir`, as `runstore`'s `StoreLayout.boards_path` and the use cases `OpenRunFolder` and
  `OpenBoardsFolder` (`StoreFoldersService`, the port `StoreFolders`, `LocalRunTree.make`), which `harness` reaches
  through its port `RunFolders` and the adapter `RunstoreRunFolders` ([test_paths.md](test_paths.md)).
- `locks.py` in full, with its tests `tests/test_locks.py` ([test_locks.md](test_locks.md)): `ProcessLock` and
  `project_lock` as `harness`'s adapter `ProcessLock` / `ProcessLocks` over `infra/`'s `FlockFiles`, the errors in
  `domain/errors.py`; and `paths.py`'s `project_lock_path` as `ProcessLocks.lock`'s file naming
  ([test_paths.md](test_paths.md)).
- `harness/claude_limits.py`, `harness/base.py`, `harness/claude.py` and `harness/registry.py` in full,
  `harness/limits.py`'s `read_tail` and `TAIL_BYTES` (so `harness/limits.py` is now brought over in full), and
  `harness/launcher.py` in full but the alias `_kill_tree` and `clear_probe_cache`.

Milestone 4 brought over, into `workflow` unless named:

- `steps/worktree.py` in full, with its tests `tests/steps/test_worktree.py` and `tests/steps/test_stale_base.py`
  ([test_worktree.md](test_worktree.md), [test_stale_base.md](test_stale_base.md)): the pure rules in
  `application/logic/worktree.py`, `ensure` as `WorktreeService.ensure`, `fast_forward_base` as
  `StaleBaseService.fast_forward_base`, `run_git` as the port `GitPort` and the adapter `GitCli`, and `git_lock` as
  the port `RepositoryLock`, whose adapter `HarnessRepositoryLock` over `harness`'s `HoldProjectLock` came with the
  composition root (card `67fd98f3`; [test_worktree.md](test_worktree.md), Finding 3).
- `steps/plan_check.py` in full ([test_plan_check.md](test_plan_check.md)): the rules in
  `application/logic/plan_check.py`, `find_validated_plan` and `mark_validated` as `PlanCheckService`, the file
  callables as the port `Files` and the adapter `DiskFiles`.
- `steps/docs_commit.py` in full ([test_docs_commit.md](test_docs_commit.md)): the rules in
  `application/logic/docs_commit.py`, `commit_documents` as `DocsCommitService`, the backfill and the stale-branch
  retirement as `DocsBackfillService`, the temporary folder as the port `Scratch` and the adapter `TempScratch`.
- `steps/integrate.py` in full ([test_integrate_step.md](test_integrate_step.md)): the rules in
  `application/logic/integrate.py` and `application/logic/merge_gate.py`, `merge_tip` as `IntegrateService`,
  `measure_merge` and `merge_completed_gate` as `MergeGateService`.
- `steps/verify.py` in full ([test_verify.md](test_verify.md)): `run_suite` as `VerifyService.run_suite`, the
  planners in `application/logic/command_plan.py`, the output and report rules in `application/logic/command_output.py`
  and `application/logic/suite_report.py`, `run_command` as the port `CommandRunner` and the adapter
  `SubprocessCommandRunner`, the logs as the port `SuiteLogs` and the adapter `LocalSuiteLogs`.
- `steps/rollup.py` in full ([test_rollup.md](test_rollup.md)): the rules in `application/logic/rollup.py` and
  `set_status` as `RollupService`, over the port `BoardPort`.
- `board.py` in full ([test_board.md](test_board.md), [test_fake_board.md](test_fake_board.md)): the port
  `BoardPort`, the adapter `BoardModuleBoard` over the board module's controller and `harness`'s `HoldProjectLock`,
  the records in `domain/board.py`, `BoardError` and `BoardLockError` in `domain/errors.py`; `tests/conftest.py`'s
  fake board as `FakeBoardPort`.
- `dispatch.py` in full ([test_dispatch.md](test_dispatch.md)): the records in `domain/dispatch.py`, the rules in
  `application/logic/dispatch.py` and `application/logic/limit_wait.py`, `next_attempt`, `read_result`, `classify`
  and `RenderedPrompt.write` as `AttemptService`, `AgentRunner` as `AgentRunnerService`, over the ports
  `DispatchFiles`, `AgentLauncher`, `PhaseJournal`, `RecordedRuns`, `Sleeper` and `StopCheck` and the adapters
  `LocalDispatchFiles`, `HarnessLauncher` and `SystemSleeper`; `PhaseJournal`'s adapter is `RunstoreJournal` and
  `RecordedRuns`' is `RunstoreRecordedRuns`, both added with the composition root (card `67fd98f3`;
  [test_dispatch.md](test_dispatch.md), Findings 6 and 7).
- `workflow/task.py` and `workflow/integrate.py` in full ([test_declared.md](test_declared.md),
  [test_task.md](test_task.md), [test_integrate.md](test_integrate.md),
  [test_integrate_workflow.md](test_integrate_workflow.md)): `DeclaredWorkflowsService.task()` and `.integrate()`,
  and the timeouts in `application/logic/agent_timeout.py`.
- `runtime/state.py` and `runtime/context.py` in full ([test_state.md](test_state.md), [test_context.md](test_context.md)):
  `Adoption`, `RunDeps` and `current_run` in `domain/`, `ContextCodec` in `domain/context_codec.py`, `PoolCodec` in
  `adapters/pool_codec.py`.
- `runtime/bridge.py` in full ([test_bridge.md](test_bridge.md), [test_stop_bridge.md](test_stop_bridge.md),
  [test_cancellation.md](test_cancellation.md)): `ThreadBridge`, killing through `harness`'s `LaunchHandle`.
- `runtime/checkpoint.py` in full ([test_checkpoint.md](test_checkpoint.md)): `CheckpointHooks` and
  `CheckpointService`, over the port `CheckpointJournal` and the adapter `RunstoreJournal`, through `runstore`'s
  `SaveCheckpoint`.
- `runtime/compile.py` in full ([test_compile.md](test_compile.md), [test_engine_registry.md](test_engine_registry.md)):
  `WorkflowCompiler`; `tests/runtime/conftest.py`'s `fresh_pygents` as a workflow name of each test's own.
- `runtime/walk.py` in full ([test_walk.md](test_walk.md)): `application/logic/binding.py`,
  `application/logic/subtask_context.py`, `application/logic/document_paths.py`, `domain/gate_verdict.py`,
  `GateEvaluationService` and `StepRunnerService`, over the port `StepJournal` and the adapter `RunstoreJournal`.
- `runtime/engine.py` in full ([test_engine.md](test_engine.md), [test_resume.md](test_resume.md),
  [test_exactly_once.md](test_exactly_once.md)): `WorkflowController.walk_subtask` through `WalkService`, over the
  port `SubtaskEngine` and the adapter `PygentsEngine`.
- `harness`'s use cases `HoldProjectLock` ([test_locks.md](test_locks.md)), `ListHarnesses` and `BuildCommand`, which
  `workflow` reaches through `BoardModuleBoard` and `HarnessLauncher`.

Milestone 5 brought over, into `runs` unless named:

- `bases.py` in full, with its tests `tests/test_bases.py` and `tests/test_base_branch.py`
  ([test_bases.md](test_bases.md), [test_base_branch.md](test_base_branch.md)): the rules in `application/logic/`
  (`merged_base.py`, `milestone_bases.py`, `stack_geometry.py`, `story_tips.py`, `bases_payload.py`), the merged bases
  as `BasesService`, the base branch as `BaseBranchService`, git through the port `WorkflowSteps` and the adapter
  `WorkflowControllerSteps` in `unlit/bootstrap/`.
- `integration.py` in full, with its tests `tests/test_integration.py` ([test_integration.md](test_integration.md)):
  `integration_branch` and `merge_order` in `application/logic/integration_order.py`, the integration as
  `IntegrationService`, the `integrate` walk through the port `SubtaskWalker` and the adapter `WorkflowSubtaskWalker`
  in `unlit/bootstrap/`.
- `comments.py` in full, with its tests `tests/test_comments.py` ([test_comments.md](test_comments.md)): the composers
  in `application/logic/comments.py` and `application/logic/card_outcome_comment.py`, the outbox as
  `CommentOutboxService` over the port `OutboxRecords` and the adapter `RunstoreOutboxRecords` in `unlit/bootstrap/`,
  the run's comments as `RunCommentService`, the board through the port `RunsBoard` and the adapter
  `BoardModuleRunsBoard` in `unlit/bootstrap/`.
- `orchestrate.py` in full, with its tests `tests/test_orchestrate.py` ([test_orchestrate.md](test_orchestrate.md)):
  one service per run kind (`CardRunService`, `StoryRunService`, `MilestoneRunService`, `BoardRunService`), their
  preflights (`CardPreflightService`, `StoryPreflightService`, `MilestonePreflightService`, `BoardPreflightService`),
  the milestone engine as `MilestoneEngineService`, `LaneService`, `BaseOnlyLaneService`, `SuperviseService`,
  `SubtaskDriveService`, `StoryRecorderService`, `PlanRecordService`, `StoryCensusService`, `RepositoryUpkeepService`
  and `MilestoneResumeService`, the pure rules in `application/logic/`, the run records through the port `RunRecords`
  and the adapter `RunstoreRunRecords` in `unlit/bootstrap/`, and the lanes' graph through the port `GraphRunner` and
  the `grafo` adapter `GrafoGraphRunner` (`grafo` is allowed only in `runs/adapters/`).
- `runs.py`, the part milestone 2 left, in full but `RunnerFactory`, with its tests `tests/test_runs.py`
  ([test_runs.md](test_runs.md)): the run id, the worktree path, the harness override, the gate context, the resume
  selection, the continuable checkpoint and the dry-run plan in `application/logic/`, `BaseBranchError`,
  `NotResumableError` and `CheckpointMismatchError` in `domain/errors.py`, `DryRunPlan` in `domain/dry_run.py`.
- The write side of `cli.py` ([test_cli.md](test_cli.md)): `run`, `resume`, `pause`, `cancel` and `reset` as
  `unlit/cli/commands/run.py`, `resume.py`, `pause.py`, `cancel.py` and `reset.py` over the use cases `Run`, `Resume`,
  `Pause`, `Cancel` and `Reset` of `RunsController`; the card run and its preflight as `CardRunService` and
  `CardPreflightService`; the dry runs as `DryRunService`; the detached runs as `DetachRunService`,
  `DetachBoardService` and `HandOffService` over the port `RunDetacher` and the adapter `HarnessRunDetacher` in
  `unlit/bootstrap/`; the flags and settings as `RunFlagsService` and `RunSettingsService` over the port `RunSettings`
  and the adapter `ProfileRunSettings`, the isolation probe as the port `IsolationProbe` and the adapter
  `HarnessIsolationProbe` in `unlit/bootstrap/`; `pause` and `cancel` as `ControlService`, `reset` as `ResetService`,
  `resume` as `ResumeService` and `TaskResumeService`; `HANDLED` as the result variants of `RunsController`, which the
  commands render as the frozen envelope.
- The rest of `models.py`: `DEFAULT_MAX_LIMIT_WAIT_HOURS` in `domain/settings.py`, read by
  `application/logic/new_run_settings.py` ([test_models.md](test_models.md)); the context variable and its getter are
  not brought over.
- The rest of `prompt.py`: reading the repository documents a phase declares, as `workflow`'s port `RepoDocReader` and
  adapter `LocalRepoDocReader`, which the composition root hands to `WalkService` ([test_prompt.md](test_prompt.md)).
- The use cases added to `workflow` and `runstore` for `runs`: see "Milestone 5: use cases added to workflow" and
  "Milestone 5: use cases added to runstore" above.
- The composition root: `_workflow` and `_runs` in `unlit/bootstrap/app.py` build the workflow and runs controllers
  and register the five write commands (card `67fd98f3`), which paid the four debts of "Milestone 4: left for the
  composition root, milestone 5" above.

The per-map files of milestones 1 to 4 keep the `Milestone 5` closings their cards wrote; this README carries the
closing that replaced each, in the findings sections above. The milestone-5 maps carry their closings in place, and
"Milestone 5: findings" above lists those still open.

**Test files**

| Owner | `am` test files |
|---|---|
| 2, helpers only | `tests/store/conftest.py` (helper; its `repo`, `conns`, `project_id` and `other_project_id` fixtures are reshaped into builders local to each adapter test, `_client`, `_pair` and `_projects`: see `## Where each name went` in [test_events.md](test_events.md), [test_leases.md](test_leases.md), [test_outbox.md](test_outbox.md), [test_queries.md](test_queries.md) and [test_writer.md](test_writer.md)), `tests/storehelpers.py` (helper; reshaped whole into `_HOLDER`, `_hold`, `_release` and `_reap` of `tests/soak/runstore/test_contention.py`, see [test_contention.md](test_contention.md); its other users are in `tests/e2e/`), `tests/eventlines.py` (helper; `run_lines` is read through `DbEvents.run_lines` and `journal_file` is `StoreLayout(data_dir).journal_path`, see [test_writer.md](test_writer.md); the test files of milestones 4 and 5 that use it bring their own reshaping) |
| 2 and 5 | `tests/test_cli.py`: the read commands and `backup`, mapped by milestone 2, and the write commands, mapped by milestone 5, both in [test_cli.md](test_cli.md) (milestone 0 already maps its command-contract subset, in `tests/scenario/TEST_MAP.md`) |
| not brought over | `tests/test_export.py`, `tests/test_cli_export.py`, `tests/test_cli_migrate.py`, `tests/test_migrate.py`, `tests/store/test_legacy.py`, `tests/legacyhelpers.py` (helper; its `journal_line` and `write_journal` are reshaped in [test_journal.md](test_journal.md)) |
| none | `tests/conftest.py` (helper), `tests/test_architecture_md.py`, `tests/test_audit_suite.py`, `tests/test_claude_md.py`, `tests/test_conftest_tiers.py`, `tests/test_package.py`, `tests/test_readme.py`, `tests/test_spelling.py`, `tests/test_tier_guards.py` |

The "none" row holds `am`'s meta tests: tests of its own documents and test tiers. The design's table (l. 142-148)
names none of them. In this repository, the `xarch` guard and `docs/project/testing.md` cover the same ground. This
README sets them aside as a judgement call (milestone-wide finding 3). `tests/conftest.py` also holds `am`'s fake
board, and that half is `FakeBoardPort` ([test_fake_board.md](test_fake_board.md)).

The `am` pin's `tests/e2e/` is not listed. Milestone 0 carried it as recordings or left it as the paid harness
(`tests/scenario/TEST_MAP.md`).

## Phase 03 done-when

The five items of the phase design's section 12 ("Done when",
`docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` l. 270-280), each checked at commit `efe33c2` of the
branch of card `8e08ce72`, which differs from `5679764` only in documents, with the command run and what it printed.

1. **All eleven commands exist and every recording replays with identical results: met in part.** `uv run unlit
   --help` lists `run`, `status`, `runs`, `events`, `logs`, `watch`, `resume`, `pause`, `cancel`, `reset` and
   `backup`, and `uv run unlit <command> --help` exits 0 for each. The milestone design (§1) reads "identical" as
   "after the masks and the recorded deviations": of the 70 scenario recordings, [replay.md](replay.md) has 3
   `replayed` and 50 `deviation` rows, which match, and 17 `left` rows, which do not. The `left` groups and their
   reasons are listed under "Milestone 5: the files mapped" above: 16 run their own checks against `unlit` but not
   their form, and `board_down_comments` runs neither. The scenario tier was not run for this section; these counts
   are the rows [replay.md](replay.md) records for cards `77cfa7d5`, `39a191fc`, `7cdbb736`, `3c8f5d48`, `5ca8f66f`,
   `4b324ec4` and `4bde458b`, not a run made here. What meets it in full: a decision by the maintainer on each `left`
   group (Open after milestone 5, below).
2. **The three gates pass on `main`, and CI passes: not met at this commit.** On this branch `uv run pytest -q`
   printed `12776 passed`, `uv run ruff check` `All checks passed!`, and `uv run xarch check --strict` exited 0.
   `git merge-base --is-ancestor HEAD origin/main` exits 1: milestone 5 is not on `main`, whose latest CI run
   (`gh run list --branch main --limit 1`) is the merge of milestones 3 and 4 (#27), green. The item is met when the
   milestone's pull request is merged to `dev`, then `dev` to `main`, with CI green (milestone design §9).
3. **Each milestone's pull request carries its test map: met for milestones 1 to 4; met for milestone 5 when its pull
   request is opened.** The pull requests of milestones 1 (#14), 2 (#16), 3 (#25) and 4 (#32) changed 19, 20, 12 and
   41 files of this folder (`gh pr view <n> --json files`), each milestone's maps counted in its "files mapped" table
   above. Milestone 5's maps are on this branch, counted under "Milestone 5: the files mapped"; its pull request does
   not exist yet.
4. **The seam recordings that could be made replay in milestones 3 and 4: met.** `uv run pytest -q
   tests/modules/harness tests/modules/workflow -k replay` printed `386 passed`. [launcher_seam.md](launcher_seam.md)
   replays 68 cases and leaves 4, those under the real `bwrap` and `unshare`; the seven `steps_seam_*.md` maps replay
   271 of the steps recording's 371 cases and leave 100, each with its reason in its map (milestone 4's table above).
5. **`xarch review` over the four modules has been run and every doubt investigated: not met.** `uv run xarch review
   unlit/modules/runs unlit/modules/workflow unlit/modules/harness unlit/modules/runstore --max-files 1000 --offline
   --format json` exited 3: 403 files found, 309 to be judged, 94 left out, 352 requests unanswered, 0 answers in the
   cache. The decision model's key (`TYPESAFE_API_KEY`) is not set, so the review sent nothing, asked nothing and
   raised no doubts; that is not the same as finding none. `--dry-run` shows that the command reaches all 403 files of
   the four modules. What meets it: the maintainer runs the same command with the key set, then a card reads each
   doubtful placement and each flagged evaluation against `uv run xarch where <path>` and the profile, and records each
   outcome here.

**Open after milestone 5**

- [test_cli.md, Finding 56](test_cli.md#findings): `resumed_run_settings` has no caller.
- [test_bases.md, Findings 2 and 3](test_bases.md#findings): the base paths no test drives end to end.
- [test_integration.md, Findings 2 and 3](test_integration.md#findings): the integrate paths no test drives end to end.
- [test_stale_base.md, Finding 4](test_stale_base.md#findings): a card whose local base cannot be fast-forwarded
  escalates at review.
- The 17 `left` replay rows ([replay.md](replay.md#findings), Findings 1 to 6), each the maintainer's call.
- Item 2 above: milestone 5 on `main` with CI green.
- Item 5 above: `xarch review` with the decision model's key, and each doubt read.
