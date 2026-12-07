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
