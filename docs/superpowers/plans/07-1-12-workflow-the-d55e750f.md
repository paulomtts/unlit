# 07.1.12 workflow: the engine notes, a step's role and its time limit — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** What a repository writes on an agent step (its prompt, instructions, model, time limit, `blocks`, and the
engine notes `compose_flow` names) reaches the brief, the launcher and the walk.

**Architecture:** Two new pure rules in `application/logic/`: `engine_notes.py` (the fixed table of notes and the
`## Engine notes` section) and `phase_role.py` (`base_role` names the bundle a phase runs on, `phase_role` lays
the step over it; both take values, the runner loads between them, since the guard `no-callbacks` keeps callables
out of `logic/`). `compose_brief` gains two parts,
`timeout_for` a `declared` limit, and `compose_flow` a pass that names the notes of every step with a repository's
prompt and gives such a step after `docs_commit` the input `plan_hash`. The services (`AgentRunnerService`,
`WalkService`, `DeclaredWorkflowsService`) and the adapter `workflow_compiler.py` wire them in; an agent phase with
`blocks = False` warns instead of escalating. With no declaration nothing changes: every existing brief, timeout and
digest is today's.

**Tech Stack:** Python 3.13, pydantic (frozen `RoleBundle`/`Policy`), pygents (the walk), pytest, ruff, xarch.

**Spec:** `docs/superpowers/specs/07-1-12-workflow-the-d55e750f.md` (prepended verbatim below).

## Global Constraints

- `export TMPDIR=/home/mtts/.cache/ur-tmp` before any `pytest` run.
- Gates, every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`; all three green at the
  end of each task.
- No `#` comments in `unlit/` or `tests/` (the `xarch` guard `no-comments`); tool directives (`# noqa`) stay.
- Docstrings state the contract only (what a caller can rely on), not history, implementation or a comparison with `am`.
- No file under `unlit/modules/workflow/adapters/bundles/`, `unlit/bootstrap/`, `tests/scenario/` changes;
  `docs/project/engine-deviations.md` does not change.
- No declaration, no difference: every digest, every brief byte for byte, every timeout of a phase with no `limit` is
  today's. No existing test of `compose_brief`, the runner or the compiler changes.
- The only existing tests that change are the `compose_flow` rows listed in spec §6.4 (each to a stricter value) and the
  `test_timeout_for` table of spec §6.5 (a `declared` column, `None` on every existing row). Any other red existing
  test means something is wrong: stop and say so.
- Pure rules live in `unlit/modules/workflow/application/logic/`, unit-tested in
  `tests/modules/workflow/application/logic/`; services are tested through `tests/fakes/`.
- `RoleBundle` and `Policy` are frozen pydantic models: change them only with `model_copy(update=...)`.
- No test asserts on the wall clock.
- Run `uv run xarch where <path>` before creating each new file (done for `engine_notes.py` and `phase_role.py`: both
  are `application/logic/`, unit tier, mirroring test file).
- Every commit ends with the trailer `Plan-Hash: <hash>` on its own last line, `<hash>` being the value of the
  implement brief's `## plan_hash` section (the commit commands below read it from `$PLAN_HASH`; set
  `PLAN_HASH=<that value>` once in your shell).
- The card's last commit has the subject `workflow: the engine notes, a step's role and its time limit` and a body
  naming the spec §3 differences and the turned tests of spec §6.4.

## Review Focus

1. **`plan_hash` and `feedback` on one step.** A built-in step with a repository's prompt after `docs_commit`, written
   `inputs` without `plan_hash`, that an `on_fail` names: its inputs end `..., "plan_hash", "feedback"` (the notes pass
   runs before `_give_feedback`), never `feedback` before `plan_hash`, never either twice. Test in Task 5
   (`test_plan_hash_comes_before_the_feedback_an_on_fail_adds`).
2. **An advisory step and the signals that are not its failure.** A `blocks = false` agent phase whose runner raises
   `JournalBusy` must propagate it, and one whose limit wait is interrupted must run the same turn again; neither may
   become an "advisory step ... failed" warning. Tests in Task 9
   (`test_an_advisory_agent_phase_lets_a_busy_journal_through`,
   `test_an_advisory_agent_phase_runs_again_after_an_interrupted_limit_wait`).
3. **A model for a harness the role's policy has no entry for.** `phase_role` with `model` and a default harness the
   base policy lacks adds that harness's entry and keeps every other one (a run whose default harness is not in the
   bundle's policy must still dispatch on the step's model). Test in Task 3
   (`test_a_model_for_a_harness_the_policy_lacks_is_added`).
4. **A `harness_map` entry still beats a step's `model`.** An operator who mapped the role name to a harness and model
   keeps that assignment even when the step writes a `model` (spec §3, `resolve_target` unchanged). Test in Task 6
   (the second row of `test_an_own_step_with_a_model_is_dispatched_on_it`).
5. **`check` and a role that is half prompt.** A role that is no bundle and has one phase with a prompt and one
   without is still loaded and still refused; a bundled role with a prompt is still loaded (its bundle is the base).
   Tests in Task 8 (the second row of `test_check_still_refuses_a_role_that_is_no_bundle_without_a_prompt`, and
   `test_check_loads_a_bundled_role_with_a_prompt`).

---

The spec, verbatim from here to "## File Structure":

**Card:** `d55e750f` (story S1 `0a652892`). Sits after 07.1.11, before 07.1.7 (plan, "Dependencies", lines 675-676).

**Parent spec** (the revised design, called **the spec** below):
`git show 2820681f:docs/superpowers/specs/2026-12-08-phase-07-revised-design.md`. **Parent plan**:
`git show 2820681f:docs/superpowers/plans/2026-12-08-phase-07-revised.md`, card 07.1.12 (plan lines 334-379).
(The local branch `docs/repository-roles-spec` points at the same files.)

Paths below are under `unlit/modules/workflow/` unless they start with `tests/` or `docs/`.

## 1. Goal

07.1.9 gave `AgentPhase` the fields `prompt`, `instructions`, `model`, `limit`, `blocks` and `notes`, and 07.1.11 made
`compose_flow` set the `no_…` notes, but nothing reads them yet: a repository's prompt, its instructions, its model,
its time limit and every note reach no brief and no launcher, and an advisory step that fails still escalates the card.
This card makes them act:

1. **The engine notes.** A brief can carry one section, `## Engine notes`, whose paragraphs come from a fixed table of
   named notes. `compose_flow` names the notes a step with a repository's prompt gets (spec §6), and gives such a step
   placed after `docs_commit` the input `plan_hash`.
2. **The brief.** `compose_brief` takes the repository's `instructions` (a part after the methodology) and the notes
   (a part before the result contract).
3. **The role.** A repository's prompt replaces the role's `system.md` and methodology; `model` is the model on the run's
   default harness; an own step runs on the built-in reviewer's bundle under its own name.
4. **The time limit.** A step's `limit` is its launcher timeout, below the per-phase flag or profile key and above the
   run's default.
5. **Advisory steps.** An agent phase with `blocks = false` that fails warns and lets the walk go on.
6. **The check.** `DeclaredWorkflowsService.check` does not ask a role that is not a bundle to load when its phase has
   a prompt.

Nothing builds a `task` from a flow yet (07.1.7 does), so on every path a run can take today, nothing changes.

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| A prompt replaces the role's `system.md` and its methodology sections; `instructions` keeps both and adds one section after them, `## Instructions of this repository` | spec §5 point 8, lines 192-193 |
| `model` is the model on the run's default harness; an own step with none runs on the built-in reviewer's | spec §5 point 9, line 194 |
| The time-limit order: the per-phase flag or profile key, then the step's `timeout_minutes` (`AgentPhase.limit`), then the run's default, then 1800 s | spec §5 point 10, lines 195-198 |
| `## Engine notes` after the rendered inputs and before the result contract, opening with the lead sentence; a built-in step in the built-in flow gets none, its brief byte for byte | spec §6, lines 206-210 |
| The table of notes, their conditions and what each says | spec §6, lines 212-222 |
| `plan_hash` is the engine's: a step with the repository's prompt after `docs_commit` always has the input | spec §6, lines 224-225 |
| A repository cannot switch a note off | spec §6, line 226 |
| `blocks = false`: a failure (bad answer, harness error) is a warning and the card goes on | spec §4, lines 151-154; plan Review Focus 6, lines 71-73 |
| File names, signatures, test names and the commit message | plan card 07.1.12, lines 334-379 |
| No declaration, no difference: digests, every brief byte for byte, no file under `adapters/bundles/` changes, no existing test of `compose_brief`, the runner or the compiler changes | spec §11, lines 375-379; plan Global Constraints, lines 40-55 |
| Pure rules in `application/logic/`, unit-tested in the mirroring folder; services tested through `tests/fakes/` | spec §13, lines 418-421; `AGENTS.md` |
| No `#` comments; docstrings state the contract only; `tests/scenario/` frozen; three gates green | `CLAUDE.md`; plan Global Constraints |

## 3. Where the card and the code differ (the code wins)

- **The `answer_critic` note** covers both `validate_spec` and `validate_plan`: both answer `CriticResult`
  (`domain/results.py:39-44`) and are judged by `critic_blockers_gate` (`application/logic/gates.py:315-326`).
- **The `no_…` notes** (`no_explore`, `no_spec`, `no_plan`, `no_plan_hash`) are set by `compose_flow` since 07.1.11
  through `flow_rules.ABSENT_NOTES` (`application/logic/flow_rules.py:17-19`), so `NOTES` holds a text for each of
  them too: `NOTES` has seventeen entries.
- **`answer_explore` and the gates.** No later step runs `verification.full_suite`: the `verify` step runs the run's own
  commands, then the explore answer's `typecheck` and `lint` (`application/services/verify.py`,
  `application/logic/command_plan.py:68-98`). `exploration_output_gate` compares `full_suite` only with a
  `provided_verification` that every run binds as `None` (`modules/runs/application/logic/gate_context.py`), not with
  the brief's `## verification` section, so the note claims neither.
- **The review's `plan_hash`** is only warned on (`plan_hash_gate` never blocks, `application/logic/gates.py`), and
  `review_facts_tagged` says so.
- **`EngineError`** is `domain/errors.py`'s `EngineError(reason, *, phase=None, ...)`.
- **`RoleBundle` and `Policy`** (`domain/roles.py`) are frozen pydantic models: a laid-over bundle is a
  `model_copy(update=...)`, never a mutation.
- **`phase_role` takes values, not a loader.** The card's `phase_role(phase, load, bundles, default_harness)` calls
  its parameter `load`, which the guard `no-callbacks` (`architecture/unlit/unlit.yaml`: `no-callbacks: {parts:
  [domain, logic]}`) refuses in `logic/` (`xarch check --strict`: "phase_role calls its parameter load"), and a guard
  is never loosened. So the rule is split in two pure functions (§4.3): `base_role(phase, bundles) -> str` names the
  bundle to load, and `phase_role(phase, base, default_harness) -> RoleBundle` lays the step over it; the runner does
  the one load between them (§4.6). The card's "load is called once" becomes a test of `base_role`'s answer and of
  the runner.
- **`resolve_target`** (`application/logic/dispatch.py:22-56`) still lets a `harness_map` entry for the role's name win
  over the policy model; a `model` written on a step is the policy model of the default harness, so an explicit
  `harness_map` entry for that role name still wins. This is not changed.
- **Existing `compose_flow` tests turn.** The card says no existing test of `compose_brief`, the runner or the compiler
  changes, and names no pin that turns; but it requires `compose_flow` to set notes and `plan_hash` on every step with a
  repository's prompt, and four tests of `tests/modules/workflow/application/logic/test_compose_flow.py` (written by
  07.1.6 and 07.1.11, before this behaviour existed) compare such tables for equality. They turn exactly as §6.4 says,
  each to a stricter expected value; no assertion is removed or loosened. Any other red test means something is wrong:
  stop and say so.

These go in the commit message and the report.

## 4. Observable behavior

### 4.1 `application/logic/engine_notes.py` (new, pure)

```python
NOTES_HEADING = "## Engine notes"
NOTES_LEAD = "The engine that runs you adds these. Where they differ from the instructions above, these win."
NOTES: Mapping[str, str]
def engine_notes(notes: Sequence[str]) -> str | None
```

- `engine_notes(())` is `None`.
- Otherwise it returns `NOTES_HEADING + "\n\n" + NOTES_LEAD + "\n\n" + "\n".join("- " + NOTES[name] for name in notes)`:
  the notes in the order given, one bullet each, no trailing newline.
- A name that is not a key of `NOTES` raises `EngineError` with the reason
  `f"names no engine note: {name!r}; the notes are: {', '.join(NOTES)}"` (the first unknown name, in the given order),
  `phase` left `None`. Nothing is returned for a sequence that holds one unknown name among known ones.
- It reads no file, clock or environment.

