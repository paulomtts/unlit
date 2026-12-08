# M06: the checker loop

Status: written by one design session (Fable) on 2026-12-08, against `dev` at `d0db8f26`, with the phase 05 spec read
from the branch `m052-spec`. Nobody could answer questions while it was written: each open question has the
conservative answer this spec is built on, and section 12 lists them all. Every claim about today's code was read in the
code; section 2 names where. Nothing was prototyped and no production code was written.

It covers roadmap phase 06, items 6.1, 6.2 and 6.3. Item 6.4 is dropped. The owner answered roadmap decision Q1: the
checker runs at each subtask, before verify, and again after Integrate.

**Amendment (2026-12-08, after stories 1 and 2 were merged).** There is no `CheckSettings` record: it was a second
copy of `runs`' `CheckConfig`, which the guard `no-twins` forbids. Where this spec names it, read: `WalkSubtask` takes
`check_commands` (empty means no checker), `max_fixes` (default 2) and `protected`; `CheckWorktree` takes `worktree`,
`commands` and `protected`. `runs` keeps `CheckConfig` and passes its values. Do not add the record back.

## 1. What it delivers

A repository names one or more **checker commands** in its profile. A run then checks each subtask's work before it
verifies it, hands what the checker found to a **fixer** agent, and checks again, a capped number of times. A milestone
run does the same once more on the integrated branch.

- **6.1** A findings document: one JSON object a checker prints, which `unlit` reads (section 3).
- **6.2** A step can send its failure back to an earlier agent phase and loop, with a cap (section 4). The checked `task`
  workflow uses it for `check`, `fix`, `recheck` (section 5); a milestone run uses it after Integrate (section 8).
- **6.3** The fixer cannot change a protected path: a gate that reads the files, not the fixer's report, fails the phase
  when one differs (section 6).

The roadmap's sentence, read against this design: a subtask whose work breaks a checker rule ends `done` after one run
of the fixer; one the fixer cannot put right in `check.max_fixes` runs ends `escalated` at `recheck`, and the
escalation's detail holds the findings.

A checker is a command outside the package. The engine names no checker: `xarch` appears in this repository's code
only where it does today (the guard test and the gates).

**A run with no checker configured behaves exactly as today**: the same fourteen phases, the same digests, the same
events, the same stored run row, the same binding table. Section 9 says how each is kept.

## 2. What exists today, read in the code

