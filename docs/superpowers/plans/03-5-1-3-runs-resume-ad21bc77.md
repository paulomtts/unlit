# 03.5.1.3 runs: resume selection, orphan attempts and the dry-run plan

Card `ad21bc77`, story S1 ("What `runs` stands on") of milestone 5, after card `7cccc24d` (03.5.1.2, the repository,
branch and run id rules). Parent design: `docs/superpowers/specs/2026-12-03-phase-03-milestone-5-runs-design.md` (cited
as **M5**), and the phase design `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (cited as **P3**),
sections 5 (l. 95-120), 6 (l. 121-163) and 7 (l. 164-205). Source: `am` at `74cc2a0`, `/home/mtts/Code/agent-manager-pin`
(read only, never imported).

## 1. Goal

Bring over the rest of `am`'s `src/agent_manager/runs.py` (l. 187-431) as pure rules of the `runs` module:

| `am` name (`runs.py` line) | What it does | `unlit` place |
|---|---|---|
| `NotResumableError` (73) | `resume` found the run, and nothing in it can be picked up | `runs/domain/errors.py` |
| `CheckpointMismatchError` (83) | `resume` found a checkpoint saved under another workflow digest | `runs/domain/errors.py` |
| `HarnessOverride` (206), `with_harness_override` (213) | a run with `resume --harness-timeout` replacing both recorded timeouts | `logic/harness_override.py` |
| `gate_context` (228) | the four gate parameters a walk binds | `logic/gate_context.py` |
| `select_resumable` (248) | the one subtask of a run in flight, or a refusal | `logic/resume_selection.py` |
| `orphan_attempts` (296) | the attempts recorded `started` with no end | `logic/resume_selection.py` |
| `continuable_checkpoint` (315) | its rule only: a saved checkpoint is continued when its digest is the task's and it holds a turn | `logic/continuable_checkpoint.py` (`pending_phase`, `is_continuable`) |
| `DryRunPlan` (333) | the plan `--dry-run` prints: levels, then the integrate plan | `runs/domain/dry_run.py` |
| `compute_dry_run_plan` (346) | that plan, from a milestone's census | `logic/dry_run_plan.py` |
| `integration.integration_branch` (73), `integration.merge_order` (78) (`am`'s `integration.py`) | the integrate branch's name and the stories' merge order, which the plan needs now | `logic/integration_order.py` |

`RunnerFactory` (187) is **not** brought over (section 4.9, Finding 5). Replace this card's rows of
`docs/project/engine-test-map/test_runs.md`, and the rows of `test_cli.md` whose subject is `select_resumable` or
`orphan_attempts` (section 6).

## 2. Inherited constraints

- Placement by the profile, not `am`'s folders; pure rules in `application/logic/` (one file per rule) or `domain/`; the
  world behind a port with an adapter; sequences in `application/services/` (M5 l. 56-61, l. 81-84). This card adds
  **no** port, adapter, service, controller use case or `contract/` name: all its code is pure.
- A port lands in the card whose own code first uses it; the dead-code guard refuses a `Protocol` in
  `application/ports/` that no other application file names (M5 l. 79-80; `docs/project/testing.md` l. 398). This is
  why `RunnerFactory` and the "latest open checkpoint" read are not here.
- Other modules only through their `contract/` (M5 l. 62-66). This card imports nothing from `workflow`, `runstore`,
  `harness` or `board` at all: the cycle `runs → workflow → runstore → runs` (`test_runs.md` Finding 4) forbids a
  `runs` adapter over `workflow`, and no rule here needs one.
- The engine speaks as `unlit` (P3 §5; M5 l. 95-97): a text a person sees writes `unlit status <id>` where `am` wrote
  `agent-manager status <id>`. No other word changes.
- An obvious fixable defect is fixed and recorded in `docs/project/engine-deviations.md`; a text that a recording
  carries and that changes is recorded there too (precedent: "The stale-branch ref and the scratch folder are named for
  unlit"). Section 6.4.
- Tests reshaped to `docs/project/testing.md`: each in its folder's tier, Given/When/Then tables with an `id` per row, no
  private name, nothing skipped, no wall clock; one map file per `am` test file, every `Findings` entry ends with what
  closes it (M5 l. 124-132; `CLAUDE.md`).
- `application/logic/` may import only its module's `application/logic/` and `domain/`, `kernel/`, `kernel/logic/`, and
  no library (so no `pydantic` import in logic; calling `.model_copy` on a `Run` from `domain/` is fine). Its tests may
  import test code from `tests/modules/runs/` only (`uv run xarch where`).
- No `#` comments in `unlit/` or `tests/`; contract-only docstrings (no `am`, no history, no implementation notes);
  `tests/scenario/` untouched; never loosen the profile, a guard, a gate or a test (`CLAUDE.md`).
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green.

## 3. Placement (each checked with `uv run xarch where`)

| File | Part; tier and file of its test |
|---|---|
| `unlit/modules/runs/domain/errors.py` (modify) | domain; unit, `tests/modules/runs/domain/test_errors.py` (modify) |
| `unlit/modules/runs/domain/dry_run.py` (new) | domain; unit, `tests/modules/runs/domain/test_dry_run.py` |
| `unlit/modules/runs/application/logic/gate_context.py` | logic; unit, `tests/modules/runs/application/logic/test_gate_context.py` |
| `unlit/modules/runs/application/logic/harness_override.py` | logic; unit, `.../logic/test_harness_override.py` |
| `unlit/modules/runs/application/logic/resume_selection.py` | logic; unit, `.../logic/test_resume_selection.py` |
| `unlit/modules/runs/application/logic/continuable_checkpoint.py` | logic; unit, `.../logic/test_continuable_checkpoint.py` |
| `unlit/modules/runs/application/logic/integration_order.py` | logic; unit, `.../logic/test_integration_order.py` |
| `unlit/modules/runs/application/logic/dry_run_plan.py` | logic; unit, `.../logic/test_dry_run_plan.py` |
| `tests/modules/runs/builders.py` (modify) | support: builders of the run tree (section 5.0) |

