<!-- The card's spec, prepended verbatim; the implementation plan follows the rule below. -->

# 06.1.6 workflow: a walk carries its checker

Card `57111523-eb22-4f70-a4d6-caae2734a67a`, subtask of story S1 (`4dbd9e76`). Parent design:
`git show m06-spec:docs/superpowers/specs/2026-12-08-phase-06-checker-loop-design.md` (cited below as **M06**, by
section and line). Parent plan: `git show m06-spec:docs/superpowers/plans/2026-12-08-phase-06-checker-loop.md`, part
`06.1.6` (lines 153-176).

## 1. What this card delivers

A walk of one subtask can be given a checker. With one, `task` is the checked workflow of M06 5.3 (lines 170-192) and
`repair` (M06 5.4, lines 194-198) can be walked; the walk's binding carries the checker commands and the protected
paths, so the `check`, `fix` and `recheck` phases that card 06.1.5 declared bind what they need. Without one, a walk is
exactly what it is today.

This card is the proof, inside the `workflow` module, of roadmap items 6.2 (a step loops back) and 6.3 (what the fixer
may not edit): ten walks over the walk rig, one per behavior in section 4.

## 2. Inherited constraints

- M06 5.5, lines 202-206: `CheckSettings(commands: tuple[str, ...], max_fixes: int = 2, protected: tuple[str, ...] = ())`;
  `WalkSubtask.checks: CheckSettings | None = None`; the workflow by cap; `repair` needs `cmd.checks`, `EngineError`
  without; two binding keys, added last; with `None`, today's binding key for key.
- M06 9, lines 320-323: **no checker, no difference**, each such contract pinned by a test against a value computed
  before the change.
- M06 6.1, lines 215-221: `unlit.toml` is always protected; an entry is a file or a folder; a trailing `/` changes
  nothing; no patterns. The rule exists already as `protected_entries` in
  `unlit/modules/workflow/application/logic/protected_paths.py`.
- M06 5.3, lines 185-192, and 6.3, lines 230-246: the verdicts the walks in section 4 assert (clean skips `fix` and
  `recheck`; every fix is followed by `verify`; at the cap `escalated` at `recheck` with the brief as detail; a
  protected path changed, or a fix left uncommitted, `escalated` at `fix`; a resume compares against the first
  fingerprint).
- M06 3, lines 81-86, and 3.1, lines 88-112: a broken checker raises `CheckError` and the phase escalates; the brief's
  text and its last line `All of them: <log_dir>/findings.json`.
- M06 4, line 134: the loop count travels in the checkpointed turn, so a resume keeps the cap.
- M06 9, lines 326-331: the only existing tests this milestone may turn are the named table pins; none of them belongs
  to this card. **This card turns no existing test red.**
- M06 12 (lines 377-396) and 13 (lines 398-404): settled answers and the milestone's out-of-scope list, not reopened.
- The card's rules: the engine names no checker (no `xarch` under `unlit/`); no `#` comments; docstrings state the
  contract only; nothing under `tests/scenario/`; `xarch where` before any new file; the test of a verdict or refusal
  first.

## 3. Behavior

### 3.1 The contract (`unlit/modules/workflow/contract/`)

- `CheckSettings` is a frozen dataclass in `contract/commands.py` with exactly the fields
  `commands: tuple[str, ...]`, `max_fixes: int = 2`, `protected: tuple[str, ...] = ()`, in that order. It validates
  nothing: the range of `max_fixes` (1 to 5) and the shape of `protected` are the profile's and `runs`' rules
  (M06 7.1, 7.2), applied before a `CheckSettings` is built.
- `WalkSubtask.workflow` is `Literal["task", "integrate", "repair"]`.
- `WalkSubtask.checks: CheckSettings | None = None` is a new last field, so every existing positional and keyword
  construction of `WalkSubtask` is unchanged.
- `CheckSettings` is imported in `contract/__init__.py` and listed in its `__all__`.
- `WalkSubtask`'s docstring names the three workflows and says what `checks` does: the checker, its cap and its
  protected paths; `None` walks without a checker; `repair` needs it.

### 3.2 The workflow a walk takes (`WalkService.walk`)

| `cmd.workflow` | `cmd.checks` | Workflow walked |
|---|---|---|
| `task` | `None` | `workflows.task(None)`, today's fourteen phases, today's digest |
| `task` | set | `workflows.task(cmd.checks.max_fixes)` |
| `integrate` | either | `workflows.integrate()`, as today; `cmd.checks` changes only the binding |
| `repair` | set | `workflows.repair(cmd.checks.max_fixes)` |
| `repair` | `None` | refused: `EngineError` with no phase |

The refusal of `repair` without a checker is raised **before anything else**: before the binding is built (so before
the reserved-key refusal and the document paths), before the resume's digest check and worktree check, before the
engine is called. Nothing is recorded, run, or asked of git. Its message is pinned by this card (the M06 spec pins
none):

```
the repair workflow needs a checker, and the walk was given none
```

Through `WorkflowController.walk_subtask` it surfaces as `WalkRefused(None, <that message>)`, by the existing
`EngineError` branch; the controller's code does not change, and its docstring's list of `WalkRefused` causes gains
"a `repair` walk with no checker".

A resume of a checked walk checks the saved digest against the digest of the workflow picked by the table above, so a
checkpoint saved by a walk under another cap is a `CheckpointMismatched`, as for any other digest change.

### 3.3 The binding

With `cmd.checks is None` the binding is today's, key for key and in order:

```
card, card_details, parent_story_details, branch, base, base_branch, worktree, repo_dir, commands,
<each key of cmd.extra_context, in its order>, <the workflow's document paths, as document_paths gives them>,
repo_documents
```

With `cmd.checks` set, the binding is that table followed by exactly two more keys, the last two:

- `checks`: `list(cmd.checks.commands)`;
- `protected`: `protected_entries(cmd.checks.protected)`, a list, `unlit.toml` first, each trailing `/` removed, each
  entry once.

`checks` and `protected` are not keys the engine owns (`reserved_keys_error` does not refuse them), so an
`extra_context` may hold them. When it does and `cmd.checks` is set, the values of `cmd.checks` win and the two keys
still come last. When `cmd.checks` is `None`, an `extra_context` key named `checks` or `protected` stays where and as it
is today.

A `protected` entry that `protected_entries` refuses raises its `ValueError` out of `walk_subtask` before the engine is
called, nothing recorded. The controller does not catch it: a `CheckSettings` reaches the walk only from a checked
`CheckConfig` (M06 7.2), so such an entry is a caller's bug, and neither the card nor M06 asks for a refusal.

`repair`'s caller seeds the report through `cmd.extra_context["check"]`; `check` is not a reserved key, `repair` has no
phase named `check`, and `document_paths` of `repair` is empty, so the seeded report is what `fix` reads.

### 3.4 What a checked walk does (observable through the controller's result)

All of this is already declared by cards 06.1.2 to 06.1.5; this card makes it reachable and proves it.

When a gate fails a phase, the summary's `detail` is not the gate's own text: the engine wraps it as
`phase '<phase>' gate '<gate>' failed: blocked=<blocked>, detail=<the gate's text>`. This is today's behavior and does
not change. A raising step (item 7) is `CheckError: <message>` instead.

1. A clean first check: the summary is `done`, its `skipped` holds `fix` and `recheck`, the fixer is never launched,
   and `verify` and `mark_done` ran.
2. Findings, then a clean recheck: the fixer is launched once, the summary is `done`, and `verify` ran after `recheck`.
3. The fixer's first brief holds the findings of the first check (each finding's message) and no feedback section; on a
   second round its brief also holds the feedback, the brief of the failed `recheck`, which names that recheck's
   `findings.json` under its attempt folder `<run folder>/<card>/recheck.1/`.
4. Findings that never clear, with `max_fixes = 2`: the fixer is launched twice, the summary is `escalated` with
   `failed_phase == "recheck"`, its `detail` starts with
   `phase 'recheck' gate 'no_findings_gate' failed: blocked=check, detail=1 finding(s) from the check:`, holds the
   finding's message and names `recheck.2/findings.json`, and `verify` never ran.
5. A fixer that changes a protected path (`unlit.toml`, protected though `protected` is empty): `escalated`,
   `failed_phase == "fix"`, `detail` is exactly this one line (wrapped here):
   `phase 'fix' gate 'protected_untouched_gate' failed: blocked=protected, detail=the fixer changed protected path(s):
   unlit.toml. Nothing it did is accepted; put those paths back as they were, then resume.`; `recheck` and `verify`
   never ran.
