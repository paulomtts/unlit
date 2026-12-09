# 07.1.12 workflow: the engine notes, a step's role and its time limit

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