Every test of this card is a unit test: each proves a pure rule or a value by calling it, with no port in sight
(the unit tier's litmus, `xarch where`). No fake is used or added.

## 4. Observable behavior

### 4.1 The two resume refusals (`runs/domain/errors.py`)

```python
class NotResumableError(RuntimeError): ...
class CheckpointMismatchError(RuntimeError): ...
```

- Each is built with one message string and `str(error)` is that message.
- Both are `RuntimeError`s, as `BaseBranchError` is, and neither is a `ValueError` (Finding 1 of `test_runs.md`: no
  shared `CliError` base exists that `runs` may name).
- They are distinct types: neither is a subclass of the other, nor of `BaseBranchError`. `type(error).__name__` is
  `NotResumableError` / `CheckpointMismatchError` (the envelope's `type` is the class name, a frozen contract).
- `CheckpointMismatchError` is not a subclass of `workflow`'s `CheckpointMismatch` (a `workflow` domain name `runs`
  may not import; `workflow`'s contract publishes the result `CheckpointMismatched` instead). Finding 7.
- Docstrings, contract only. `NotResumableError`: "The run was found, and it holds nothing `resume` can pick up; the
  message names why." `CheckpointMismatchError`: "A checkpoint `resume` would continue was saved under another digest
  of the workflow; nothing was run or recorded."

### 4.2 `gate_context` (`logic/gate_context.py`)

`gate_context(commands: Sequence[str], allow_no_verification: bool) -> dict[str, Any]` returns, with exactly these keys
in this order:

```python
{"suite_cmds": list(commands), "allow_no_verification": bool(allow_no_verification),
 "caller_provided": False, "provided_verification": None}
```

- `suite_cmds` is a new list each call (a tuple in gives a list out; changing the returned list never changes the
  argument).
- `allow_no_verification` is a real `bool`: a truthy stand-in (`1`, `"yes"`) gives `True`, a falsy one (`0`, `""`)
  gives `False`, checked with `is`.

### 4.3 `with_harness_override` (`logic/harness_override.py`)

- `HarnessOverride = tuple[float | None, Mapping[str, float]]`: `(run default, per-phase map)`, as `resume
  --harness-timeout` parses it (the parsing is card `37e1719b`'s).
- `with_harness_override(run: Run, override: HarnessOverride | None) -> Run`:
  - `override is None` → returns `run` itself (`is`).
  - otherwise a copy of `run` whose `config.harness_timeout` is the override's default (`None` included) and whose
    `config.harness_timeouts` is `dict(per_phase)`: both replaced, never merged (a bare `(600.0, {})` clears the recorded
    map). Every other field of the run and of its config is unchanged; `run` itself is not changed.
  - The map is copied: changing the caller's mapping afterwards does not change the result.
  - Values are not validated here (the flag parser refuses a non-positive value, card `37e1719b`), as in `am`.

### 4.4 `select_resumable` and `orphan_attempts` (`logic/resume_selection.py`)

`select_resumable(run: Run) -> tuple[StoryRun, SubtaskRun]`. A subtask is in flight when its status is `started` or
`stopped`. Subtasks are walked in tree order (stories in order, each story's subtasks in order).

- Exactly one in flight → `(its story, it)`, the very objects of the tree (`is`).
- None in flight → `NotResumableError` with exactly:

  ``run {run.id!r} has no subtask recorded 'started' or 'stopped', so there is no work in flight to pick up (found:
  {found}); `unlit status {run.id}` shows the run as it stands``

  (one line), where `found` is `", ".join(f"{card_id}={status}")` over every subtask in tree order, or `no subtask at
  all` when the run has no subtask (no story, or stories with none). A status reads as the model holds it (`cancelled`
  is already `canceled`).
- More than one in flight → `NotResumableError` with exactly:

  ``run {run.id!r} has {n} subtasks recorded 'started' or 'stopped' ({cards}), and `resume` drives one subtask the way
  `run --card` does; `unlit status {run.id}` shows all of them``

  (one line), where `cards` is `", ".join(card_id)` of the in-flight subtasks in tree order.
- The messages differ from `am`'s only by `unlit status` for `agent-manager status` (deviation, section 6.4).

`orphan_attempts(subtask: SubtaskRun) -> list[tuple[PhaseRun, Attempt]]`: every attempt whose status is `started`,
paired with its phase, in tree order (phases in order, each phase's attempts in order), the very objects (`is`).
Attempts `ok`, `schema_invalid`, `gate_failed`, `harness_error` are never returned. No phase or no attempt → `[]`.

### 4.5 The continuable-checkpoint rule (`logic/continuable_checkpoint.py`)

`am`'s `continuable_checkpoint(store, card_id)` reads the store and judges the row. The read needs a port that has no
user in this card (the resume helpers, card `8742a042`, own it), so only the judgment comes over, as two pure functions
over the values a saved checkpoint holds (its `digest` and its `agent` state, the dict `Agent.to_dict()` gives):

- `pending_phase(agent: Mapping[str, Any]) -> str | None`: the next turn is `agent["current_turn"]` when present and
  truthy, else the first item of `agent["queue"]` when present and non-empty, else none; a missing key counts as empty.
  Returns that turn's `kwargs["phase"]`, or `None` when there is no turn. A turn without `kwargs` or `kwargs.phase`
  raises `KeyError` (as `am`). At most three statements in the body (the `no-duplicates` guard's floor is four; it must
  not read as a twin of `workflow`'s `NextTurn.of`).
- `is_continuable(digest: str, agent: Mapping[str, Any], task_digest: str) -> bool`: `False` when `digest !=
  task_digest` (decided first: the agent is then not read, so a malformed agent under another digest gives `False`, not
  `KeyError`); else `pending_phase(agent) is not None`.

A row that is not continuable means a relaunch starts the card from its first phase; it is never a refusal (that is the
caller's, card `8742a042`). Finding 6.

### 4.6 `DryRunPlan` (`runs/domain/dry_run.py`)

```python
@dataclass(frozen=True)
class DryRunPlan:
    levels: list[dict[str, Any]]
    integrate: dict[str, Any]
```

Plain data (not `pydantic`), fields in exactly that order, compared by value, frozen. Docstring: "`levels` is one row per
dispatch level and `integrate` the integrate plan, each in the key order `--dry-run` prints."

### 4.7 The integration order (`logic/integration_order.py`)

`am` keeps these in `integration.py`; the milestone's integration (card `da5cbc72`, 03.5.3.2) reuses them from here
and does not redo them (Finding 8).

- `integration_branch(branch_prefix: str) -> str` → `f"{branch_prefix}-integrate"`.
- `merge_order(stories: Iterable[StoryPlan], branch_prefix: str, base_branch: str) -> list[tuple[StoryPlan, str]]`:
  `stories` is read once into a list; levels from `compute_integrate_levels` over **every** story (done or not), each
  level in census order; a story with no subtasks is left out; each kept story paired with `story_tip(story,
  stories_by_id, branch_prefix, base_branch)` over all the stories. The caller runs `assert_no_blocker_cycles` first.

### 4.8 `compute_dry_run_plan` (`logic/dry_run_plan.py`)

```python
def compute_dry_run_plan(stories: Iterable[StoryPlan], *, repo_dir: Path, branch_prefix: str,
                         base_branch: str, max_concurrent: int) -> DryRunPlan
```

In this order:

1. `stories = list(stories)` (a one-shot iterator gives the same plan as the list).
2. `assert_no_blocker_cycles(stories)` before any geometry: a cycle raises `DependencyCycleError` whose message holds
   `#<a> -> #<b> -> #<a>`.
3. `levels = compute_levels(stories)`; `stories_by_id` over **all** stories (closed ones included, so a story blocked by
   a finished story roots on that story's tip).
4. One level row per level, keys in order: `{"level": index, "concurrent": min(len(level), max_concurrent), "stories":
   [...]}`. One story row per story of the level, keys in order: `story` (id), `title`, `root` (`story_root(...).branch`),
   `subtasks` (one row per `remaining_subtasks(story)`, keys `id`, `title`, `status`, `branch` (`subtask_branch`),
   `base` (`stack_bases(...)[subtask.id]`, computed over the full ordered list, so a done first subtask still anchors the
   second)), and, only when `root.kind == "merged"`, a last key `merged_from: list(root.blockers)` (in-milestone
   blockers in `blocked_by` order). The key is absent from every other row. A story with two or more in-milestone
   blockers is not refused here.
5. `integrate = {"branch": integration_branch(prefix), "worktree": str(worktree_for(repo_dir, branch)), "order":
   [{"story": story.id, "tip": tip} for story, tip in merge_order(stories, prefix, base_branch)]}`.

- `repo_dir` is only joined onto, never read; it must be absolute: a relative one raises `worktree_for`'s
  `ValueError("worktree_for needs an absolute repo_dir, got ...")` (Finding 3 of `test_runs.md`; every caller passes a
  located root).
- `max_concurrent` below 1 is the caller's refusal (card `6770729a`); here it is used as given.
- Empty census → `DryRunPlan(levels=[], integrate={"branch": "<prefix>-integrate", "worktree": ..., "order": []})`.

### 4.9 `RunnerFactory`: not brought over

In `am`, `RunnerFactory` builds the `AgentPhaseRunner` a card run hands to the walk, and is the seam tests replace to
launch no harness. In `unlit`, the phase runner is built inside `workflow` (`WorkflowController.walk_subtask` through
`WalkService`), which `runs` reaches through its `SubtaskWalker` port (M5 l. 67), and the seam that launches no harness
is `harness`'s launcher. A `RunnerFactory` port here would have no application user (the dead-code guard refuses it)
and no type to return (`AgentPhaseRunner` and `Store` have no `runs` home). The card run (`0a562e16`, 03.5.6.1) decides
whether `runs` needs any such seam. Finding 5.

## 5. Tests

All tables are Given/When/Then with an `id` per row. Unit tier for all of them (section 3). Asserts compare whole
values where `am` did.

### 5.0 Builders (`tests/modules/runs/builders.py`, add)

Built with the `runs` domain models only (`from unlit.modules.runs.domain.models import ...`):

- `an_attempt(n: int, status: str = "ok") -> Attempt` with a `Dispatch(harness="claude", model="m", role="r",
  cwd=Path("/w"), prompt_path=Path("/w/p"), result_path=Path("/w/r"))`.
- `a_phase_run(name: str, status: str = "done", attempts: list[Attempt] | None = None) -> PhaseRun`, `kind="agent"`.
- `a_subtask_run(card_id: str, status: str = "started", phases: list[PhaseRun] | None = None) -> SubtaskRun`,
  `branch=f"m1/task-{card_id}"`, `base_branch="main"`.
- `a_story_run(card_id: str, subtasks: list[SubtaskRun]) -> StoryRun`, `title=f"story {card_id}"`, `level=0`.
- `a_run(stories: list[StoryRun] | None = None, config: RunConfig | None = None) -> Run`, `id="20261006T120000Z-eee43099"`,
  `workflow="task"`, `repo_dir=Path("/repo")`, `base_branch="main"`, `branch_prefix="m1"`, `status="escalated"`.

### 5.1 `tests/modules/runs/domain/test_errors.py` (add)

- `test_a_resume_refusal_carries_its_message_and_is_a_runtime_error` — rows `not-resumable` (`NotResumableError`),
  `checkpoint-mismatch` (`CheckpointMismatchError`): given `error = cls("why")`, then `str(error) == "why"`,
  `isinstance(error, RuntimeError)`, `not isinstance(error, ValueError)`, `type(error).__name__ == cls.__name__`.
- `test_the_resume_refusals_are_distinct_types` — neither of the two is a subclass of the other, nor of
  `BaseBranchError`, and `BaseBranchError` is a subclass of neither.

### 5.2 `tests/modules/runs/domain/test_dry_run.py` (new)

- `test_a_dry_run_plan_is_a_frozen_dataclass_of_levels_then_integrate` — `dataclasses.is_dataclass(DryRunPlan)`; field
  names `["levels", "integrate"]`; two plans with equal values are equal; assigning `plan.levels = []` raises
  `dataclasses.FrozenInstanceError`.

### 5.3 `tests/modules/runs/application/logic/test_gate_context.py` (new)

- `test_gate_context_binds_the_four_gate_parameters` — rows: `one-command` (`["uv run pytest"]`, `False`) → the whole
  dict of 4.2 with `suite_cmds == ["uv run pytest"]`; `a-tuple-of-two` (`("a", "b")`, `True`) → `["a", "b"]`, `True`;
  `no-commands` (`[]`, `False`) → `[]`. Also `list(result) == ["suite_cmds", "allow_no_verification",
  "caller_provided", "provided_verification"]`.
- `test_gate_context_reads_allow_no_verification_as_a_bool` — rows `one` (`1` → `True`), `zero` (`0` → `False`),
  `empty-text` (`""` → `False`), `some-text` (`"yes"` → `True`): `result["allow_no_verification"] is expected`.
- `test_gate_context_hands_a_new_list` — given `commands = ["a"]`, appending to `result["suite_cmds"]` leaves `commands
  == ["a"]`.

### 5.4 `tests/modules/runs/application/logic/test_harness_override.py` (new)

Given `a_run(config=RunConfig(harness_timeout=900.0, harness_timeouts={"implement": 3600.0}))`:

- `test_no_override_keeps_the_run_itself` — `with_harness_override(run, None) is run`.
- `test_an_override_replaces_both_recorded_timeouts_wholesale` — rows `default-only-clears-the-map` (`(600.0, {})` →
  `(600.0, {})`), `map-only-clears-the-default` (`(None, {"plan": 120.0})` → `(None, {"plan": 120.0})`),
  `both` (`(60.0, {"review": 90.0})` → `(60.0, {"review": 90.0})`); then `replaced.config.max_concurrent_stories ==
  run.config.max_concurrent_stories`, `(replaced.id, replaced.status) == (run.id, run.status)`, and the original still
  holds `(900.0, {"implement": 3600.0})`.
- `test_the_override_map_is_copied` — `per_phase = {"plan": 120.0}`; after the call `per_phase["plan"] = 1.0`; the
  result still holds `{"plan": 120.0}`.

### 5.5 `tests/modules/runs/application/logic/test_resume_selection.py` (new)

- `test_select_resumable_returns_the_one_subtask_in_flight` — rows `started-after-a-done-story` (story `story-1` with
  `card-1=done`, story `story-2` with `card-2=started` → `story-2`, `card-2`), `stopped-after-a-done-story` (same with
  `stopped`), `a-lone-started` (`story-1` with `card-1=started`); then `story.card_id == expected` and `subtask is` the
  in-flight object.
- `test_select_resumable_refuses_a_run_with_nothing_in_flight` — exact message (4.4), with `run.id
  "20261006T120000Z-eee43099"`, rows: `done` (`card-1=done` → `found: card-1=done`), `escalated` (`card-1=escalated`),
  `done-and-escalated` (`card-1=done, card-2=escalated` in one story → `found: card-1=done, card-2=escalated`),
  `failed-and-pending` (two stories → `card-1=failed, card-2=pending`), `legacy-cancelled` (status `"cancelled"` →
  `card-1=canceled`), `no-story` (`stories=[]` → `found: no subtask at all`), `stories-without-subtasks` (one story,
  no subtasks → `no subtask at all`). Each message ends ``; `unlit status 20261006T120000Z-eee43099` shows the run as it
  stands`` and holds no `agent-manager` and no `run --milestone`.
- `test_select_resumable_refuses_more_than_one_subtask_in_flight` — exact message (4.4), rows
  `two-started-in-one-story` (`card-1`, `card-2` started → `2 subtasks recorded 'started' or 'stopped' (card-1,
  card-2)`), `started-and-stopped-across-stories`, `three-in-flight` (→ `3 subtasks ... (card-1, card-2, card-3)`).
- `test_orphan_attempts_are_exactly_the_attempts_recorded_started` — rows: `am-shape` (phases `explore` done with
  attempts `1 gate_failed`, `2 ok`; `spec` started with `1 started`; `implement` started with `1 harness_error`, `2
  started` → `[(spec, its attempt 1), (implement, its attempt 2)]`, compared by identity of each element),
  `every-terminal-status` (one phase with `ok`, `schema_invalid`, `gate_failed`, `harness_error` → `[]`), `no-phases`
  (→ `[]`), `a-phase-without-attempts` (→ `[]`).

### 5.6 `tests/modules/runs/application/logic/test_continuable_checkpoint.py` (new)

A turn is written `{"kwargs": {"phase": name, "loop": 0}}`.

- `test_pending_phase_is_the_turn_in_flight_else_the_queue_head` — rows: `turn-in-flight-wins`
  (`current_turn=turn("plan")`, `queue=[turn("implement")]` → `"plan"`), `queue-head` (`current_turn=None`, `queue=[
  turn("implement"), turn("review")]` → `"implement"`), `empty-turn-reads-as-none` (`current_turn={}`, `queue=[turn(
  "implement")]` → `"implement"`), `no-current-turn-key` (`{"queue": [turn("spec")]}` → `"spec"`), `empty-queue`
  (`current_turn=None`, `queue=[]` → `None`), `no-keys` (`{}` → `None`).
- `test_pending_phase_refuses_a_turn_without_a_phase` — rows `no-kwargs` (`{"current_turn": {"x": 1}}`), `no-phase`
  (`{"queue": [{"kwargs": {"loop": 0}}]}`): `pytest.raises(KeyError)`.
- `test_a_checkpoint_is_continuable_only_under_the_task_digest_with_a_turn_left` — `task_digest = "d1"`; rows:
  `parked` (`"d1"`, queue `[turn("implement")]` → `True`), `another-digest` (`"d0"`, same agent → `False`),
  `escalated-with-no-turn` (`"d1"`, `{"current_turn": None, "queue": []}` → `False`), `escalated-still-holding-a-turn`
  (`"d1"`, `current_turn=turn("review")` → `True`), `another-digest-with-a-malformed-turn` (`"d0"`,
  `{"current_turn": {"x": 1}}` → `False`, no `KeyError`).

### 5.7 `tests/modules/runs/application/logic/test_integration_order.py` (new)

Story and subtask ids from `a_card_uuid` (branches and bases need card ids); expected tips from `story_tip` /
`subtask_branch`.

- `test_the_integration_branch_is_the_prefix_dash_integrate` — rows `m3` → `m3-integrate`, `nested` (`m3/x` →
  `m3/x-integrate`).
- `test_merge_order_pairs_each_story_with_subtasks_with_its_tip_in_integrate_order` — rows: `blocker-first` (`b`
  blocked by `a`, census `[b, a]` → `[a, b]`), `census-order-within-a-level` (`a`, `b`, `c` independent → `[a, b, c]`),
  `done-stories-included` (`a` done with its subtasks done, `b` todo → both), `a-story-without-subtasks-is-left-out`
  (`a` with no subtasks, `b` → `[b]`), `one-shot-iterator` (`iter([a, b])` → same as the list), `empty` (→ `[]`). Each
  element is `(story, tip)` with `tip == story_tip(story, by_id, "m3", "main")`.

### 5.8 `tests/modules/runs/application/logic/test_dry_run_plan.py` (new)

`PLAN_REPO = Path("/repo")`, prefix `m3`, base `main`, default `max_concurrent=4`; ids `a_card_uuid(f"{n:08x}")`,
subtasks via `a_subtask_plan(id, status, title=f"subtask {n}")`, stories via `a_story_plan(id, blocked_by, status,
subtasks)`.

- `test_compute_dry_run_plan_computes_levels_bases_roots_and_the_integrate_plan` — `am`'s case (l. 240-301): `a` with
  subtasks `11 done`, `12 todo`; `b` with `21` blocked by `a`. Expected `DryRunPlan` equal as a whole: level 0 holds `a`
  with root `main` and only subtask `12`, whose base is `11`'s branch; level 1 holds `b` rooted on `a`'s tip (`12`'s
  branch) with base the same; `integrate == {"branch": "m3-integrate", "worktree":
  "/repo/.claude/worktrees/m3-integrate", "order": [{"story": a.id, "tip": a-tip}, {"story": b.id, "tip": b-tip}]}`.
- `test_compute_dry_run_plan_bounds_each_level_by_max_concurrent` — four stories, the fourth blocked by the first; rows
  `bound-1` → `[1, 1]`, `bound-2` → `[2, 1]`, `bound-10` → `[3, 1]`.
- `test_compute_dry_run_plan_checks_for_blocker_cycles_first` — `a` blocked by `b`, `b` by `a` → `DependencyCycleError`
  whose message holds `f"#{a.id} -> #{b.id} -> #{a.id}"`.
- `test_compute_dry_run_plan_marks_only_merged_roots_with_merged_from` — `c` blocked by `[b.id, "outside", a.id]`:
  `root == "m3/base-00000003"`, `merged_from == [b.id, a.id]`, the row's keys are `["story", "title", "root",
  "subtasks", "merged_from"]`, and `a`'s and `b`'s rows have no `merged_from`.
- `test_compute_dry_run_plan_accepts_a_one_shot_iterator` — `plan(iter([a, b])) == plan([a, b])`.
- `test_compute_dry_run_plan_over_an_empty_census` — the empty plan of 4.8.
- `test_a_story_blocked_by_a_finished_story_roots_on_its_tip` (added) — `a` done with subtask `11 done`, `b` todo with
  `21`, blocked by `a`: `levels` is one level, index 0, holding only `b`, whose `root` and `21`'s `base` are `11`'s
  branch; `integrate["order"]` names `a` then `b`.
- `test_compute_dry_run_plan_refuses_a_relative_repo_dir` (added) — `repo_dir=Path("repo")` → `ValueError` matching
  `needs an absolute repo_dir`.

## 6. The maps and documents

### 6.1 `docs/project/engine-test-map/test_runs.md`

- `Source:` line: add card `ad21bc77`.
- Abbreviations (add): `RE` is `tests/modules/runs/domain/test_errors.py`, `DR` is
  `tests/modules/runs/domain/test_dry_run.py`, `GC` is `tests/modules/runs/application/logic/test_gate_context.py`,
  `HO` is `.../logic/test_harness_override.py`, `DP` is `.../logic/test_dry_run_plan.py`, `IO` is
  `.../logic/test_integration_order.py`, `CC` is `.../logic/test_continuable_checkpoint.py` (written out in full, as the
  existing abbreviations are).
- `## Where each name went`: replace the row "the rest (...) | card `ad21bc77`" by one row per name of the table of
  section 1, plus `RunnerFactory` (187) → "not brought over (Finding 5)".
- `## Tests`, the 18 rows of this card:

| `am` test (line) | verdict | `unlit` test | note |
|---|---|---|---|
| `test_gate_context_shape:73` | moved | `GC::test_gate_context_binds_the_four_gate_parameters` | rows `one-command`, `a-tuple-of-two`, `no-commands` |
| `test_gate_context_coerces_allow_no_verification_to_bool:82` | reshaped | `GC::test_gate_context_reads_allow_no_verification_as_a_bool` | four rows |
| `test_runner_factory_is_a_keyword_only_protocol:88` | left | — | not brought over: the phase runner is built inside `workflow` (Finding 5) |
| `test_cli_error_subclasses_share_the_moved_base:160` | reshaped | `RE::test_a_resume_refusal_carries_its_message_and_is_a_runtime_error` | `RuntimeError`, no `CliError` (Findings 1, 7); `HANDLED` is card `76c49443`'s |
| `test_default_runner_factory_stays_in_cli:168` | left | — | no runner factory in `unlit` (Finding 5); `runs` imports no `cli/`, held by `xarch check --strict` |
| `test_resume_error_types_are_defined_in_runs:176` | reshaped | `RE::test_a_resume_refusal_carries_its_message_and_is_a_runtime_error`, `RE::test_the_resume_refusals_are_distinct_types` | not a `workflow` `CheckpointMismatch` (Finding 7) |
| `test_dry_run_plan_is_a_plain_dataclass_of_levels_then_integrate:229` | reshaped | `DR::test_a_dry_run_plan_is_a_frozen_dataclass_of_levels_then_integrate` | the plan lives in `domain/`, its computation in `logic/` |
| `test_compute_dry_run_plan_computes_levels_bases_roots_and_the_integrate_plan:240` | moved | `DP::test_compute_dry_run_plan_computes_levels_bases_roots_and_the_integrate_plan` | |
| `test_compute_dry_run_plan_bounds_each_level_by_the_passed_max_concurrent:304` | moved | `DP::test_compute_dry_run_plan_bounds_each_level_by_max_concurrent` | |
| `test_compute_dry_run_plan_checks_for_blocker_cycles_first:319` | moved | `DP::test_compute_dry_run_plan_checks_for_blocker_cycles_first` | |
| `test_compute_dry_run_plan_marks_only_merged_roots_with_merged_from:331` | moved | `DP::test_compute_dry_run_plan_marks_only_merged_roots_with_merged_from` | |
| `test_compute_dry_run_plan_accepts_a_one_shot_iterator:346` | moved | `DP::test_compute_dry_run_plan_accepts_a_one_shot_iterator` | |
| `test_compute_dry_run_plan_over_an_empty_census:353` | moved | `DP::test_compute_dry_run_plan_over_an_empty_census` | |
| `test_compute_dry_run_plan_runs_in_a_fresh_interpreter_that_imported_runs_first:364` | left | — | no import cycle to guard: the plan imports only `runs`' own logic; the layering is held by `xarch check --strict` |
| `test_checkpoint_resume_phase_stays_in_cli:427` | left | — | `checkpoint_resume_phase` is the `resume` command's, card 03.5.8.3; no `cli` re-export exists |
| `test_with_harness_override_none_keeps_the_run:446` | moved | `HO::test_no_override_keeps_the_run_itself` | |
| `test_with_harness_override_replaces_both_values_wholesale:460` | moved | `HO::test_an_override_replaces_both_recorded_timeouts_wholesale` | |
| `test_with_harness_override_copies_the_map:475` | moved | `HO::test_the_override_map_is_copied` | |

- `added` rows (appended to `## Tests`): `GC::test_gate_context_hands_a_new_list`,
  `IO::test_the_integration_branch_is_the_prefix_dash_integrate`,
  `IO::test_merge_order_pairs_each_story_with_subtasks_with_its_tip_in_integrate_order` (Finding 8),
  `DP::test_a_story_blocked_by_a_finished_story_roots_on_its_tip`,
  `DP::test_compute_dry_run_plan_refuses_a_relative_repo_dir` (Finding 3),
  `CC::test_pending_phase_is_the_turn_in_flight_else_the_queue_head`,
  `CC::test_pending_phase_refuses_a_turn_without_a_phase`,
  `CC::test_a_checkpoint_is_continuable_only_under_the_task_digest_with_a_turn_left` (Finding 6).
- Rows `:379` and `:408` stay `left`, `card 03.5.7.2`.

### 6.2 Findings added to `test_runs.md` (each ends with a closing the meta-test accepts)

5. `RunnerFactory` is not brought over: `unlit` builds the phase runner inside `workflow` (`walk_subtask`), which `runs`
   reaches through `SubtaskWalker`, and the seam that launches no harness is `harness`'s launcher; a port here would
   have no application user and no type to return. Closed by card `0a562e16`.
6. `continuable_checkpoint` is split: the judgment (`pending_phase`, `is_continuable`) is here; the read of the latest
   open checkpoint of a card across runs, for the task workflow, and the return of that row (`runstore`'s contract has
   no such use case yet) belong to the resume helpers, which add the read to a `runs` port and the use case to
   `runstore`'s contract. `test_cli.md`'s row `test_continuable_checkpoint_is_the_open_matching_row_or_none:8751` stays
   `left` until then. Closed by card `8742a042`.
7. `NotResumableError` and `CheckpointMismatchError` are `RuntimeError`s, and `CheckpointMismatchError` is not a
   subclass of `workflow`'s `CheckpointMismatch` (a `workflow` domain name `runs` may not import; `workflow` answers a
   mismatch with the result `CheckpointMismatched`). The envelope keys on the class name, so what a person sees does not
   change. Closed by card `76c49443`.
8. `integration_branch` and `merge_order` (`am`'s `integration.py` l. 73-98) land in `logic/integration_order.py`
   because the dry-run plan needs them; the milestone's integration reuses them and maps their `test_integration` rows.
   Closed by card `da5cbc72`.
9. `select_resumable`'s refusals name `unlit status <id>` where `am` named `agent-manager status <id>` (P3 §5); the
   replay's `as_unlit` renames the word `am`, not `agent-manager`, so `contract_resume`'s recorded refusal differs
   (`engine-deviations.md`, "`resume`'s refusals name `unlit status`"). The replay.

### 6.3 `docs/project/engine-test-map/test_cli.md`

- `Source:` line: add card `ad21bc77`.
- Abbreviations (add, after the `watch` line): "For `resume`: `RSL` is
  `tests/modules/runs/application/logic/test_resume_selection.py`."
- Rows (each from `left` to the verdict given):

| `am` test (line) | verdict | `unlit` test | note |
|---|---|---|---|
| `test_select_resumable_returns_the_single_started_subtask:468` | reshaped | `RSL::test_select_resumable_returns_the_one_subtask_in_flight` | row `started-after-a-done-story` |
| `test_select_resumable_refuses_a_run_with_nothing_in_flight:479` | reshaped | `RSL::test_select_resumable_refuses_a_run_with_nothing_in_flight` | row `done`; `unlit status` (`test_runs.md` Finding 9) |
| `test_select_resumable_refuses_an_escalated_subtask_by_name:493` | reshaped | `RSL::test_select_resumable_refuses_a_run_with_nothing_in_flight` | row `escalated` |
| `test_select_resumable_refuses_more_than_one_subtask_in_flight:506` | reshaped | `RSL::test_select_resumable_refuses_more_than_one_subtask_in_flight` | row `two-started-in-one-story` |
| `test_orphan_attempts_are_exactly_the_ones_recorded_started:539` | reshaped | `RSL::test_orphan_attempts_are_exactly_the_attempts_recorded_started` | row `am-shape` |
| `test_select_resumable_on_pygents_returns_a_lone_stopped_subtask:8546` | reshaped | `RSL::test_select_resumable_returns_the_one_subtask_in_flight` | row `stopped-after-a-done-story` |
| `test_select_resumable_on_pygents_still_returns_a_lone_started_subtask:8557` | reshaped | `RSL::test_select_resumable_returns_the_one_subtask_in_flight` | row `a-lone-started` |
| `test_select_resumable_on_pygents_refuses_nothing_in_flight_without_the_relaunch_remedy:8567` | reshaped | `RSL::test_select_resumable_refuses_a_run_with_nothing_in_flight` | row `done-and-escalated` (no `run --milestone`) |
| `test_select_resumable_on_pygents_refuses_a_lone_escalated_subtask:8582` | reshaped | `RSL::test_select_resumable_refuses_a_run_with_nothing_in_flight` | row `escalated` |
| `test_select_resumable_on_pygents_refuses_a_started_and_a_stopped_subtask_together:8592` | reshaped | `RSL::test_select_resumable_refuses_more_than_one_subtask_in_flight` | row `started-and-stopped-across-stories` |

- `test_not_resumable_is_a_cli_error_and_rides_the_handled_tuple:461` stays `left`; its note becomes "`HANDLED` is the
  `run` command's envelope, card 03.5.8.5; the type is `RuntimeError` (`test_runs.md` Finding 7)".
- `test_continuable_checkpoint_is_the_open_matching_row_or_none:8751` stays `left`; its note becomes "the read is card
  03.5.4.2's (`test_runs.md` Finding 6); the judgment is
  `tests/modules/runs/application/logic/test_continuable_checkpoint.py::test_a_checkpoint_is_continuable_only_under_the_task_digest_with_a_turn_left`".
- The `checkpoint_resume_phase` rows (`:8651`-`:8719`) are not this card's: they stay `left`, `resume`: milestone 5.

### 6.4 `docs/project/engine-deviations.md` (new section, at the end)

`## \`resume\`'s refusals name \`unlit status\``, in the file's shape:

- **`am`.** `select_resumable`'s two refusals end ``; `agent-manager status <run>` shows the run as it stands`` /
  ``... shows all of them``.
- **`unlit`.** They name `` `unlit status <run>` ``: the engine speaks as `unlit` (P3 §5); `as_unlit` renames only the
  word `am`.
- **Differs from.** `contract_resume` (`commands[7]`, the refusal of a run with nothing in flight). The `unlit` pin is
  `tests/modules/runs/application/logic/test_resume_selection.py::test_select_resumable_refuses_a_run_with_nothing_in_flight`.
- **Commit.** The hash of the commit that lands `resume_selection.py` (written by the maps task, which commits after it).
- **Milestone 5.** The replay must expect `` `unlit status <run:1>` `` where the recording says `` `agent-manager status
  <run:1>` ``.

### 6.5 `docs/project/engine-test-map/README.md`

- `## Milestone 5: the files mapped`: the `test_runs.md` row's Card becomes `` `7cccc24d`, `ad21bc77` ``, its counts
  32 tests, 23 mapped, 9 left, and Added counted from the file as written (1 + the 8 of 6.1 = 9). Add a row
  `[test_cli.md](test_cli.md) | tests/test_cli.py, its milestone-5 rows | 7cccc24d, ad21bc77 | 13 | 13 | 0 | 0` and
  one sentence: the row counts only the `test_cli` rows milestone-5 cards have mapped (three by `7cccc24d`, ten by
  `ad21bc77`); later cards add theirs.
- `## Not yet brought over`, source row `5, runs`: "`runs.py`'s `RunnerFactory`, `with_harness_override`,
  `gate_context`, the resume selection and the dry-run plan (l. 187-431)" becomes "`runs.py`'s `RunnerFactory` (l. 187;
  [test_runs.md](test_runs.md#findings) Finding 5)"; `integration.py` stays listed (only l. 73-98 came over; add "(its
  `integration_branch` and `merge_order` are in `runs`, [test_runs.md](test_runs.md#findings) Finding 8)").
- Test-file row `5`: `tests/test_runs.py (its card 03.5.1.3 and 03.5.7.2 rows)` becomes `tests/test_runs.py (its card
  03.5.6.1, 03.5.7.2 and 03.5.8.3 rows)`.

## 7. Out of scope

- The read of the latest open checkpoint, a `runs` port over `runstore` for it, and returning the row
  (`continuable_checkpoint`'s I/O half): card `8742a042` (03.5.4.2, the resume helpers).
- `checkpoint_resume_phase`, the `resume` command, parsing `--harness-timeout`, raising `CheckpointMismatchError` with
  its message: card `37e1719b` (03.5.8.3).
- `RunnerFactory` or any seam replacing it: card `0a562e16` (03.5.6.1).
- The dry run as a command and `dry_run_payload` (`test_runs.md` rows `:379`, `:408`), `already_done_entries`: card
  `f809f3cb` (03.5.7.2).
- The integration itself (`IntegrateSuccess`, `IntegrateEscalation`, the merges): card `da5cbc72` (03.5.3.2), which
  reuses 4.7.
- The envelope (`HANDLED`, exit codes): card `76c49443` (03.5.8.5). Refusing `max_concurrent < 1`, resolving
  `--repo-dir`: card `6770729a` (03.5.8.4).
- The settings port: card `579575a7` (03.5.1.4).
- Cutting the import cycle `runs → workflow → runstore → runs` (Finding 4): the maintainer's call.
- Any controller use case, `contract/` name, `cli/` code or composition-root wiring; anything under `tests/scenario/`.

## 8. Tasks for the planner

Each task ends with the three gates green and uses the writing-plans format. A suggested cut:

1. **Errors and builders.** 4.1 with 5.1; the run-tree builders of 5.0 (used by tasks 2 and 3). Produces
   `NotResumableError(message)`, `CheckpointMismatchError(message)`, `an_attempt`, `a_phase_run`, `a_subtask_run`,
   `a_story_run`, `a_run`.
2. **Gate context and harness override.** 4.2 with 5.3; 4.3 with 5.4.
3. **Resume selection and the continuable rule.** 4.4 with 5.5; 4.5 with 5.6.
4. **The dry-run plan.** 4.6 with 5.2; 4.7 with 5.7; 4.8 with 5.8. Produces `DryRunPlan`, `integration_branch`,
   `merge_order`, `compute_dry_run_plan`.
5. **Maps and documents** (section 6), checked by `tests/architecture/test_map_rows_name_real_tests.py` and
   `test_findings_name_their_closing.py`; the deviation's commit hash is task 3's.

Review Focus candidates for the plan (inputs a person will hit that the `am` tests did not pin): a subtask whose status
was stored with the legacy spelling `cancelled` (the refusal names `canceled`); a run with stories but no subtasks (`no
subtask at all`); a story blocked by a story that is already done (it roots on that story's tip and the done story still
joins the merge order); a checkpoint whose `current_turn` is an empty dict (the queue head is the next turn); a
checkpoint under another digest whose agent state is malformed (not continuable, no `KeyError`).

---

# 03.5.1.3 runs: resume selection, orphan attempts and the dry-run plan — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bring over the rest of `am`'s `runs.py` (l. 187-431) and `integration.py`'s `integration_branch`/`merge_order` as pure rules and values of the `runs` module, with their tests and test maps.

**Architecture:** Every piece is pure: two errors and one frozen dataclass in `unlit/modules/runs/domain/`, six rule files in `unlit/modules/runs/application/logic/`. No port, adapter, service, controller use case or `contract/` name is added, and nothing is imported from `workflow`, `runstore`, `harness` or `board`. Every test is a unit test; run-tree builders are added to `tests/modules/runs/builders.py`.

**Tech Stack:** Python 3.13, pydantic (only in `domain/models.py`, already there), pytest, ruff, `xarch` (`uv run xarch where`, `uv run xarch check --strict`).

**Spec:** `docs/superpowers/specs/03-5-1-3-runs-resume-ad21bc77.md` (prepended above).

## Global Constraints

- Gates, all three green at the end of every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` stay); the `xarch` guard `no-comments` enforces it.
- Docstrings state the contract only: no `am`, no history, no implementation notes, no comparison.
- `application/logic/` imports only its module's `application/logic/` and `domain/`, `kernel/`, `kernel/logic/`, and no library (no `pydantic` import there; calling `.model_copy` on a `Run` is fine).
- Tests of `application/logic/` may import test code from `tests/modules/runs/` only.
- A text a person sees writes `unlit status <id>` where `am` wrote `agent-manager status <id>`; no other word changes.
- `tests/scenario/` is never edited; the `am` pin (`/home/mtts/Code/agent-manager-pin`) is read only.
- Never loosen the profile, a guard, a gate or an existing test.
- Tests are tables (`pytest.mark.parametrize("a, b", [pytest.param(..., id="...")])`) with an `id` per row; no wall clock, nothing skipped, no private name imported; no `if`/`for` statement in a table test's body.
- `ruff.toml`: line length 140; `PT` style (names as one comma-separated string, rows as a list); public non-test functions need a return annotation (`ANN201`).
- Each Findings entry of a map ends with a closing `tests/architecture/test_findings_name_their_closing.py` accepts; each non-`left` row names tests that exist (`tests/architecture/test_map_rows_name_real_tests.py`). Map aliases must be one or two capital letters (the meta-test does not read a longer one).

## Review Focus

1. A subtask stored with the legacy status `cancelled`: the refusal names it `canceled` — `test_select_resumable_refuses_a_run_with_nothing_in_flight` row `legacy-cancelled` (Task 3).
2. A run with stories but no subtasks: the refusal says `no subtask at all`, it does not crash or print `found: )` — row `stories-without-subtasks` (Task 3).
3. A story blocked by a story already done: it roots on that story's tip, and the done story still joins the merge order — `test_a_story_blocked_by_a_finished_story_roots_on_its_tip` (Task 4).
4. A checkpoint whose `current_turn` is an empty dict: the queue head is the next turn — row `empty-turn-reads-as-none` (Task 3).
5. A checkpoint under another digest whose agent state is malformed: not continuable, no `KeyError` — row `another-digest-with-a-malformed-turn` (Task 3).

## Deviations from the spec made at planning

- **Alias `SR`, not `RSL`** (spec 6.3). `tests/architecture/test_map_rows_name_real_tests.py` reads an alias of one or two capital letters only (`[A-Z]{1,2}`); a reference `RSL::test_x` is never resolved, so a misspelt test name would pass unchecked. `SR` is unused in `test_cli.md`.
- **Finding 9 of `test_runs.md` closes with a link to `engine-deviations.md`** (spec 6.2 ends it with "The replay.", which `test_findings_name_their_closing.py` refuses). The accepted form is `Closed by [...](../engine-deviations.md#...)`.

## File Structure

| File | Responsibility |
|---|---|
| `unlit/modules/runs/domain/errors.py` (modify) | adds `NotResumableError`, `CheckpointMismatchError` |
| `unlit/modules/runs/domain/dry_run.py` (new) | `DryRunPlan` |
| `unlit/modules/runs/application/logic/gate_context.py` (new) | `gate_context` |
| `unlit/modules/runs/application/logic/harness_override.py` (new) | `HarnessOverride`, `with_harness_override` |
| `unlit/modules/runs/application/logic/resume_selection.py` (new) | `IN_FLIGHT`, `select_resumable`, `orphan_attempts` |
| `unlit/modules/runs/application/logic/continuable_checkpoint.py` (new) | `pending_phase`, `is_continuable` |
| `unlit/modules/runs/application/logic/integration_order.py` (new) | `integration_branch`, `merge_order` |
| `unlit/modules/runs/application/logic/dry_run_plan.py` (new) | `compute_dry_run_plan` |
| `tests/modules/runs/builders.py` (modify) | `an_attempt`, `a_phase_run`, `a_subtask_run`, `a_story_run`, `a_run` |
| `tests/modules/runs/domain/test_errors.py` (modify), `tests/modules/runs/domain/test_dry_run.py` (new) | unit tests of the domain additions |
| `tests/modules/runs/application/logic/test_{gate_context,harness_override,resume_selection,continuable_checkpoint,integration_order,dry_run_plan}.py` (new) | unit tests of the rules |
| `docs/project/engine-test-map/test_runs.md`, `test_cli.md`, `README.md`, `docs/project/engine-deviations.md` (modify) | maps and the deviation |

---

### Task 1: The two resume refusals and the run-tree builders

**Files:**
- Modify: `unlit/modules/runs/domain/errors.py` (append after `BaseBranchError`)
- Modify: `tests/modules/runs/domain/test_errors.py`
- Modify: `tests/modules/runs/builders.py`

**Interfaces:**
- Consumes: `Attempt`, `Dispatch`, `PhaseRun`, `Run`, `RunConfig`, `StoryRun`, `SubtaskRun` from `unlit/modules/runs/domain/models.py` (existing).
- Produces:
  - `NotResumableError(message: str)` and `CheckpointMismatchError(message: str)`, both `RuntimeError` subclasses, in `unlit.modules.runs.domain.errors`.
  - In `tests.modules.runs.builders`: `an_attempt(n: int, status: str = "ok") -> Attempt`, `a_phase_run(name: str, status: str = "done", attempts: list[Attempt] | None = None) -> PhaseRun`, `a_subtask_run(card_id: str, status: str = "started", phases: list[PhaseRun] | None = None) -> SubtaskRun`, `a_story_run(card_id: str, subtasks: list[SubtaskRun]) -> StoryRun`, `a_run(stories: list[StoryRun] | None = None, config: RunConfig | None = None) -> Run` (id `"20261006T120000Z-eee43099"`).

- [ ] **Step 1: Write the failing tests**

In `tests/modules/runs/domain/test_errors.py`, replace the import block

```python
from unlit.modules.runs.domain.errors import (
    BaseBranchError,
    CensusOrderError,
    DependencyCycleError,
    MilestoneNotFoundError,
    StoryBlockedError,
    StoryNotFoundError,
)
```

with

```python
from unlit.modules.runs.domain.errors import (
    BaseBranchError,
    CensusOrderError,
    CheckpointMismatchError,
    DependencyCycleError,
    MilestoneNotFoundError,
    NotResumableError,
    StoryBlockedError,
    StoryNotFoundError,
)
```

and append at the end of the file:

```python
@pytest.mark.parametrize("refusal, name", [
    pytest.param(NotResumableError, "NotResumableError", id="not-resumable"),
    pytest.param(CheckpointMismatchError, "CheckpointMismatchError", id="checkpoint-mismatch"),
])
def test_a_resume_refusal_carries_its_message_and_is_a_runtime_error(refusal, name):
    error = refusal("why")
    assert (str(error), isinstance(error, RuntimeError), isinstance(error, ValueError), type(error).__name__) == (
        "why", True, False, name,
    )


def test_the_resume_refusals_are_distinct_types():
    refusals = (NotResumableError, CheckpointMismatchError, BaseBranchError)
    assert [issubclass(one, other) for one in refusals for other in refusals if one is not other] == [False] * 6
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/modules/runs/domain/test_errors.py -q`
Expected: collection ERROR, `ImportError: cannot import name 'CheckpointMismatchError'`.

- [ ] **Step 3: Write the minimal implementation**

Append to `unlit/modules/runs/domain/errors.py`:

```python


class NotResumableError(RuntimeError):
    """The run was found, and it holds nothing `resume` can pick up; the message names why."""


class CheckpointMismatchError(RuntimeError):
    """A checkpoint `resume` would continue was saved under another digest of the workflow; nothing was run or
    recorded."""
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/modules/runs/domain/test_errors.py -q`
Expected: all pass.

- [ ] **Step 5: Add the run-tree builders**

In `tests/modules/runs/builders.py`, replace the first two lines

```python
from unlit.modules.runs.domain.census import StoryPlan, SubtaskPlan
from unlit.modules.runs.domain.published import CardNode
```

with

```python
from pathlib import Path

from unlit.modules.runs.domain.census import StoryPlan, SubtaskPlan
from unlit.modules.runs.domain.models import Attempt, Dispatch, PhaseRun, Run, RunConfig, StoryRun, SubtaskRun
from unlit.modules.runs.domain.published import CardNode
```

and append at the end of the file:

```python


def an_attempt(n: int, status: str = "ok") -> Attempt:
    return Attempt(
        n=n,
        status=status,
        dispatch=Dispatch(
            harness="claude", model="m", role="r", cwd=Path("/w"), prompt_path=Path("/w/p"), result_path=Path("/w/r"),
        ),
    )


def a_phase_run(name: str, status: str = "done", attempts: list[Attempt] | None = None) -> PhaseRun:
    return PhaseRun(name=name, kind="agent", status=status, attempts=list(attempts or []))


def a_subtask_run(card_id: str, status: str = "started", phases: list[PhaseRun] | None = None) -> SubtaskRun:
    return SubtaskRun(
        card_id=card_id, branch=f"m1/task-{card_id}", base_branch="main", status=status, phases=list(phases or []),
    )


def a_story_run(card_id: str, subtasks: list[SubtaskRun]) -> StoryRun:
    return StoryRun(card_id=card_id, title=f"story {card_id}", level=0, subtasks=subtasks)


def a_run(stories: list[StoryRun] | None = None, config: RunConfig | None = None) -> Run:
    return Run(
        id="20261006T120000Z-eee43099",
        workflow="task",
        repo_dir=Path("/repo"),
        base_branch="main",
        branch_prefix="m1",
        status="escalated",
        config=RunConfig() if config is None else config,
        stories=list(stories or []),
    )
```

The builders are first used in Tasks 2 and 3; until then `xarch check --strict` must still pass (builders are test support, not a fake, so the dead-code guard does not read them).

- [ ] **Step 6: Run the three gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. If `ruff check` reports import order (`I001`) in a file this task touched, fix the order by hand to match the error, never with a `noqa`.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runs/domain/errors.py tests/modules/runs/domain/test_errors.py tests/modules/runs/builders.py
git commit -m "feat(runs): NotResumableError, CheckpointMismatchError and the run-tree builders"
```

---

### Task 2: Gate context and harness override

**Files:**
- Create: `unlit/modules/runs/application/logic/gate_context.py`
- Create: `unlit/modules/runs/application/logic/harness_override.py`
- Test: `tests/modules/runs/application/logic/test_gate_context.py`
- Test: `tests/modules/runs/application/logic/test_harness_override.py`

**Interfaces:**
- Consumes: `a_run(stories=None, config=None) -> Run` (Task 1); `Run`, `RunConfig` from `unlit.modules.runs.domain.models`.
- Produces: `gate_context(commands: Sequence[str], allow_no_verification: bool) -> dict[str, Any]`; `HarnessOverride = tuple[float | None, Mapping[str, float]]`; `with_harness_override(run: Run, override: HarnessOverride | None) -> Run`.

- [ ] **Step 1: Write the failing gate-context test**

Create `tests/modules/runs/application/logic/test_gate_context.py`:

```python
import pytest

from unlit.modules.runs.application.logic.gate_context import gate_context


@pytest.mark.parametrize("commands, allow, suite", [
    pytest.param(["uv run pytest"], False, ["uv run pytest"], id="one-command"),
    pytest.param(("a", "b"), True, ["a", "b"], id="a-tuple-of-two"),
    pytest.param([], False, [], id="no-commands"),
])
def test_gate_context_binds_the_four_gate_parameters(commands, allow, suite):
    result = gate_context(commands, allow)
    assert result == {
        "suite_cmds": suite,
        "allow_no_verification": allow,
        "caller_provided": False,
        "provided_verification": None,
    }
    assert list(result) == ["suite_cmds", "allow_no_verification", "caller_provided", "provided_verification"]


@pytest.mark.parametrize("allow, expected", [
    pytest.param(1, True, id="one"),
    pytest.param(0, False, id="zero"),
    pytest.param("", False, id="empty-text"),
    pytest.param("yes", True, id="some-text"),
])
def test_gate_context_reads_allow_no_verification_as_a_bool(allow, expected):
    assert gate_context(["a"], allow)["allow_no_verification"] is expected


def test_gate_context_hands_a_new_list():
    commands = ["a"]
    gate_context(commands, False)["suite_cmds"].append("b")
    assert commands == ["a"]
```

- [ ] **Step 2: Run it to verify it fails**

Run: `uv run pytest tests/modules/runs/application/logic/test_gate_context.py -q`
Expected: collection ERROR, `ModuleNotFoundError: No module named 'unlit.modules.runs.application.logic.gate_context'`.

- [ ] **Step 3: Implement `gate_context`**

Create `unlit/modules/runs/application/logic/gate_context.py`:

```python
from collections.abc import Sequence
from typing import Any


def gate_context(commands: Sequence[str], allow_no_verification: bool) -> dict[str, Any]:
    """The four gate parameters a walk binds, in this key order: `suite_cmds` (a new list of `commands`),
    `allow_no_verification` (a real `bool` of the argument), `caller_provided` (`False`) and `provided_verification`
    (`None`)."""
    return {
        "suite_cmds": list(commands),
        "allow_no_verification": bool(allow_no_verification),
        "caller_provided": False,
        "provided_verification": None,
    }
```

- [ ] **Step 4: Run it to verify it passes**

Run: `uv run pytest tests/modules/runs/application/logic/test_gate_context.py -q`
Expected: 8 passed.

- [ ] **Step 5: Write the failing harness-override test**

Create `tests/modules/runs/application/logic/test_harness_override.py`:

```python
import pytest

from tests.modules.runs.builders import a_run
from unlit.modules.runs.application.logic.harness_override import with_harness_override
from unlit.modules.runs.domain.models import Run, RunConfig


def a_timed_run() -> Run:
    return a_run(config=RunConfig(harness_timeout=900.0, harness_timeouts={"implement": 3600.0}))


def test_no_override_keeps_the_run_itself():
    run = a_timed_run()
    assert with_harness_override(run, None) is run


@pytest.mark.parametrize("override, expected", [
    pytest.param((600.0, {}), (600.0, {}), id="default-only-clears-the-map"),
    pytest.param((None, {"plan": 120.0}), (None, {"plan": 120.0}), id="map-only-clears-the-default"),
    pytest.param((60.0, {"review": 90.0}), (60.0, {"review": 90.0}), id="both"),
])
def test_an_override_replaces_both_recorded_timeouts_wholesale(override, expected):
    run = a_timed_run()
    replaced = with_harness_override(run, override)
    assert (replaced.config.harness_timeout, replaced.config.harness_timeouts) == expected
    assert replaced.config.max_concurrent_stories == run.config.max_concurrent_stories
    assert (replaced.id, replaced.status) == (run.id, run.status)
    assert (run.config.harness_timeout, run.config.harness_timeouts) == (900.0, {"implement": 3600.0})


def test_the_override_map_is_copied():
    per_phase = {"plan": 120.0}
    replaced = with_harness_override(a_timed_run(), (None, per_phase))
    per_phase["plan"] = 1.0
    assert replaced.config.harness_timeouts == {"plan": 120.0}
```

- [ ] **Step 6: Run it to verify it fails**

Run: `uv run pytest tests/modules/runs/application/logic/test_harness_override.py -q`
Expected: collection ERROR, `ModuleNotFoundError: No module named 'unlit.modules.runs.application.logic.harness_override'`.

- [ ] **Step 7: Implement `with_harness_override`**

Create `unlit/modules/runs/application/logic/harness_override.py`:

```python
from collections.abc import Mapping

from unlit.modules.runs.domain.models import Run

HarnessOverride = tuple[float | None, Mapping[str, float]]
"""A resume's harness timeouts: `(run default, per-phase map)`. Applied, it replaces both of a run's recorded timeouts."""


def with_harness_override(run: Run, override: HarnessOverride | None) -> Run:
    """`run` itself when `override` is `None`; else a copy whose `config.harness_timeout` is the override's default
    (`None` included) and whose `config.harness_timeouts` is a copy of its map, both replaced, never merged. Every other
    field is kept, and `run` is not changed."""
    if override is None:
        return run
    default, per_phase = override
    config = run.config.model_copy(update={"harness_timeout": default, "harness_timeouts": dict(per_phase)})
    return run.model_copy(update={"config": config})
```

- [ ] **Step 8: Run it to verify it passes**

Run: `uv run pytest tests/modules/runs/application/logic/test_harness_override.py -q`
Expected: 5 passed.

- [ ] **Step 9: Check placement and run the gates**

Run: `uv run xarch where unlit/modules/runs/application/logic/gate_context.py` and `uv run xarch where unlit/modules/runs/application/logic/harness_override.py`
Expected: each says `part: application/logic/ in module 'runs'` and `tested by: unit tier: tests/modules/runs/application/logic/test_<name>.py`.

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 10: Commit**

```bash
git add unlit/modules/runs/application/logic/gate_context.py unlit/modules/runs/application/logic/harness_override.py \
  tests/modules/runs/application/logic/test_gate_context.py tests/modules/runs/application/logic/test_harness_override.py
git commit -m "feat(runs): gate_context and with_harness_override"
```

---

### Task 3: Resume selection, orphan attempts and the continuable rule

**Files:**
- Create: `unlit/modules/runs/application/logic/resume_selection.py`
- Create: `unlit/modules/runs/application/logic/continuable_checkpoint.py`
- Test: `tests/modules/runs/application/logic/test_resume_selection.py`
- Test: `tests/modules/runs/application/logic/test_continuable_checkpoint.py`

**Interfaces:**
- Consumes: `NotResumableError` (Task 1); `an_attempt`, `a_phase_run`, `a_subtask_run`, `a_story_run`, `a_run` (Task 1).
- Produces: `IN_FLIGHT: tuple[str, ...] = ("started", "stopped")`; `select_resumable(run: Run) -> tuple[StoryRun, SubtaskRun]`; `orphan_attempts(subtask: SubtaskRun) -> list[tuple[PhaseRun, Attempt]]`; `pending_phase(agent: Mapping[str, Any]) -> str | None`; `is_continuable(digest: str, agent: Mapping[str, Any], task_digest: str) -> bool`. Task 5 records the hash of this task's commit in `engine-deviations.md`.

- [ ] **Step 1: Write the failing resume-selection test**

Create `tests/modules/runs/application/logic/test_resume_selection.py`:

```python
import pytest

from tests.modules.runs.builders import a_phase_run, a_run, a_story_run, a_subtask_run, an_attempt
from unlit.modules.runs.application.logic.resume_selection import orphan_attempts, select_resumable
from unlit.modules.runs.domain.errors import NotResumableError
from unlit.modules.runs.domain.models import Run

NOTHING = (
    "run '20261006T120000Z-eee43099' has no subtask recorded 'started' or 'stopped', so there is no work in flight to"
    " pick up (found: {found}); `unlit status 20261006T120000Z-eee43099` shows the run as it stands"
)
MANY = (
    "run '20261006T120000Z-eee43099' has {n} subtasks recorded 'started' or 'stopped' ({cards}), and `resume` drives"
    " one subtask the way `run --card` does; `unlit status 20261006T120000Z-eee43099` shows all of them"
)


def a_run_of(*stories: tuple[str, list[tuple[str, str]]]) -> Run:
    return a_run([a_story_run(story, [a_subtask_run(card, status) for card, status in subtasks]) for story, subtasks in stories])


@pytest.mark.parametrize("stories, at, story_id", [
    pytest.param([("story-1", [("card-1", "done")]), ("story-2", [("card-2", "started")])], (1, 0), "story-2",
                 id="started-after-a-done-story"),
    pytest.param([("story-1", [("card-1", "done")]), ("story-2", [("card-2", "stopped")])], (1, 0), "story-2",
                 id="stopped-after-a-done-story"),
    pytest.param([("story-1", [("card-1", "started")])], (0, 0), "story-1", id="a-lone-started"),
])
def test_select_resumable_returns_the_one_subtask_in_flight(stories, at, story_id):
    run = a_run_of(*stories)
    story, subtask = select_resumable(run)
    assert (story.card_id, story is run.stories[at[0]], subtask is run.stories[at[0]].subtasks[at[1]]) == (story_id, True, True)


@pytest.mark.parametrize("stories, found", [
    pytest.param([("story-1", [("card-1", "done")])], "card-1=done", id="done"),
    pytest.param([("story-1", [("card-1", "escalated")])], "card-1=escalated", id="escalated"),
    pytest.param([("story-1", [("card-1", "done"), ("card-2", "escalated")])], "card-1=done, card-2=escalated",
                 id="done-and-escalated"),
    pytest.param([("story-1", [("card-1", "failed")]), ("story-2", [("card-2", "pending")])], "card-1=failed, card-2=pending",
                 id="failed-and-pending"),
    pytest.param([("story-1", [("card-1", "cancelled")])], "card-1=canceled", id="legacy-cancelled"),
    pytest.param([], "no subtask at all", id="no-story"),
    pytest.param([("story-1", [])], "no subtask at all", id="stories-without-subtasks"),
])
def test_select_resumable_refuses_a_run_with_nothing_in_flight(stories, found):
    with pytest.raises(NotResumableError) as caught:
        select_resumable(a_run_of(*stories))
    message = str(caught.value)
    assert (message, "agent-manager" in message, "run --milestone" in message) == (NOTHING.format(found=found), False, False)


@pytest.mark.parametrize("stories, n, cards", [
    pytest.param([("story-1", [("card-1", "started"), ("card-2", "started")])], 2, "card-1, card-2",
                 id="two-started-in-one-story"),
    pytest.param([("story-1", [("card-1", "started")]), ("story-2", [("card-2", "stopped")])], 2, "card-1, card-2",
                 id="started-and-stopped-across-stories"),
    pytest.param([("story-1", [("card-1", "started"), ("card-2", "stopped")]), ("story-2", [("card-4", "done"), ("card-3", "started")])],
                 3, "card-1, card-2, card-3", id="three-in-flight"),
])
def test_select_resumable_refuses_more_than_one_subtask_in_flight(stories, n, cards):
    with pytest.raises(NotResumableError) as caught:
        select_resumable(a_run_of(*stories))
    assert str(caught.value) == MANY.format(n=n, cards=cards)


@pytest.mark.parametrize("phases, expected", [
    pytest.param(
        [("explore", "done", [(1, "gate_failed"), (2, "ok")]), ("spec", "started", [(1, "started")]),
         ("implement", "started", [(1, "harness_error"), (2, "started")])],
        [(1, 0), (2, 1)], id="am-shape"),
    pytest.param([("plan", "done", [(1, "ok"), (2, "schema_invalid"), (3, "gate_failed"), (4, "harness_error")])], [],
                 id="every-terminal-status"),
    pytest.param([], [], id="no-phases"),
    pytest.param([("plan", "pending", [])], [], id="a-phase-without-attempts"),
])
def test_orphan_attempts_are_exactly_the_attempts_recorded_started(phases, expected):
    subtask = a_subtask_run("card-1", phases=[
        a_phase_run(name, status, [an_attempt(n, outcome) for n, outcome in attempts]) for name, status, attempts in phases
    ])
    found = orphan_attempts(subtask)
    assert [(id(phase), id(attempt)) for phase, attempt in found] == [
        (id(subtask.phases[p]), id(subtask.phases[p].attempts[a])) for p, a in expected
    ]
```

- [ ] **Step 2: Run it to verify it fails**

Run: `uv run pytest tests/modules/runs/application/logic/test_resume_selection.py -q`
Expected: collection ERROR, `ModuleNotFoundError: No module named 'unlit.modules.runs.application.logic.resume_selection'`.

- [ ] **Step 3: Implement the selection rules**

Create `unlit/modules/runs/application/logic/resume_selection.py`:

```python
from unlit.modules.runs.domain.errors import NotResumableError
from unlit.modules.runs.domain.models import Attempt, PhaseRun, Run, StoryRun, SubtaskRun

IN_FLIGHT = ("started", "stopped")
"""The subtask statuses `resume` picks up."""


def select_resumable(run: Run) -> tuple[StoryRun, SubtaskRun]:
    """The one subtask of `run` in flight (`started` or `stopped`) and its story, the very objects of the tree.

    No subtask in flight, or more than one, raises `NotResumableError`. The first message lists every subtask as
    `<card_id>=<status>` in tree order (`no subtask at all` when there is none); the second names the in-flight
    subtasks in tree order. Both end by pointing at `unlit status <run id>`.
    """
    in_flight = [(story, subtask) for story in run.stories for subtask in story.subtasks if subtask.status in IN_FLIGHT]
    if len(in_flight) == 1:
        return in_flight[0]
    if not in_flight:
        found = ", ".join(
            f"{subtask.card_id}={subtask.status}" for story in run.stories for subtask in story.subtasks
        ) or "no subtask at all"
        raise NotResumableError(
            f"run {run.id!r} has no subtask recorded 'started' or 'stopped', so there is no work in flight to pick up"
            f" (found: {found}); `unlit status {run.id}` shows the run as it stands"
        )
    cards = ", ".join(subtask.card_id for _story, subtask in in_flight)
    raise NotResumableError(
        f"run {run.id!r} has {len(in_flight)} subtasks recorded 'started' or 'stopped' ({cards}), and `resume` drives"
        f" one subtask the way `run --card` does; `unlit status {run.id}` shows all of them"
    )


def orphan_attempts(subtask: SubtaskRun) -> list[tuple[PhaseRun, Attempt]]:
    """Every attempt of `subtask` recorded `started`, paired with its phase, in tree order; the very objects."""
    return [(phase, attempt) for phase in subtask.phases for attempt in phase.attempts if attempt.status == "started"]
```

- [ ] **Step 4: Run it to verify it passes**

Run: `uv run pytest tests/modules/runs/application/logic/test_resume_selection.py -q`
Expected: 17 passed.

- [ ] **Step 5: Write the failing continuable-checkpoint test**

Create `tests/modules/runs/application/logic/test_continuable_checkpoint.py`:

```python
import pytest

from unlit.modules.runs.application.logic.continuable_checkpoint import is_continuable, pending_phase


def turn(phase: str) -> dict[str, dict[str, object]]:
    return {"kwargs": {"phase": phase, "loop": 0}}


@pytest.mark.parametrize("agent, phase", [
    pytest.param({"current_turn": turn("plan"), "queue": [turn("implement")]}, "plan", id="turn-in-flight-wins"),
    pytest.param({"current_turn": None, "queue": [turn("implement"), turn("review")]}, "implement", id="queue-head"),
    pytest.param({"current_turn": {}, "queue": [turn("implement")]}, "implement", id="empty-turn-reads-as-none"),
    pytest.param({"queue": [turn("spec")]}, "spec", id="no-current-turn-key"),
    pytest.param({"current_turn": None, "queue": []}, None, id="empty-queue"),
    pytest.param({}, None, id="no-keys"),
])
def test_pending_phase_is_the_turn_in_flight_else_the_queue_head(agent, phase):
    assert pending_phase(agent) == phase


@pytest.mark.parametrize("agent", [
    pytest.param({"current_turn": {"x": 1}}, id="no-kwargs"),
    pytest.param({"queue": [{"kwargs": {"loop": 0}}]}, id="no-phase"),
])
def test_pending_phase_refuses_a_turn_without_a_phase(agent):
    with pytest.raises(KeyError):
        pending_phase(agent)


@pytest.mark.parametrize("digest, agent, continuable", [
    pytest.param("d1", {"queue": [turn("implement")]}, True, id="parked"),
    pytest.param("d0", {"queue": [turn("implement")]}, False, id="another-digest"),
    pytest.param("d1", {"current_turn": None, "queue": []}, False, id="escalated-with-no-turn"),
    pytest.param("d1", {"current_turn": turn("review"), "queue": []}, True, id="escalated-still-holding-a-turn"),
    pytest.param("d0", {"current_turn": {"x": 1}}, False, id="another-digest-with-a-malformed-turn"),
])
def test_a_checkpoint_is_continuable_only_under_the_task_digest_with_a_turn_left(digest, agent, continuable):
    assert is_continuable(digest, agent, "d1") is continuable
```

- [ ] **Step 6: Run it to verify it fails**

Run: `uv run pytest tests/modules/runs/application/logic/test_continuable_checkpoint.py -q`
Expected: collection ERROR, `ModuleNotFoundError: No module named 'unlit.modules.runs.application.logic.continuable_checkpoint'`.

- [ ] **Step 7: Implement the continuable rule**

Create `unlit/modules/runs/application/logic/continuable_checkpoint.py` (keep `pending_phase` at two statements: the `no-duplicates` guard compares functions of four statements or more, and this one must not read as `workflow`'s `NextTurn.of`):

```python
from collections.abc import Mapping
from typing import Any


def pending_phase(agent: Mapping[str, Any]) -> str | None:
    """The phase of the next turn of `agent`, an agent's state as `Agent.to_dict()` gives it: the turn in flight
    (`current_turn`) when set and not empty, else the head of `queue`; a missing key counts as empty. `None` when there
    is no turn. A turn without `kwargs.phase` raises `KeyError`."""
    turn = agent.get("current_turn") or next(iter(agent.get("queue") or ()), None)
    return None if turn is None else turn["kwargs"]["phase"]


def is_continuable(digest: str, agent: Mapping[str, Any], task_digest: str) -> bool:
    """Whether a saved checkpoint is continued: its `digest` is `task_digest` and its `agent` still holds a turn. Under
    another digest the answer is `False` and `agent` is not read."""
    return digest == task_digest and pending_phase(agent) is not None
```

- [ ] **Step 8: Run it to verify it passes**

Run: `uv run pytest tests/modules/runs/application/logic/test_continuable_checkpoint.py -q`
Expected: 13 passed.

- [ ] **Step 9: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. If `xarch check --strict` reports `no-duplicates` for `pending_phase`, it has grown past three statements: bring it back to the two above.

- [ ] **Step 10: Commit**

```bash
git add unlit/modules/runs/application/logic/resume_selection.py unlit/modules/runs/application/logic/continuable_checkpoint.py \
  tests/modules/runs/application/logic/test_resume_selection.py tests/modules/runs/application/logic/test_continuable_checkpoint.py
git commit -m "feat(runs): select_resumable, orphan_attempts and the continuable-checkpoint rule"
```

---

### Task 4: The dry-run plan

**Files:**
- Create: `unlit/modules/runs/domain/dry_run.py`
- Create: `unlit/modules/runs/application/logic/integration_order.py`
- Create: `unlit/modules/runs/application/logic/dry_run_plan.py`
- Test: `tests/modules/runs/domain/test_dry_run.py`
- Test: `tests/modules/runs/application/logic/test_integration_order.py`
- Test: `tests/modules/runs/application/logic/test_dry_run_plan.py`

**Interfaces:**
- Consumes (existing): `assert_no_blocker_cycles(stories: list[StoryPlan]) -> None` (`logic/assert_no_blocker_cycles.py`); `compute_levels`, `compute_integrate_levels` (`logic/story_levels.py`); `story_root`, `story_tip`, `stack_bases`, `subtask_branch` (`logic/stack_geometry.py`); `remaining_subtasks` (`logic/story_doneness.py`); `worktree_for(repo_dir: Path, branch: str) -> Path` (`logic/worktree_path.py`); `StoryPlan`, `SubtaskPlan` (`domain/census.py`); builders `a_card_uuid`, `a_story_plan(id, blocked_by=None, status="todo", subtasks=None)`, `a_subtask_plan(id, status="todo", title=None)`.
- Produces: `DryRunPlan(levels: list[dict[str, Any]], integrate: dict[str, Any])` in `unlit.modules.runs.domain.dry_run`; `integration_branch(branch_prefix: str) -> str` and `merge_order(stories: Iterable[StoryPlan], branch_prefix: str, base_branch: str) -> list[tuple[StoryPlan, str]]` in `logic/integration_order.py`; `compute_dry_run_plan(stories: Iterable[StoryPlan], *, repo_dir: Path, branch_prefix: str, base_branch: str, max_concurrent: int) -> DryRunPlan` in `logic/dry_run_plan.py`.

- [ ] **Step 1: Write the failing `DryRunPlan` test**

Create `tests/modules/runs/domain/test_dry_run.py`:

```python
import dataclasses

import pytest

from unlit.modules.runs.domain.dry_run import DryRunPlan


def test_a_dry_run_plan_is_a_frozen_dataclass_of_levels_then_integrate():
    plan = DryRunPlan(levels=[{"level": 0}], integrate={"branch": "m3-integrate"})
    assert dataclasses.is_dataclass(DryRunPlan)
    assert [field.name for field in dataclasses.fields(DryRunPlan)] == ["levels", "integrate"]
    assert plan == DryRunPlan(levels=[{"level": 0}], integrate={"branch": "m3-integrate"})
    with pytest.raises(dataclasses.FrozenInstanceError):
        plan.levels = []
```

- [ ] **Step 2: Run it to verify it fails**

Run: `uv run pytest tests/modules/runs/domain/test_dry_run.py -q`
Expected: collection ERROR, `ModuleNotFoundError: No module named 'unlit.modules.runs.domain.dry_run'`.

- [ ] **Step 3: Implement `DryRunPlan`**

Create `unlit/modules/runs/domain/dry_run.py`:

```python
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class DryRunPlan:
    """`levels` is one row per dispatch level and `integrate` the integrate plan, each in the key order `--dry-run`
    prints."""

    levels: list[dict[str, Any]]
    integrate: dict[str, Any]
```

- [ ] **Step 4: Run it to verify it passes**

Run: `uv run pytest tests/modules/runs/domain/test_dry_run.py -q`
Expected: 1 passed.

- [ ] **Step 5: Write the failing integration-order test**

Create `tests/modules/runs/application/logic/test_integration_order.py`:

```python
import pytest

from tests.modules.runs.builders import a_card_uuid, a_story_plan, a_subtask_plan
from unlit.modules.runs.application.logic.integration_order import integration_branch, merge_order
from unlit.modules.runs.application.logic.stack_geometry import story_tip
from unlit.modules.runs.domain.census import SubtaskPlan

A_ID = a_card_uuid("0000000a")
B_ID = a_card_uuid("0000000b")
C_ID = a_card_uuid("0000000c")


def a_task(hex8: str, status: str = "todo") -> SubtaskPlan:
    return a_subtask_plan(a_card_uuid(hex8), status, title=f"task {hex8}")


A = a_story_plan(A_ID, subtasks=[a_task("aaaa0001")])
B = a_story_plan(B_ID, subtasks=[a_task("bbbb0001")])
C = a_story_plan(C_ID, subtasks=[a_task("cccc0001")])
B_AFTER_A = a_story_plan(B_ID, [A_ID], subtasks=[a_task("bbbb0001")])
A_DONE = a_story_plan(A_ID, status="done", subtasks=[a_task("aaaa0001", "done"), a_task("aaaa0002", "done")])
A_EMPTY = a_story_plan(A_ID, subtasks=[])


@pytest.mark.parametrize("prefix, branch", [
    pytest.param("m3", "m3-integrate", id="m3"),
    pytest.param("m3/x", "m3/x-integrate", id="nested"),
])
def test_the_integration_branch_is_the_prefix_dash_integrate(prefix, branch):
    assert integration_branch(prefix) == branch


@pytest.mark.parametrize("given, census, expected", [
    pytest.param([B_AFTER_A, A], [B_AFTER_A, A], [A, B_AFTER_A], id="blocker-first"),
    pytest.param([A, B, C], [A, B, C], [A, B, C], id="census-order-within-a-level"),
    pytest.param([A_DONE, B], [A_DONE, B], [A_DONE, B], id="done-stories-included"),
    pytest.param([A_EMPTY, B], [A_EMPTY, B], [B], id="a-story-without-subtasks-is-left-out"),
    pytest.param(iter([A, B_AFTER_A]), [A, B_AFTER_A], [A, B_AFTER_A], id="one-shot-iterator"),
    pytest.param([], [], [], id="empty"),
])
def test_merge_order_pairs_each_story_with_subtasks_with_its_tip_in_integrate_order(given, census, expected):
    by_id = {story.id: story for story in census}
    assert merge_order(given, "m3", "main") == [(story, story_tip(story, by_id, "m3", "main")) for story in expected]
```

- [ ] **Step 6: Run it to verify it fails**

Run: `uv run pytest tests/modules/runs/application/logic/test_integration_order.py -q`
Expected: collection ERROR, `ModuleNotFoundError: No module named 'unlit.modules.runs.application.logic.integration_order'`.

- [ ] **Step 7: Implement the integration order**

Create `unlit/modules/runs/application/logic/integration_order.py`:

```python
from collections.abc import Iterable

from unlit.modules.runs.application.logic.stack_geometry import story_tip
from unlit.modules.runs.application.logic.story_levels import compute_integrate_levels
from unlit.modules.runs.domain.census import StoryPlan


def integration_branch(branch_prefix: str) -> str:
    """`<branch_prefix>-integrate`: the one branch every story tip is merged into."""
    return f"{branch_prefix}-integrate"


def merge_order(stories: Iterable[StoryPlan], branch_prefix: str, base_branch: str) -> list[tuple[StoryPlan, str]]:
    """Each story that has subtasks, paired with its `story_tip`, in integrate order.

    `stories` is read once. Levels come from `compute_integrate_levels` over every story, finished or not, each level
    in census order; a story with no subtasks is left out. Run `assert_no_blocker_cycles` first.
    """
    stories = list(stories)
    stories_by_id = {story.id: story for story in stories}
    return [
        (story, story_tip(story, stories_by_id, branch_prefix, base_branch))
        for level in compute_integrate_levels(stories)
        for story in level
        if story.subtasks
    ]
```

- [ ] **Step 8: Run it to verify it passes**

Run: `uv run pytest tests/modules/runs/application/logic/test_integration_order.py -q`
Expected: 8 passed.

- [ ] **Step 9: Write the failing dry-run-plan test**

Create `tests/modules/runs/application/logic/test_dry_run_plan.py`:

```python
from collections.abc import Iterable
from pathlib import Path

import pytest

from tests.modules.runs.builders import a_card_uuid, a_story_plan, a_subtask_plan
from unlit.modules.runs.application.logic.dry_run_plan import compute_dry_run_plan
from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
from unlit.modules.runs.domain.census import StoryPlan, SubtaskPlan
from unlit.modules.runs.domain.dry_run import DryRunPlan
from unlit.modules.runs.domain.errors import DependencyCycleError

PLAN_REPO = Path("/repo")


def plan_id(n: int) -> str:
    return a_card_uuid(f"{n:08x}")


def plan_subtask(n: int, status: str = "todo") -> SubtaskPlan:
    return a_subtask_plan(plan_id(n), status, title=f"subtask {n}")


def plan_story(n: int, subtasks: list[SubtaskPlan], blocked_by: list[str] | None = None, status: str = "todo") -> StoryPlan:
    return a_story_plan(plan_id(n), blocked_by, status, subtasks)


def plan(stories: Iterable[StoryPlan], max_concurrent: int = 4, repo_dir: Path = PLAN_REPO) -> DryRunPlan:
    return compute_dry_run_plan(stories, repo_dir=repo_dir, branch_prefix="m3", base_branch="main", max_concurrent=max_concurrent)


def branch(subtask: SubtaskPlan) -> str:
    return subtask_branch("m3", subtask)


def test_compute_dry_run_plan_computes_levels_bases_roots_and_the_integrate_plan():
    a = plan_story(1, [plan_subtask(11, "done"), plan_subtask(12)])
    b = plan_story(2, [plan_subtask(21)], blocked_by=[plan_id(1)])
    assert plan([a, b]) == DryRunPlan(
        levels=[
            {
                "level": 0,
                "concurrent": 1,
                "stories": [
                    {
                        "story": a.id,
                        "title": a.title,
                        "root": "main",
                        "subtasks": [
                            {
                                "id": plan_id(12),
                                "title": "subtask 12",
                                "status": "todo",
                                "branch": branch(a.subtasks[1]),
                                "base": branch(a.subtasks[0]),
                            },
                        ],
                    },
                ],
            },
            {
                "level": 1,
                "concurrent": 1,
                "stories": [
                    {
                        "story": b.id,
                        "title": b.title,
                        "root": branch(a.subtasks[-1]),
                        "subtasks": [
                            {
                                "id": plan_id(21),
                                "title": "subtask 21",
                                "status": "todo",
                                "branch": branch(b.subtasks[0]),
                                "base": branch(a.subtasks[-1]),
                            },
                        ],
                    },
                ],
            },
        ],
        integrate={
            "branch": "m3-integrate",
            "worktree": "/repo/.claude/worktrees/m3-integrate",
            "order": [
                {"story": a.id, "tip": branch(a.subtasks[-1])},
                {"story": b.id, "tip": branch(b.subtasks[-1])},
            ],
        },
    )


@pytest.mark.parametrize("bound, concurrent", [
    pytest.param(1, [1, 1], id="bound-1"),
    pytest.param(2, [2, 1], id="bound-2"),
    pytest.param(10, [3, 1], id="bound-10"),
])
def test_compute_dry_run_plan_bounds_each_level_by_max_concurrent(bound, concurrent):
    stories = [
        plan_story(1, [plan_subtask(11)]),
        plan_story(2, [plan_subtask(21)]),
        plan_story(3, [plan_subtask(31)]),
        plan_story(4, [plan_subtask(41)], blocked_by=[plan_id(1)]),
    ]
    assert [level["concurrent"] for level in plan(stories, max_concurrent=bound).levels] == concurrent


def test_compute_dry_run_plan_checks_for_blocker_cycles_first():
    a = plan_story(1, [plan_subtask(11)], blocked_by=[plan_id(2)])
    b = plan_story(2, [plan_subtask(21)], blocked_by=[plan_id(1)])
    with pytest.raises(DependencyCycleError) as caught:
        plan([a, b])
    assert f"#{a.id} -> #{b.id} -> #{a.id}" in str(caught.value)


def test_compute_dry_run_plan_marks_only_merged_roots_with_merged_from():
    a = plan_story(1, [plan_subtask(11)])
    b = plan_story(2, [plan_subtask(21)])
    c = plan_story(3, [plan_subtask(31)], blocked_by=[b.id, "outside", a.id])
    rows = {row["story"]: row for level in plan([a, b, c]).levels for row in level["stories"]}
    assert (rows[c.id]["root"], rows[c.id]["merged_from"], list(rows[c.id])) == (
        "m3/base-00000003", [b.id, a.id], ["story", "title", "root", "subtasks", "merged_from"],
    )
    assert ("merged_from" in rows[a.id], "merged_from" in rows[b.id]) == (False, False)


def test_compute_dry_run_plan_accepts_a_one_shot_iterator():
    a = plan_story(1, [plan_subtask(11)])
    b = plan_story(2, [plan_subtask(21)], blocked_by=[plan_id(1)])
    assert plan(iter([a, b])) == plan([a, b])


def test_compute_dry_run_plan_over_an_empty_census():
    assert plan([]) == DryRunPlan(
        levels=[],
        integrate={"branch": "m3-integrate", "worktree": "/repo/.claude/worktrees/m3-integrate", "order": []},
    )


def test_a_story_blocked_by_a_finished_story_roots_on_its_tip():
    a = plan_story(1, [plan_subtask(11, "done")], status="done")
    b = plan_story(2, [plan_subtask(21)], blocked_by=[a.id])
    result = plan([a, b])
    level = result.levels[0]
    row = level["stories"][0]
    assert (len(result.levels), level["level"], [each["story"] for each in level["stories"]]) == (1, 0, [b.id])
    assert (row["root"], row["subtasks"][0]["base"]) == (branch(a.subtasks[0]), branch(a.subtasks[0]))
    assert [entry["story"] for entry in result.integrate["order"]] == [a.id, b.id]


def test_compute_dry_run_plan_refuses_a_relative_repo_dir():
    with pytest.raises(ValueError, match="needs an absolute repo_dir"):
        plan([], repo_dir=Path("repo"))
```

- [ ] **Step 10: Run it to verify it fails**

Run: `uv run pytest tests/modules/runs/application/logic/test_dry_run_plan.py -q`
Expected: collection ERROR, `ModuleNotFoundError: No module named 'unlit.modules.runs.application.logic.dry_run_plan'`.

- [ ] **Step 11: Implement `compute_dry_run_plan`**

Create `unlit/modules/runs/application/logic/dry_run_plan.py`:

```python
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any

from unlit.modules.runs.application.logic.assert_no_blocker_cycles import assert_no_blocker_cycles
from unlit.modules.runs.application.logic.integration_order import integration_branch, merge_order
from unlit.modules.runs.application.logic.stack_geometry import stack_bases, story_root, subtask_branch
from unlit.modules.runs.application.logic.story_doneness import remaining_subtasks
from unlit.modules.runs.application.logic.story_levels import compute_levels
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.domain.census import StoryPlan
from unlit.modules.runs.domain.dry_run import DryRunPlan


def _story_row(story: StoryPlan, stories_by_id: Mapping[str, StoryPlan], prefix: str, base_branch: str) -> dict[str, Any]:
    bases = stack_bases(story, stories_by_id, prefix, base_branch)
    root = story_root(story, stories_by_id, prefix, base_branch)
    row: dict[str, Any] = {
        "story": story.id,
        "title": story.title,
        "root": root.branch,
        "subtasks": [
            {
                "id": subtask.id,
                "title": subtask.title,
                "status": subtask.status,
                "branch": subtask_branch(prefix, subtask),
                "base": bases[subtask.id],
            }
            for subtask in remaining_subtasks(story)
        ],
    }
    if root.kind == "merged":
        row["merged_from"] = list(root.blockers)
    return row


def compute_dry_run_plan(
    stories: Iterable[StoryPlan],
    *,
    repo_dir: Path,
    branch_prefix: str,
    base_branch: str,
    max_concurrent: int,
) -> DryRunPlan:
    """The plan `--dry-run` prints for a milestone's census.

    `stories` is read once, and a blocker cycle raises `DependencyCycleError` before any branch is derived. `levels`
    holds one row per dispatch level (`level`, `concurrent` = `min(len(level), max_concurrent)`, `stories`); each story
    row holds `story`, `title`, `root`, `subtasks` (its remaining subtasks, each with `id`, `title`, `status`, `branch`,
    `base`) and, only when its root is a merged base, `merged_from` (its in-milestone blockers in `blocked_by` order).
    Roots and bases are derived over every story of the census, finished ones included. `integrate` holds the
    integrate `branch`, its `worktree` under `repo_dir`, and the merge `order` of `merge_order`. `repo_dir` is only
    joined onto, and a relative one raises `ValueError`; `max_concurrent` is used as given.
    """
    stories = list(stories)
    assert_no_blocker_cycles(stories)
    stories_by_id = {story.id: story for story in stories}
    levels = [
        {
            "level": index,
            "concurrent": min(len(level), max_concurrent),
            "stories": [_story_row(story, stories_by_id, branch_prefix, base_branch) for story in level],
        }
        for index, level in enumerate(compute_levels(stories))
    ]
    branch = integration_branch(branch_prefix)
    return DryRunPlan(
        levels=levels,
        integrate={
            "branch": branch,
            "worktree": str(worktree_for(repo_dir, branch)),
            "order": [{"story": story.id, "tip": tip} for story, tip in merge_order(stories, branch_prefix, base_branch)],
        },
    )
```

- [ ] **Step 12: Run it to verify it passes**

Run: `uv run pytest tests/modules/runs/application/logic/test_dry_run_plan.py -q`
Expected: 10 passed.

- [ ] **Step 13: Check placement and run the gates**

Run: `uv run xarch where unlit/modules/runs/domain/dry_run.py`, `uv run xarch where unlit/modules/runs/application/logic/integration_order.py`, `uv run xarch where unlit/modules/runs/application/logic/dry_run_plan.py`
Expected: `domain/` and `application/logic/` in module `runs`, each tested by the unit test file created above.

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 14: Commit**

```bash
git add unlit/modules/runs/domain/dry_run.py unlit/modules/runs/application/logic/integration_order.py \
  unlit/modules/runs/application/logic/dry_run_plan.py tests/modules/runs/domain/test_dry_run.py \
  tests/modules/runs/application/logic/test_integration_order.py tests/modules/runs/application/logic/test_dry_run_plan.py
git commit -m "feat(runs): DryRunPlan, the integration order and compute_dry_run_plan"
```

---

### Task 5: Maps and documents

**Files:**
- Modify: `docs/project/engine-test-map/test_runs.md`
- Modify: `docs/project/engine-test-map/test_cli.md` (l. 3, l. 165-167, l. 192-197, l. 470-474, l. 483)
- Modify: `docs/project/engine-test-map/README.md` (l. 1270, l. 1306, l. 1420)
- Modify: `docs/project/engine-deviations.md` (append)

**Interfaces:**
- Consumes: the test names of Tasks 1-4 (exact names below); the hash of Task 3's commit.
- Produces: nothing code relies on. Checked by `tests/architecture/test_map_rows_name_real_tests.py` and `tests/architecture/test_findings_name_their_closing.py`.

- [ ] **Step 1: Rewrite `test_runs.md`'s header, abbreviations and Findings**

In `docs/project/engine-test-map/test_runs.md`, replace the line

```
Source: `am` at `74cc2a0`, `tests/test_runs.py`, which tests `src/agent_manager/runs.py`. Card `7cccc24d`.
```

with

```
Source: `am` at `74cc2a0`, `tests/test_runs.py`, which tests `src/agent_manager/runs.py`. Cards `7cccc24d`, `ad21bc77`.
```

Replace the abbreviations paragraph (the three lines starting `Abbreviations: \`RI\``) with:

```
Abbreviations: `RI` is `tests/modules/runs/application/logic/test_run_id.py`, `WP` is
`tests/modules/runs/application/logic/test_worktree_path.py`, `SE` is `tests/modules/runstore/domain/test_errors.py`,
`LF` is `tests/modules/runstore/adapters/test_local_repo_folders.py`, `RE` is `tests/modules/runs/domain/test_errors.py`,
`DR` is `tests/modules/runs/domain/test_dry_run.py`, `GC` is `tests/modules/runs/application/logic/test_gate_context.py`,
`HO` is `tests/modules/runs/application/logic/test_harness_override.py`, `DP` is
`tests/modules/runs/application/logic/test_dry_run_plan.py`, `IO` is
`tests/modules/runs/application/logic/test_integration_order.py`, `CC` is
`tests/modules/runs/application/logic/test_continuable_checkpoint.py`.
```

After Finding 4 (which ends `Milestone 5, the maintainer's call.`) and before `## Where each name went`, insert:

```
5. `RunnerFactory` is not brought over: `unlit` builds the phase runner inside `workflow` (`walk_subtask`), which `runs`
   reaches through `SubtaskWalker`, and the seam that launches no harness is `harness`'s launcher; a port here would
   have no application user and no type to return. Closed by card `0a562e16`.
6. `continuable_checkpoint` is split: the judgment (`pending_phase`, `is_continuable`) is here; the read of the latest
   open checkpoint of a card across runs, for the task workflow, and the return of that row (`runstore`'s contract has
   no such use case yet) belong to the resume helpers, which add the read to a `runs` port and the use case to
   `runstore`'s contract. `test_cli.md`'s row `test_continuable_checkpoint_is_the_open_matching_row_or_none:8751` stays
   `left` until then. Closed by card `8742a042`.
7. `NotResumableError` and `CheckpointMismatchError` are `RuntimeError`s, and `CheckpointMismatchError` is not a
   subclass of `workflow`'s `CheckpointMismatch` (a `workflow` domain name `runs` may not import; `workflow` answers a
   mismatch with the result `CheckpointMismatched`). The envelope keys on the class name, so what a person sees does not
   change. Closed by card `76c49443`.
8. `integration_branch` and `merge_order` (`am`'s `integration.py` l. 73-98) land in `logic/integration_order.py`
   because the dry-run plan needs them; the milestone's integration reuses them and maps their `test_integration` rows.
   Closed by card `da5cbc72`.
9. `select_resumable`'s refusals name `unlit status <id>` where `am` named `agent-manager status <id>` (P3 §5); the
   replay's `as_unlit` renames the word `am`, not `agent-manager`, so `contract_resume`'s recorded refusal differs.
   Closed by [engine-deviations.md](../engine-deviations.md#resumes-refusals-name-unlit-status).
```

- [ ] **Step 2: Rewrite `test_runs.md`'s "Where each name went"**

Replace the row

```
| the rest (`RunnerFactory`, `gate_context`, `with_harness_override`, the resume selection, the dry-run plan) | card `ad21bc77` (03.5.1.3) | not this card's |
```

with

```
| `NotResumableError` (73), `CheckpointMismatchError` (83) | `unlit/modules/runs/domain/errors.py` | the two refusals of `resume`, `RuntimeError`s (Finding 7) |
| `RunnerFactory` (187) | not brought over | the phase runner is built inside `workflow` (Finding 5) |
| `HarnessOverride` (206), `with_harness_override` (213) | `unlit/modules/runs/application/logic/harness_override.py` | a pure copy of the run record |
| `gate_context` (228) | `unlit/modules/runs/application/logic/gate_context.py` | a pure value of its two arguments |
| `select_resumable` (248), `orphan_attempts` (296) | `unlit/modules/runs/application/logic/resume_selection.py` | pure rules over the run tree |
| `continuable_checkpoint` (315) | `pending_phase`, `is_continuable` in `unlit/modules/runs/application/logic/continuable_checkpoint.py` | the judgment only; the read is the resume helpers' (Finding 6) |
| `DryRunPlan` (333) | `unlit/modules/runs/domain/dry_run.py` | a value |
| `compute_dry_run_plan` (346) | `unlit/modules/runs/application/logic/dry_run_plan.py` | pure over the census |
| `integration.integration_branch` (`am:integration.py` 73), `integration.merge_order` (78) | `unlit/modules/runs/application/logic/integration_order.py` | the dry-run plan needs them (Finding 8) |
```

- [ ] **Step 3: Rewrite this card's 18 rows of `test_runs.md`'s `## Tests` and append the added rows**

Replace each of these rows (whole line, matched by its first cell) with the line given:

```
| `test_gate_context_shape:73` | moved | `GC::test_gate_context_binds_the_four_gate_parameters` | rows `one-command`, `a-tuple-of-two`, `no-commands` |
| `test_gate_context_coerces_allow_no_verification_to_bool:82` | reshaped | `GC::test_gate_context_reads_allow_no_verification_as_a_bool` | four rows |
| `test_runner_factory_is_a_keyword_only_protocol:88` | left | — | not brought over: the phase runner is built inside `workflow` (Finding 5) |
| `test_cli_error_subclasses_share_the_moved_base:160` | reshaped | `RE::test_a_resume_refusal_carries_its_message_and_is_a_runtime_error` | `RuntimeError`, no `CliError` (Findings 1, 7); `HANDLED` is card `76c49443`'s |
| `test_default_runner_factory_stays_in_cli:168` | left | — | no runner factory in `unlit` (Finding 5); `runs` imports no `cli/`, held by `xarch check --strict` |
| `test_resume_error_types_are_defined_in_runs:176` | reshaped | `RE::test_a_resume_refusal_carries_its_message_and_is_a_runtime_error`, `RE::test_the_resume_refusals_are_distinct_types` | not a `workflow` `CheckpointMismatch` (Finding 7) |
| `test_dry_run_plan_is_a_plain_dataclass_of_levels_then_integrate:229` | reshaped | `DR::test_a_dry_run_plan_is_a_frozen_dataclass_of_levels_then_integrate` | the plan lives in `domain/`, its computation in `logic/` |
| `test_compute_dry_run_plan_computes_levels_bases_roots_and_the_integrate_plan:240` | moved | `DP::test_compute_dry_run_plan_computes_levels_bases_roots_and_the_integrate_plan` | |
| `test_compute_dry_run_plan_bounds_each_level_by_the_passed_max_concurrent:304` | moved | `DP::test_compute_dry_run_plan_bounds_each_level_by_max_concurrent` | |
| `test_compute_dry_run_plan_checks_for_blocker_cycles_first:319` | moved | `DP::test_compute_dry_run_plan_checks_for_blocker_cycles_first` | |
| `test_compute_dry_run_plan_marks_only_merged_roots_with_merged_from:331` | moved | `DP::test_compute_dry_run_plan_marks_only_merged_roots_with_merged_from` | |
| `test_compute_dry_run_plan_accepts_a_one_shot_iterator:346` | moved | `DP::test_compute_dry_run_plan_accepts_a_one_shot_iterator` | |
| `test_compute_dry_run_plan_over_an_empty_census:353` | moved | `DP::test_compute_dry_run_plan_over_an_empty_census` | |
| `test_compute_dry_run_plan_runs_in_a_fresh_interpreter_that_imported_runs_first:364` | left | — | no import cycle to guard: the plan imports only `runs`' own logic; the layering is held by `xarch check --strict` |
| `test_checkpoint_resume_phase_stays_in_cli:427` | left | — | `checkpoint_resume_phase` is the `resume` command's, card 03.5.8.3; no `cli` re-export exists |
| `test_with_harness_override_none_keeps_the_run:446` | moved | `HO::test_no_override_keeps_the_run_itself` | |
| `test_with_harness_override_replaces_both_values_wholesale:460` | moved | `HO::test_an_override_replaces_both_recorded_timeouts_wholesale` | |
| `test_with_harness_override_copies_the_map:475` | moved | `HO::test_the_override_map_is_copied` | |
```

The rows `:379` and `:408` stay as they are (`left`, `card 03.5.7.2`). After the last row of the table (`| — | added | \`WP::test_worktree_for_refuses_a_relative_repo_dir\` | ... |`), append:

```
| — | added | `GC::test_gate_context_hands_a_new_list` | changing the answer never changes the commands given |
| — | added | `IO::test_the_integration_branch_is_the_prefix_dash_integrate` | rows `m3`, `nested` (Finding 8) |
| — | added | `IO::test_merge_order_pairs_each_story_with_subtasks_with_its_tip_in_integrate_order` | blocker first, census order, done stories kept, an empty story left out, a one-shot iterator (Finding 8) |
| — | added | `DP::test_a_story_blocked_by_a_finished_story_roots_on_its_tip` | the done story is not dispatched, still roots its dependent and joins the merge order |
| — | added | `DP::test_compute_dry_run_plan_refuses_a_relative_repo_dir` | `worktree_for`'s refusal (Finding 3) |
| — | added | `CC::test_pending_phase_is_the_turn_in_flight_else_the_queue_head` | the next turn of a saved agent (Finding 6) |
| — | added | `CC::test_pending_phase_refuses_a_turn_without_a_phase` | `KeyError` (Finding 6) |
| — | added | `CC::test_a_checkpoint_is_continuable_only_under_the_task_digest_with_a_turn_left` | the digest is judged first (Finding 6) |
```

Check: `grep -c "| left |" docs/project/engine-test-map/test_runs.md` → `9`; `grep -c "| added |" docs/project/engine-test-map/test_runs.md` → `9`.

- [ ] **Step 4: Edit `test_cli.md`**

In `docs/project/engine-test-map/test_cli.md`:

Line 3: replace ``Cards `67137ec6`, `301fb10c`, `957604eb`, `d47a4cd8`, `81e48b56`, `7cccc24d`.`` with ``Cards `67137ec6`, `301fb10c`, `957604eb`, `d47a4cd8`, `81e48b56`, `7cccc24d`, `ad21bc77`.``

After the `watch` abbreviations line ``\`CW\` is \`tests/cli/commands/test_watch.py\`; \`XW\` is \`tests/acceptance/test_watch.py\`.`` insert a new line:

```
For `resume`: `SR` is `tests/modules/runs/application/logic/test_resume_selection.py`.
```

Replace these rows (whole line, matched by the first cell):

```
| `test_not_resumable_is_a_cli_error_and_rides_the_handled_tuple:461` | left | | `HANDLED` is the `run` command's envelope, card 03.5.8.5; the type is `RuntimeError` (`test_runs.md` Finding 7) |
| `test_select_resumable_returns_the_single_started_subtask:468` | reshaped | `SR::test_select_resumable_returns_the_one_subtask_in_flight` | row `started-after-a-done-story` |
| `test_select_resumable_refuses_a_run_with_nothing_in_flight:479` | reshaped | `SR::test_select_resumable_refuses_a_run_with_nothing_in_flight` | row `done`; `unlit status` (`test_runs.md` Finding 9) |
| `test_select_resumable_refuses_an_escalated_subtask_by_name:493` | reshaped | `SR::test_select_resumable_refuses_a_run_with_nothing_in_flight` | row `escalated` |
| `test_select_resumable_refuses_more_than_one_subtask_in_flight:506` | reshaped | `SR::test_select_resumable_refuses_more_than_one_subtask_in_flight` | row `two-started-in-one-story` |
| `test_orphan_attempts_are_exactly_the_ones_recorded_started:539` | reshaped | `SR::test_orphan_attempts_are_exactly_the_attempts_recorded_started` | row `am-shape` |
| `test_select_resumable_on_pygents_returns_a_lone_stopped_subtask:8546` | reshaped | `SR::test_select_resumable_returns_the_one_subtask_in_flight` | row `stopped-after-a-done-story` |
| `test_select_resumable_on_pygents_still_returns_a_lone_started_subtask:8557` | reshaped | `SR::test_select_resumable_returns_the_one_subtask_in_flight` | row `a-lone-started` |
| `test_select_resumable_on_pygents_refuses_nothing_in_flight_without_the_relaunch_remedy:8567` | reshaped | `SR::test_select_resumable_refuses_a_run_with_nothing_in_flight` | row `done-and-escalated` (no `run --milestone`) |
| `test_select_resumable_on_pygents_refuses_a_lone_escalated_subtask:8582` | reshaped | `SR::test_select_resumable_refuses_a_run_with_nothing_in_flight` | row `escalated` |
| `test_select_resumable_on_pygents_refuses_a_started_and_a_stopped_subtask_together:8592` | reshaped | `SR::test_select_resumable_refuses_more_than_one_subtask_in_flight` | row `started-and-stopped-across-stories` |
| `test_continuable_checkpoint_is_the_open_matching_row_or_none:8751` | left | | the read is card 03.5.4.2's (`test_runs.md` Finding 6); the judgment is `tests/modules/runs/application/logic/test_continuable_checkpoint.py::test_a_checkpoint_is_continuable_only_under_the_task_digest_with_a_turn_left` |
```

The `checkpoint_resume_phase` rows (`:8651`-`:8719`) stay as they are.

- [ ] **Step 5: Edit the README**

In `docs/project/engine-test-map/README.md`, replace the row

```
| [test_runs.md](test_runs.md) | `tests/test_runs.py` | `7cccc24d` | 32 | 9 | 23 | 1 |
```

with

```
| [test_runs.md](test_runs.md) | `tests/test_runs.py` | `7cccc24d`, `ad21bc77` | 32 | 23 | 9 | 9 |
```

and after the `test_base_branch.md` row add the row

```
| [test_cli.md](test_cli.md) | `tests/test_cli.py`, its milestone-5 rows | `7cccc24d`, `ad21bc77` | 13 | 13 | 0 | 0 |
```

then, after the table (a blank line, then this paragraph before `## Milestone 5: use cases added to workflow`):

```
The `test_cli.md` row counts only the `test_cli` rows milestone-5 cards have mapped (three by `7cccc24d`, ten by
`ad21bc77`); later cards add theirs.
```

In `## Not yet brought over`, row `| 5, \`runs\` | ...`, replace

```
`integration.py`, `orchestrate.py`, `runs.py`'s `RunnerFactory`, `with_harness_override`, `gate_context`, the resume selection and the dry-run plan (l. 187-431),
```

with

```
`integration.py` (its `integration_branch` and `merge_order` are in `runs`, [test_runs.md](test_runs.md#findings) Finding 8), `orchestrate.py`, `runs.py`'s `RunnerFactory` (l. 187; [test_runs.md](test_runs.md#findings) Finding 5),
```

In the test-file table, row `5`, replace ``tests/test_runs.py` (its card 03.5.1.3 and 03.5.7.2 rows)`` with ``tests/test_runs.py` (its card 03.5.6.1, 03.5.7.2 and 03.5.8.3 rows)``.

- [ ] **Step 6: Append the deviation**

Get Task 3's commit hash:

Run: `git log -1 --format=%h -- unlit/modules/runs/application/logic/resume_selection.py`
Expected: one short hash, the commit `feat(runs): select_resumable, orphan_attempts and the continuable-checkpoint rule`.

Append to `docs/project/engine-deviations.md` (a blank line before the heading), writing that hash in place of `HASH`:

```
## `resume`'s refusals name `unlit status`

- **`am`.** `select_resumable`'s two refusals end ``; `agent-manager status <run>` shows the run as it stands`` and
  ``; `agent-manager status <run>` shows all of them``.
- **`unlit`.** They name `` `unlit status <run>` ``: the engine speaks as `unlit` (P3 §5); `as_unlit` renames only the
  word `am`.
- **Differs from.** `contract_resume` (`commands[7]`, the refusal of a run with nothing in flight). The `unlit` pin is
  `tests/modules/runs/application/logic/test_resume_selection.py::test_select_resumable_refuses_a_run_with_nothing_in_flight`.
- **Commit.** `HASH`.
- **Milestone 5.** The replay must expect `` `unlit status <run:1>` `` where the recording says `` `agent-manager status
  <run:1>` ``.
```

Confirm `HASH` no longer appears: `grep -n "HASH" docs/project/engine-deviations.md` → no output.

- [ ] **Step 7: Run the meta-tests, then the gates**

Run: `uv run pytest tests/architecture/test_map_rows_name_real_tests.py tests/architecture/test_findings_name_their_closing.py -q`
Expected: all pass. A failure names the map line and the reference or entry; fix the text, never the meta-test.

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 8: Commit**

```bash
git add docs/project/engine-test-map/test_runs.md docs/project/engine-test-map/test_cli.md \
  docs/project/engine-test-map/README.md docs/project/engine-deviations.md
git commit -m "docs(test-map): test_runs and test_cli rows of 03.5.1.3, the unlit status deviation"
```
<!-- task-pipeline: validated -->