6. A fixer that leaves the tree dirty: `escalated`, `failed_phase == "fix"`, `detail` starts with
   `phase 'fix' gate 'fix_committed_gate' failed: blocked=fix, detail=the fix is not committed, so the branch would not hold it: `;
   `recheck` never ran.
7. A checker that prints no findings document: `escalated`, `failed_phase == "check"`, `detail` holds
   `printed no findings document`; the fixer is never launched.
8. A walk killed during the fixer's second turn and resumed from its last checkpoint: the checkpoint's next turn is
   `fix` at loop 1, and the resumed walk ends `escalated` at `recheck` after **one** more fixer launch (three in all, the
   killed one included), not a fresh pair.
9. `repair` seeded with a findings report under `check`: the fixer is launched once, `recheck` runs clean, the summary
   is `done`, and no phase of `task` ran.
10. `repair` with `checks=None`: `WalkRefused(None, "the repair workflow needs a checker, and the walk was given none")`,
    no agent launched, no step recorded.

## 4. Tests

The tier of each file is what `uv run xarch where` gives it: both files below are **integration** tests (the tier
"drives one use case through its real controller", ports from `tests/fakes/`, test code only from
`tests/modules/workflow/`). Each test is written before the code it proves and is first seen failing for the right
reason: the contract tests fail on `CheckSettings`/`checks` not existing, the binding pin is green before the code
changes and must stay green.

### 4.1 The binding pin, written first and green before any code changes

File: `tests/modules/workflow/application/test_walk_subtask.py` (integration; mirrors `application/controller.py`).
It goes here rather than in `test_walk_task.py` or `services/test_walk_service.py` (the plan allows either) because
this file already observes the binding through `FakeSubtaskEngine.plans[0].binding` with `walk_parts()`/`a_command()`
(`first_plan` helper, line 133), and the binding test it sits next to (line 140) compares dicts, not key order.

- `test_a_walk_without_a_checker_binds_what_it_bound`: a `task` walk with `extra_context={"merge_tip": "abc"}`; asserts
  `list(plan.binding)` equals the literal key list of 3.3 (`"merge_tip"` in the extra-context slot, then
  `"plan_path", "spec_path"` as `document_paths` orders them; the engineer reads the order from the current code and
  writes it as a literal) and that `"checks"` and `"protected"` are absent. Run it green on the unchanged code, then
  keep it green.
- `test_a_checked_walk_binds_the_checker_commands_and_the_protected_paths_last`: `checks=CheckSettings(("chk a",),
  protected=("architecture/", "unlit.toml"))`; the key list is the pin's plus `checks`, `protected`, and the values are
  `["chk a"]` and `["unlit.toml", "architecture"]`.
- `test_the_checker_wins_over_extra_context_keys_of_its_names`: `extra_context={"checks": "x", "protected": "y"}` with a
  `CheckSettings`; the last two keys are `checks` and `protected`, holding the settings' values.
- `test_a_checked_task_walks_the_capped_workflow`: with `CheckSettings(("chk",), max_fixes=3)` the plan's workflow has
  the digest of `workflows.task(3)`; with no checks, the digest of `workflows.task()`. (Compare
  `plan.deps.workflow.digest()` with the `DeclaredWorkflowsService` the helpers build.)
- `test_an_integrate_walk_with_a_checker_is_still_integrate`: `workflow="integrate"` with a `CheckSettings`: the
  workflow is `integrate`, and the binding ends with `checks`, `protected`.
- `test_repair_without_a_checker_is_refused_before_anything_runs`: `workflow="repair"` with no checks and an
  `extra_context` holding a reserved key: the result is `WalkRefused(None, "the repair workflow needs a checker, and the
  walk was given none")` (the repair refusal wins over the reserved-key one), the engine got no plan, git was not
  called.

### 4.2 The checked walks

File (new): `tests/modules/workflow/application/test_walk_checked.py` (integration, over
`tests/modules/workflow/walk_rig.py`). A module docstring; every assertion on the controller's result
(`walked.summary`, `walked.result`) first, and on the launcher's counts and prompts where the result cannot say it.
The names are the plan's (lines 166-170); each proves the item of 3.4 with its number.

| Test | 3.4 | Given | Then |
|---|---|---|---|
| `test_a_clean_check_skips_the_fixer` | 1 | checker always clean | `done`; `{"fix", "recheck"} <= set(skipped)`; fixer launched 0 times; `verify` among `step_names()` |
| `test_one_fix_then_the_subtask_is_done` | 2 | findings, then clean | `done`; fixer launched once; step order holds `check`, `recheck`, `verify` in that order |
| `test_the_fixer_reads_the_findings_and_then_the_feedback` | 3 | findings, findings, clean | `done`; fixer launched twice; first fixer prompt holds the finding message and not `recheck.1`; second holds `recheck.1/findings.json` |
| `test_the_cap_escalates_at_recheck_with_the_findings` | 4 | findings always, `max_fixes=2` | `escalated` at `recheck`; detail starts with the prefix of 3.4.4 and holds the message; fixer launched twice; `verify` not run |
| `test_a_changed_protected_path_escalates_at_fix` | 5 | `worktree_files={"unlit.toml": ...}`; fixer's launch rewrites it | `escalated` at `fix` with the exact detail of 3.4.5; `recheck` not run |
| `test_a_fix_left_uncommitted_escalates_at_fix` | 6 | fixer's launch makes the status argv answer `" M a.py\n"` | `escalated` at `fix`; detail starts with the prefix of 3.4.6; `recheck` not run |
| `test_a_broken_checker_escalates_at_check` | 7 | checker prints `not json`, exit 1 | `escalated` at `check`; detail holds `printed no findings document`; fixer launched 0 times |
| `test_a_resume_keeps_the_loop_count` | 8 | findings always; fixer ends `[CLEAN_END, Crash(), CLEAN_END]` | killed walk raises `Crash`; `NextTurn.of(killed.latest().checkpoint.agent) == NextTurn("fix", 1)`; resumed `escalated` at `recheck`; fixer launched 3 times |
| `test_repair_walks_from_a_seeded_report` | 9 | `workflow="repair"`, `extra_context=GATE_CONTEXT \| {"check": <report>}`, checker clean | `done`; fixer launched once; no `TASK_AGENT_ROLES` role launched; `step_names() == ["recheck"]` |
| `test_repair_without_a_checker_is_refused` | 10 | `workflow="repair"`, no checks | `WalkRefused(None, <3.2 message>)`; nothing launched; no step recorded |

Every checked test but the last passes `checks=CheckSettings(CHECKER)` with a module constant `CHECKER`, a command
whose argv shares no token with the suite's `uv run pytest -q` (for example `("chk --format findings",)`).

The seeded report of test 9 is what `CheckService.run` answers for one finding over the rig's worktree: keys `clean`
(`False`), `count` (1), `findings` (one row with `command`, `message`, `file`, `line`, `rule`, `fix`, `hint`), `detail`
(any non-empty brief), and `protected` (`{}`, the fingerprint of a worktree with no protected file). A test builds it
by calling `CheckService.run` over the rig's own fakes or writes it as a literal; either way `protected` must equal the
rig's real fingerprint or `fix` escalates.

### 4.3 What the rig gains (`tests/modules/workflow/walk_rig.py`)

Extended only as far as a checker and a fixer need (card, and plan line 165); nothing else of the rig changes and
every existing rig test stays green.

- `CLEAN["fixer"]`: a `FixResult(fixed=True, summary=SUMMARY)` JSON, so a fixer launch passes by default.
- `Rig(checker=...)`: a sequence of `CommandResult`s answered to the checker commands in order, the last repeating;
  default one clean document, `CommandResult(0, '{"findings": []}\n', "")`. The suite's answer by the `uv` token is
  unchanged. This needs a runner that answers a match in sequence: a small subclass of `FakeCommandRunner` in the rig
  (or an option of the fake that keeps its current behavior by default), not a change to how existing scripts match.
- Module helpers `clean_check()`, `found(message)` building those stdout documents.
- The suite logs and the files know the folders `check.1`-`check.9` and `recheck.1`-`recheck.9` under
  `<run folder>/<CARD_ID>/` for `RUN` and `OTHER_RUN`, as `verify.1`-`verify.9` are known today: `FakeSuiteLogs` so the
  log start does not raise, and `FakeFiles` (through `mkdir`) so `findings.json` can be appended.