| Fact | Where |
|---|---|
| `Goto` exists only on `AgentPhase` (`on_fail`); a `Step` has `gates`, `best_effort`, `when` and `skip_to` | `unlit/modules/workflow/domain/phases.py` |
| A failed step escalates unless it is `best_effort`; a passing step with a true `when` jumps to `skip_to`, and the phases between are reported as skipped | `step_phase` in `unlit/modules/workflow/adapters/workflow_compiler.py` |
| A failed agent phase with `on_fail` queues `{"for", "from", "detail"}` and the turn of the named phase at `loop + 1`, while `loop < max_loops`; the item reaches that phase's prompt as its `feedback` input | `agent_phase` there; `PoolCodec.binding_table`; `_feedback` in `application/logic/prompt.py` |
| `StepOutcome` does not say whether a failure was a gate's verdict or an exception | `domain/step_run.py`, `application/services/step_runner.py` |
| `task` has fourteen phases; `verify` follows `review`. `integrate` is `resolve`, `verify` | `application/services/declared_workflows_service.py` |
| The workflow a walk uses is chosen by name (`task` or `integrate`); the binding is the subtask's context, then `extra_context`, then the document paths, then `repo_documents` | `application/services/walk_service.py` |
| `Workflow.digest()` hashes one record per phase; a resume saved under another digest is refused | `phases.py`; `walk_service.py`; `runs/application/logic/checkpoint_digest.py` |
| The digests are read once when the app is built and given to `MilestoneEngineService` and `TaskResumeService` | `unlit/bootstrap/app.py` (`_runs`) |
| Verification commands are split with `shlex` and run with no shell, each with a one-hour timeout, in the worktree, with `UNLIT_RUN_ID` and `UNLIT_CARD_ID` | `application/logic/command_plan.py`, `application/services/verify.py`, `adapters/subprocess_command_runner.py` |
| A milestone run's Integrate merges every story tip, walks the `integrate` workflow only for a conflicting tip, then verifies once with a plain call, not a declared phase | `unlit/modules/runs/application/services/integration_service.py` |
| A run setting travels: `unlit.toml` → `Profile` → `ProfileValues` → `RecordedSettings` → `StartRun` → a preflight's `RunConfig` → the run row; the walker is built from the run row | `modules/profile/`, `runs/adapters/profile_run_settings.py`, `runs/application/logic/new_run_settings.py`, `runs/application/controller.py` (`_arguments`), the three preflight services, `bootstrap/workflow_subtask_walker.py` |
| The run row's `config` is dumped whole into the `run_upsert` event, and the recordings hold it key for key | `runstore/adapters/db_run_store.py`; any file under `tests/scenario/recordings/` |
| The classes that implement a port of `runs` over another module's controller are in `bootstrap/`, because `runs/adapters/` importing another engine module's `contract/` closes an import cycle | `docs/project/architecture-review-2026-12-08.md` |
| A role is a folder of `system.md`, `policy.toml` and `VENDORED.lock` under `workflow/adapters/bundles/` | `adapters/packaged_role_files.py` |
| `xarch check --format json` (0.4.0) prints one object whose list is `violations`, each with `rule`, `file`, `line`, `message`, `fix`, `hint`; a `--strict` failure is not in that list | run in this checkout |

## 3. The findings document (6.1)

A checker command prints **one JSON object on stdout**:

```json
{"findings": [
  {"message": "domain imports infra", "file": "unlit/modules/x/domain/a.py", "line": 12,
   "rule": "imports", "fix": "move the call behind a port", "hint": null}
]}
```

- `findings` is required and is a list. Each entry is an object with `message`, a non-blank string. `file` (a string,
  a path relative to the folder the command ran in), `line` (an integer of 1 or more), `rule`, `fix` and `hint`
  (strings) are optional; `null` means absent.
- Every other key, at the top and in an entry, is ignored, so a checker may print more.
- Anything else (no object, no `findings` list, an entry that is not an object or has no `message`, a wrong type) is
  not a findings document.

What one command's run means:

| Exit | Stdout | Meaning |
|---|---|---|
| 0 | a document with no finding | clean |
| any | a document with at least one finding | findings (the document decides, also on exit 0) |
| not 0 | a document with no finding | broken: `<command> exited <code> but reported no finding` |
| any | not a findings document | broken: `<command> printed no findings document (one JSON object with a "findings" list): <reason>` |
| cannot start | | broken: `could not run <command>: <error>` |

A command killed at its timeout exits non-zero and is read by the same rows. *Broken* is never clean and is never sent
to the fixer: it raises `CheckError`, and the phase escalates. A checker that is silent on success must still print
`{"findings": []}`: a misconfigured checker that always "passes" is the failure this rule exists to stop.

Several commands run in order, **all of them** even after one reports findings, so the fixer sees everything at once;
the first broken one stops the step.

### 3.1 The check's report

`CheckService.run` (section 5.1) answers one mapping, exactly these keys in this order:

- `clean`: `True` when no command reported a finding;
- `count`: how many findings;
- `findings`: a list of rows, in command order then document order, each
  `{"command", "message", "file", "line", "rule", "fix", "hint"}`, an absent value `None`;
- `detail`: `""` when clean, else the brief below;
- `protected`: the fingerprint of the protected paths (section 6.2).

The brief, which is what a person and the fixer read:

```
<count> finding(s) from the check:
- <file>:<line>: <message> [<rule>] Fix: <fix>
- ...
... and <n> more.
All of them: <log_dir>/findings.json
```

