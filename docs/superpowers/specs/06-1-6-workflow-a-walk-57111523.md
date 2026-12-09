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