- The rig's class docstring names the checker default.

`rig.launcher.on_launch["fixer"]` (assignable after construction) is how tests 5 and 6 act during the fixer's turn:
test 5 writes new bytes to `Path(WT) / "unlit.toml"` through `rig.files.write`; test 6 sets
`rig.git.answers[status(WT)] = " M a.py\n"`, where `status` is `integrate_answers.status`. Setting the answer at the
fixer's launch, not in `Rig(git=...)`, keeps every earlier phase of `task` reading today's clean status.

## 5. Files

| File | Change |
|---|---|
| `unlit/modules/workflow/contract/commands.py` | `CheckSettings`; `WalkSubtask.workflow` gains `"repair"`; `WalkSubtask.checks`; docstring |
| `unlit/modules/workflow/contract/__init__.py` | import and export `CheckSettings` |
| `unlit/modules/workflow/application/services/walk_service.py` | the workflow by 3.2; the refusal; the two binding keys; `walk`'s docstring |
| `unlit/modules/workflow/application/controller.py` | docstring of `walk_subtask` only |
| `tests/modules/workflow/walk_rig.py` | 4.3 |
| `tests/modules/workflow/application/test_walk_subtask.py` | 4.1 |
| `tests/modules/workflow/application/test_walk_checked.py` | new, 4.2 |

Run `uv run xarch where <path>` before creating `test_walk_checked.py` (it answers: integration tier, mirrors
`application/controller.py`). No other file is created.

## 6. Out of scope

- **Card 06.1.7**: `CheckWorktree`, `WorktreeChecked`, `CheckUnrunnable`, `CheckWorktreeResult`,
  `WorkflowController.check_worktree` and its constructor argument, `unlit/bootstrap/app.py`,
  `tests/modules/workflow/application/helpers.py`'s controller argument, `test_check_worktree.py` (M06 5.5, line 209,
  the last point). The plan's part 06.1.6 lists these (lines 158-161, 172); the card gives them to 06.1.7 and the card
  wins on its own scope.
- Anything under `unlit/modules/runs/` (cards 06.2.x, 06.3.x): passing a run's `check` to a walk, Integrate's check.
- Any file under `unlit/bootstrap/`.
- Validation of `max_fixes` or `protected` in `CheckSettings` (M06 7.1, 7.2 own it); a refusal of a bad protected entry
  by the controller (3.3).
- Everything in M06 13 (lines 398-404) and the settled answers of M06 12.
- `docs/project/engine-deviations.md`: the milestone's one deviation (M06 9, lines 332-333) is written by the card that
  makes a run reach the loop; this card adds none.

## 7. Where the card, the plan, the spec and the code disagree

- Plan part 06.1.6 versus card: the plan puts `CheckWorktree` and its wiring in 06.1.6; the card moves them to 06.1.7.
  This spec follows the card.
- Card versus M06: none.
- M06 versus the code: none found. `DeclaredWorkflowsService.task(max_fixes)`, `repair(max_fixes)`, `CheckService`,
  the two gates, `protected_entries` and the prompt inputs `findings`, `checks`, `protected` all exist at HEAD
  (`65530faa`) as M06 describes them. M06 pins no text for the `repair` refusal; 3.2 pins one.

## 8. For the planner

Follow the writing-plans format of the brief. Hand-off points:

- **Global Constraints**: the inherited constraints of section 2, one line each; "no checker, no difference"; the
  refusal text of 3.2 verbatim; no `#` comments; no `xarch` under `unlit/`; gates `uv run pytest -q`,
  `uv run ruff check`, `uv run xarch check --strict`.