`<file>:<line>: ` is `<file>: ` without a line and nothing without a file; ` [<rule>]` and ` Fix: <fix>` appear only
when given. At most `FINDINGS_SHOWN = 20` rows are shown; the `... and <n> more.` line only when more exist; the last
line only when the step has an attempt folder. With an attempt folder the step also writes the whole report's
`findings` as `findings.json` there, and appends each command's output to the suite logs as `verify` does.

## 4. A step that loops back (6.2)

`Step` gains `on_fail: Goto | None = None`, with the meaning `AgentPhase.on_fail` has:

- **When it applies.** Only when the step ran, returned its mapping, and a **gate failed** it. A step that raises (a
  broken checker, a binding error, a result that is not a mapping, a broken gate) escalates as today. `StepOutcome`
  gains `gate_failed: bool = False`, set only for that case.
- **What happens.** While `loop < on_fail.max_loops`, `step_phase` queues
  `{"for": <on_fail.phase>, "from": <step>, "detail": <the gate's message>}` and the turn of `on_fail.phase` at
  `loop + 1`. Otherwise it raises `Escalated(<step>, <the gate's message>)` as today.
- **Validation.** `Workflow.validate` refuses a step whose `on_fail` has `max_loops < 1` or names a phase that is not
  earlier, with the two messages the agent phase has, and refuses `best_effort` together with `on_fail`
  (`` `best_effort` and `on_fail` do not go together ``).
- **Digest.** A step's record ends with `repr(on_fail)` **only when `on_fail` is not `None`**, so the digest of every
  workflow that has no such step is byte for byte what it is today.
- **Loop count.** `fresh_loop_after` reads a step with an `on_fail` as it reads an agent phase with one, in both of its
  roles (a member, and a later phase whose `on_fail` keeps an earlier one out). `step_phase` hands the next phase loop
  `0` after a passing step that is in the set, as `agent_phase` does. For a workflow with no such step the set is
  unchanged.

Nothing else of the walk changes: a checkpoint is saved before every turn, the loop count travels in the turn, so a
resume keeps the cap.

## 5. The checked workflows

### 5.1 The check service

`CheckService(runner: CommandRunner, logs: SuiteLogs, files: Files, git: GitPort)` in
`workflow/application/services/check_service.py`:

- `run(checks, worktree, protected=(), *, log_dir=None, run_id=None, card=None) -> dict[str, object]`: plans `checks`
  as `verify` plans its commands, runs each in `worktree` with the id overlay, reads each stdout by section 3, and
  answers the report of 3.1. `ValueError` for a worktree that is not an existing absolute folder or a malformed
  command, before anything runs; `CheckError` for a broken checker.
- `protected_untouched_gate(check, worktree, protected)` and `fix_committed_gate(worktree)`: section 6.

Pure pieces go to `application/logic/`: reading a document and building the rows and the brief (`findings.py`), the
predicate `check_is_clean(check)` and the gate `no_findings_gate(result)` (`check_gates.py`), and the protected-path
rules (`protected_paths.py`). `no_findings_gate` answers `None` when `result["clean"]` is `True`, else
`{"blocked": "check", "detail": <the report's detail>}`; a result that is not a mapping is blocked.

`CheckError` is a new error in `workflow/domain/errors.py`, shaped like `VerifyError`.

### 5.2 The fixer

- Role bundle `fixer` in `workflow/adapters/bundles/fixer/`: `system.md`, `policy.toml` (the resolver's tools and
  attempt budget, `claude = "opus"`), an empty `VENDORED.lock`. The system text says: fix the code so the check
  passes, never the check; the `feedback` section, when present, is the newest check and the `findings` section the
  first; run the `checks` commands to see the current state; never change a path under `protected`; change nothing the
  findings do not need; commit the work and leave the tree clean; then write the result file; and the resolver
  bundle's paragraph about running headless and one-shot.
- Result model `FixResult` in `workflow/domain/results.py`: `fixed: bool`, `summary: str`. It is the fixer's claim and
  is never trusted: `recheck` decides.