`NOTES` holds exactly these seventeen keys, in this order, each paragraph one line with no newline (the texts are the
contract; the test pins them by `engine_notes`'s output):

| Key | Paragraph |
|---|---|
| `one_shot` | ``You run headless and one-shot: the process exits the moment your turn ends. Run every command to completion in the foreground, however long it takes; if a command outlasts your shell tool's default timeout, raise the timeout rather than backgrounding it. Never background a command and end your turn to wait for a notification: none ever comes, the process dies without writing the result file, and the step is lost.`` |
| `no_commit` | ``Never run `git commit`. A later step of this flow commits the documents.`` |
| `writes_spec` | ``Write the spec to exactly the path in this brief's `## spec_path` section.`` |
| `writes_plan` | ``Write the plan to exactly the path in this brief's `## plan_path` section.`` |
| `trailer` | ``End every commit message you write with the trailer `Plan-Hash: <hash>` on its own last line, where `<hash>` is the value of this brief's `## plan_hash` section, exactly as written there. Never compute the hash yourself, and never leave a commit without the trailer.`` |
| `answer_explore` | ``Your answer: `refused` and `reason` say whether you declined the card and why, and no gate reads them; `summary` is your findings, and the gate stops the step when it is shorter than 60 characters or a placeholder; `verification.full_suite` is the list of commands that make up this repository's suite: the gate stops the step when it is not a list or a command in it is shorter than 3 characters; `verification.typecheck` is the type-check command ("" with none) and `verification.lint` the list of lint commands (empty with none): no gate reads them, and a flow that verifies runs them after its suite, so give only commands exactly as you would type them.`` |
| `answer_spec` | ``Your answer: `path` is the path you wrote the spec to and `note` a remark or null; no gate reads either.`` |
| `answer_plan` | ``Your answer: `path` is the path you wrote the plan to, `self_reviewed` whether you checked the plan against the spec, and `note` a remark or null; no gate reads any of them.`` |
| `answer_critic` | ``Your answer: `blockers` is true when the document has a problem that must be fixed before the work goes on, and the gate then stops the step with `reason` as what must change (with no `reason`, "spec has unresolvable blockers"); `summary` is your review, and no gate reads it.`` |
| `answer_implement` | ``Your answer: `blocked` is true only when you could not finish the work, and the gate then stops the card with `blocked_reason` as the reason; `resumed` says whether you continued an earlier attempt's commits, `plan_hash` is the hash your commit trailers carry ("" with none) and `report` what you did, and no gate reads these three.`` |
| `review_facts_tagged` | ``Commit every change you make. Then, once you have finished committing, run exactly these three commands and report their output verbatim: `git status --porcelain`, `git rev-list --count <base>..HEAD` and `PLAN_HASH=<hash>; git log <base>..HEAD --format=%B \| grep -c "^Plan-Hash: $PLAN_HASH"`, where `<base>` is the value of this brief's `## base_branch` section and `<hash>` the value of its `## plan_hash` section. Report the first as `porcelain`, the second as `commit_count`, the third as `tagged_count`, and the value of `## plan_hash` as `plan_hash`. The engine stops the card on a tree that is not clean, on no commits, on fewer tagged commits than commits, and warns on a `plan_hash` that is not the one it recorded.`` |
| `review_facts` | ``Commit every change you make. Then, once you have finished committing, run exactly these two commands and report their output verbatim: `git status --porcelain` and `git rev-list --count <base>..HEAD`, where `<base>` is the value of this brief's `## base_branch` section. Report the first as `porcelain` and the second as `commit_count`; give `tagged_count` 0 and `plan_hash` "": this flow commits no documents, so there is no trailer to count. The engine stops the card on a tree that is not clean and on no commits.`` |
| `fix_rules` | ``Change no path that this brief's `## protected` section lists. Commit your work, and leave the worktree clean: nothing uncommitted and nothing untracked.`` |
| `no_explore` | ``This flow has no explore step, so this brief has no `## explore` section: work from the sections it has.`` |
| `no_spec` | ``This flow has no spec, so this brief has no `## spec_path` section: work from the card and the sections this brief has.`` |
| `no_plan` | ``This flow has no plan, so this brief has no `## plan_path` section: work from the sections it has. A `## plan_hash` section this brief has is the hash of the spec; use it as you would a plan's.`` |
| `no_plan_hash` | ``This flow commits no documents, so this brief has no `## plan_hash` section: add no `Plan-Hash` trailer, and give "" and 0 wherever an answer asks for a plan hash or a count of tagged commits.`` |

(The `\|` in `review_facts_tagged` is a Markdown escape of this table; the paragraph holds a plain `|`.) `one_shot` and
the two `review_facts` paragraphs take their wording from `adapters/bundles/coder/system.md:14-19` and
`adapters/bundles/reviewer/system.md:46-54`, which are read, never changed.

### 4.2 `compose_brief` (`application/logic/brief.py`)

New signature, the existing keyword arguments unchanged:

```python
def compose_brief(role, rendered, *, result_path=None, result_model=None, feedback=None,
                  instructions: str | None = None, notes: str | None = None) -> str
```

- New constant `INSTRUCTIONS_HEADING = "## Instructions of this repository"`.
- The parts, in order: the role's system text (left out when only newlines), `PROCESS_SAFETY_BLOCK`, one part per
  methodology file, **then** `INSTRUCTIONS_HEADING + "\n" + instructions.strip("\n")` when `instructions` is not `None`
  and not blank (`.strip()` empty), `rendered.text`, **then** `notes` when it is not `None` and not blank, the result
  contract, the feedback. Joined as today (`"\n\n"`, each part stripped of newlines, one final newline).
- With both `None` (or blank) the output is byte for byte today's. The module docstring and `compose_brief`'s docstring
  name the two new parts.

### 4.3 `base_role` and `phase_role` (`application/logic/phase_role.py`, new, pure)

Both take values and call no parameter: the guard `no-callbacks` (`architecture/unlit/unlit.yaml`, parts
`[domain, logic]`) forbids a `logic/` function that calls a callable it is given, so the service does the loading.

```python
BASE_ROLE = "reviewer"

def base_role(phase: AgentPhase, bundles: Collection[str]) -> str
def phase_role(phase: AgentPhase, base: RoleBundle, default_harness: str) -> RoleBundle
```

- `base_role`: `phase.role` when `phase.role in bundles` or the phase has neither `prompt` nor `model`; else
  `BASE_ROLE`. (A role that is no bundle and has neither is still its own name, so loading it still refuses, as today.)
- `phase_role`, `phase.prompt is None and phase.model is None`: returns `base` itself (the same object).
- Otherwise it returns `base` copied with `name=phase.role` and:
  - with `phase.prompt`: `system` is `phase.prompt` and `methodology` is empty;
  - with `phase.model`: `policy.default_model[default_harness]` is `phase.model`; every other entry of
    `default_model`, and every other field of the policy, is the base's.
- Every field not named above is the base's.

### 4.4 `compose_flow` (`application/logic/compose_flow.py`)

After the tables are built and fitted and **before** `_give_feedback` and `_carry_verification`, one pass over the
agent tables (those with `role`) that have a `prompt` key (a repository's prompt: an own agent step, or a built-in or
`fix` table whose flow table wrote `prompt`). Command steps and tables without `prompt` are untouched. For each such
table named `name`, at index `i` of the composed `names`:

- `notes` is set to a new list holding, in this order, each name whose condition holds:

  | Note | Condition |
  |---|---|
  | `one_shot` | always |
  | `no_commit` | `docs_commit` is in `names` after `i` |
  | `writes_spec` | `name == "spec"` |
  | `writes_plan` | `name == "plan"` |
  | `trailer` | `docs_commit` is in `names` before `i` |
  | `answer_explore`, `answer_spec`, `answer_plan`, `answer_implement` | `name` is `explore`, `spec`, `plan`, `implement` |
  | `answer_critic` | `name` is `validate_spec` or `validate_plan` |
  | `review_facts_tagged` | `name == "review"` and `docs_commit` is in `names` before `i` |
  | `review_facts` | `name == "review"` and `docs_commit` is not in `names` |
  | `fix_rules` | `name == "fix"` |

  (`_fit` already gives such a table no `no_…` note, so nothing else sets its `notes`.) A `review` placed before
  `docs_commit` gets `no_commit` and neither facts note: the spec's table gives it none, and its gates are 07.1.11's.
- When `docs_commit` is in `names` before `i` and the table's `inputs` lack `plan_hash`, `plan_hash` is appended to
  them, written inputs included. `_give_feedback` then runs as today, so a `feedback` it adds comes after.

Every other table, and every table of a flow with no repository prompt, is what 07.1.11 makes it: an empty flow still
gives the bundled tables (`test_an_empty_flow_is_the_bundled_tables`). The docstring's sentence "Written `inputs` are
kept as written" gains "except that a step with a repository's prompt after `docs_commit` always reads `plan_hash`",
and a sentence states the notes rule.

Examples (the full flow, `checks = ()`): an own step `security` after `implement` gets `["one_shot", "trailer"]` and
inputs `[card, parent_story, branch, base_branch, spec_path, plan_path, feedback, plan_hash]`; `spec` with a prompt gets
`["one_shot", "no_commit", "writes_spec", "answer_spec"]`; `review` with a prompt gets
`["one_shot", "trailer", "review_facts_tagged"]`; in the quick flow (`remove = QUICK`) `implement` with a prompt gets
`["one_shot", "answer_implement"]` and `review` with a prompt `["one_shot", "review_facts"]`; with `CHECK_PHASES`, `fix`
with a prompt gets `["one_shot", "trailer", "fix_rules"]` and reads `plan_hash` too.

### 4.5 `timeout_for` (`application/logic/dispatch.py`)

`timeout_for(phase_name, overrides, run_default, declared: float | None = None) -> float`: `overrides[phase_name]`
when present, else `declared` when not `None`, else `run_default` when not `None`, else `DEFAULT_TIMEOUT` (1800.0).
No bound is checked. With `declared` left out, every result is today's.

### 4.6 `AgentRunnerService` (`application/services/agent_runner.py`)

- `run()`: the launcher's `harnesses()` is asked first, then the role is
  `phase_role(phase, self._roles.load(base_role(phase, self._roles.names())), names.default)`, then `resolve_target`
  as today with that role. `load` is called exactly once per `run()`. A load error (the phase's own role, or
  `reviewer` for an own step) still propagates unchanged before anything is recorded.
- `_attempt()`: `compose_brief(..., instructions=phase.instructions, notes=engine_notes(phase.notes))` and
  `timeout_for(phase.name, harness_timeouts, harness_timeout, declared=None if phase.limit is None else
  phase.limit.total_seconds())`.
- An unknown note name raises `EngineError` from the attempt like any other exception after `started` (recorded
  `failed` with `"EngineError: ..."`, propagated). `read_phase` does not refuse unknown note names, so this is the
  first place one is caught; compose_flow never writes one.
- `adopt()` is unchanged. `run()`'s docstring names the role rule, the brief's two parts and the limit.
- For a phase with no prompt, instructions, model, limit or notes, the brief, target and timeout are today's.

### 4.7 The walk's `launcher_timeout` (`application/services/walk_service.py`)

`launcher_timeout(name)` is `timeout_for(name, overrides=cmd.agents.harness_timeouts,
run_default=cmd.agents.harness_timeout, declared=<seconds of workflow.phase(name).limit>)`, `declared` being `None`
when that phase is not an `AgentPhase` or its `limit` is `None`. A turn of a phase with a `limit` therefore gets that
limit plus the margin; a run's `harness_timeouts` entry for the phase still wins. `turn_allowance` is unchanged.

### 4.8 Advisory agent phases (`adapters/workflow_compiler.py`, `agent_phase`)

For a phase whose `blocks` is `False`, from the render (`_against_cut_ref` and `deps.render`) through the run or
adoption:

- `JournalBusy` propagates and `LimitWaitInterrupted` queues the same turn again, as today; a `BaseException` that is
  not an `Exception` (`WalkCancelled`) propagates, as today.
- Any `AgentPhaseFailed` appends `f"advisory step '{phase}' failed: {failure.detail}"` to `deps.warnings`; any other
  `Exception` appends `f"advisory step '{phase}' failed: {type(error).__name__}: {error}"`. No result is pooled, no
  loop back is taken, and the next turn, `compiled.after(phase, 0 if phase in fresh_loop_after else loop,
  deps.turn_allowance)`, is queued when not `None`.
- A missing runner or renderer is still an `EngineError` raised (a wiring fault, not the step's).

For a phase with `blocks = True` (every built-in phase) the behaviour is byte for byte today's. The function's
docstring names the advisory rule.

### 4.9 `DeclaredWorkflowsService.check` (`application/services/declared_workflows_service.py`)

Each distinct role of the agent phases is loaded once, in declared order, as today, except that a role that is not in
`self._roles.names()` and whose phases all have a `prompt` is not loaded (it runs on the reviewer's bundle). A role not
in `names()` with a phase that has no prompt is still loaded, and its `RoleBundleError` still refuses. The docstring
says so. `names()` is asked at most once per call.

## 5. Out of scope

- Building the run's `task` from a flow, the run's flow, `--workflow`, `workflow show`: cards 07.1.7, 07.1.8, 07.3.6,
  07.3.7.
- Reading prompt files, protecting prompt paths from the fixer (spec §5 points 1-7): 07.2.4, 07.2.5 and the walk cards.
- The done comment's advice line (spec §4): 07.3.8. An advisory command step's warning is `best_effort`'s, already
  there.
- Measuring the review's git facts in a gate (spec §6, line 227; question 4).
- Refusing an unknown note name in `read_phase`; a `harness.timeouts` name for an own step; a model per harness; tool
  lists (spec §14).
- Any file under `adapters/bundles/`, `bootstrap/`, `tests/scenario/`; `docs/project/engine-deviations.md` (its
  sections are 07.3.5's).

- **Noted for 07.1.7, not solved here:** a `fix` with the repository's prompt reads `plan_hash`, which the `repair`
  workflow (`fix` and `recheck`, no `docs_commit`) cannot render, and its `trailer` note names that section. 07.1.7
  builds `repair` from the composed tables and has to take both out there (or seed `docs_commit`).

## 6. Tests

Tests first: each new test is written, run red for the stated reason, then made green.
`export TMPDIR=/home/mtts/.cache/ur-tmp` before any run.

### 6.1 Unit, `tests/modules/workflow/application/logic/test_engine_notes.py` (new)

Pure function, so the unit tier in the mirroring folder.

- `test_engine_notes` (parametrized): `()` → `None`; `("one_shot",)` → the heading, blank line, lead, blank line,
  `- ` + the `one_shot` paragraph exactly as §4.1; `("no_plan", "no_spec")` → two bullets in that order;
  `("one_shot", "nonsense")` → `EngineError` whose reason is the §4.1 message for `'nonsense'`.
- `test_every_note_compose_flow_can_set_has_a_text`: every value of `ABSENT_NOTES` and every name of the §4.4 table is
  a key of `NOTES`, and `NOTES` has no other key; every paragraph is non-blank and holds no newline.
- `test_the_notes_quote_the_bundles_where_they_must` (one assertion each): `review_facts_tagged` holds the three
  commands of `reviewer/system.md:51-53` exactly, `review_facts` the first two; both hold "the value of this brief's
  `## base_branch` section"; `review_facts_tagged` holds "the value of its `## plan_hash` section".

### 6.2 Unit, `tests/modules/workflow/application/logic/test_brief.py` (new tests only)

- `test_a_brief_with_no_instructions_and_no_notes_is_unchanged` (parametrized: both `None`, both `""`, both `"\n  \n"`):
  the output equals the call without the two arguments.
- `test_the_instructions_follow_the_methodology_and_the_notes_precede_the_contract`: with a methodology file, a result
  contract and feedback, the parts appear in the order system, process safety, methodology,
  `## Instructions of this repository\n<text>`, rendered text, the notes text, `## Result contract`, feedback, each
  separated by one blank line (assert on the whole string).

### 6.3 Unit, `tests/modules/workflow/application/logic/test_phase_role.py` (new)

Both functions take values only; no test passes a callable.

- `test_base_role` with five `pytest.param` ids: "a bundle with neither is itself"; "a bundle with a prompt is itself";
  "no bundle with neither is still itself" (so its load refuses); "no bundle with a prompt is the reviewer"; "no bundle
  with a model is the reviewer".
- `test_phase_role` with four `pytest.param` ids: "neither prompt nor model is the base itself" (identity);
  "a prompt replaces system and methodology" (bundled role; policy and name kept); "a model is the default
  harness's" (bundled role; `default_model` of another harness kept; system and methodology kept); "a role that is no
  bundle is the reviewer's under its own name" (prompt and model; base is the reviewer).
- `test_an_own_step_with_no_model_runs_on_the_reviewers`: an own step (role not in `bundles`) with a prompt and no
  model has `base_role` `"reviewer"`, and `phase_role` on the reviewer's bundle gets the reviewer's `policy` unchanged
  and `name` equal to its role.
- `test_a_model_for_a_harness_the_policy_lacks_is_added`: the default harness's entry is added, every other kept.

### 6.4 Unit, `tests/modules/workflow/application/logic/test_compose_flow.py`

New:

- `test_the_notes_of_an_own_prompt`, one `pytest.param` id per row of the spec's table: `one_shot` (own step, no
  documents), `no_commit` (own step before `docs_commit`), `writes_spec`, `writes_plan`, `trailer` (own step after
  `docs_commit`), `answer_explore`, `answer_spec`, `answer_plan`, `answer_critic` (both validators), `answer_implement`,
  `review_facts_tagged`, `review_facts` (quick flow), `fix_rules` (with `CHECK_PHASES`), and "a review before
  docs_commit" (`steps = ("implement", "review", "spec")`: `["one_shot", "no_commit"]`). Each asserts the table's whole
  `notes` list.
- `test_an_own_prompt_after_docs_commit_always_reads_plan_hash`: written inputs `["branch"]` on an own step after
  `implement` become `["branch", "plan_hash"]`; on an own step before `docs_commit` they stay `["branch"]`; a
  `review` with a prompt and written inputs `["branch", "plan_hash"]` is not given a second one.
- `test_a_built_in_prompt_in_the_built_in_flow_gets_no_note`: with and without `CHECK_PHASES`, a flow whose tables only
  write `instructions`, `model`, `timeout_minutes` on every agent step gives no table a `notes` key.

The existing tests that turn (each to a stricter value; nothing removed):

| Test | Row | New expected value |
|---|---|---|
| `test_an_own_agent_step_becomes_a_phase_table` | "blocking, after spec and plan" | `notes: ["one_shot", "trailer"]`, inputs `EVERY_INPUT + ["plan_hash"]` |
| same | "blocking, with no spec and no plan" | `notes: ["one_shot"]`, inputs unchanged |
| same | "blocking, after plan and before spec" | `notes: ["one_shot", "no_commit"]`, inputs unchanged |
| same | "advisory" | `notes: ["one_shot", "trailer"]`, inputs `EVERY_INPUT + ["plan_hash"]` |
| same | "every optional key written" | `notes: ["one_shot", "trailer"]`, inputs `["branch", "base_branch", "plan_hash"]` |
| `test_a_built_in_table_is_laid_over_its_bundled_one` | "spec with its own prompt" | `notes: ["one_shot", "no_commit", "writes_spec", "answer_spec"]` |
| `test_a_step_with_its_own_prompt_is_adapted_and_not_told` | (single) | `notes: ["one_shot", "answer_implement"]`: still told no `no_…` note |
| `test_written_inputs_are_kept_as_written` | all | gains a `notes` column, the assertion `"notes" not in table` becoming `table.get("notes") == notes`: `None` for the three rows without a prompt, `["one_shot", "trailer"]` for "an earlier step's answer", whose inputs become `["implement", "spec_path", "plan_hash"]` |

### 6.5 Unit, `tests/modules/workflow/application/logic/test_dispatch.py`

`test_timeout_for` gains a `declared` column (`None` on every existing row, so they assert today's values) and rows:
"an override beats the declared limit" (`{"implement": 120.0}`, declared 3600.0 → 120.0); "the declared limit beats the
run default" (declared 3600.0, run 600.0 → 3600.0); "the declared limit beats 1800" (declared 60.0, run `None` → 60.0);
"another phase's override does not beat it" (`{"explore": 5.0}`, declared 90.0 → 90.0).

### 6.6 Integration, `tests/modules/workflow/application/services/test_agent_runner.py` (new tests only)

Services through `tests/fakes/`; a new rig parameter or helper gives `FakeRoleFiles` a `reviewer` bundle, without
changing `a_rig`'s existing callers.

- `test_an_own_prompt_is_the_briefs_first_part_and_its_notes_follow`: an `AgentPhase` with role `security` (no bundle),
  `prompt`, `instructions` and `notes=("one_shot", "trailer")` writes a prompt file that starts with the prompt text,
  holds no methodology heading of the reviewer, holds `## Instructions of this repository`, and holds
  `engine_notes(...)` between the rendered text and `## Result contract`; the dispatch's model is the reviewer's for
  the default harness.
- `test_an_own_step_with_a_model_is_dispatched_on_it` : with `model="claude-opus-5-5"` the dispatch's model is that one.
- `test_a_steps_limit_is_its_launcher_timeout_unless_the_run_names_the_phase` (parametrized): `limit=timedelta(minutes=
  90)` gives timeout 5400.0; with settings `harness_timeouts={phase: 300.0}` it gives 300.0; with neither, the run
  default.
- `test_an_unknown_note_fails_the_phase`: `notes=("nonsense",)` records the phase `failed` and raises `EngineError`.
- `test_an_own_step_without_a_reviewer_bundle_records_nothing`: an own step with a prompt whose role files hold no
  `reviewer` raises the `RoleBundleError` for `reviewer`, records nothing and launches nothing.

### 6.7 Integration, `tests/modules/workflow/application/services/test_walk_service.py` (new test)

- `test_a_phase_limit_is_the_turns_launcher_timeout`: a walk of a workflow whose agent phase has `limit` gets that
  limit as its launcher timeout (observed through the turn's timeout or the fake engine's `WalkPlan.launcher_timeout`);
  a `harness_timeouts` entry for the phase wins; a phase with no limit gets today's value.

### 6.8 Integration, `tests/modules/workflow/application/services/test_declared_workflows_service.py` (new tests)

- `test_check_does_not_load_an_own_step_with_a_prompt`: a workflow with an agent phase `security` (role not a bundle,
  `prompt` set) passes `check`, and `security` was never asked of the role files.
- `test_check_still_refuses_a_role_that_is_no_bundle_without_a_prompt`: the same phase without a prompt is refused
  with the `RoleBundleError` as cause, as today.

### 6.9 Adapter, `tests/modules/workflow/adapters/test_workflow_compiler.py` (new test)

- `test_an_advisory_agent_phase_that_fails_queues_the_next_turn` (parametrized): with the `StubRunner` answering an
  `AgentPhaseFailed(…, detail="bad answer")`, a `RuntimeError("boom")`, and a render that raises: the walk reaches the
  next phase, `warnings` holds `advisory step 'security' failed: bad answer` (resp. `...: RuntimeError: boom`), and the
  pool holds no `security` result. A fourth case: the same phase with `blocks=True` still escalates (today's behaviour,
  pinned beside it).

No acceptance, scenario or CLI test: nothing reaches a run until 07.1.7 (spec §13, lines 418-428).

## 7. Files

| File | Change |
|---|---|
| `application/logic/engine_notes.py` | new |
| `application/logic/phase_role.py` | new |
| `application/logic/brief.py` | two keyword arguments, `INSTRUCTIONS_HEADING` |
| `application/logic/dispatch.py` | `timeout_for`'s `declared` |
| `application/logic/compose_flow.py` | the notes pass, `plan_hash`, docstring |
| `application/services/agent_runner.py` | `base_role`, the load, `phase_role`, brief, timeout, docstring |
| `application/services/walk_service.py` | `launcher_timeout` |
| `application/services/declared_workflows_service.py` | `check` |
| `adapters/workflow_compiler.py` | advisory agent phases |
| `tests/…` mirroring each, as §6 | new tests; the turns of §6.4 and the column of §6.5 |

Run `uv run xarch where <path>` before creating each new file.

## 8. Gates

`uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green. Commit message:
`workflow: the engine notes, a step's role and its time limit`, naming the §3 differences and the turned tests of §6.4.

## File Structure

| File | Responsibility | Task |
|---|---|---|
| `unlit/modules/workflow/application/logic/engine_notes.py` (new) | the seventeen notes, the `## Engine notes` section | 1 |
| `unlit/modules/workflow/application/logic/brief.py` | `instructions` and `notes` parts, `INSTRUCTIONS_HEADING` | 2 |
| `unlit/modules/workflow/application/logic/phase_role.py` (new) | the bundle a phase runs on | 3 |
| `unlit/modules/workflow/application/logic/dispatch.py` | `timeout_for(..., declared=None)` | 4 |
| `unlit/modules/workflow/application/logic/compose_flow.py` | the notes pass and `plan_hash` | 5 |
| `unlit/modules/workflow/application/services/agent_runner.py` | `phase_role`, brief parts, the step's limit | 6 |
| `unlit/modules/workflow/application/services/walk_service.py` | `launcher_timeout` reads a phase's `limit` | 7 |
| `unlit/modules/workflow/application/services/declared_workflows_service.py` | `check` skips an own step with a prompt | 8 |
| `unlit/modules/workflow/adapters/workflow_compiler.py` | advisory agent phases | 9 |
| `tests/modules/workflow/application/logic/test_engine_notes.py` (new) | unit | 1 |
| `tests/modules/workflow/application/logic/test_brief.py` | new tests | 2 |
| `tests/modules/workflow/application/logic/test_phase_role.py` (new) | unit | 3 |
| `tests/modules/workflow/application/logic/test_dispatch.py` | `declared` column and rows | 4 |
| `tests/modules/workflow/application/logic/test_compose_flow.py` | new tests; the turned rows | 5 |
| `tests/modules/workflow/application/services/test_agent_runner.py` | `a_rig(roles=...)`; new tests | 6 |
| `tests/modules/workflow/application/helpers.py` | `walk_parts(workflows=...)` | 7 |
| `tests/modules/workflow/application/services/test_walk_service.py` | new test | 7 |
| `tests/modules/workflow/application/services/declared_workflows.py` | `CountingRoleFiles.listed` | 8 |
| `tests/modules/workflow/application/services/test_declared_workflows_service.py` | new tests | 8 |
| `tests/modules/workflow/adapters/test_workflow_compiler.py` | new tests | 9 |

Tasks 1-5 are pure logic and independent of each other except that Task 1's test imports `flow_rules.ABSENT_NOTES`
(already there). Task 6 needs Tasks 1-4. Task 7 needs Task 4. Tasks 8 and 9 need nothing new.

---

### Task 1: The engine notes

**Files:**
- Create: `unlit/modules/workflow/application/logic/engine_notes.py`
- Test: `tests/modules/workflow/application/logic/test_engine_notes.py` (new)

**Interfaces:**
- Consumes: `EngineError(reason, *, phase=None, ...)` from `unlit/modules/workflow/domain/errors.py`;
  `ABSENT_NOTES` from `unlit/modules/workflow/application/logic/flow_rules.py` (test only).
- Produces: `NOTES_HEADING: str`, `NOTES_LEAD: str`, `NOTES: Mapping[str, str]` (seventeen keys, in spec §4.1 order),
  `engine_notes(notes: Sequence[str]) -> str | None`. Used by Task 6 (`agent_runner.py`) and Task 6's tests.

- [ ] **Step 1: Write the failing test**

Create `tests/modules/workflow/application/logic/test_engine_notes.py`:

```python
import pytest

from unlit.modules.workflow.application.logic.engine_notes import NOTES, NOTES_HEADING, NOTES_LEAD, engine_notes
from unlit.modules.workflow.application.logic.flow_rules import ABSENT_NOTES
from unlit.modules.workflow.domain.errors import EngineError

HEAD = ("## Engine notes\n\nThe engine that runs you adds these. Where they differ from the instructions above, these "
        "win.\n\n")
ONE_SHOT = ("You run headless and one-shot: the process exits the moment your turn ends. Run every command to completion "
            "in the foreground, however long it takes; if a command outlasts your shell tool's default timeout, raise the "
            "timeout rather than backgrounding it. Never background a command and end your turn to wait for a "
            "notification: none ever comes, the process dies without writing the result file, and the step is lost.")
NO_PLAN = ("This flow has no plan, so this brief has no `## plan_path` section: work from the sections it has. A "
           "`## plan_hash` section this brief has is the hash of the spec; use it as you would a plan's.")
NO_SPEC = ("This flow has no spec, so this brief has no `## spec_path` section: work from the card and the sections this "
           "brief has.")
EVERY = ("one_shot, no_commit, writes_spec, writes_plan, trailer, answer_explore, answer_spec, answer_plan, answer_critic, "
         "answer_implement, review_facts_tagged, review_facts, fix_rules, no_explore, no_spec, no_plan, no_plan_hash")
COMPOSED = {"one_shot", "no_commit", "writes_spec", "writes_plan", "trailer", "answer_explore", "answer_spec",
            "answer_plan", "answer_critic", "answer_implement", "review_facts_tagged", "review_facts", "fix_rules"}
STATUS = "`git status --porcelain`"
COUNT = "`git rev-list --count <base>..HEAD`"
TAGGED = '`PLAN_HASH=<hash>; git log <base>..HEAD --format=%B | grep -c "^Plan-Hash: $PLAN_HASH"`'
BASE = "the value of this brief's `## base_branch` section"


def outcome(notes):
    try:
        return engine_notes(notes)
    except EngineError as error:
        return ("raised", error.reason, error.phase)


@pytest.mark.parametrize("notes, then", [
    pytest.param((), None, id="no note is no section"),
    pytest.param(("one_shot",), HEAD + "- " + ONE_SHOT, id="one note is the heading, the lead and one bullet"),
    pytest.param(("no_plan", "no_spec"), HEAD + "- " + NO_PLAN + "\n- " + NO_SPEC, id="the notes in the order given"),
    pytest.param(("one_shot", "nonsense"), ("raised", "names no engine note: 'nonsense'; the notes are: " + EVERY, None),
                 id="an unknown name raises naming it and every note"),
])
def test_engine_notes(notes, then):
    assert outcome(notes) == then


def test_the_heading_and_the_lead_are_fixed():
    assert (NOTES_HEADING, NOTES_LEAD) == (
        "## Engine notes", "The engine that runs you adds these. Where they differ from the instructions above, these win.")


def test_every_note_compose_flow_can_set_has_a_text():
    assert set(NOTES) == set(ABSENT_NOTES.values()) | COMPOSED
    assert [name for name, text in NOTES.items() if not text.strip() or "\n" in text] == []


def test_the_notes_quote_the_bundles_where_they_must():
    tagged, plain = NOTES["review_facts_tagged"], NOTES["review_facts"]
    assert [command in tagged for command in (STATUS, COUNT, TAGGED)] == [True, True, True]
    assert [command in plain for command in (STATUS, COUNT, TAGGED)] == [True, True, False]
    assert (BASE in tagged, BASE in plain) == (True, True)
    assert "the value of its `## plan_hash` section" in tagged
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; uv run pytest tests/modules/workflow/application/logic/test_engine_notes.py -q`
Expected: collection ERROR, `ModuleNotFoundError: No module named 'unlit.modules.workflow.application.logic.engine_notes'`.

- [ ] **Step 3: Write the implementation**

Create `unlit/modules/workflow/application/logic/engine_notes.py`:

```python
"""The engine notes: the fixed paragraphs, by name, that a brief's `## Engine notes` section is made of."""

from collections.abc import Mapping, Sequence

from unlit.modules.workflow.domain.errors import EngineError

NOTES_HEADING = "## Engine notes"
"""Heading of the section that carries the engine notes."""

NOTES_LEAD = "The engine that runs you adds these. Where they differ from the instructions above, these win."
"""The sentence the section opens with."""

NOTES: Mapping[str, str] = {
    "one_shot": (
        "You run headless and one-shot: the process exits the moment your turn ends. Run every command to completion in "
        "the foreground, however long it takes; if a command outlasts your shell tool's default timeout, raise the "
        "timeout rather than backgrounding it. Never background a command and end your turn to wait for a notification: "
        "none ever comes, the process dies without writing the result file, and the step is lost."
    ),
    "no_commit": "Never run `git commit`. A later step of this flow commits the documents.",
    "writes_spec": "Write the spec to exactly the path in this brief's `## spec_path` section.",
    "writes_plan": "Write the plan to exactly the path in this brief's `## plan_path` section.",
    "trailer": (
        "End every commit message you write with the trailer `Plan-Hash: <hash>` on its own last line, where `<hash>` is "
        "the value of this brief's `## plan_hash` section, exactly as written there. Never compute the hash yourself, "
        "and never leave a commit without the trailer."
    ),
    "answer_explore": (
        "Your answer: `refused` and `reason` say whether you declined the card and why, and no gate reads them; "
        "`summary` is your findings, and the gate stops the step when it is shorter than 60 characters or a "
        "placeholder; `verification.full_suite` is the list of commands that make up this repository's suite: the gate "
        "stops the step when it is not a list or a command in it is shorter than 3 characters; "
        "`verification.typecheck` is the type-check command (\"\" with none) and `verification.lint` the list of lint "
        "commands (empty with none): no gate reads them, and a flow that verifies runs them after its suite, so give "
        "only commands exactly as you would type them."
    ),
    "answer_spec": (
        "Your answer: `path` is the path you wrote the spec to and `note` a remark or null; no gate reads either."
    ),
    "answer_plan": (
        "Your answer: `path` is the path you wrote the plan to, `self_reviewed` whether you checked the plan against the "
        "spec, and `note` a remark or null; no gate reads any of them."
    ),
    "answer_critic": (
        "Your answer: `blockers` is true when the document has a problem that must be fixed before the work goes on, "
        "and the gate then stops the step with `reason` as what must change (with no `reason`, \"spec has "
        "unresolvable blockers\"); `summary` is your review, and no gate reads it."
    ),
    "answer_implement": (
        "Your answer: `blocked` is true only when you could not finish the work, and the gate then stops the card with "
        "`blocked_reason` as the reason; `resumed` says whether you continued an earlier attempt's commits, "
        "`plan_hash` is the hash your commit trailers carry (\"\" with none) and `report` what you did, and no gate "
        "reads these three."
    ),
    "review_facts_tagged": (
        "Commit every change you make. Then, once you have finished committing, run exactly these three commands and "
        "report their output verbatim: `git status --porcelain`, `git rev-list --count <base>..HEAD` and "
        "`PLAN_HASH=<hash>; git log <base>..HEAD --format=%B | grep -c \"^Plan-Hash: $PLAN_HASH\"`, where `<base>` is "
        "the value of this brief's `## base_branch` section and `<hash>` the value of its `## plan_hash` section. "
        "Report the first as `porcelain`, the second as `commit_count`, the third as `tagged_count`, and the value of "
        "`## plan_hash` as `plan_hash`. The engine stops the card on a tree that is not clean, on no commits, on fewer "
        "tagged commits than commits, and warns on a `plan_hash` that is not the one it recorded."
    ),
    "review_facts": (
        "Commit every change you make. Then, once you have finished committing, run exactly these two commands and "
        "report their output verbatim: `git status --porcelain` and `git rev-list --count <base>..HEAD`, where "
        "`<base>` is the value of this brief's `## base_branch` section. Report the first as `porcelain` and the second "
        "as `commit_count`; give `tagged_count` 0 and `plan_hash` \"\": this flow commits no documents, so there is no "
        "trailer to count. The engine stops the card on a tree that is not clean and on no commits."
    ),
    "fix_rules": (
        "Change no path that this brief's `## protected` section lists. Commit your work, and leave the worktree clean: "
        "nothing uncommitted and nothing untracked."
    ),
    "no_explore": (
        "This flow has no explore step, so this brief has no `## explore` section: work from the sections it has."
    ),
    "no_spec": (
        "This flow has no spec, so this brief has no `## spec_path` section: work from the card and the sections this "
        "brief has."
    ),
    "no_plan": (
        "This flow has no plan, so this brief has no `## plan_path` section: work from the sections it has. A "
        "`## plan_hash` section this brief has is the hash of the spec; use it as you would a plan's."
    ),
    "no_plan_hash": (
        "This flow commits no documents, so this brief has no `## plan_hash` section: add no `Plan-Hash` trailer, and "
        "give \"\" and 0 wherever an answer asks for a plan hash or a count of tagged commits."
    ),
}
"""Each engine note's name and its paragraph, one line with no newline."""


def engine_notes(notes: Sequence[str]) -> str | None:
    """The `## Engine notes` section of the notes named `notes`, in the order given; `None` when `notes` is empty.

    The section is `NOTES_HEADING`, a blank line, `NOTES_LEAD`, a blank line, then one `- ` bullet per name holding its
    `NOTES` paragraph, one per line, with no trailing newline. The first name, in the given order, that is not a key of
    `NOTES` raises `EngineError` naming it and every note there is, its `phase` `None`. Reads no file, clock or
    environment.
    """
    if not notes:
        return None
    for name in notes:
        if name not in NOTES:
            raise EngineError(f"names no engine note: {name!r}; the notes are: {', '.join(NOTES)}")
    return NOTES_HEADING + "\n\n" + NOTES_LEAD + "\n\n" + "\n".join("- " + NOTES[name] for name in notes)
```

Compare each paragraph against the spec §4.1 table once by eye (the `\"` are Python escapes of a plain `"`; the
table's `\|` is a plain `|`).

- [ ] **Step 4: Run the test to verify it passes**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; uv run pytest tests/modules/workflow/application/logic/test_engine_notes.py -q`
Expected: PASS (7 passed).

- [ ] **Step 5: Run the gates**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/workflow/application/logic/engine_notes.py tests/modules/workflow/application/logic/test_engine_notes.py
git commit -m "workflow: the engine notes" -m "Plan-Hash: $PLAN_HASH"
```

---

### Task 2: The brief takes the repository's instructions and the notes

**Files:**
- Modify: `unlit/modules/workflow/application/logic/brief.py` (module docstring; new constant after
  `RESULT_HEADING`; `compose_brief` lines 32-57)
- Test: `tests/modules/workflow/application/logic/test_brief.py` (new tests appended; the import block gains
  `INSTRUCTIONS_HEADING`)

**Interfaces:**
- Consumes: nothing new.
- Produces: `INSTRUCTIONS_HEADING = "## Instructions of this repository"`;
  `compose_brief(role, rendered, *, result_path=None, result_model=None, feedback=None, instructions: str | None = None,
  notes: str | None = None) -> str`. Used by Task 6.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/workflow/application/logic/test_brief.py`, change the import block

```python
from unlit.modules.workflow.application.logic.brief import (
    FEEDBACK_HEADING,
    METHODOLOGY_HEADING_PREFIX,
    PROCESS_SAFETY_BLOCK,
    RESULT_HEADING,
    compose_brief,
)
```

to

```python
from unlit.modules.workflow.application.logic.brief import (
    FEEDBACK_HEADING,
    INSTRUCTIONS_HEADING,
    METHODOLOGY_HEADING_PREFIX,
    PROCESS_SAFETY_BLOCK,
    RESULT_HEADING,
    compose_brief,
)
```

and append at the end of the file:

```python
NOTES = "## Engine notes\n\nThe engine that runs you adds these.\n\n- Never run `git commit`."


@pytest.mark.parametrize("blank", [
    pytest.param(None, id="both None"),
    pytest.param("", id="both empty"),
    pytest.param("\n  \n", id="both only whitespace"),
])
def test_a_brief_with_no_instructions_and_no_notes_is_unchanged(blank):
    given = {"result_path": RESULT_PATH, "result_model": StandInResult, "feedback": FEEDBACK}
    plain = compose_brief(role(methodology={"writing-plans.md": PLANS_BODY}), rendered(), **given)

    brief = compose_brief(role(methodology={"writing-plans.md": PLANS_BODY}), rendered(), **given,
                          instructions=blank, notes=blank)

    assert brief == plain


def test_the_instructions_follow_the_methodology_and_the_notes_precede_the_contract():
    plain = compose_brief(role(), rendered(), result_path=RESULT_PATH, result_model=StandInResult)
    contract = RESULT_HEADING + plain.split(RESULT_HEADING, 1)[1].rstrip("\n")

    brief = compose_brief(role(methodology={"writing-plans.md": PLANS_BODY}), rendered(), result_path=RESULT_PATH,
                          result_model=StandInResult, feedback=FEEDBACK, instructions="\nReject any new dependency.\n\n",
                          notes=NOTES)

    assert brief == "\n\n".join([
        CODER_SYSTEM.strip("\n"),
        PROCESS_SAFETY_BLOCK,
        METHODOLOGY_HEADING_PREFIX + "writing-plans.md\n" + PLANS_BODY.strip("\n"),
        "## Instructions of this repository\nReject any new dependency.",
        rendered().text.strip("\n"),
        NOTES,
        contract,
        FEEDBACK_HEADING + "\n" + FEEDBACK,
    ]) + "\n"
    assert INSTRUCTIONS_HEADING == "## Instructions of this repository"
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; uv run pytest tests/modules/workflow/application/logic/test_brief.py -q`
Expected: collection ERROR, `ImportError: cannot import name 'INSTRUCTIONS_HEADING'`.

- [ ] **Step 3: Write the implementation**

In `unlit/modules/workflow/application/logic/brief.py`, replace the module docstring

```python
"""Composing one dispatch's brief: the role's instructions, the process-safety rule, the methodology, the rendered
prompt, the result contract and the feedback, in that order."""
```

with

```python
"""Composing one dispatch's brief: the role's instructions, the process-safety rule, the methodology, the repository's
instructions, the rendered prompt, the engine notes, the result contract and the feedback, in that order."""
```

After the `RESULT_HEADING` constant and its docstring, add:

```python
INSTRUCTIONS_HEADING = "## Instructions of this repository"
"""Heading of the part that carries the instructions a repository wrote for the step."""
```

Replace the whole `compose_brief` function with:

```python
def compose_brief(
    role: RoleBundle,
    rendered: RenderedPrompt,
    *,
    result_path: Path | str | None = None,
    result_model: type[ResultSchema] | None = None,
    feedback: str | None = None,
    instructions: str | None = None,
    notes: str | None = None,
) -> str:
    """The whole brief for one dispatch, its parts separated by one blank line and ending in one newline.

    The parts are the role's system text (left out when it is only newlines), `PROCESS_SAFETY_BLOCK`, one part per
    methodology file, `INSTRUCTIONS_HEADING` and `instructions` when `instructions` is not blank, `rendered.text`,
    `notes` (an engine notes section) when it is not blank, the result contract when both `result_path` and
    `result_model` are given, and `feedback` when it is not blank. With `instructions` and `notes` `None` or blank, the
    brief is the one composed without them. Half a contract, or a result path that is not absolute, raises
    `EngineError` naming the rendered phase.
    """
    parts: list[str] = [role.system] if role.system.strip("\n") else []
    parts.append(PROCESS_SAFETY_BLOCK)
    for filename, body in role.methodology.items():
        parts.append(METHODOLOGY_HEADING_PREFIX + filename + "\n" + body.strip("\n"))
    if instructions is not None and instructions.strip():
        parts.append(INSTRUCTIONS_HEADING + "\n" + instructions.strip("\n"))
    parts.append(rendered.text)
    if notes is not None and notes.strip():
        parts.append(notes)
    contract = _result_contract(rendered.phase, result_path, result_model)
    if contract is not None:
        parts.append(contract)
    if feedback is not None and feedback.strip():
        parts.append(FEEDBACK_HEADING + "\n" + feedback.strip("\n"))
    return "\n\n".join(part.strip("\n") for part in parts) + "\n"
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; uv run pytest tests/modules/workflow/application/logic/test_brief.py -q`
Expected: PASS (every existing test of the file still passes, unchanged).

- [ ] **Step 5: Run the gates**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/workflow/application/logic/brief.py tests/modules/workflow/application/logic/test_brief.py
git commit -m "workflow: a brief takes the repository's instructions and the engine notes" -m "Plan-Hash: $PLAN_HASH"
```

---

### Task 3: The role a phase runs on

**Files:**
- Create: `unlit/modules/workflow/application/logic/phase_role.py`
- Test: `tests/modules/workflow/application/logic/test_phase_role.py` (new)

Both functions take values and call no parameter. The guard `no-callbacks` (`architecture/unlit/unlit.yaml`:
`no-callbacks: {parts: [domain, logic]}`) refuses a `logic/` function that calls a callable it was given; the runner
(Task 6) does the loading between `base_role` and `phase_role`. Do not pass `load` into either function.

**Interfaces:**
- Consumes: `AgentPhase` (`domain/phases.py`; fields `role`, `prompt`, `model`), `RoleBundle`, `Policy`
  (`domain/roles.py`).
- Produces: `BASE_ROLE = "reviewer"`, `base_role(phase: AgentPhase, bundles: Collection[str]) -> str` and
  `phase_role(phase: AgentPhase, base: RoleBundle, default_harness: str) -> RoleBundle`. Used by Task 6.

- [ ] **Step 1: Write the failing test**

Create `tests/modules/workflow/application/logic/test_phase_role.py`:

```python
import pytest

from unlit.modules.workflow.application.logic.phase_role import BASE_ROLE, base_role, phase_role
from unlit.modules.workflow.domain.phases import AgentPhase
from unlit.modules.workflow.domain.roles import Policy, RoleBundle

POLICY = Policy(allowed_tools=["Read", "Edit"], default_model={"claude": "sonnet", "codex": "gpt-5"}, max_attempts=2)
REVIEWER_POLICY = Policy(allowed_tools=["Read", "Bash"], default_model={"claude": "opus"}, max_attempts=1)
CODER = RoleBundle(name="coder", system="# Coder\n", policy=POLICY, methodology={"tdd.md": "# TDD\n"})
REVIEWER = RoleBundle(name="reviewer", system="# Reviewer\n", policy=REVIEWER_POLICY,
                      methodology={"reviewing.md": "# Reviewing\n"})
BUNDLES = ("coder", "reviewer")
PROMPT = "# Security\n\nLook for secrets in the diff.\n"
MODEL = "claude-opus-5-5"


def a_phase(role: str = "coder", **fields) -> AgentPhase:
    return AgentPhase(name="implement", role=role, inputs=(), result=None, **fields)


@pytest.mark.parametrize("phase, name", [
    pytest.param(a_phase(), "coder", id="a bundle with neither is itself"),
    pytest.param(a_phase(prompt=PROMPT), "coder", id="a bundle with a prompt is itself"),
    pytest.param(a_phase("security"), "security", id="no bundle with neither is still itself"),
    pytest.param(a_phase("security", prompt=PROMPT), "reviewer", id="no bundle with a prompt is the reviewer"),
    pytest.param(a_phase("security", model=MODEL), "reviewer", id="no bundle with a model is the reviewer"),
])
def test_base_role(phase, name):
    assert base_role(phase, BUNDLES) == name


@pytest.mark.parametrize("phase, base, expected, same", [
    pytest.param(a_phase(), CODER, CODER, True, id="neither prompt nor model is the base itself"),
    pytest.param(a_phase(prompt=PROMPT), CODER,
                 RoleBundle(name="coder", system=PROMPT, policy=POLICY, methodology={}), False,
                 id="a prompt replaces system and methodology"),
    pytest.param(a_phase(model=MODEL), CODER,
                 RoleBundle(name="coder", system="# Coder\n", methodology={"tdd.md": "# TDD\n"},
                            policy=POLICY.model_copy(update={"default_model": {"claude": MODEL, "codex": "gpt-5"}})),
                 False, id="a model is the default harness's"),
    pytest.param(a_phase("security", prompt=PROMPT, model=MODEL), REVIEWER,
                 RoleBundle(name="security", system=PROMPT, methodology={},
                            policy=REVIEWER_POLICY.model_copy(update={"default_model": {"claude": MODEL}})),
                 False, id="a role that is no bundle is the reviewer's under its own name"),
])
def test_phase_role(phase, base, expected, same):
    role = phase_role(phase, base, "claude")

    assert (role, role is base) == (expected, same)


def test_an_own_step_with_no_model_runs_on_the_reviewers():
    phase = a_phase("security", prompt=PROMPT)

    role = phase_role(phase, REVIEWER, "claude")

    assert (base_role(phase, BUNDLES), BASE_ROLE) == ("reviewer", "reviewer")
    assert (role.name, role.policy, role.system, role.methodology) == ("security", REVIEWER_POLICY, PROMPT, {})


def test_a_model_for_a_harness_the_policy_lacks_is_added():
    role = phase_role(a_phase(model=MODEL), CODER, "fake")

    assert role.policy.default_model == {"claude": "sonnet", "codex": "gpt-5", "fake": MODEL}
    assert (role.policy.allowed_tools, role.policy.max_attempts) == (POLICY.allowed_tools, POLICY.max_attempts)
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; uv run pytest tests/modules/workflow/application/logic/test_phase_role.py -q`
Expected: collection ERROR, `ModuleNotFoundError: No module named 'unlit.modules.workflow.application.logic.phase_role'`.

- [ ] **Step 3: Write the implementation**

Create `unlit/modules/workflow/application/logic/phase_role.py`:

```python
"""The role bundle one agent phase runs on: the bundle to load for it, and that bundle laid over with the prompt and
the model a repository wrote for the step."""

from collections.abc import Collection
from typing import Any

from unlit.modules.workflow.domain.phases import AgentPhase
from unlit.modules.workflow.domain.roles import RoleBundle

BASE_ROLE = "reviewer"
"""The role whose bundle a step runs on when its own role is no bundle."""


def base_role(phase: AgentPhase, bundles: Collection[str]) -> str:
    """The name of the bundle `phase` runs on: `phase.role` when it is one of `bundles` or the phase has neither a
    `prompt` nor a `model`, else `BASE_ROLE`."""
    if phase.role in bundles or (phase.prompt is None and phase.model is None):
        return phase.role
    return BASE_ROLE


def phase_role(phase: AgentPhase, base: RoleBundle, default_harness: str) -> RoleBundle:
    """The bundle `phase` runs on, `base` being the bundle `base_role` names.

    With neither `phase.prompt` nor `phase.model`, it is `base` itself. Otherwise it is `base` named `phase.role`; with
    `phase.prompt` its `system` is the prompt and its `methodology` is empty; with `phase.model` its policy's
    `default_model` maps `default_harness` to that model, every other entry and every other policy field the base's.
    Every other field is the base's.
    """
    if phase.prompt is None and phase.model is None:
        return base
    update: dict[str, Any] = {"name": phase.role}
    if phase.prompt is not None:
        update["system"] = phase.prompt
        update["methodology"] = {}
    if phase.model is not None:
        models = {**base.policy.default_model, default_harness: phase.model}
        update["policy"] = base.policy.model_copy(update={"default_model": models})
    return base.model_copy(update=update)
```

- [ ] **Step 4: Run the test to verify it passes**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; uv run pytest tests/modules/workflow/application/logic/test_phase_role.py -q`
Expected: PASS (11 passed).

- [ ] **Step 5: Run the gates**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. If `xarch check --strict` reports `no-callbacks` for `phase_role.py`, a callable was passed into
`logic/`: take it out (the guard is never loosened).

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/workflow/application/logic/phase_role.py tests/modules/workflow/application/logic/test_phase_role.py
git commit -m "workflow: the role a phase runs on" -m "Plan-Hash: $PLAN_HASH"
```

---

### Task 4: A step's declared limit in `timeout_for`

**Files:**
- Modify: `unlit/modules/workflow/application/logic/dispatch.py:128-135` (`timeout_for`)
- Test: `tests/modules/workflow/application/logic/test_dispatch.py:148-158` (`test_timeout_for`)

**Interfaces:**
- Consumes: `DEFAULT_TIMEOUT` (1800.0) from `domain/dispatch.py`.
- Produces: `timeout_for(phase_name: str, overrides: Mapping[str, float], run_default: float | None,
  declared: float | None = None) -> float`. Used by Tasks 6 and 7.

- [ ] **Step 1: Write the failing test**

In `tests/modules/workflow/application/logic/test_dispatch.py`, replace the whole `test_timeout_for` block (its
`@pytest.mark.parametrize` and the function) with:

```python
@pytest.mark.parametrize("phase, overrides, run_default, declared, then", [
    pytest.param("explore", {"explore": 120.0}, 600.0, None, 120.0, id="the phase override wins"),
    pytest.param("spec", {"explore": 120.0}, 600.0, None, 600.0, id="the run default is next"),
    pytest.param("explore", {}, None, None, 1800.0, id="neither is 1800"),
    pytest.param("spec", {"explore": 120.0}, None, None, 1800.0, id="only another phase's override is 1800"),
    pytest.param("explore", {"integrate": 300.0}, 600.0, None, 600.0, id="an override for another phase is not read"),
    pytest.param("explore", {"explore": 2.0}, 2.5, None, 2.0, id="a sub-floor override passes through"),
    pytest.param("spec", {"explore": 2.0}, 2.5, None, 2.5, id="a sub-floor run default passes through"),
    pytest.param("implement", {"implement": 120.0}, None, 3600.0, 120.0, id="an override beats the declared limit"),
    pytest.param("implement", {}, 600.0, 3600.0, 3600.0, id="the declared limit beats the run default"),
    pytest.param("implement", {}, None, 60.0, 60.0, id="the declared limit beats 1800"),
    pytest.param("implement", {"explore": 5.0}, None, 90.0, 90.0, id="another phase's override does not beat it"),
])
def test_timeout_for(phase, overrides, run_default, declared, then):
    assert timeout_for(phase, overrides, run_default, declared) == then
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; uv run pytest tests/modules/workflow/application/logic/test_dispatch.py -q -k timeout_for`
Expected: FAIL, `TypeError: timeout_for() takes 3 positional arguments but 4 were given` on every row.

- [ ] **Step 3: Write the implementation**

In `unlit/modules/workflow/application/logic/dispatch.py`, replace `timeout_for` with:

```python
def timeout_for(
    phase_name: str, overrides: Mapping[str, float], run_default: float | None, declared: float | None = None
) -> float:
    """The seconds an attempt of `phase_name` gets: its entry in `overrides`, else `declared` (the step's own limit)
    when it is not `None`, else `run_default` when it is not `None`, else `DEFAULT_TIMEOUT`. No bound is checked; an
    entry for another phase is never read."""
    if phase_name in overrides:
        return overrides[phase_name]
    if declared is not None:
        return declared
    if run_default is not None:
        return run_default
    return DEFAULT_TIMEOUT
```

- [ ] **Step 4: Run the test to verify it passes**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; uv run pytest tests/modules/workflow/application/logic/test_dispatch.py -q`
Expected: PASS.

- [ ] **Step 5: Run the gates**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/workflow/application/logic/dispatch.py tests/modules/workflow/application/logic/test_dispatch.py
git commit -m "workflow: a step's declared limit sits between the run's entry for it and the run's default" -m "Plan-Hash: $PLAN_HASH"
```

---

### Task 5: `compose_flow` names the notes of a step with a repository's prompt

**Files:**
- Modify: `unlit/modules/workflow/application/logic/compose_flow.py` (constants after `_NO_INPUT`, `compose_flow`
  body lines 90-93 and its docstring, two new private functions after `_fitted_gate`)
- Test: `tests/modules/workflow/application/logic/test_compose_flow.py` (the turned rows of spec §6.4; new tests
  appended at the end of the file)

**Interfaces:**
- Consumes: nothing from earlier tasks (the note names are plain strings; Task 1's test pins that each is a key of
  `NOTES`).
- Produces: a composed agent table with a `prompt` key gets `notes: list[str]` and, after `docs_commit`, `plan_hash`
  in its `inputs`. Read later by `read_phase` into `AgentPhase.notes` (07.1.7 wires it; nothing here).

The notes, in this order, each when its condition holds (`i` the table's index in the composed `names`):

| Note | Condition |
|---|---|
| `one_shot` | always |
| `no_commit` | `docs_commit` in `names` after `i` |
| `writes_spec` / `writes_plan` | the step is `spec` / `plan` |
| `trailer` | `docs_commit` in `names` before `i` |
| `answer_explore`, `answer_spec`, `answer_plan`, `answer_implement` | the step is `explore`, `spec`, `plan`, `implement` |
| `answer_critic` | the step is `validate_spec` or `validate_plan` |
| `review_facts_tagged` | the step is `review` and `docs_commit` before `i` |
| `review_facts` | the step is `review` and no `docs_commit` in `names` |
| `fix_rules` | the step is `fix` |

- [ ] **Step 1: Turn the existing rows (spec §6.4)**

In `tests/modules/workflow/application/logic/test_compose_flow.py`:

(a) Replace the whole `@pytest.mark.parametrize("flow, table", [...])` block above
`test_an_own_agent_step_becomes_a_phase_table` with:

```python
@pytest.mark.parametrize("flow, table", [
    pytest.param(a_flow(tables={"security": SECURITY}),
                 {**AGENT, "inputs": [*EVERY_INPUT, "plan_hash"], "gates": ["step_ok"], "notes": ["one_shot", "trailer"]},
                 id="blocking, after spec and plan"),
    pytest.param(a_flow(remove=["spec", "validate_spec", "plan", "validate_plan"], tables={"security": SECURITY}),
                 {**AGENT, "inputs": ["card", "parent_story", "branch", "base_branch", "feedback"], "gates": ["step_ok"],
                  "notes": ["one_shot"]},
                 id="blocking, with no spec and no plan"),
    pytest.param(a_flow(steps=("explore", "plan", "security", "implement", "spec"), tables={"security": {"prompt": PROMPT}}),
                 {**AGENT, "inputs": ["card", "parent_story", "branch", "base_branch", "plan_path", "feedback"],
                  "gates": ["step_ok"], "notes": ["one_shot", "no_commit"]}, id="blocking, after plan and before spec"),
    pytest.param(a_flow(tables={"security": {**SECURITY, "blocks": False}}),
                 {**AGENT, "blocks": False, "inputs": [*EVERY_INPUT, "plan_hash"], "notes": ["one_shot", "trailer"]},
                 id="advisory"),
    pytest.param(a_flow(tables={"security": {**SECURITY, "model": "claude-opus-5-5", "inputs": ["branch", "base_branch"],
                                             "on_fail": "implement", "max_loops": 2, "timeout_minutes": 45}}),
                 {**AGENT, "model": "claude-opus-5-5", "inputs": ["branch", "base_branch", "plan_hash"], "gates": ["step_ok"],
                  "on_fail": {"phase": "implement", "max_loops": 2}, "timeout_minutes": 45, "limit_minutes": 45,
                  "notes": ["one_shot", "trailer"]},
                 id="every optional key written"),
])
```

(b) In the parametrize block of `test_a_built_in_table_is_laid_over_its_bundled_one`, replace the row

```python
    pytest.param((), "spec", {"prompt": PROMPT}, {**BUNDLED["spec"], "prompt": PROMPT}, {},
                 id="spec with its own prompt"),
```

with

```python
    pytest.param((), "spec", {"prompt": PROMPT},
                 {**BUNDLED["spec"], "prompt": PROMPT, "notes": ["one_shot", "no_commit", "writes_spec", "answer_spec"]}, {},
                 id="spec with its own prompt"),
```

(c) Replace `test_a_step_with_its_own_prompt_is_adapted_and_not_told` with:

```python
def test_a_step_with_its_own_prompt_is_adapted_and_not_told():
    plan = composed(a_flow(remove=QUICK, tables={"implement": {"prompt": PROMPT}}))
    assert table_of(plan, "implement") == {**BUNDLED["implement"], "prompt": PROMPT, "inputs": FIRST,
                                           "notes": ["one_shot", "answer_implement"]}
```

(d) Replace the whole `test_written_inputs_are_kept_as_written` block (parametrize and function) with:

```python
@pytest.mark.parametrize("checks, flow, name, inputs, notes", [
    pytest.param((), a_flow(remove=QUICK, tables={"implement": {"inputs": ["card"]}}), "implement", ["card"], None,
                 id="a name no step produces"),
    pytest.param((), a_flow(tables={"implement": {"inputs": ["explore", "plan_hash"]}}), "implement",
                 ["explore", "plan_hash"], None, id="inputs produced before the step"),
    pytest.param((), a_flow(tables={"security": {**SECURITY, "inputs": ["implement", "spec_path"]}}), "security",
                 ["implement", "spec_path", "plan_hash"], ["one_shot", "trailer"], id="an earlier step's answer"),
    pytest.param(CHECK_PHASES, a_flow(tables={"fix": {"inputs": ["findings", "branch"]}}), "fix",
                 ["findings", "branch", "feedback"], None, id="findings after check, and the feedback recheck sends back"),
])
def test_written_inputs_are_kept_as_written(checks, flow, name, inputs, notes):
    table = table_of(composed(flow, checks), name)
    assert table["inputs"] == inputs
    assert table.get("notes") == notes
```

- [ ] **Step 2: Write the new tests**

Append at the end of `tests/modules/workflow/application/logic/test_compose_flow.py`:

```python
OWN = {"prompt": PROMPT}
WRITTEN = {"instructions": "Be strict.", "model": "claude-opus-5-5", "timeout_minutes": 60}
AGENT_STEPS = ("explore", "spec", "validate_spec", "plan", "validate_plan", "implement", "review")


@pytest.mark.parametrize("checks, flow, name, notes", [
    pytest.param((), a_flow(remove=QUICK, tables={"security": SECURITY}), "security", ["one_shot"],
                 id="one_shot: an own step in a flow with no documents"),
    pytest.param((), a_flow(tables={"security": {"prompt": PROMPT, "after": "validate_plan"}}), "security",
                 ["one_shot", "no_commit"], id="no_commit: an own step before docs_commit"),
    pytest.param((), a_flow(tables={"spec": OWN}), "spec", ["one_shot", "no_commit", "writes_spec", "answer_spec"],
                 id="writes_spec and answer_spec"),
    pytest.param((), a_flow(tables={"plan": OWN}), "plan", ["one_shot", "no_commit", "writes_plan", "answer_plan"],
                 id="writes_plan and answer_plan"),
    pytest.param((), a_flow(tables={"security": SECURITY}), "security", ["one_shot", "trailer"],
                 id="trailer: an own step after docs_commit"),
    pytest.param((), a_flow(tables={"explore": OWN}), "explore", ["one_shot", "no_commit", "answer_explore"],
                 id="answer_explore"),
    pytest.param((), a_flow(tables={"validate_spec": OWN}), "validate_spec", ["one_shot", "no_commit", "answer_critic"],
                 id="answer_critic on validate_spec"),
    pytest.param((), a_flow(tables={"validate_plan": OWN}), "validate_plan", ["one_shot", "no_commit", "answer_critic"],
                 id="answer_critic on validate_plan"),
    pytest.param((), a_flow(tables={"implement": OWN}), "implement", ["one_shot", "trailer", "answer_implement"],
                 id="answer_implement"),
    pytest.param((), a_flow(tables={"review": OWN}), "review", ["one_shot", "trailer", "review_facts_tagged"],
                 id="review_facts_tagged"),
    pytest.param((), a_flow(remove=QUICK, tables={"review": OWN}), "review", ["one_shot", "review_facts"],
                 id="review_facts: the quick flow"),
    pytest.param(CHECK_PHASES, a_flow(tables={"fix": OWN}), "fix", ["one_shot", "trailer", "fix_rules"],
                 id="fix_rules: with a checker"),
    pytest.param((), a_flow(steps=("implement", "review", "spec"), tables={"review": OWN}), "review",
                 ["one_shot", "no_commit"], id="a review before docs_commit"),
])
def test_the_notes_of_an_own_prompt(checks, flow, name, notes):
    assert table_of(composed(flow, checks), name)["notes"] == notes


@pytest.mark.parametrize("checks, flow, name, inputs", [
    pytest.param((), a_flow(tables={"security": {**SECURITY, "inputs": ["branch"]}}), "security", ["branch", "plan_hash"],
                 id="written inputs of an own step after implement gain it"),
    pytest.param((), a_flow(tables={"security": {"prompt": PROMPT, "after": "validate_plan", "inputs": ["branch"]}}),
                 "security", ["branch"], id="written inputs of an own step before docs_commit stay"),
    pytest.param((), a_flow(tables={"review": {"prompt": PROMPT, "inputs": ["branch", "plan_hash"]}}), "review",
                 ["branch", "plan_hash"], id="a review that reads it already is not given a second one"),
    pytest.param(CHECK_PHASES, a_flow(tables={"fix": OWN}), "fix", [*CHECKED["fix"]["inputs"], "plan_hash"],
                 id="fix with its own prompt reads it too"),
])
def test_an_own_prompt_after_docs_commit_always_reads_plan_hash(checks, flow, name, inputs):
    assert table_of(composed(flow, checks), name)["inputs"] == inputs


def test_plan_hash_comes_before_the_feedback_an_on_fail_adds():
    plan = composed(a_flow(tables={"implement": {"prompt": PROMPT, "inputs": ["branch"]}, "review": {"on_fail": "implement"}}))
    assert table_of(plan, "implement")["inputs"] == ["branch", "plan_hash", "feedback"]
    assert table_of(plan, "implement")["notes"] == ["one_shot", "trailer", "answer_implement"]


@pytest.mark.parametrize("checks, steps", [
    pytest.param((), AGENT_STEPS, id="no checker"),
    pytest.param(CHECK_PHASES, (*AGENT_STEPS, "fix"), id="a checker"),
])
def test_a_built_in_prompt_in_the_built_in_flow_gets_no_note(checks, steps):
    plan = composed(a_flow(tables={name: dict(WRITTEN) for name in steps}), checks)
    assert [table["name"] for table in plan.tables if "notes" in table] == []


def test_the_notes_and_plan_hash_share_nothing_with_the_flow():
    written = {"prompt": PROMPT, "after": "implement", "inputs": ["branch"]}
    before = copy.deepcopy(written)
    plan = composed(a_flow(tables={"security": written}))
    table_of(plan, "security")["inputs"].append("extra")
    table_of(plan, "security")["notes"].append("extra")
    assert written == before
```

- [ ] **Step 3: Run the tests to verify they fail**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; uv run pytest tests/modules/workflow/application/logic/test_compose_flow.py -q`
Expected: FAIL. The turned rows fail on a missing `notes` key and a missing `plan_hash`; `test_the_notes_of_an_own_prompt`
fails with `KeyError: 'notes'`; the `plan_hash` tests fail where `plan_hash` is expected;
`test_a_built_in_prompt_in_the_built_in_flow_gets_no_note`, the two "stay"/"already" rows and the share-nothing test may
already pass (they pin what must not change). Every other test of the file passes.

- [ ] **Step 4: Write the implementation**

In `unlit/modules/workflow/application/logic/compose_flow.py`:

(a) After the line `_NO_INPUT = "is no input; the inputs are: " + ", ".join(sorted(INPUT_NAMES))` add:

```python
_DOCS_COMMIT = "docs_commit"
_ANSWER_NOTES = {"explore": "answer_explore", "spec": "answer_spec", "plan": "answer_plan", "validate_spec": "answer_critic",
                 "validate_plan": "answer_critic", "implement": "answer_implement"}
```

(b) In `compose_flow`'s body, replace

```python
    tables = [_table(name, flow, names, by_name) for name in names]
    _give_feedback(tables)
```

with

```python
    tables = [_table(name, flow, names, by_name) for name in names]
    _tell_own_prompts(tables, names)
    _give_feedback(tables)
```

(c) In `compose_flow`'s docstring, replace

```
    word becomes the word of the first missing work step. Then every agent step an `on_fail` names reads `feedback`,
    appended when missing, and when the flow has `verify` and no table holds the gate `verification`, the
    `VERIFICATION_HOME` table gets it. Written `inputs` are kept as written.
```

with

```
    word becomes the word of the first missing work step. Then every agent step whose table holds a repository's
    `prompt` gets `notes`, in this order: `one_shot`; `no_commit` when `docs_commit` comes after it; `writes_spec` for
    `spec`, `writes_plan` for `plan`; `trailer` when `docs_commit` comes before it; the answer note of `explore`, `spec`,
    `plan`, `validate_spec`, `validate_plan` (`answer_critic`) and `implement`; for `review`, `review_facts_tagged` when
    `docs_commit` comes before it and `review_facts` when the flow has no `docs_commit`; `fix_rules` for `fix`. Such a
    step after `docs_commit` reads `plan_hash`, appended when missing. Then every agent step an `on_fail` names reads
    `feedback`, appended when missing, and when the flow has `verify` and no table holds the gate `verification`, the
    `VERIFICATION_HOME` table gets it. Written `inputs` are kept as written, except that a step with a repository's
    prompt after `docs_commit` always reads `plan_hash`.
```

(d) After the function `_fitted_gate` (and before `_give_feedback`) add:

```python
def _tell_own_prompts(tables: Sequence[dict[str, Any]], names: list[str]) -> None:
    """Give each agent table (one with `role`) of `tables` that holds a repository's `prompt` its `_prompt_notes` as a
    new list, and append `plan_hash` to its inputs when `docs_commit` comes before it in `names` and it does not read it
    yet. `tables` and `names` are in the same order."""
    for at, table in enumerate(tables):
        if "role" not in table or "prompt" not in table:
            continue
        before, after = names[:at], names[at + 1:]
        table["notes"] = _prompt_notes(str(table["name"]), before, after)
        inputs = table.get("inputs", [])
        if _DOCS_COMMIT in before and "plan_hash" not in inputs:
            table["inputs"] = [*inputs, "plan_hash"]


def _prompt_notes(name: str, before: Sequence[str], after: Sequence[str]) -> list[str]:
    """The engine notes of the step `name` with a repository's prompt, given the composed names `before` and `after`
    it."""
    committed = _DOCS_COMMIT in before
    notes = ["one_shot"]
    if _DOCS_COMMIT in after:
        notes.append("no_commit")
    if name in ("spec", "plan"):
        notes.append(f"writes_{name}")
    if committed:
        notes.append("trailer")
    if name in _ANSWER_NOTES:
        notes.append(_ANSWER_NOTES[name])
    if name == "review" and committed:
        notes.append("review_facts_tagged")
    if name == "review" and _DOCS_COMMIT not in (*before, *after):
        notes.append("review_facts")
    if name == "fix":
        notes.append("fix_rules")
    return notes
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; uv run pytest tests/modules/workflow/application/logic/test_compose_flow.py tests/modules/workflow/application/logic/test_engine_notes.py -q`
Expected: PASS, `test_an_empty_flow_is_the_bundled_tables` included.

- [ ] **Step 6: Run the gates**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/workflow/application/logic/compose_flow.py tests/modules/workflow/application/logic/test_compose_flow.py
git commit -m "workflow: a step with a repository's prompt is told the engine notes and reads plan_hash" \
  -m "Turned, each to a stricter value: test_an_own_agent_step_becomes_a_phase_table (five rows), test_a_built_in_table_is_laid_over_its_bundled_one (spec with its own prompt), test_a_step_with_its_own_prompt_is_adapted_and_not_told, test_written_inputs_are_kept_as_written (a notes column)." \
  -m "Plan-Hash: $PLAN_HASH"
```

---

### Task 6: The runner dispatches a phase on its role, its brief parts and its limit

**Files:**
- Modify: `unlit/modules/workflow/application/services/agent_runner.py` (imports; `run()` lines 91-97 and its
  docstring; `_attempt()` lines 225-232)
- Test: `tests/modules/workflow/application/services/test_agent_runner.py` (imports; `a_rig` gains `roles`; new tests
  appended)

**Interfaces:**
- Consumes: `engine_notes(notes) -> str | None` (Task 1); `compose_brief(..., instructions=, notes=)` and
  `INSTRUCTIONS_HEADING` (Task 2); `base_role(phase, bundles) -> str` and
  `phase_role(phase, base, default_harness) -> RoleBundle` (Task 3);
  `timeout_for(name, overrides, run_default, declared=None)` (Task 4); `RoleFiles.names() -> list[str]`,
  `RoleFiles.load(name) -> RoleBundle`; `AgentLauncher.harnesses() -> HarnessNames(names, default)`.
- Produces: nothing new for later tasks.

- [ ] **Step 1: Give the rig a `roles` parameter**

In `tests/modules/workflow/application/services/test_agent_runner.py`, change the `a_rig` signature line

```python
def a_rig(results=(VALID,), ends=(CLEAN,), *, role=EXPLORER, folders=(), files=None, names=None, settings=SETTINGS,
          phase_error=None, attempt_error=None, clock=None, sleeper=None, stop=None, recorded=None,
          cancelled=None) -> Rig:
```

to

```python
def a_rig(results=(VALID,), ends=(CLEAN,), *, role=EXPLORER, folders=(), files=None, names=None, settings=SETTINGS,
          phase_error=None, attempt_error=None, clock=None, sleeper=None, stop=None, recorded=None,
          cancelled=None, roles=None) -> Rig:
```

and inside it replace `roles=FakeRoleFiles({"explorer": role})` with
`roles=FakeRoleFiles({"explorer": role} if roles is None else roles)`. No existing caller passes `roles`.

- [ ] **Step 2: Write the failing tests**

In the same file, change the brief import block to

```python
from unlit.modules.workflow.application.logic.brief import (
    FEEDBACK_HEADING,
    INSTRUCTIONS_HEADING,
    METHODOLOGY_HEADING_PREFIX,
    RESULT_HEADING,
    compose_brief,
)
```

add the import `from unlit.modules.workflow.application.logic.engine_notes import engine_notes` after the
`...application.logic.dispatch` import line (ruff's order), and append at the end of the file:

```python
OWN_PROMPT = "# Security\n\nLook for secrets in the diff.\n"
INSTRUCTIONS = "Report every finding, however small."
REVIEWER = RoleBundle(name="reviewer", system="Standing instructions for reviewer.\n",
                      policy=Policy(allowed_tools=["Read"], default_model={"fake": "reviewer-model"}, max_attempts=1),
                      methodology={"reviewing.md": "# Reviewing\n"})
WITH_REVIEWER = {"explorer": EXPLORER, "reviewer": REVIEWER}


def security(**fields) -> AgentPhase:
    return AgentPhase(**{"name": "security", "role": "security", "inputs": (), "result": CriticResult,
                         "prompt": OWN_PROMPT, **fields})


def test_an_own_prompt_is_the_briefs_first_part_and_its_notes_follow():
    rig = a_rig(roles=WITH_REVIEWER)
    notes = engine_notes(("one_shot", "trailer"))

    rig.agent.run(security(instructions=INSTRUCTIONS, notes=("one_shot", "trailer")), CONTEXT, RENDERED)

    own = RoleBundle(name="security", system=OWN_PROMPT, policy=REVIEWER.policy)
    prompt = rig.launcher.prompts[0]
    assert prompt == append_feedback(compose_brief(own, RENDERED, result_path=result_path(1, "security"),
                                                   result_model=CriticResult, instructions=INSTRUCTIONS, notes=notes), ())
    assert (prompt.startswith(OWN_PROMPT), METHODOLOGY_HEADING_PREFIX in prompt,
            INSTRUCTIONS_HEADING + "\n" + INSTRUCTIONS in prompt) == (True, False, True)
    assert prompt.index(RENDERED.text.strip("\n")) < prompt.index(notes) < prompt.index(RESULT_HEADING)
    dispatch = rig.launcher.calls[0][0]
    assert (dispatch.role, dispatch.model) == ("security", "reviewer-model")


@pytest.mark.parametrize("settings, model", [
    pytest.param(SETTINGS, "claude-opus-5-5", id="the step's model on the default harness"),
    pytest.param(replace(SETTINGS, harness_map={"security": HarnessAssignment(harness="fake", model="mapped-model")}),
                 "mapped-model", id="a harness_map entry for the role still wins"),
])
def test_an_own_step_with_a_model_is_dispatched_on_it(settings, model):
    rig = a_rig(roles=WITH_REVIEWER, settings=settings)

    rig.agent.run(security(model="claude-opus-5-5"), CONTEXT, RENDERED)

    assert rig.launcher.calls[0][0].model == model


@pytest.mark.parametrize("limit, overrides, timeout", [
    pytest.param(timedelta(minutes=90), {}, 5400.0, id="the step's limit is its launcher timeout"),
    pytest.param(timedelta(minutes=90), {"explore": 300.0}, 300.0, id="the run's entry for the phase wins"),
    pytest.param(None, {}, 45.0, id="with neither, the run default"),
])
def test_a_steps_limit_is_its_launcher_timeout_unless_the_run_names_the_phase(limit, overrides, timeout):
    rig = a_rig(settings=replace(SETTINGS, harness_timeouts=overrides))

    rig.agent.run(explore(passing, limit=limit), CONTEXT, RENDERED)

    assert [dispatch.timeout for dispatch, _mode, _log in rig.launcher.calls] == [timeout]


def test_an_unknown_note_fails_the_phase():
    rig = a_rig()

    with pytest.raises(EngineError) as caught:
        rig.agent.run(explore(passing, notes=("nonsense",)), CONTEXT, RENDERED)

    assert caught.value.reason.startswith("names no engine note: 'nonsense'; the notes are: one_shot, ")
    assert (phases_of(rig.journal), last_detail(rig.journal), rig.launcher.calls) == (
        [("explore", S), ("explore", "failed")], f"EngineError: {caught.value}", [])


def test_an_own_step_without_a_reviewer_bundle_records_nothing():
    rig = a_rig()

    with pytest.raises(RoleBundleError) as caught:
        rig.agent.run(security(), CONTEXT, RENDERED)

    assert (caught.value.role, rig.journal.mock_calls, rig.launcher.calls) == ("reviewer", [], [])
```

- [ ] **Step 3: Run the tests to verify they fail**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; uv run pytest tests/modules/workflow/application/services/test_agent_runner.py -q`
Expected: the new tests FAIL: the own-prompt and model tests with `RoleBundleError` (`no such role bundle` for
`security`), the limit row "the step's limit is its launcher timeout" with `[45.0] != [5400.0]`, the unknown note test
with `DID NOT RAISE`, and `test_an_own_step_without_a_reviewer_bundle_records_nothing` on `'security' != 'reviewer'`
(today the runner loads the phase's own role). Every existing test passes.

- [ ] **Step 4: Write the implementation**

In `unlit/modules/workflow/application/services/agent_runner.py`:

(a) After `from unlit.modules.workflow.application.logic.dispatch import (...)` add (keep the imports sorted as ruff
wants them):

```python
from unlit.modules.workflow.application.logic.engine_notes import engine_notes
```

and after the `limit_wait` import block:

```python
from unlit.modules.workflow.application.logic.phase_role import base_role, phase_role
```

(b) In `run()`, replace

```python
        role = self._roles.load(phase.role)
        names = self._launcher.harnesses()
        target = resolve_target(
```

with

```python
        names = self._launcher.harnesses()
        role = phase_role(phase, self._roles.load(base_role(phase, self._roles.names())), names.default)
        target = resolve_target(
```

The runner, not `logic/`, calls `self._roles.load`, once per `run()`: `base_role` names the bundle, the runner loads
it, `phase_role` lays the step over it. Do not hand `self._roles.load` to a `logic/` function (guard
`no-callbacks`).

(c) In `run()`'s docstring, replace these three lines (the third goes on with ` Then the phase is recorded ...`,
which stays where it is, right after `naming the phase.`)

```
        Before anything is recorded or launched, the role is loaded (its `RoleBundleError` propagates), its harness and
        model resolved, and `context["worktree"]` read; a resolution failure, or a worktree missing or `None`, raises
        `EngineError` naming the phase.
```

with

```
        Before anything is recorded or launched, the bundle `base_role` names is loaded once and laid over by
        `phase_role` for the launcher's default harness (a repository's `prompt` replaces the role's system text and
        methodology, a `model` is the default harness's, a role that is no bundle runs on the reviewer's bundle under
        its own name; a `RoleBundleError` propagates), its harness and model resolved, and `context["worktree"]` read; a
        resolution failure, or a worktree missing or `None`, raises `EngineError` naming the phase.
```

Then add this paragraph of its own (a blank line on each side) just before the paragraph that starts
``After `started`:``:

```
        Each brief carries `phase.instructions` and the engine notes of `phase.notes`; each attempt's timeout is the
        run's entry for the phase, else `phase.limit`, else the run's `harness_timeout`, else the default. A note name
        that is no engine note fails the phase as any other exception after `started` does.
```

(d) In `_attempt()`, replace

```python
        brief = compose_brief(
            role,
            rendered,
            result_path=None if phase.result is None else folder / RESULT_NAME,
            result_model=phase.result,
        )
        prompt_path = self._attempts.write_prompt(replace(rendered, text=append_feedback(brief, feedback)), folder)
        timeout = timeout_for(phase.name, self._settings.harness_timeouts, self._settings.harness_timeout)
```

with

```python
        brief = compose_brief(
            role,
            rendered,
            result_path=None if phase.result is None else folder / RESULT_NAME,
            result_model=phase.result,
            instructions=phase.instructions,
            notes=engine_notes(phase.notes),
        )
        prompt_path = self._attempts.write_prompt(replace(rendered, text=append_feedback(brief, feedback)), folder)
        declared = None if phase.limit is None else phase.limit.total_seconds()
        timeout = timeout_for(phase.name, self._settings.harness_timeouts, self._settings.harness_timeout, declared)
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; uv run pytest tests/modules/workflow/application/services/test_agent_runner.py -q`
Expected: PASS, every existing test unchanged (`test_the_brief`, `test_timeouts`,
`test_a_role_that_does_not_load_records_nothing` included: `explorer` with neither prompt nor model is its own base,
so its `RoleBundleError` still propagates before anything is recorded).

- [ ] **Step 6: Run the gates**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/workflow/application/services/agent_runner.py tests/modules/workflow/application/services/test_agent_runner.py
git commit -m "workflow: a phase runs on its role, its brief parts and its limit" -m "Plan-Hash: $PLAN_HASH"
```

---

### Task 7: The walk's launcher timeout reads a phase's limit

**Files:**
- Modify: `unlit/modules/workflow/application/services/walk_service.py` (imports; `walk()` lines 106-108 and its
  docstring; a new static method)
- Modify: `tests/modules/workflow/application/helpers.py` (`walk_parts` gains `workflows`)
- Test: `tests/modules/workflow/application/services/test_walk_service.py` (new test)

**Interfaces:**
- Consumes: `timeout_for(name, overrides, run_default, declared=None)` (Task 4); `Workflow.phase(name)`;
  `AgentSettings.harness_timeouts`, `AgentSettings.harness_timeout` (`unlit/modules/workflow/contract`).
- Produces: `WalkPlan.launcher_timeout(name)` now honours `AgentPhase.limit`.

- [ ] **Step 1: Let `walk_parts` take the workflows**

In `tests/modules/workflow/application/helpers.py`, add the import
`from unlit.modules.workflow.application.services.declared_workflows_service import DeclaredWorkflowsService` (sorted
with the other `services` imports), change the `walk_parts` signature to

```python
def walk_parts(
    engine: FakeSubtaskEngine | None = None,
    git: FakeGitPort | None = None,
    files: FakeFiles | None = None,
    lock: FakeRepositoryLock | None = None,
    runner: FakeCommandRunner | None = None,
    board: FakeBoardPort | None = None,
    workflows: DeclaredWorkflowsService | None = None,
) -> Walk:
```

append to its docstring the sentence `` `workflows` by default is `declared().service`. `` (inside the closing `"""`),
and replace the line `    workflows = declared().service` with

```python
    workflows = declared().service if workflows is None else workflows
```

- [ ] **Step 2: Write the failing test**

In `tests/modules/workflow/application/services/test_walk_service.py`, replace the import block with

```python
"""Integration: what the walk service raises, which the controller turns into results."""

from dataclasses import replace
from datetime import timedelta

import pytest

from tests.fakes.fake_subtask_engine import FakeSubtaskEngine
from tests.modules.workflow.application.helpers import a_command, a_saved, walk_parts
from tests.modules.workflow.application.services.declared_workflows import declared
from unlit.modules.workflow.contract import AgentSettings
from unlit.modules.workflow.domain.errors import CheckpointMismatch, EngineError, JournalBusy
from unlit.modules.workflow.domain.phases import Workflow
```

(the module docstring line stays the file's first line), and append at the end of the file:

```python
class LimitedWorkflows:
    """The declared workflows, the `task` workflow's phases named in `limits` given those launcher limits."""

    def __init__(self, limits: dict[str, timedelta]) -> None:
        self._inner = declared().service
        self._limits = limits

    def task(self, max_fixes: int | None = None) -> Workflow:
        workflow = self._inner.task(max_fixes)
        return Workflow(workflow.name, tuple(
            replace(phase, limit=self._limits[phase.name]) if phase.name in self._limits else phase
            for phase in workflow.phases))

    def integrate(self) -> Workflow:
        return self._inner.integrate()

    def repair(self, max_fixes: int) -> Workflow:
        return self._inner.repair(max_fixes)


@pytest.mark.parametrize("agents, phase, seconds", [
    pytest.param(AgentSettings("direct"), "implement", 5400.0, id="a phase's limit is its launcher timeout"),
    pytest.param(AgentSettings("direct", harness_timeout=600.0), "implement", 5400.0,
                 id="the limit beats the run default"),
    pytest.param(AgentSettings("direct", harness_timeouts={"implement": 300.0}), "implement", 300.0,
                 id="the run's entry for the phase wins"),
    pytest.param(AgentSettings("direct"), "review", 1800.0, id="a phase with no limit gets today's value"),
    pytest.param(AgentSettings("direct", harness_timeout=600.0), "review", 600.0,
                 id="a phase with no limit gets the run default"),
])
def test_a_phase_limit_is_the_turns_launcher_timeout(agents, phase, seconds):
    walk = walk_parts(workflows=LimitedWorkflows({"implement": timedelta(minutes=90)}))

    walk.service.walk(a_command(agents=agents))

    assert walk.engine.plans[0].launcher_timeout(phase) == seconds
```

- [ ] **Step 3: Run the test to verify it fails**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; uv run pytest tests/modules/workflow/application/services/test_walk_service.py -q`
Expected: the first two rows FAIL (`1800.0 != 5400.0`, `600.0 != 5400.0`); the other three and the existing tests pass.

- [ ] **Step 4: Write the implementation**

In `unlit/modules/workflow/application/services/walk_service.py`:

(a) Change `from unlit.modules.workflow.contract import WalkSubtask` to
`from unlit.modules.workflow.contract import AgentSettings, WalkSubtask`, and
`from unlit.modules.workflow.domain.phases import Workflow` to
`from unlit.modules.workflow.domain.phases import AgentPhase, Workflow`.

(b) In `walk()`, replace

```python
        launcher_timeout = partial(
            timeout_for, overrides=cmd.agents.harness_timeouts, run_default=cmd.agents.harness_timeout
        )
```

with

```python
        launcher_timeout = partial(self._launcher_timeout, workflow, cmd.agents)
```

(c) In `walk()`'s docstring, after the sentence ending `...and names its pending phase as \`resumed_at\` (\`None\` when it
holds no turn); a declined one is a fresh walk.` insert the sentence
`An agent phase's launcher timeout is the run's \`harness_timeouts\` entry for it, else its \`limit\`, else the run's
\`harness_timeout\`, else the default.` (re-wrap the paragraph at 120 columns).

(d) After `_worktree_kept` add:

```python
    @staticmethod
    def _launcher_timeout(workflow: Workflow, agents: AgentSettings, name: str) -> float:
        phase = workflow.phase(name)
        limit = phase.limit if isinstance(phase, AgentPhase) else None
        declared = None if limit is None else limit.total_seconds()
        return timeout_for(name, agents.harness_timeouts, agents.harness_timeout, declared)
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; uv run pytest tests/modules/workflow/application/ -q`
Expected: PASS.

- [ ] **Step 6: Run the gates**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/workflow/application/services/walk_service.py tests/modules/workflow/application/helpers.py tests/modules/workflow/application/services/test_walk_service.py
git commit -m "workflow: a phase's limit is its turn's launcher timeout" -m "Plan-Hash: $PLAN_HASH"
```

---

### Task 8: `check` does not load an own step with a prompt

**Files:**
- Modify: `unlit/modules/workflow/application/services/declared_workflows_service.py:117-128` (`check`)
- Modify: `tests/modules/workflow/application/services/declared_workflows.py` (`CountingRoleFiles` counts `names`)
- Test: `tests/modules/workflow/application/services/test_declared_workflows_service.py` (new tests appended)

**Interfaces:**
- Consumes: `RoleFiles.names() -> list[str]`, `RoleFiles.load(name) -> RoleBundle`; `AgentPhase.prompt`.
- Produces: nothing new for other tasks.

- [ ] **Step 1: Let `CountingRoleFiles` count `names`**

In `tests/modules/workflow/application/services/declared_workflows.py`, replace the class `CountingRoleFiles` with:

```python
class CountingRoleFiles(FakeRoleFiles):
    """`role_files()`, recording in `loaded` every role name `load` was asked for, in order, and in `listed` how many
    times `names` was asked."""

    def __init__(self) -> None:
        super().__init__(role_files().bundles)
        self.loaded: list[str] = []
        self.listed = 0

    def names(self) -> list[str]:
        self.listed += 1
        return super().names()

    def load(self, name: str) -> RoleBundle:
        self.loaded.append(name)
        return super().load(name)
```

- [ ] **Step 2: Write the failing tests**

Append at the end of `tests/modules/workflow/application/services/test_declared_workflows_service.py`:

```python
OWN_PROMPT = "# Security\n\nLook for secrets in the diff.\n"


def own_step(name: str = "security", role: str = "security", prompt: str | None = OWN_PROMPT) -> AgentPhase:
    return AgentPhase(name, role=role, inputs=(), result=None, timeout=agent_timeout(20), prompt=prompt)


def test_check_does_not_load_an_own_step_with_a_prompt():
    roles = CountingRoleFiles()
    service = declared(roles).service

    assert service.check(Workflow("own", (own_step(), own_step("security_again")))) is None
    assert (roles.loaded, roles.listed) == ([], 1)


@pytest.mark.parametrize("phases", [
    pytest.param((own_step(prompt=None),), id="an own step with no prompt"),
    pytest.param((own_step(), own_step("security_again", prompt=None)), id="one of the role's phases has no prompt"),
])
def test_check_still_refuses_a_role_that_is_no_bundle_without_a_prompt(phases):
    roles = CountingRoleFiles()
    service = declared(roles).service

    with pytest.raises(WorkflowError) as caught:
        service.check(Workflow("own", phases))

    cause = caught.value.__cause__
    assert (caught.value.phase, type(cause), cause.role, cause.reason, roles.loaded) == (
        "security", RoleBundleError, "security", "no such role bundle", ["security"])


def test_check_loads_a_bundled_role_with_a_prompt():
    roles = CountingRoleFiles()
    service = declared(roles).service

    assert service.check(Workflow("own", (own_step("implement", role="coder"),))) is None
    assert (roles.loaded, roles.listed) == (["coder"], 1)
```

- [ ] **Step 3: Run the tests to verify they fail**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; uv run pytest tests/modules/workflow/application/services/test_declared_workflows_service.py -q`
Expected: `test_check_does_not_load_an_own_step_with_a_prompt` FAILS with `WorkflowError: phase 'security': role
'security' does not load: ...`; `test_check_loads_a_bundled_role_with_a_prompt` FAILS on `listed` (`0 != 1`); the
refusal rows pass (they pin today's behaviour); every existing test passes.

- [ ] **Step 4: Write the implementation**

In `unlit/modules/workflow/application/services/declared_workflows_service.py`, replace the whole `check` method with:

```python
    def check(self, workflow: Workflow) -> None:
        """Refuse `workflow` with a `WorkflowError` naming the first phase at fault, or return `None`.

        Each distinct role of its agent phases is loaded once, in declared order, except a role that is not one of the
        role files' `names()` and whose every phase has a `prompt`: such a step runs on the reviewer's bundle and is not
        loaded. `names()` is asked at most once. A role whose load raises `RoleBundleError` is refused, that error the
        refusal's `__cause__`, and any other exception of the load propagates as it is. The inputs are checked against
        `INPUT_NAMES` and every timeout against `LAUNCHER_TIMEOUT`.
        """
        agents = [phase for phase in workflow.phases if isinstance(phase, AgentPhase)]
        bundles: list[str] | None = None
        role_errors: dict[str, Exception] = {}
        for role in dict.fromkeys(phase.role for phase in agents):
            if all(phase.prompt is not None for phase in agents if phase.role == role):
                if bundles is None:
                    bundles = self._roles.names()
                if role not in bundles:
                    continue
            try:
                self._roles.load(role)
            except RoleBundleError as error:
                role_errors[role] = error
        workflow.validate(launcher_timeout=LAUNCHER_TIMEOUT, input_names=INPUT_NAMES, role_errors=role_errors)
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; uv run pytest tests/modules/workflow/application/services/ -q`
Expected: PASS, `test_each_distinct_role_is_loaded_once_in_declared_order` and
`test_a_role_files_failure_that_is_no_bundle_error_propagates_unchanged` included.

- [ ] **Step 6: Run the gates**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/workflow/application/services/declared_workflows_service.py tests/modules/workflow/application/services/declared_workflows.py tests/modules/workflow/application/services/test_declared_workflows_service.py
git commit -m "workflow: the check does not load an own step that brings its prompt" -m "Plan-Hash: $PLAN_HASH"
```

---

### Task 9: An advisory agent phase warns and the walk goes on

**Files:**
- Modify: `unlit/modules/workflow/adapters/workflow_compiler.py` (`_build`'s inner `agent_phase`, lines 129-167; two
  new static methods after `_against_cut_ref`)
- Test: `tests/modules/workflow/adapters/test_workflow_compiler.py` (new tests appended)

**Interfaces:**
- Consumes: `AgentPhase.blocks`; `RunDeps.warnings: list[str]`, `RunDeps.render`, `RunDeps.take_adoption(phase, loop)`,
  `RunDeps.turn_allowance`; `AgentPhaseFailed.detail`.
- Produces: the warning text `f"advisory step '{phase}' failed: {detail}"` (an `AgentPhaseFailed`) or
  `f"advisory step '{phase}' failed: {type(error).__name__}: {error}"` (any other `Exception`) in `deps.warnings`.

- [ ] **Step 1: Write the failing tests**

Append at the end of `tests/modules/workflow/adapters/test_workflow_compiler.py`:

```python
def advisory_then_step(blocks: bool = False) -> Workflow:
    return Workflow(a_name(), (AgentPhase("security", "security", (), None, blocks=blocks), Step("b", noop)))


@pytest.mark.parametrize("given, warning", [
    pytest.param(lambda: {"agent_runner": StubRunner(answers={"security": [failed("security", "bad answer")]})},
                 "advisory step 'security' failed: bad answer", id="a bad answer"),
    pytest.param(lambda: {"agent_runner": StubRunner(answers={"security": [RuntimeError("boom")]})},
                 "advisory step 'security' failed: RuntimeError: boom", id="a runner error"),
    pytest.param(lambda: {"render": StubRender(fail=RuntimeError("boom"))},
                 "advisory step 'security' failed: RuntimeError: boom", id="a render that raises"),
])
def test_an_advisory_agent_phase_that_fails_queues_the_next_turn(given, warning):
    deps = a_run(advisory_then_step(), **given())

    agent = walk(deps)

    assert (deps.steps.names, deps.warnings, "security" in pool_ids(agent)) == (["b"], [warning], False)


def test_a_blocking_agent_phase_that_fails_still_escalates():
    deps = a_run(advisory_then_step(blocks=True),
                 agent_runner=StubRunner(answers={"security": [failed("security", "bad answer")]}))

    with pytest.raises(Escalated) as caught:
        walk(deps)

    assert (caught.value.phase, caught.value.detail, deps.steps.names, deps.warnings) == ("security", "bad answer", [], [])


def test_an_advisory_agent_phase_that_passes_is_pooled():
    deps = a_run(advisory_then_step(), agent_runner=StubRunner(answers={"security": [{"findings": []}]}))

    agent = walk(deps)

    assert (agent.context_pool.get("security").content, deps.steps.names, deps.warnings) == ({"findings": []}, ["b"], [])


def test_an_advisory_agent_phase_lets_a_busy_journal_through():
    busy = JournalBusy("the journal gave up after 5 attempt(s)")
    deps = a_run(advisory_then_step(), agent_runner=StubRunner(answers={"security": [busy]}))

    with pytest.raises(JournalBusy) as caught:
        walk(deps)

    assert (caught.value is busy, deps.warnings, deps.steps.names) == (True, [], [])


def test_an_advisory_agent_phase_runs_again_after_an_interrupted_limit_wait():
    runner = StubRunner(answers={"security": [LimitWaitInterrupted("security"), {"findings": []}]})
    deps = a_run(advisory_then_step(), agent_runner=runner)

    agent = walk(deps)

    assert (runner.names, deps.warnings, agent.context_pool.get("security").content) == (
        ["security", "security"], [], {"findings": []})
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; uv run pytest tests/modules/workflow/adapters/test_workflow_compiler.py -q`
Expected: the three rows of `test_an_advisory_agent_phase_that_fails_queues_the_next_turn` FAIL (an `Escalated` for
the runner rows, the raw `RuntimeError` for the render row); the other new tests pass (they pin what must not change);
every existing test passes.

- [ ] **Step 3: Write the implementation**

In `unlit/modules/workflow/adapters/workflow_compiler.py`:

(a) After the static method `_against_cut_ref` add:

```python
    @staticmethod
    async def _rendered(deps: RunDeps, phase: Any, table: dict[str, Any]) -> Any:
        """The prompt of the agent phase `phase`, rendered by the run's renderer from `table` as `phase` reads it."""
        return deps.render(phase, await WorkflowCompiler._against_cut_ref(deps, phase, table))

    @staticmethod
    async def _result(deps: RunDeps, runner: Any, phase: Any, loop: int, table: dict[str, Any], rendered: Any) -> Any:
        """The result of the agent phase `phase` at `loop`: the adopted result when the run carries an adoption of it and
        `runner` adopts it, else what `runner` runs from `table` and `rendered`."""
        adoption = deps.take_adoption(phase.name, loop)
        adopt = getattr(runner, "adopt", None)
        adopted = None
        if adoption is not None and adopt is not None:
            adopted = await ThreadBridge.call_step(
                adopt, {"phase": phase, "context": table, "source_run": adoption.source_run, "floor": adoption.floor})
        if adopted is not None:
            return adopted.result
        return await ThreadBridge.call_agent(runner.run, phase, table, rendered)
```

(b) Replace the whole inner `async def agent_phase(...)` of `_build` (from its `async def` line through its last
`yield nxt`, i.e. up to the blank line before `async def step_phase`) with:

```python
        async def agent_phase(phase: str, loop: int, pool: ContextPool, memory: ContextQueue):
            """Run the agent phase `phase` through the run's agent runner, or adopt its recorded result; pool the result
            and queue the next turn, a loop back with feedback, or the same turn again.

            A phase that does not block never stops the walk: when its render, run or adoption fails, the warning
            `advisory step '<phase>' failed: <detail>` (an `AgentPhaseFailed`'s detail, else `<class>: <text>`) is
            appended to the run's warnings, nothing is pooled, no loop back is taken and the next turn is queued. For
            every phase a busy journal propagates, an interrupted limit wait queues the same turn again and a
            `BaseException` that is not an `Exception` propagates.
            """
            deps = WorkflowCompiler._enter(phase)
            compiled = deps.compiled or own["compiled"]
            p = deps.workflow.phase(phase)
            runner = deps.agent_runner
            if runner is None:
                raise EngineError("is an agent phase, but no agent runner was injected", phase=phase)
            if deps.render is None:
                raise EngineError("is an agent phase, but no prompt renderer was injected", phase=phase)
            table = PoolCodec.binding_table(pool, memory, phase)
            if not p.blocks:
                warning: str | None = None
                result: Any = None
                try:
                    rendered = await WorkflowCompiler._rendered(deps, p, table)
                    result = await WorkflowCompiler._result(deps, runner, p, loop, table, rendered)
                except JournalBusy:
                    raise
                except LimitWaitInterrupted:
                    yield compiled.turn_for(phase, loop, deps.turn_allowance)
                    return
                except AgentPhaseFailed as failed:
                    warning = failed.detail
                except Exception as error:
                    warning = f"{type(error).__name__}: {error}"
                if warning is None:
                    yield ContextItem(id=phase, description=f"{phase} result", content=ContextCodec.encode(result))
                else:
                    deps.warnings.append(f"advisory step '{phase}' failed: {warning}")
                nxt = compiled.after(phase, 0 if phase in fresh_loop_after else loop, deps.turn_allowance)
                if nxt is not None:
                    yield nxt
                return
            rendered = await WorkflowCompiler._rendered(deps, p, table)
            try:
                result = await WorkflowCompiler._result(deps, runner, p, loop, table, rendered)
            except JournalBusy:
                raise
            except AgentPhaseFailed as failure:
                goto = p.loop_back(loop)
                if goto is not None:
                    yield ContextItem(content={"for": goto.phase, "from": phase, "detail": failure.detail})
                    yield compiled.turn_for(goto.phase, loop + 1, deps.turn_allowance)
                    return
                raise Escalated(phase, failure.detail, result=failure.result) from failure
            except LimitWaitInterrupted:
                yield compiled.turn_for(phase, loop, deps.turn_allowance)
                return
            except Exception as error:
                raise Escalated(phase, f"{type(error).__name__}: {error}") from error
            yield ContextItem(id=phase, description=f"{phase} result", content=ContextCodec.encode(result))
            nxt = compiled.after(phase, 0 if phase in fresh_loop_after else loop, deps.turn_allowance)
            if nxt is not None:
                yield nxt
```

The blocking path is today's code with the adoption and the run moved into `_result` and the render into
`_rendered`: the render still happens outside the `try` (a render error still propagates raw, and the carried adoption
is still not taken: `test_a_render_error_propagates_and_nothing_is_dispatched` pins both), and the adoption is still
taken after the render.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; uv run pytest tests/modules/workflow/adapters/ -q`
Expected: PASS, every existing test of `test_workflow_compiler.py` and `test_pygents_engine.py` unchanged.

- [ ] **Step 5: Run the gates**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 6: Check the card's promises once more**

Run: `git diff --stat "$BASE"..HEAD -- unlit/modules/workflow/adapters/bundles unlit/bootstrap tests/scenario docs/project/engine-deviations.md`,
`$BASE` being the value of the implement brief's `## base_branch` section.
Expected: no output (none of them changed).

Run: `grep -rn "^\s*#" unlit/modules/workflow/application/logic/engine_notes.py unlit/modules/workflow/application/logic/phase_role.py`
Expected: no output.

- [ ] **Step 7: Commit (the card's commit)**

```bash
git add unlit/modules/workflow/adapters/workflow_compiler.py tests/modules/workflow/adapters/test_workflow_compiler.py
git commit -m "workflow: the engine notes, a step's role and its time limit" \
  -m "An advisory agent step (blocks = false) that fails is a warning and the walk goes on; the card's engine notes, a step's role, model and time limit reach the brief and the launcher (earlier commits of this card)." \
  -m "Where the card and the code differ (the code wins): answer_critic covers validate_spec and validate_plan (both answer CriticResult, judged by critic_blockers_gate); NOTES also holds the four no_ notes compose_flow sets since 07.1.11 (seventeen entries); answer_explore claims no gate reads verification.typecheck or lint and promises nothing about full_suite against the brief's verification section; review_facts_tagged says a wrong plan_hash is only warned on (plan_hash_gate never blocks); EngineError is domain/errors.py's; phase_role takes values, not a loader (guard no-callbacks), so base_role names the bundle and the runner loads it; a laid-over RoleBundle is a model_copy; a harness_map entry for the role's name still wins over a step's model (resolve_target unchanged)." \
  -m "Turned compose_flow tests, each to a stricter value: test_an_own_agent_step_becomes_a_phase_table (five rows), test_a_built_in_table_is_laid_over_its_bundled_one (spec with its own prompt), test_a_step_with_its_own_prompt_is_adapted_and_not_told, test_written_inputs_are_kept_as_written (a notes column). test_timeout_for gained a declared column, None on every existing row." \
  -m "Plan-Hash: $PLAN_HASH"
```

---

## Self-review against the spec

**Spec coverage.**

| Spec | Task |
|---|---|
| §4.1 `engine_notes.py`: heading, lead, seventeen notes in order, `None` for `()`, the unknown-name `EngineError` | 1 |
| §4.2 `compose_brief` `instructions` and `notes`, `INSTRUCTIONS_HEADING`, unchanged when blank, docstrings | 2 |
| §3 `phase_role` takes values (guard `no-callbacks`): `base_role` + `phase_role`, the runner loads | 3, 6 |
| §4.3 `base_role` (five cases) and `phase_role`: identity, bundled base, reviewer base renamed, prompt, model | 3 |
| §4.4 `compose_flow` notes pass, `plan_hash`, order before `_give_feedback`, docstring | 5 |
| §4.5 `timeout_for(..., declared=None)` | 4 |
| §4.6 runner: `harnesses()` first, one load of `base_role`'s name, `phase_role`, brief parts, the limit, unknown note fails the phase, a missing reviewer records nothing, docstring | 6 |
| §4.7 walk `launcher_timeout` with `declared` | 7 |
| §4.8 advisory agent phases; blocking unchanged; wiring faults still raise | 9 |
| §4.9 `check` skips a no-bundle role whose phases all have a prompt; `names()` at most once | 8 |
| §6.1-§6.9 tests | 1, 2, 3, 5, 4, 6, 7, 8, 9 respectively |
| §6.4 turned tests | 5 (Step 1) |
| §8 gates and the commit message | every task's gate step; Task 9 Step 7 |

**Placeholder scan.** No step says "TBD", "similar to", or describes code without showing it. The only prose edits
are docstring re-wraps (Task 7 Step 4c), whose new sentence is given verbatim.

**Type consistency.** `engine_notes(Sequence[str]) -> str | None` (Task 1) is called with `phase.notes:
tuple[str, ...]` (Task 6). `compose_brief(..., instructions: str | None, notes: str | None)` (Task 2) is called with
`phase.instructions` and `engine_notes(...)` (Task 6). `base_role(phase, bundles) -> str` (Task 3) is called with
`self._roles.names()`, and `phase_role(phase, base, default_harness)` (Task 3) with
`self._roles.load(base_role(...))` and `names.default` (Task 6); neither takes a callable. `timeout_for(name, overrides,
run_default, declared=None)` (Task 4) is called positionally with four arguments in Tasks 6 and 7.
`CountingRoleFiles.listed` (Task 8 Step 1) is read by Task 8's tests only.

**Review Focus.** Each line has its test in the owning task: 1 → Task 5 `test_plan_hash_comes_before_the_feedback_an_on_fail_adds`;
2 → Task 9 `test_an_advisory_agent_phase_lets_a_busy_journal_through` and
`test_an_advisory_agent_phase_runs_again_after_an_interrupted_limit_wait`; 3 → Task 3
`test_a_model_for_a_harness_the_policy_lacks_is_added`; 4 → Task 6 second row of
`test_an_own_step_with_a_model_is_dispatched_on_it`; 5 → Task 8 second row of
`test_check_still_refuses_a_role_that_is_no_bundle_without_a_prompt` and `test_check_loads_a_bundled_role_with_a_prompt`.
<!-- task-pipeline: validated -->