- **Task order**: (1) the binding pin of 4.1, green on unchanged code; (2) the contract and the walk service with the
  rest of 4.1, each test red first; (3) the rig of 4.3 with the checked walks of 4.2, each red first (they fail on
  `CheckSettings` before task 2 lands, so in practice red-first means: write the walk test, watch it fail for the
  behavior, e.g. on the rig's missing folder or answer, then extend the rig).
- **Review Focus**, the inputs this spec implies that the list above covers least:
  1. A resume of a checked walk with another cap: `CheckpointMismatched`, not a silent walk under the wrong workflow
     (add `test_a_resume_under_another_cap_is_mismatched` to `test_walk_checked.py`: kill a walk with `max_fixes=2` in
     `fix`, resume with `max_fixes=3`).
  2. `checks`/`protected` also present in `extra_context` (covered by 4.1's third test).
  3. `repair` without a checker but with a bad `extra_context`: the repair refusal must come first (4.1's last test).
  4. An `integrate` walk given a checker: still `integrate`, never the checked `task` (4.1).
  5. A checker command that shares a token with the suite command would be answered by the wrong script in the rig:
     `CHECKER` must share no token with `COMMANDS`.

---

# 06.1.6 workflow: a walk carries its checker — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Give a walk of one subtask an optional checker (`WalkSubtask.checks: CheckSettings | None`), so `task` walks
the checked workflow, `repair` can be walked, and the binding carries `checks` and `protected`; without a checker, a walk
is exactly what it is today.

**Architecture:** `CheckSettings` is a new frozen dataclass in the `workflow` contract. `WalkService.walk` picks the
workflow from `cmd.workflow` and `cmd.checks` (refusing `repair` without a checker before anything else) and, when a
checker is given, appends two binding keys. Everything the checked workflow does (the `check`, `fix`, `recheck` phases,
their gates, `CheckService`) already exists; this card makes it reachable and proves it with ten walks over the walk rig.

**Tech Stack:** Python 3, dataclasses, pytest, the repo's fakes under `tests/fakes/`, `uv run` for every command.

**Spec:** `docs/superpowers/specs/06-1-6-workflow-a-walk-57111523.md` (prepended in full above this plan).

## Global Constraints

- Gates, all three green after every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- **No checker, no difference**: with `cmd.checks is None` the workflow, its digest and the binding (key for key, in
  order) are today's; pinned by a test written and green before any code changes.
- The refusal text, verbatim: `the repair workflow needs a checker, and the walk was given none`.
- `CheckSettings(commands: tuple[str, ...], max_fixes: int = 2, protected: tuple[str, ...] = ())`, fields in that order,
  frozen, validating nothing.
- `WalkSubtask.workflow: Literal["task", "integrate", "repair"]`; `WalkSubtask.checks: CheckSettings | None = None` is
  the new **last** field.
- With `cmd.checks` set, the binding gains exactly two keys, the last two: `checks` = `list(cmd.checks.commands)`,
  `protected` = `protected_entries(cmd.checks.protected)`.
- `unlit.toml` is always protected (`protected_entries` puts it first); an entry is a file or a folder; a trailing `/`
  changes nothing; no patterns.
- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` stay). Docstrings state the contract only.
- The engine names no checker: no `xarch` string anywhere under `unlit/`.
- Nothing under `tests/scenario/` is touched. No file under `unlit/bootstrap/` or `unlit/modules/runs/` is touched.
- No profile, guard, gate or existing test is loosened. The only existing assertion that changes is
  `FIELDS` in `tests/modules/workflow/contract/test_commands.py`, which gains `"checks"` (a stricter pin of the new
  field list, see "Where this plan departs from the spec").
- Run `uv run xarch where <path>` before creating any new file. Only one new file is created:
  `tests/modules/workflow/application/test_walk_checked.py` (integration tier, mirrors `application/controller.py`).
- Long-running commands get a `timeout` (for example `timeout 600 uv run pytest -q`). Never `pkill`/`killall`.
- Line length is 140 (`ruff.toml`).

## Review Focus

1. **A resume of a checked walk under another cap** must be `CheckpointMismatched`, never a silent walk under the wrong
   workflow. Test: `test_a_resume_under_another_cap_is_mismatched` (Task 3).
2. **`checks`/`protected` also present in `extra_context`**: with a checker, the checker's values win and the two keys
   come last; without one, the extra keys stay where and as they are today. Tests:
   `test_the_checker_wins_over_extra_context_keys_of_its_names` and
   `test_without_a_checker_extra_keys_named_checks_and_protected_stay_as_given` (Task 2).
3. **`repair` without a checker but with a bad `extra_context`**: the repair refusal comes first, nothing built.
   Test: `test_repair_without_a_checker_is_refused_before_anything_runs` (Task 2).
4. **An `integrate` walk given a checker** stays `integrate` and only its binding changes. Test:
   `test_an_integrate_walk_with_a_checker_is_still_integrate` (Task 2).
5. **A protected entry `protected_entries` refuses** (`../out`) raises its `ValueError` out of `walk_subtask` before the
   engine gets a plan. Test: `test_a_refused_protected_entry_raises_before_the_engine` (Task 2). (The rig's `CHECKER`
   sharing no token with `COMMANDS` is pinned by `test_the_checker_shares_no_token_with_the_suite`, Task 3.)

## Where this plan departs from the spec

- The spec's file table (section 5) does not list `tests/modules/workflow/contract/test_commands.py`, and says "this
  card turns no existing test red". But `test_walk_subtask_takes_a_stop_signal_and_no_other_stop` pins the exact field
  list of `WalkSubtask` (`FIELDS`), so adding `checks` (which spec 3.1 mandates) makes it fail. Task 2 appends
  `"checks"` to `FIELDS` (stricter, not looser) and adds the contract tests of `CheckSettings` to that file. Nothing else
  departs.
- The spec puts the constant `CHECKER` in the test module; the rig must recognise the checker's argv, so `CHECKER`
  (and `CHECKER_TOKEN`) live in `tests/modules/workflow/walk_rig.py` and the test module imports them.

## Facts the engineer needs (verified at HEAD `65530faa`)

- The current binding key order of a `task` walk with `extra_context={"merge_tip": "abc"}` is exactly:
  `card, card_details, parent_story_details, branch, base, base_branch, worktree, repo_dir, commands, merge_tip,
  plan_path, spec_path, repo_documents` (verified by running the code).
- `DeclaredWorkflowsService.task(max_fixes=None)`, `.integrate()`, `.repair(max_fixes)` exist in
  `unlit/modules/workflow/application/services/declared_workflows_service.py`.
- `protected_entries` is in `unlit/modules/workflow/application/logic/protected_paths.py`; it raises `ValueError("a
  protected path must be a relative path inside the repository, got '../out'")` for `"../out"`.
- `EngineError(reason)` with no phase stringifies to `reason` alone; `WorkflowController.walk_subtask` turns it into
  `WalkRefused(None, reason)` (existing `except EngineError` branch, `application/controller.py:105`).
- A step that declares `log_dir` gets the attempt folder `<run folder>/<card id>/<phase>.<n>`; `CheckService.run`
  starts the suite logs there and appends `findings.json` there through `Files.append_text`, which in `FakeFiles`
  needs the folder to exist.
- The rig's `clean_git()` already answers `status(WT)` (the `fix_committed_gate` argv,
  `integrate_answers.status`) with `""`, through `finished()`.
- A spike against HEAD (monkeypatched workflow choice) produced exactly the verdicts Task 3 pins: the cap detail ends
  `All of them: /d/unlit/runs/run-1/<CARD_ID>/recheck.2/findings.json`; the second fixer prompt's feedback section names
  `recheck.1/findings.json`; a clean check gives `skipped == ["fix", "recheck"]`; a repair walk records only the step
  `recheck`; the resumed walk's checkpoint turn is `NextTurn("fix", 1)` and three fixer launches in all.

---

### Task 1: Pin today's binding (no code change)

**Files:**
- Modify: `tests/modules/workflow/application/test_walk_subtask.py` (append after the last test, line 260)

**Interfaces:**
- Consumes: `first_plan(**changes)` (defined at `test_walk_subtask.py:133`), `WalkPlan.binding`.
- Produces: the module constant `UNCHECKED_KEYS` (a `list[str]`) that Task 2's tests in the same file reuse.

- [ ] **Step 1: Write the pin test**

Append to `tests/modules/workflow/application/test_walk_subtask.py`:

```python
UNCHECKED_KEYS = ["card", "card_details", "parent_story_details", "branch", "base", "base_branch", "worktree", "repo_dir",
                  "commands", "merge_tip", "plan_path", "spec_path", "repo_documents"]


def test_a_walk_without_a_checker_binds_what_it_bound():
    plan = first_plan(extra_context={"merge_tip": "abc"})

    assert list(plan.binding) == UNCHECKED_KEYS
    assert ("checks" in plan.binding, "protected" in plan.binding) == (False, False)
```

- [ ] **Step 2: Run it; it must be green on the unchanged code**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/test_walk_subtask.py::test_a_walk_without_a_checker_binds_what_it_bound`
Expected: `1 passed`. If it fails, the literal list is wrong: fix the literal to what the code binds today (never the
code), and say so in the commit message.

- [ ] **Step 3: Run the gates**

Run: `timeout 900 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 4: Commit**

```bash
git add tests/modules/workflow/application/test_walk_subtask.py
git commit -m "tests: pin the binding of a walk without a checker"
```

---

### Task 2: The contract and the walk service

**Files:**
- Modify: `unlit/modules/workflow/contract/commands.py` (add `CheckSettings` before `WalkSubtask`, lines 23-47)
- Modify: `unlit/modules/workflow/contract/__init__.py` (import and `__all__`)
- Modify: `unlit/modules/workflow/application/services/walk_service.py` (`walk`, `_binding`, new `_workflow`)
- Modify: `unlit/modules/workflow/application/controller.py:94-102` (docstring of `walk_subtask` only)
- Test: `tests/modules/workflow/contract/test_commands.py`
- Test: `tests/modules/workflow/application/test_walk_subtask.py`

**Interfaces:**
- Consumes: `UNCHECKED_KEYS` from Task 1; `DeclaredWorkflowsService.task(max_fixes: int | None = None) -> Workflow`,
  `.integrate() -> Workflow`, `.repair(max_fixes: int) -> Workflow`; `protected_entries(protected: object) -> list[str]`.
- Produces:
  - `unlit.modules.workflow.contract.CheckSettings(commands: tuple[str, ...], max_fixes: int = 2, protected: tuple[str, ...] = ())`, frozen.
  - `WalkSubtask.workflow: Literal["task", "integrate", "repair"]`, `WalkSubtask.checks: CheckSettings | None = None` (last field).
  - `WalkService.walk(cmd)` refusing `repair` without checks with
    `EngineError("the repair workflow needs a checker, and the walk was given none")`.

- [ ] **Step 1: Write the failing contract tests**

In `tests/modules/workflow/contract/test_commands.py`:

1. Add `CheckSettings` to the import from `unlit.modules.workflow.contract` (alphabetical, after `AgentSettings`):

```python
from unlit.modules.workflow.contract import (
    AgentSettings,
    CheckRef,
    CheckSettings,
    EnsureWorktree,
    MeasureMerge,
    MergeTip,
    RefreshRepository,
    RunGit,
    RunPlace,
    SetCardStatus,
    WalkSubtask,
)
```

2. Replace the `FIELDS` constant with:

```python
FIELDS = ["workflow", "story_id", "subtask", "repo_dir", "run", "agents", "commands", "card", "parent_story",
          "extra_context", "stop", "resume_from", "checks"]
```

3. Append these tests at the end of the file:

```python
def test_a_walk_has_no_checker_by_default():
    assert a_command().checks is None


def test_a_walk_names_three_workflows():
    assert typing.get_args(typing.get_type_hints(WalkSubtask)["workflow"]) == ("task", "integrate", "repair")


def test_check_settings_hold_the_commands_a_cap_of_two_and_no_protected_path_by_default():
    settings = CheckSettings(("chk",))

    assert [each.name for each in dataclasses.fields(CheckSettings)] == ["commands", "max_fixes", "protected"]
    assert (settings.commands, settings.max_fixes, settings.protected) == (("chk",), 2, ())
    assert typing.get_type_hints(WalkSubtask)["checks"] == CheckSettings | None


def test_check_settings_validate_nothing_and_compare_by_value():
    settings = CheckSettings(("chk",), max_fixes=0, protected=("../out",))

    assert settings == CheckSettings(("chk",), 0, ("../out",))
    with pytest.raises(dataclasses.FrozenInstanceError):
        settings.max_fixes = 3  # type: ignore[misc]
```

- [ ] **Step 2: Run them to see them fail**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/contract/test_commands.py`
Expected: collection error `ImportError: cannot import name 'CheckSettings' from 'unlit.modules.workflow.contract'`.

- [ ] **Step 3: Add `CheckSettings` and the field to the contract**

In `unlit/modules/workflow/contract/commands.py`, insert before `@dataclass(frozen=True) class WalkSubtask`:

```python
@dataclass(frozen=True)
class CheckSettings:
    """A walk's checker: the checker `commands`, run in order; `max_fixes`, the most times its fixer runs; `protected`,
    the paths relative to the repository that the fixer may not change, besides `unlit.toml`, which is always protected.
    Nothing is validated here."""

    commands: tuple[str, ...]
    max_fixes: int = 2
    protected: tuple[str, ...] = ()
```

Replace the whole `WalkSubtask` class with:

```python
@dataclass(frozen=True)
class WalkSubtask:
    """Walk one subtask through the `task`, the `integrate` or the `repair` workflow to an end.

    `story_id` is the story the subtask belongs to; `subtask` its facts; `repo_dir` the repository; `run` the run it
    records into, whose id names the agent `<run_id>:<card_id>`; `agents` how its agent phases run; `commands` the
    verification commands; `card` and `parent_story` the cards its phases read, or `None`; `extra_context` more binding
    keys, none of them a key the engine owns. `stop` is the walk's only stop, or `None`. `resume_from` continues from a
    saved checkpoint instead of the first phase, or is `None`. `checks` is the walk's checker, its cap on fixes and its
    protected paths: with it, `task` is the checked `task` for that cap and `repair` is walked for that cap; `None`
    walks without a checker, and `repair` needs one. Each command has its own `extra_context`.
    """

    workflow: Literal["task", "integrate", "repair"]
    story_id: str
    subtask: SubtaskFacts
    repo_dir: Path
    run: RunPlace
    agents: AgentSettings
    commands: tuple[str, ...] = ()
    card: Card | None = None
    parent_story: Card | None = None
    extra_context: Mapping[str, object] = field(default_factory=dict)
    stop: StopSignal | None = None
    resume_from: SavedCheckpoint | None = None
    checks: CheckSettings | None = None
```

In `unlit/modules/workflow/contract/__init__.py`, add `CheckSettings` to the import from
`unlit.modules.workflow.contract.commands` (after `AgentSettings`):

```python
from unlit.modules.workflow.contract.commands import (
    AgentSettings,
    CheckRef,
    CheckSettings,
    DescribeWorkflows,
    EnsureWorktree,
    MeasureMerge,
    MergeTip,
    RefreshRepository,
    RunGit,
    SetCardStatus,
    VerifySuite,
    WalkSubtask,
)
```

and in `__all__` replace the line `"AgentSettings",` with:

```python
    "AgentSettings",
    "CheckSettings",
```

- [ ] **Step 4: Run the contract tests; they pass**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/contract/test_commands.py`
Expected: all passed.

- [ ] **Step 5: Write the failing walk tests**

In `tests/modules/workflow/application/test_walk_subtask.py`:

1. Add to the existing `from unlit.modules.workflow.contract import (...)` block the name `CheckSettings` (after
   `AgentSettings`).
2. Add this import (alphabetically among the `tests.` imports, after the `helpers` import):

```python
from tests.modules.workflow.application.services.declared_workflows import declared
```

3. Append after `test_a_walk_without_a_checker_binds_what_it_bound`:

```python
REPAIR_REFUSED = "the repair workflow needs a checker, and the walk was given none"
SUBTASK_KEYS = UNCHECKED_KEYS[:9]


def test_a_checked_walk_binds_the_checker_commands_and_the_protected_paths_last():
    plan = first_plan(extra_context={"merge_tip": "abc"},
                      checks=CheckSettings(("chk a",), protected=("architecture/", "unlit.toml")))

    assert list(plan.binding) == [*UNCHECKED_KEYS, "checks", "protected"]
    assert (plan.binding["checks"], plan.binding["protected"]) == (["chk a"], ["unlit.toml", "architecture"])


def test_the_checker_wins_over_extra_context_keys_of_its_names():
    plan = first_plan(extra_context={"checks": "x", "protected": "y"}, checks=CheckSettings(("chk a",)))

    assert list(plan.binding) == [*SUBTASK_KEYS, "plan_path", "spec_path", "repo_documents", "checks", "protected"]
    assert (plan.binding["checks"], plan.binding["protected"]) == (["chk a"], ["unlit.toml"])


def test_without_a_checker_extra_keys_named_checks_and_protected_stay_as_given():
    plan = first_plan(extra_context={"checks": "x", "protected": "y"})

    assert list(plan.binding) == [*SUBTASK_KEYS, "checks", "protected", "plan_path", "spec_path", "repo_documents"]
    assert (plan.binding["checks"], plan.binding["protected"]) == ("x", "y")


def test_a_checked_task_walks_the_capped_workflow():
    workflows = declared().service

    capped = first_plan(checks=CheckSettings(("chk",), max_fixes=3)).deps.workflow
    unchecked = first_plan().deps.workflow

    assert (capped.name, capped.digest()) == ("task", workflows.task(3).digest())
    assert (unchecked.name, unchecked.digest()) == ("task", workflows.task().digest())
    assert capped.digest() != unchecked.digest()


def test_an_integrate_walk_with_a_checker_is_still_integrate():
    plan = first_plan(workflow="integrate", card=None, checks=CheckSettings(("chk a",)))

    assert (plan.deps.workflow.name, plan.deps.workflow.digest()) == ("integrate", declared().service.integrate().digest())
    assert list(plan.binding)[-2:] == ["checks", "protected"]
    assert (plan.binding["checks"], plan.binding["protected"]) == (["chk a"], ["unlit.toml"])


def test_a_checked_repair_walks_the_capped_repair_workflow():
    plan = first_plan(workflow="repair", checks=CheckSettings(("chk",), max_fixes=3))

    assert (plan.deps.workflow.name, plan.deps.workflow.digest()) == ("repair", declared().service.repair(3).digest())


def test_repair_without_a_checker_is_refused_before_anything_runs():
    walk = walk_parts()

    result = walk.controller.walk_subtask(a_command(workflow="repair", extra_context={"worktree": "/x"}))

    assert (result, walk.engine.plans, walk.git.calls, walk.built) == (WalkRefused(None, REPAIR_REFUSED), [], [], [])


def test_a_refused_protected_entry_raises_before_the_engine():
    walk = walk_parts()

    with pytest.raises(ValueError, match="a protected path must be a relative path inside the repository"):
        walk.controller.walk_subtask(a_command(checks=CheckSettings(("chk",), protected=("../out",))))

    assert (walk.engine.plans, walk.built) == ([], [])
```

- [ ] **Step 6: Run them to see them fail for the right reason**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/test_walk_subtask.py`
Expected: the new tests FAIL: the binding has no `checks`/`protected` keys (assertion on the key list), the capped
digest equals the unchecked one, `repair` walks `integrate` (wrong name), and the repair refusal is
`WalkRefused(None, "extra_context supplies 'worktree', ...")` instead of the repair message; the protected-entry test
fails with `DID NOT RAISE`. `test_without_a_checker_extra_keys_named_checks_and_protected_stay_as_given` and the Task 1
pin PASS (they describe today's behavior). Every other existing test in the file passes.

- [ ] **Step 7: Implement the workflow choice, the refusal and the two keys**

In `unlit/modules/workflow/application/services/walk_service.py`:

1. Add these imports (keep the existing import groups sorted as `ruff` wants them):

```python
from unlit.modules.workflow.application.logic.protected_paths import protected_entries
from unlit.modules.workflow.domain.errors import CheckpointMismatch, EngineError
```

(the second line replaces the existing `from unlit.modules.workflow.domain.errors import CheckpointMismatch`).

2. Below the imports, before `class WalkService`, add:

```python
REPAIR_NEEDS_CHECKER = "the repair workflow needs a checker, and the walk was given none"
```

3. Replace the whole `walk` method's docstring and its first line (`workflow = self._workflows.task() if ...`) so the
   method starts:

```python
    def walk(self, cmd: WalkSubtask) -> SubtaskSummary:
        """Walk the subtask `cmd` names through its workflow and return the engine's summary, `resumed_at` set.

        The workflow is `repair` for `cmd.checks.max_fixes`; `integrate`; or `task`, the checked `task` for
        `cmd.checks.max_fixes` when `cmd.checks` is set. A `repair` walk with no `cmd.checks` raises `EngineError` (no
        phase) before anything else. Nothing is recorded, run or asked of git before the engine is called, but a resume's
        worktree check. The binding is the subtask's context, then `cmd.extra_context`, then the workflow's document
        paths, then `repo_documents`, the conventions documents read through the `RepoDocReader` (the subtask's worktree
        when its folder exists, else the repository); with `cmd.checks` set, `checks` (its commands, as a list) and
        `protected` (`protected_entries` of its protected paths) follow last, over any extra key of those names, and a
        protected path `protected_entries` refuses raises its `ValueError`. An extra key the engine owns raises
        `EngineError` (no phase), and so does an unresolvable document path. A resume saved under another digest of the
        workflow raises `CheckpointMismatch`. A resume whose worktree folder is missing asks git to add it again: a
        branch that survived keeps the resume, with one warning; a gone branch or an error declines it, with one warning,
        and the walk starts over; the check never raises. A kept resume continues from the saved agent with its floor
        and names its pending phase as `resumed_at` (`None` when it holds no turn); a declined one is a fresh walk.
        Either way the saved agent's name is freed before the walk. The summary's warnings are the engine's, then every
        warning the walk's agent runner collected. The engine's `EngineError` and `JournalBusy` propagate.
        """
        workflow = self._workflow(cmd)
        binding = self._binding(cmd, workflow)
```

   (the rest of `walk` is unchanged).

4. Add this method directly after `walk`:

```python
    def _workflow(self, cmd: WalkSubtask) -> Workflow:
        checks = cmd.checks
        if cmd.workflow == "repair":
            if checks is None:
                raise EngineError(REPAIR_NEEDS_CHECKER)
            return self._workflows.repair(checks.max_fixes)
        if cmd.workflow == "integrate":
            return self._workflows.integrate()
        return self._workflows.task(None if checks is None else checks.max_fixes)
```

5. Replace `_binding` with:

```python
    def _binding(self, cmd: WalkSubtask, workflow: Workflow) -> dict[str, Any]:
        binding = subtask_context(cmd.subtask, cmd.repo_dir, cmd.commands, card=cmd.card, parent_story=cmd.parent_story)
        refused = reserved_keys_error(cmd.extra_context)
        if refused is not None:
            raise refused
        binding.update(cmd.extra_context)
        binding.update(document_paths(workflow, cmd.card))
        binding["repo_documents"] = self._repo_docs.read(cmd.subtask.worktree_path, cmd.repo_dir)
        checks = cmd.checks
        if checks is not None:
            protected = protected_entries(checks.protected)
            binding.pop("checks", None)
            binding.pop("protected", None)
            binding["checks"] = list(checks.commands)
            binding["protected"] = protected
        return binding
```

- [ ] **Step 8: Update the controller's docstring**

In `unlit/modules/workflow/application/controller.py`, in the docstring of `walk_subtask`, replace

```
        phase at fault (or `None`) and the message for a wiring or workflow fault (an extra key the engine owns, a
        document path that cannot be resolved, a missing runner, an unresolvable input): nothing more recorded.
```

with

```
        phase at fault (or `None`) and the message for a wiring or workflow fault (an extra key the engine owns, a
        document path that cannot be resolved, a missing runner, an unresolvable input, a `repair` walk with no
        checker): nothing more recorded.
```

No code of the controller changes.

- [ ] **Step 9: Run the walk tests; they pass**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/test_walk_subtask.py tests/modules/workflow/contract/test_commands.py`
Expected: all passed.

- [ ] **Step 10: Run the gates**

Run: `timeout 900 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green; if `ruff check` only reports import order, run `uv run ruff check --fix` and re-run.
`grep -rn xarch unlit/` prints nothing new from this task.

- [ ] **Step 11: Commit**

```bash
git add unlit/modules/workflow/contract/commands.py unlit/modules/workflow/contract/__init__.py \
  unlit/modules/workflow/application/services/walk_service.py unlit/modules/workflow/application/controller.py \
  tests/modules/workflow/contract/test_commands.py tests/modules/workflow/application/test_walk_subtask.py
git commit -m "workflow: a walk carries its checker, and repair needs one"
```

---

### Task 3: The rig learns the checker, and the checked walks

**Files:**
- Modify: `tests/modules/workflow/walk_rig.py` (constants, `CLEAN`, a runner subclass, `Rig.__init__`, `Rig` docstring)
- Create: `tests/modules/workflow/application/test_walk_checked.py`

**Interfaces:**
- Consumes: `CheckSettings` and `WalkSubtask.checks` (Task 2); `Rig`, `Walked`, `Crash`, `CLEAN_END`, `CARD_ID`, `RUN`,
  `COMMANDS`, `GATE_CONTEXT`, `SUMMARY`, `WT`, `declared_over` from `walk_rig`; `status(worktree)` from
  `tests/modules/workflow/application/services/integrate_answers.py`.
- Produces (in `walk_rig.py`):
  - `CHECKER: tuple[str, ...] = ("chk --format findings",)`, `CHECKER_TOKEN = "chk"`.
  - `clean_check() -> str`, `found(message: str) -> str` (findings-document stdout).
  - `CLEAN["fixer"]`: a `FixResult(fixed=True, summary=SUMMARY)` JSON.
  - `CheckingRunner(FakeCommandRunner)` with `checker: list[CommandResult]`.
  - `Rig(..., checker: Sequence[CommandResult] = (CommandResult(0, clean_check(), ""),))`.

- [ ] **Step 1: Check where the new file goes**

Run: `uv run xarch where tests/modules/workflow/application/test_walk_checked.py`
Expected: `kind: test, integration tier`, `mirrors: application/controller.py in module 'workflow'`, test code only from
`tests/modules/workflow/`.

- [ ] **Step 2: Write the first checked walk test**

Create `tests/modules/workflow/application/test_walk_checked.py` with:

```python
"""Use case: walk one subtask with a checker, through the checked `task` workflow or `repair`, on the real engine over a
scripted launcher and a scripted checker."""

from tests.modules.workflow.walk_rig import CHECKER, Rig
from unlit.modules.workflow.contract import CheckSettings

SETTINGS = CheckSettings(CHECKER)


def test_a_clean_check_skips_the_fixer():
    rig = Rig()

    walked = rig.walk(checks=SETTINGS)

    summary = walked.summary
    assert (summary.status, summary.failed_phase, summary.skipped) == ("done", None, ["fix", "recheck"])
    assert (rig.launcher.count("fixer"), walked.step_names()[-3:]) == (0, ["check", "verify", "mark_done"])
```

- [ ] **Step 3: Run it to see it fail**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/test_walk_checked.py`
Expected: collection error `ImportError: cannot import name 'CHECKER' from 'tests.modules.workflow.walk_rig'`.

- [ ] **Step 4: Extend the rig**

In `tests/modules/workflow/walk_rig.py`:

1. Add `FixResult` to the import from `unlit.modules.workflow.domain.results` (alphabetical: after `ExploreResult`):

```python
from unlit.modules.workflow.domain.results import (
    CriticResult,
    ExploreResult,
    FixResult,
    ImplementResult,
    PlanResult,
    ResolveResult,
    ReviewResult,
    SpecResult,
    Verification,
)
```

2. After the line `GREEN = CommandResult(0, "1 passed\n", "")` add:

```python
CHECKER = ("chk --format findings",)
"""The checker commands of a checked walk; their argv shares no token with `COMMANDS`."""
CHECKER_TOKEN = "chk"
"""The token by which the rig's runner tells a checker command from any other."""
ATTEMPT_PHASES = ("verify", "check", "recheck")
"""The steps that write logs into attempt folders `<phase>.1` to `<phase>.9` of the card in `RUN` and `OTHER_RUN`."""


def clean_check() -> str:
    """A findings document holding no finding, as a checker prints it."""
    return json.dumps({"findings": []}) + "\n"


def found(message: str) -> str:
    """A findings document holding one finding whose message is `message`, as a checker prints it."""
    return json.dumps({"findings": [{"message": message}]}) + "\n"
```

3. In the `CLEAN` mapping, add after the `"resolver": resolved(),` line:

```python
    "fixer": FixResult(fixed=True, summary=SUMMARY).model_dump_json(),
```

4. Add this class directly before `class ScriptedLauncher`:

```python
class CheckingRunner(FakeCommandRunner):
    """A `FakeCommandRunner` answering every argv that holds `CHECKER_TOKEN` with the next of `checker` (the last
    repeats), recorded in `calls` as the fake records it; any other argv is answered as the fake answers it."""

    def __init__(
        self,
        checker: Sequence[CommandResult],
        answers: Sequence[tuple[Sequence[str], CommandResult | BaseException]],
        *,
        directories: Sequence[str],
    ) -> None:
        super().__init__(answers, directories=directories)
        self.checker = list(checker)
        self.checked = 0

    def run(self, argv: list[str], cwd: str, env: Mapping[str, str] | None) -> CommandResult:
        if CHECKER_TOKEN not in argv:
            return super().run(argv, cwd, env)
        self.calls.append((list(argv), cwd, None if env is None else dict(env)))
        answer = self.checker[min(self.checked, len(self.checker) - 1)]
        self.checked += 1
        return answer
```

5. Replace the `Rig` class docstring and `__init__` (keep every other method unchanged) with:

```python
class Rig:
    """One world in which `CARD`'s subtask is walked again and again, each walk by a newly built controller.

    By default every phase of `task` and `integrate` passes: git adds `WT` on the existing branch, commits the spec and
    the plan and finds the merge finished; the files hold `WT`, and the spec author's and the planner's launches write the
    spec and the validated plan; the board holds `CARD`; every command answers `suite`, but a checker command, which
    answers the next of `checker` (the last repeats; by default one clean findings document); every role answers
    `CLEAN`. The attempt folders of `ATTEMPT_PHASES` exist for the suite logs and the files.
    `results`, `ends` and `on_launch` script the launcher by role (see `ScriptedLauncher`);
    `git` overrides git's answers by argv; `worktree_files` adds files under `WT` by relative name;
    `board` and `sleeper` replace those fakes.
    Every walk, crashed or not, is folded into `recorded` under its run, as the run's events would hold it.
    """

    def __init__(
        self,
        *,
        results: Mapping[str, Sequence[str | None]] | None = None,
        ends: Mapping[str, Sequence[ProcessEnd | BaseException]] | None = None,
        on_launch: Mapping[str, Callable[[], None]] | None = None,
        git: Mapping[tuple[str, ...], object] | None = None,
        board: FakeBoardPort | None = None,
        sleeper: FakeSleeper | None = None,
        suite: CommandResult = GREEN,
        worktree_files: Mapping[str, str] | None = None,
        checker: Sequence[CommandResult] = (CommandResult(0, clean_check(), ""),),
    ) -> None:
        attempt_folders = [run.folder / CARD_ID / f"{phase}.{n}" for run in (RUN, OTHER_RUN) for phase in ATTEMPT_PHASES
                           for n in range(1, 10)]
        self.clock = FakeClock(NOW)
        self.git = FakeGitPort({**clean_git(), **(git or {})})
        self.files = FakeFiles(files={Path(WT) / name: body for name, body in (worktree_files or {}).items()},
                               folders=[Path(WT), *attempt_folders])
        self.board = FakeBoardPort() if board is None else board
        self.board.add_card(CARD.title, card_id=CARD_ID, status="in_progress")
        self.runner = CheckingRunner(checker, [(["uv"], suite)], directories=[WT])
        self.logs = FakeSuiteLogs(attempt_folders)
        self.sleeper = FakeSleeper() if sleeper is None else sleeper
        self.dispatch_files = FakeDispatchFiles()
        self.launcher = ScriptedLauncher(self.dispatch_files, results, ends, on_launch, self.authoring())
        self.recorded = FakeRecordedRuns({})
        self.last = Walked(RUN)
```

- [ ] **Step 5: Run the first test and every existing rig test**

Run: `timeout 600 uv run pytest -q tests/modules/workflow/application/test_walk_checked.py tests/modules/workflow/application/test_walk_task.py tests/modules/workflow/application/test_walk_resume.py tests/modules/workflow/application/test_walk_integrate.py tests/modules/workflow/application/test_walk_exactly_once.py`
Expected: all passed. If an existing rig test fails because the files now hold the attempt folders, stop and report it:
the rig must change nothing an existing test sees.

- [ ] **Step 6: Write the remaining checked walk tests**

Replace the whole of `tests/modules/workflow/application/test_walk_checked.py` with:

```python
"""Use case: walk one subtask with a checker, through the checked `task` workflow or `repair`, on the real engine over a
scripted launcher and a scripted checker."""

from pathlib import Path

import pytest

from tests.fakes.fake_board_port import FakeBoardPort
from tests.fakes.fake_command_runner import FakeCommandRunner
from tests.fakes.fake_files import FakeFiles
from tests.fakes.fake_git import FakeGitPort
from tests.fakes.fake_suite_logs import FakeSuiteLogs
from tests.modules.workflow.application.services.integrate_answers import status
from tests.modules.workflow.walk_rig import (
    CARD_ID,
    CHECKER,
    CHECKER_TOKEN,
    CLEAN_END,
    COMMANDS,
    GATE_CONTEXT,
    RUN,
    WT,
    Crash,
    Rig,
    declared_over,
    found,
)
from unlit.modules.workflow.application.logic.resume import mismatch_message
from unlit.modules.workflow.contract import CheckpointMismatched, CheckSettings, WalkRefused
from unlit.modules.workflow.domain.checkpoint import NextTurn
from unlit.modules.workflow.domain.command_result import CommandResult

SETTINGS = CheckSettings(CHECKER)
MESSAGE = "the shim is untested"
FINDINGS = CommandResult(1, found(MESSAGE), "")
CLEAN_CHECK = CommandResult(0, '{"findings": []}\n', "")
ATTEMPTS = f"{RUN.folder}/{CARD_ID}"
CAPPED = (f"phase 'recheck' gate 'no_findings_gate' failed: blocked=check, detail=1 finding(s) from the check:\n"
          f"- {MESSAGE}\nAll of them: {ATTEMPTS}/recheck.2/findings.json")
PROTECTED_CHANGED = ("phase 'fix' gate 'protected_untouched_gate' failed: blocked=protected, detail=the fixer changed "
                     "protected path(s): unlit.toml. Nothing it did is accepted; put those paths back as they were, then "
                     "resume.")
UNCOMMITTED = ("phase 'fix' gate 'fix_committed_gate' failed: blocked=fix, detail=the fix is not committed, so the branch "
               "would not hold it: M a.py")
REPAIR_REFUSED = "the repair workflow needs a checker, and the walk was given none"
REPORT = {
    "clean": False,
    "count": 1,
    "findings": [{"command": CHECKER[0], "message": MESSAGE, "file": None, "line": None, "rule": None, "fix": None,
                  "hint": None}],
    "detail": f"1 finding(s) from the check:\n- {MESSAGE}",
    "protected": {},
}


def fixer_prompts(rig: Rig) -> list[str]:
    """Every prompt the fix phase dispatched, in order."""
    return [text for _, text in rig.dispatch_files.writes if "# phase: fix\n" in text]


def test_the_checker_shares_no_token_with_the_suite():
    checker_tokens = {token for command in CHECKER for token in command.split()}
    suite_tokens = {token for command in COMMANDS for token in command.split()}

    assert (checker_tokens & suite_tokens, CHECKER_TOKEN in checker_tokens, CHECKER_TOKEN in suite_tokens) == (
        set(), True, False)


def test_a_clean_check_skips_the_fixer():
    rig = Rig()

    walked = rig.walk(checks=SETTINGS)

    summary = walked.summary
    assert (summary.status, summary.failed_phase, summary.skipped) == ("done", None, ["fix", "recheck"])
    assert (rig.launcher.count("fixer"), walked.step_names()[-3:]) == (0, ["check", "verify", "mark_done"])


def test_one_fix_then_the_subtask_is_done():
    rig = Rig(checker=[FINDINGS, CLEAN_CHECK])

    walked = rig.walk(checks=SETTINGS)

    assert (walked.summary.status, walked.summary.failed_phase) == ("done", None)
    assert (rig.launcher.count("fixer"), walked.step_names()[-4:]) == (1, ["check", "recheck", "verify", "mark_done"])


def test_the_fixer_reads_the_findings_and_then_the_feedback():
    rig = Rig(checker=[FINDINGS, FINDINGS, CLEAN_CHECK])

    walked = rig.walk(checks=SETTINGS)

    first, second = fixer_prompts(rig)
    assert (walked.summary.status, rig.launcher.count("fixer")) == ("done", 2)
    assert (MESSAGE in first, "## feedback" in first, "recheck.1" in first) == (True, False, False)
    assert ("## feedback" in second, f"{ATTEMPTS}/recheck.1/findings.json" in second) == (True, True)


def test_the_cap_escalates_at_recheck_with_the_findings():
    rig = Rig(checker=[FINDINGS])

    walked = rig.walk(checks=CheckSettings(CHECKER, max_fixes=2))

    summary = walked.summary
    assert (summary.status, summary.failed_phase, summary.detail) == ("escalated", "recheck", CAPPED)
    assert (rig.launcher.count("fixer"), "verify" in walked.step_names()) == (2, False)


def test_a_changed_protected_path_escalates_at_fix():
    rig = Rig(checker=[FINDINGS], worktree_files={"unlit.toml": "max_fixes = 2\n"})
    rig.launcher.on_launch["fixer"] = lambda: rig.files.write(Path(WT) / "unlit.toml", "max_fixes = 5\n")

    walked = rig.walk(checks=SETTINGS)

    summary = walked.summary
    assert (summary.status, summary.failed_phase, summary.detail) == ("escalated", "fix", PROTECTED_CHANGED)
    assert ("recheck" in walked.step_names(), "verify" in walked.step_names()) == (False, False)


def test_a_fix_left_uncommitted_escalates_at_fix():
    rig = Rig(checker=[FINDINGS])
    rig.launcher.on_launch["fixer"] = lambda: rig.git.answers.__setitem__(status(WT), " M a.py\n")

    walked = rig.walk(checks=SETTINGS)

    summary = walked.summary
    assert (summary.status, summary.failed_phase, summary.detail) == ("escalated", "fix", UNCOMMITTED)
    assert "recheck" not in walked.step_names()


def test_a_broken_checker_escalates_at_check():
    rig = Rig(checker=[CommandResult(1, "not json\n", "")])

    walked = rig.walk(checks=SETTINGS)

    summary = walked.summary
    assert (summary.status, summary.failed_phase, summary.detail.startswith("CheckError: ")) == ("escalated", "check", True)
    assert "printed no findings document" in summary.detail
    assert rig.launcher.count("fixer") == 0


def test_a_resume_keeps_the_loop_count():
    rig = Rig(checker=[FINDINGS], ends={"fixer": [CLEAN_END, Crash(), CLEAN_END]})
    with pytest.raises(Crash):
        rig.walk(checks=SETTINGS)
    killed = rig.last

    resumed = rig.walk(checks=SETTINGS, resume_from=killed.latest())

    assert NextTurn.of(killed.latest().checkpoint.agent) == NextTurn("fix", 1)
    assert (resumed.summary.status, resumed.summary.failed_phase, resumed.summary.resumed_at) == (
        "escalated", "recheck", "fix")
    assert rig.launcher.count("fixer") == 3


def test_a_resume_under_another_cap_is_mismatched():
    rig = Rig(checker=[FINDINGS], ends={"fixer": [Crash()]})
    with pytest.raises(Crash):
        rig.walk(checks=CheckSettings(CHECKER, max_fixes=2))
    saved = rig.last.latest()
    other_cap = declared_over(FakeGitPort(), FakeFiles(), FakeBoardPort(), FakeCommandRunner(), FakeSuiteLogs()).task(3)

    resumed = rig.walk(checks=CheckSettings(CHECKER, max_fixes=3), resume_from=saved)

    assert resumed.result == CheckpointMismatched(mismatch_message(saved, "task", other_cap.digest()))
    assert (rig.launcher.count("fixer"), resumed.steps, resumed.checkpoints) == (1, [], [])


def test_repair_walks_from_a_seeded_report():
    rig = Rig(checker=[CLEAN_CHECK])

    walked = rig.walk(workflow="repair", checks=SETTINGS, extra_context={**GATE_CONTEXT, "check": REPORT})

    assert (walked.summary.status, walked.summary.failed_phase) == ("done", None)
    assert (rig.launcher.launched(), walked.step_names()) == (["fixer"], ["recheck"])
    assert MESSAGE in fixer_prompts(rig)[0]


def test_repair_without_a_checker_is_refused():
    rig = Rig()

    walked = rig.walk(workflow="repair")

    assert walked.result == WalkRefused(None, REPAIR_REFUSED)
    assert (rig.launcher.launched(), walked.steps, walked.checkpoints, rig.runner.calls) == ([], [], [], [])
```

Notes for the engineer:
- `rig.launcher.on_launch` is a plain `dict`, assignable after construction; the hook runs during the fixer's launch,
  before its result lands, so every phase before `fix` reads the original `unlit.toml` and a clean `status(WT)`.
- `REPORT["protected"]` is `{}` because the rig's worktree holds no `unlit.toml` in that test, so the fingerprint
  `fix`'s gate takes is `{}` too; a different value would make `fix` escalate.
- `walked.summary.detail` of the broken checker contains a JSON-decoder message whose exact wording comes from Python;
  that is why the test checks the prefix and the substring rather than the whole text.

- [ ] **Step 7: Run the checked walks**

Run: `timeout 600 uv run pytest -q tests/modules/workflow/application/test_walk_checked.py -v`
Expected: 13 passed. These behaviors were declared by cards 06.1.2 to 06.1.5 and became reachable in Task 2, so once
the rig knows the checker they pass. Make each one prove itself: for every test, temporarily break the one thing it
pins and see it fail, then restore it:
- `test_a_clean_check_skips_the_fixer`: run it with `Rig(checker=[FINDINGS, CLEAN_CHECK])` → fails on `skipped`.
- `test_the_cap_escalates_at_recheck_with_the_findings`: run it with `max_fixes=3` → fails (three fixer launches,
  `recheck.3`).
- `test_a_changed_protected_path_escalates_at_fix`: drop the `on_launch` line → fails (`done` instead of `escalated`).
- `test_a_fix_left_uncommitted_escalates_at_fix`: drop the `on_launch` line → fails.
- `test_a_resume_keeps_the_loop_count`: resume without `resume_from` → fails (fresh pair, four fixer launches).
- `test_repair_without_a_checker_is_refused`: pass `checks=SETTINGS` → fails.
Restore every change; nothing of this experiment is committed.

- [ ] **Step 8: Run the gates**

Run: `timeout 900 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. `git status --short` shows no file under `tests/scenario/`, `unlit/bootstrap/` or
`unlit/modules/runs/`.

- [ ] **Step 9: Commit**

```bash
git add tests/modules/workflow/walk_rig.py tests/modules/workflow/application/test_walk_checked.py
git commit -m "tests: walk the checked task and repair through the rig"
```

---

## Self-review against the spec

- 3.1 contract: `CheckSettings` fields and defaults, `WalkSubtask.workflow` with `repair`, `checks` last, export,
  docstrings → Task 2 Steps 1-4.
- 3.2 table: `task`/None (Task 1 pin + `test_a_checked_task_walks_the_capped_workflow`), `task`/set (same),
  `integrate`/either (`test_an_integrate_walk_with_a_checker_is_still_integrate`, existing
  `test_the_integrate_workflow_is_walked_by_name`), `repair`/set (`test_a_checked_repair_walks_the_capped_repair_workflow`,
  `test_repair_walks_from_a_seeded_report`), `repair`/None (two refusal tests). Refusal first, before the reserved-key
  refusal and the engine: `test_repair_without_a_checker_is_refused_before_anything_runs`. Controller docstring: Task 2
  Step 8. Resume under another cap: `test_a_resume_under_another_cap_is_mismatched`.
- 3.3 binding: pin (Task 1); two keys last with values; checker wins over extra keys; extra keys untouched without a
  checker; `ValueError` before the engine; `check` seeded for `repair` (Task 3).
- 3.4 items 1-10 → the ten tests of `test_walk_checked.py` named in spec 4.2, plus the Review Focus test.
- 4.3 rig: `CLEAN["fixer"]`, `Rig(checker=...)` with a last-repeating sequence and a clean default, `clean_check()`,
  `found()`, the attempt folders `check.1-9`, `recheck.1-9` for both runs in `FakeSuiteLogs` and `FakeFiles`, the
  class docstring → Task 3 Step 4.
- Placeholders: none; every code step shows its code. Names are consistent: `CheckSettings`, `checks`, `CHECKER`,
  `CHECKER_TOKEN`, `CheckingRunner`, `clean_check`, `found`, `UNCHECKED_KEYS`, `REPAIR_NEEDS_CHECKER`.
<!-- task-pipeline: validated -->