- Three new prompt inputs in `prompt.py`'s table: `findings` (the `findings` list of the context key `check`, as
  JSON; its producer is `check`), `checks` and `protected` (the context keys of those names, as JSON).

### 5.3 `task`, checked

`DeclaredWorkflowsService.task(max_fixes: int | None = None)`. With `None` it is today's workflow, equal to it and
with its digest. With a number it is the same fourteen phases with three more between `review` and `verify`:

```python
Step("check", checks.run, when=check_is_clean, skip_to="verify"),
AgentPhase("fix", role="fixer",
           inputs=("branch", "base_branch", "findings", "checks", "protected", "verification", "feedback"),
           result=FixResult, gates=(checks.protected_untouched_gate, checks.fix_committed_gate),
           retry=Retry(2, ("schema_invalid",)), timeout=agent_timeout(30)),
Step("recheck", checks.run, gates=(no_findings_gate,),
     on_fail=Goto("fix", max_fixes - 1) if max_fixes > 1 else None),
```

- `check` passes whenever the checker ran. Clean: it skips to `verify`, and the summary's `skipped` names `fix` and
  `recheck`. Findings: `fix` runs.
- `recheck` clean: `verify` runs, so **every fix is followed by the whole verification suite** before the subtask is
  `done` (the roadmap's risk "fixes land code no review saw": the loop is capped and the suite runs after it).
- `recheck` with findings: back to `fix` with the brief as feedback, until the fixer has run `max_fixes` times; then
  the subtask escalates at `recheck` with the brief as its detail. The first report stays in the summary's results
  under `check`, and the whole list is in the attempt folder's `findings.json`. The detail reaches the run's report,
  the `escalated` event and the card's outcome comment the way every escalation's does today.

### 5.4 `repair`

`DeclaredWorkflowsService.repair(max_fixes: int)`: a third workflow, named `repair`, of the phases `fix` and `recheck`
exactly as above. Its caller seeds the context key `check` with a report (section 8). `WalkSubtask.workflow` accepts
`"repair"`.

### 5.5 What a walk carries

- `workflow/contract`: `CheckSettings(commands: tuple[str, ...], max_fixes: int = 2, protected: tuple[str, ...] = ())`,
  and `WalkSubtask.checks: CheckSettings | None = None`.
- `WalkService.walk` picks `task(None if cmd.checks is None else cmd.checks.max_fixes)`; `repair` needs `cmd.checks`
  (`EngineError` without). When `cmd.checks` is set, the binding gets two more keys, added last: `checks` (the commands,
  a list) and `protected` (the protected entries of 6.1, a list). When it is `None` the binding is today's, key for key.
- `DescribeWorkflows(max_fixes: int | None = None)`: with `None`, today's answer (`task` then `integrate`); with a
  number, the checked `task`, `integrate`, then `repair`.
- One new use case, for section 8: `CheckWorktree(worktree: Path, checks: CheckSettings)` →
  `WorktreeChecked(report)` | `CheckUnrunnable(message)` | `StepRefused(message)`, over `CheckService.run` with no
  attempt folder.

## 6. What the fixer may not edit (6.3)

### 6.1 The protected paths

`check.protected` in the profile lists paths relative to the repository's root. An entry protects the file of that
name, or everything under the folder of that name; a trailing `/` changes nothing; there are no patterns. **`unlit.toml`
is always protected**, listed or not: it names the checker and this list. For this repository the list would be
`architecture/`, `.xarch/`, `pyproject.toml` and `tests/architecture/` (the profile, the baseline, the table that
names the profile, the guard tests).

### 6.2 The fingerprint

The fingerprint is `{<path relative to the worktree>: <sha256 of the file's bytes>}` for every regular file at or
under a protected entry, read through the `Files` port; a missing entry gives no key, and a folder that resolves
outside the worktree is not entered. `CheckService.run` takes it and puts it in its report, so the report of `check`
holds the state **before any fixer ran**.

### 6.3 The two gates of `fix`

- `protected_untouched_gate(check, worktree, protected)` takes the fingerprint again and compares it with
  `check["protected"]`. Any path added, removed or changed fails the phase:
  `{"blocked": "protected", "detail": "the fixer changed protected path(s): <paths, sorted, joined by ", ">. Nothing
  it did is accepted; put those paths back as they were, then resume."}`. A `check` with no fingerprint is blocked
  too.
- `fix_committed_gate(worktree)` reads `git status --porcelain --untracked-files=all`; a tree that is not clean fails
  the phase: `{"blocked": "fix", "detail": "the fix is not committed, so the branch would not hold it: <lines>"}`.

Neither reads the fixer's result. `fix` has no `on_fail` and retries only `schema_invalid`, so **either failure
escalates the subtask at `fix`**: nothing after it runs, nothing is merged, and a person decides. A resume runs `fix`
again and compares against the same first fingerprint, so it cannot pass while a protected path still differs.

What this guarantees: no phase after `fix` runs while a protected path differs from its state before the first fix.
What it does not: it does not stop the fixer from writing the file during its turn (it is found afterwards), and it
does not judge what the coder did earlier in the subtask.

## 7. The profile and the run's settings

### 7.1 `unlit.toml`

```toml
[check]
commands = ["my-checker --format findings"]
max_fixes = 2
protected = ["architecture/", "tests/architecture/"]
```

| Key | Accepts | Default | Meaning |
|---|---|---|---|
| `check.commands` | a list of non-empty strings | `[]` | the checker commands; none means no checker |
| `check.max_fixes` | an integer from 1 to 5 | `2` | how many times the fixer may run for one subtask |
| `check.protected` | a list of non-empty relative paths with no `..` part | `[]` | what the fixer may not change |

`max_fixes` and `protected` are read only when `commands` is not empty. In `read_profile` the `check` table is read
after `docs` and its problems come last, so every existing problem order holds. `Profile` gains `check_commands`,
`check_max_fixes`, `check_protected`; `as_document` gains the `check` table; `unlit profile explain` lists the three
keys. There is no flag of `run` or `resume`.

### 7.2 Through `runs`

- `runs/domain`: `CheckConfig` (`commands`, at least one; `max_fixes`, 1 to 5, default 2; `protected`), a frozen
  record that loads from and dumps to JSON.
- `ProfileValues.check` and `RecordedSettings.check`: a `CheckConfig`, or `None` when the profile names no command. A
  new run takes the profile's; a resume keeps the run's recorded one and reads no profile.
- `StartRun.checks: CheckConfig | None = None`, passed by `unlit run` from the settled settings, carried by
  `_arguments` to every run service and written by the three preflights into `RunConfig.check`.
- **`RunConfig.check` is `None` by default and a dump of a `RunConfig` whose `check` is `None` has no `check` key.**
  A stored config without the key loads as `None`. This is what keeps the `run_upsert` event and the stored row of a
  run with no checker identical to today's.

## 8. After Integrate

`IntegrationService.integrate` gains `checks: CheckConfig | None = None`; the engine passes the run row's
`config.check`. With `None` nothing changes. Otherwise, after the last tip is merged and **before** the final
verification:

1. The integrated worktree is checked with a plain call, `WorkflowSteps.check(worktree, checks)`, which answers
   `clean`, `findings` (with the report) or `broken` (with the message).
2. `clean`: nothing is recorded; the final verification runs as today.
3. `broken`: `IntegrateEscalation(None, (), "the check of the integrated branch could not run in <worktree>:
   <message>")`.
4. `findings`: the story `integrate` is recorded `started` if it was not, the subtask `check` (card id `check`, the
   integration branch, the base branch, the worktree) is recorded, and `SubtaskWalker.walk_repair` walks the `repair`
   workflow with the report under the context key `check`, never resumed (`resume_from=None`). A walk that does not
   end `done` is `IntegrateEscalation(None, (), "the fixer did not clear the check of <branch>: phase <failed phase>
   ended <status> (<detail>). The branch and worktree are left as they are in <worktree>; a human must fix what the
   check reports there, then relaunch.")`. A walk that ends `done` goes on to the final verification, unchanged.

So the suite runs after the loop here too. A story run and a card run have no Integrate and so no second check. The
resolver walks (`integrate`, and the merged bases) are not checked.

Two ports of `runs` grow by one method each: `WorkflowSteps.check` and `SubtaskWalker.walk_repair`; and
`SubtaskWalker.walk_task` hands the run's `check` to the walk. Their implementations are the two existing classes
`bootstrap/workflow_controller_steps.py` and `bootstrap/workflow_subtask_walker.py`, which cannot leave `bootstrap/`
until phase 09 breaks the import cycle. **No new file and no new class goes into `bootstrap/`**; the two classes get
the methods their ports get, and `app.py` builds `CheckService`. Phase 09 moves them whole.

### 8.1 The digests

A run's `task` digest now depends on its cap. `_runs` in `app.py` passes, in place of the two fixed values,
`digests: Callable[[int | None], Mapping[str, str]]` to `MilestoneEngineService` (asked with the run row's cap when a
resume reads its checkpoints, and once with `None` at construction for the check it makes today) and
`task_digest: Callable[[int | None], str]` to `TaskResumeService`. The cap of a run is
`None if config.check is None else config.check.max_fixes`. The agent phase names that `--harness-timeout` is checked
against stay those of the unchecked workflows, so that flag's refusals keep their text.

## 9. Contracts that hold

- **No checker, no difference.** `task()` equals today's and has its digest; `describe_workflows(DescribeWorkflows())`
  is today's answer; a walk's binding has no new key; a `RunConfig` dump has no new key; no event is added; Integrate
  makes the calls it makes today. Each has a test that pins it against a value computed before the change.
- **The envelope, the exit codes, the event line and its ten kinds** are untouched. A checked run adds phase records
  under the three new names and, after Integrate, a subtask `check` under the story `integrate`.
- **The recordings stay as they are**, nothing under `tests/scenario/` is edited, and no replay expectation is added.
- **The profile, the guards, the gates and the existing tests are not loosened.** The tests this milestone turns are
  the exact pins of a table that grows: `THIRTEEN_INPUTS` in `tests/modules/workflow/application/logic/test_prompt.py`,
  the pins of the profile's keys and document under `tests/modules/profile/` and `tests/acceptance/test_profile.py`,
  the two lists of shipped roles (`SHIPPED` in `tests/modules/workflow/adapters/test_packaged_role_files.py`, `ROLES`
  in `tests/modules/workflow/application/services/declared_workflows.py`), and the constructor arguments of `MilestoneEngineService` and
  `TaskResumeService` in their tests' helpers. Any other red test means something is wrong.
- **One deviation**, with its section in `docs/project/engine-deviations.md`: "A configured checker adds a check and
  fix loop" (`am` has no step that loops back and no checker; nothing recorded differs; the replay expects nothing).

## 10. Tests by tier

| Tier | Where | What |
|---|---|---|
| unit | `tests/modules/workflow/application/logic/test_findings.py`, `test_check_gates.py`, `test_protected_paths.py` | every row of section 3; the brief's text, the cap of 20; the predicate and the gate; an entry protects a file or a folder, `unlit.toml` always, the changed paths of two fingerprints |
| unit | `tests/modules/workflow/domain/test_phases.py` | `Step.on_fail`: `loop_back`, the three refusals, the digest unchanged without it and changed with it, `fresh_loop_after` with a looping step |
| integration | `tests/modules/workflow/application/services/test_step_runner.py`, `tests/modules/workflow/adapters/test_workflow_compiler.py` | `gate_failed` set only for a gate's verdict; a step's gate failure loops back with the feedback item, escalates at the cap, and a step that raises never loops |
| integration | `tests/modules/workflow/application/services/test_check_service.py` | the report over fakes: clean, findings, several commands, each broken row, the logs and `findings.json`, the fingerprint; the two gates |
| unit, integration | `test_prompt.py`, `tests/modules/workflow/adapters/test_packaged_role_files.py`, `tests/modules/workflow/domain/test_results.py` | the three inputs; the `fixer` bundle loads; `FixResult` |
| integration | `tests/modules/workflow/application/services/test_checked_declared.py`, `test_task_declared.py`, `tests/modules/workflow/application/test_describe_workflows.py` | the checked `task` and `repair` phase by phase; both pass `check`; `task()` and its digest unchanged |
| integration | `tests/modules/workflow/application/test_walk_checked.py`, `test_check_worktree.py` | over the walk rig: clean skips `fix` and `recheck`; one fix then `done`; the cap then `escalated` at `recheck` with the findings; a protected path changed, and a fix not committed, each `escalated` at `fix`; a broken checker `escalated` at `check`; a resume keeps the loop count; no `checks`, today's binding |
| unit, integration | `tests/modules/profile/` | the `check` table: defaults, each refusal, the problem order, the document |
| unit, integration | `tests/modules/runs/` | the settings' resolution; `RunConfig`'s dump with and without `check`; each run service hands `checks` to its preflight; the digests by cap; Integrate's four outcomes of section 8 and its unchanged path |
| acceptance | `tests/acceptance/test_checker_loop.py` | through `bootstrap/` with a stand-in checker and a stand-in fixer: a card run ends `done` after one fix; one that cannot be fixed ends `escalated` with the finding in its envelope; a fixer that edits `unlit.toml` ends `escalated` at `fix`; a milestone run fixes a finding that only the integrated branch has |

No scenario test and no recording. A refusal's or a verdict's test is written before its code.

## 11. What phase 07 should know

Phase 07 declares the workflow in the repository profile. This design leaves it these seams and these debts:

1. **The three phases are ordinary declared data.** `check` and `recheck` are `Step`s over one callable with a
   predicate, a gate and an `on_fail`; `fix` is an `AgentPhase`. Nothing in the engine knows the word "check". The
   registry of 7.1 needs these names: the step `CheckService.run`; the predicate `check_is_clean`; the gates
   `no_findings_gate`, `protected_untouched_gate`, `fix_committed_gate`; the role `fixer`; the result `FixResult`; the
   inputs `findings`, `checks`, `protected`.
2. **The only switch is `task(max_fixes)`.** It stands in for a declaration. With 07 the bundled `task` profile is the
   fourteen phases and a repository adds the three; `check.max_fixes` becomes the `max_loops` of the declared `Goto`.
   `check.commands` and `check.protected` stay data the steps bind, as `verify.commands` is.
3. **The digest seam is already per run** (`digests(cap)`, section 8.1). 7.2 widens the argument from the cap to the
   declared workflow. The digest covers the shape, not `check.commands` or `check.protected`, which are recorded in
   the run row and seeded in the binding, as the suite is.
4. **After Integrate is still plain Python.** The second check and the final verification are calls of
   `IntegrationService`, and `repair` is a workflow of its own that only it walks. 7.3's `integrate` profile has to
   turn the post-merge part into declared phases; then `repair` folds into it.
5. **`harness.timeouts.<phase>` reads a fixed list of phase names** in `profile/domain/settings.py`; `fix` is not in
   it, so the fixer's time limit is the run's default or the declared 35 minutes. A registry should derive that list.
6. **`RunConfig` leaves out what is not set.** Whatever 07 records of the profile in the run row has to follow the
   same rule, or every recording's `run_upsert` differs.
7. **A step's `on_fail` fires on a gate's verdict only** and names an earlier phase; a declaration cannot make a
   raising step loop.

## 12. Open questions, and the answer assumed

| # | Question | Assumed | To change it |
|---|---|---|---|
| 1 | Who speaks whose format: does `xarch` print a `findings` list, or does `unlit` read `xarch`'s `violations`? | `unlit` defines its own document; `xarch` gains it in its own repository (a `findings` list that also carries the `--strict` failures). Until then `xarch` cannot be this repository's checker | Rename the key in section 3 (one constant), or add a second accepted key |
| 2 | Does this milestone add a `[check]` table to this repository's `unlit.toml`? | No: it changes how `unlit` builds itself and needs question 1 first. The README shows the table | One line of `unlit.toml`, by hand |
| 3 | A fixer changed a protected path: escalate at once, or send it back to put the path right? | Escalate at once | `Retry` or an `on_fail` on `fix`, with the same gate |
| 4 | The cap: default and range of `check.max_fixes` | 2, from 1 to 5 | The setting's rule |
| 5 | Is there a `--check` flag on `run` or `resume`? | No, the profile only | A flag threaded as `--verify` is |
| 6 | Exit 0 with findings | Findings: the document decides | One row of section 3 |
| 7 | A fix left uncommitted | The gate escalates; the engine commits nothing for an agent | A committing step |
| 8 | Is fixed code reviewed again (`fix` back through `review`)? | No: the cap and the suite after the loop are the roadmap's stated step | Declare `recheck` before `review`, or loop to `implement` |
| 9 | Does the fixer see the card? | No: the findings, the commands, the protected list, the suite | An input of `fix` |
| 10 | The fixer's model | `opus`, as the resolver's | `policy.toml` |
| 11 | Patterns in `check.protected` | None: a file or a folder | The rule in `protected_paths.py` |
| 12 | After Integrate: check before or after the final verification, and is the check walked or called? | Called, before; the fixer is walked only when there are findings; the suite runs once, after | Section 8 |
| 13 | A per-phase time limit for `fix` in the profile | Not offered (section 11, point 5) | Add `fix` to the profile's phase list |
| 14 | More than eight checker commands would outlast a step's turn | Not refused; `verify` has the same limit | A rule on `check.commands` |
| 15 | A checker that writes files into the tree makes `fix_committed_gate` fail | Documented: a checker writes nothing the repository does not ignore | Compare the status before and after the fix |
| 16 | Is a run recorded before this milestone checked when it is resumed? | No: its row has no `check` | Nothing |

## 13. Out of scope

- Phase 07, 08 and 09; any move out of `bootstrap/`.
- The change to `xarch` (question 1) and this repository's `[check]` table (question 2).
- A report mode (item 6.4), a checker that only warns, a finding's severity.
- A `--check` flag, a check at `unlit check` time, a check of the resolver's walks.
- `docs/roadmap.html`: items 6.1 to 6.3 and decision Q1 are updated by the session that shepherds the milestone.

## 14. The cut

Three stories, thirteen cards; the plan and the script carry each card's files and tests.

```
M06 checker loop
  S1 The loop in the workflow                              (no blocker)
    06.1.1 workflow: the findings document
    06.1.2 workflow: a step loops back to an agent phase
    06.1.3 workflow: the check service and the protected paths
    06.1.4 workflow: the fixer role and its inputs
    06.1.5 workflow: the checked task and the repair workflow
    06.1.6 workflow: a walk carries its checker
  S2 The profile and the run's settings                    (no blocker)
    06.2.1 profile: the check table
    06.2.2 runs: the checker settings a run starts with
    06.2.3 runs: a run records its checker settings
  S3 Runs drive the checker                                (blocked by S1 and S2)
    06.3.1 runs: a subtask's walk is checked
    06.3.2 runs: the check after Integrate
    06.3.3 acceptance: the loop through the real wiring
    06.3.4 docs: the checker loop
```

S1 touches only `workflow` (and `app.py`'s `_workflow`, in its last card); S2 touches `profile`, `runs` and the `run`
command; they share no file. S3 starts from the merge of their tips. Every story's subtasks are one chain, in the
order shown. The cards are made by `docs/superpowers/plans/m06-cards.sh`, **not run** by the session that wrote it
(checked with `bash -n` and against a stand-in command that only logs: seventeen `add`, twelve `block`, no real board
touched). The branch prefix is `m06`.
