# 03.5.4.1 runs: payloads, outcomes and the supervisor plan

Card `74a873fc`, story S4 ("Planning and preflight") of milestone 5, after story S1 (cards `0e903e5e`, `7cccc24d`,
`ad21bc77`, `579575a7`, all done). Parent design: `docs/superpowers/specs/2026-12-03-phase-03-milestone-5-runs-design.md`
(cited as **M5**), and the phase design `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (cited as **P3**),
sections 5 (l. 95-120), 6 (l. 121-163) and 7 (l. 164-205). Source: `am` at `74cc2a0`,
`/home/mtts/Code/agent-manager-pin/src/agent_manager/orchestrate.py` l. 109-607 and `tests/test_orchestrate.py` (read
only, never imported). `orch:N` below is a line of that `orchestrate.py`, `t:N` the line of a `def test_` in that
`test_orchestrate.py`.

## 1. Goal

Bring over the pure part of `orchestrate.py` that describes what a milestone's lanes did and what the supervisor
schedules, as values in `runs/domain/` and pure rules in `runs/application/logic/`; create the test map
`docs/project/engine-test-map/test_orchestrate.md` with one row for every one of the 376 tests of `am`'s
`tests/test_orchestrate.py`.

| `am` name (`orch:` line) | What it is | `unlit` place |
|---|---|---|
| `LaneKind` (109), `LaneOutcome` (118) | how one story's lane ended, and what it did | `runs/domain/lane.py` |
| `LaneEscalated` (140), `LaneStopped` (150) | the exceptions a lane raises so its dependents never start, each carrying its outcome | `runs/domain/lane.py` |
| `stopped_row` (158), `escalation_row` (167) | the row shapes every payload lists a stopped or escalated lane in | `logic/lane_rows.py` |
| `controlled_payload` (178) | the result of a run a `pause` or `cancel` ended | `logic/controlled_payload.py` |
| `escalated_payload` (213) | the result of a run a lane escalated | `logic/escalated_payload.py` |
| `bases_payload` (313), `with_bases` (331) | the `bases` key every result carries when a merged base was built | `logic/bases_payload.py` |
| `PlannedStory` (406) | one pending story with its level, stack bases and tip | `runs/domain/supervisor_plan.py` |
| `plan_levels` (428) | the pending stories' waves, each story planned | `logic/plan_levels.py` |
| `story_tips` (466) | every story with subtasks and the branch its stack ends on | `logic/story_tips.py` |
| `SupervisorPlan` (490) | what the supervisor schedules | `runs/domain/supervisor_plan.py` |
| `supervisor_plan` (522) | a `SupervisorPlan` from the census, the waves and the store rows | `logic/supervisor_plan.py` |
| `collect_outcomes` (553) | one outcome per lane after the graph ran | `logic/collect_outcomes.py` |

**Not built here** (section 7, each a `left` row and a Finding in the map): `integrated_payload` (281) and
`integrate_escalated_payload` (296), whose input types `IntegrateSuccess` and `IntegrateEscalation` are defined by the
integration card `da5cbc72`; `post_comment` (346), `post_comment_async` (364) and `_utcnow` (340), which need the
outbox and the board port of card `bf93cdf1`; `Driver` (371), a seam whose only user is the lane (card `008d8ced`).

## 2. Inherited constraints

- **Placement by the profile**, not `am`'s folders (M5 §3 l. 56-60): pure rules with no I/O in `application/logic/`
  (one file per rule) or `domain/`. Every file of this card is pure: no port, adapter, service, controller use case or
  `contract/` name is added. `uv run xarch where <path>` is run before each file is created (section 3 gives what it
  answered).
- **A port lands only with its first user** (M5 §3 l. 79-80; `docs/project/testing.md` l. 398, `dead-code`): this card
  adds no `Protocol`. That is why `Driver` is not here.
- **Other modules only through their `contract/`** (M5 §3 l. 62-66). This card imports nothing from `workflow`,
  `runstore`, `harness`, `board` or `profile`; `runs`' domain may import only its own `domain/`, `kernel/` and
  `kernel/logic/` (and `pydantic`); its logic may import only its own `application/logic/`, `domain/`, `kernel/`,
  `kernel/logic/`, and no library. `grafo` is allowed only in `runs/adapters/` (M5 §3 l. 76-78), so no file here
  names a `grafo` type.
- **A move reshapes layout, never behaviour** (M5 §3 l. 83-84; Call 8, l. 218): the one behaviour change is the
  defect fix of section 4.5, recorded in `docs/project/engine-deviations.md` (section 6.3).
- **The engine speaks as `unlit`** (P3 §5; M5 §4 l. 95-97): the pause hint is `unlit resume <run_id>`. The scenario
  mask `as_unlit` (`tests/scenario/masking.py` l. 352) renames the word `am` to `unlit` in every string, so the
  recordings' `am resume <id>` already reads `unlit resume <id>` and this is no deviation entry.
- **Frozen contracts** (P3 §5): the payload keys, their order and their values are what a run prints inside the
  envelope; they are copied key for key, in the same insertion order.
- **Tests** (M5 §6 l. 124-133; `docs/project/testing.md`): unit tier only, each in the folder `xarch where` gives it; no
  private names, no fakes, no mocks, no clock, nothing skipped; standalone tests named for their outcome, table tests
  named for the rule with sentence `id`s. The three meta-tests of `tests/architecture/` run under `uv run pytest -q`.
- **Project rules** (`CLAUDE.md`): no `#` comments in `unlit/` or `tests/`; docstrings state the contract only (no
  `am`, no history, no "T6"/"supervisor-tree" references, no card ids); never loosen a guard, gate or test; nothing
  under `tests/scenario/` changes.
- **Gates**: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green at the end of the card.

## 3. Placement (each checked with `uv run xarch where`)

| File | Part | May import |
|---|---|---|
| `unlit/modules/runs/domain/lane.py` | `domain/` of `runs` | own `domain/`, `kernel/`, `kernel/logic/`; `pydantic` |
| `unlit/modules/runs/domain/supervisor_plan.py` | `domain/` of `runs` | same |
| `unlit/modules/runs/application/logic/{lane_rows,controlled_payload,escalated_payload,bases_payload,plan_levels,story_tips,supervisor_plan,collect_outcomes}.py` | `application/logic/` of `runs` | own `application/logic/` and `domain/`, `kernel/`, `kernel/logic/`; no library |
| `tests/modules/runs/domain/test_lane.py`, `test_supervisor_plan.py` | unit tier | as their subject |
| `tests/modules/runs/application/logic/test_<rule>.py`, one per logic file above | unit tier | as their subject |

Consequences of these rules for the shapes:

- `PlannedStory` loses `am`'s `remaining` property: it called `remaining_subtasks`, which lives in
  `application/logic/story_doneness.py`, and the domain may not import logic. A caller asks
  `remaining_subtasks(planned.story)`, which is what the property returned. (Layout only.)
- `SupervisorPlan.checkpoints` cannot name `runstore`'s checkpoint row (the domain may not import `runstore`). It is
  `Mapping[str, Any]`, keyed by card id; the resume-helpers card `8742a042`, which first fills it, may narrow the value
  type to a `runs` value of its own. (Layout only.)
- `collect_outcomes` takes `succeeded: Collection[str]` (the ids of the story nodes that produced an output) where `am`
  took `nodes: Mapping[str, grafo.Node]` and read `node.output is not None`: the logic may not name `grafo`, and the
  `GraphRunner` adapter of card `2fe248df` gives the ids. (Layout only; section 4.8 states the equivalence.)
- The lane exceptions sit with `LaneOutcome` in `domain/lane.py` (they carry it); if `xarch check --strict` asks for
  them in `domain/errors.py`, they move there with the same names, and nothing else changes.

## 4. Observable behavior

Story ids, subtask ids and run ids are plain strings to every rule here; the branch rules (`story_tip`, `story_root`,
`stack_bases`) need card-shaped ids, so tests of sections 4.6 to 4.8 build them with `a_card_uuid` (section 5.0).

### 4.1 `LaneKind`, `LaneOutcome`, `LaneEscalated`, `LaneStopped` (`domain/lane.py`)

- `LaneKind = Literal["done", "escalated", "stopped", "pending"]`.
- `LaneOutcome` is a frozen dataclass with, in this order: `kind: LaneKind`, `story: str | None`, `level: int | None`,
  `subtask: str | None = None`, `failed_phase: str | None = None`, `detail: str | None = None`,
  `before_phase: str | None = None`, `completed: tuple[str, ...] = ()`, `warnings: tuple[str, ...] = ()`,
  `primary: bool = False`, `base: RootPlan | None = None` (`RootPlan` from `runs/domain/stack.py`). Equality is by
  value; `dataclasses.replace` works on it.
- `LaneEscalated(outcome)` and `LaneStopped(outcome)` are `Exception` subclasses, neither a subclass of the other. Each
  keeps the outcome it was given, the same object, as `.outcome`. Their messages:
  - `LaneEscalated`: `story {story} escalated at {subtask}: {detail}` (each field formatted with `str()`; `None`
    prints `None`);
  - `LaneStopped`: `story {story} stopped before {subtask}`.

### 4.2 `stopped_row`, `escalation_row` (`logic/lane_rows.py`)

- `stopped_row(outcome)` → `{"story", "subtask", "before_phase"}`, in that key order, from the outcome's fields.
- `escalation_row(outcome)` → `{"level", "story", "subtask", "failed_phase", "detail"}`, in that key order.
- Neither looks at `kind`.

### 4.3 `controlled_payload(run_id, command, outcomes, warnings)` (`logic/controlled_payload.py`)

`command: Command` (`unlit/kernel/stop.py`), `outcomes: Sequence[LaneOutcome]` in wave order, `warnings: list[str]`.
Returns a new `dict`, keys in exactly this order:

1. `"paused": True` when `command == "pause"`, else `CANCELED: True` (`unlit/kernel/logic/canceled.py`, the string
   `"canceled"`; never `"cancelled"`);
2. `"run_id"`;
3. `"stopped"`: `stopped_row` of every outcome of kind `stopped`, in the given order;
4. `"completed"`: every outcome's `completed` subtasks, whatever its kind, flattened in the given order;
5. `"pending"`: the `story` of every outcome of kind `pending`, in order;
6. `"warnings"`: the list given (the same object);
7. a pause adds `"resume": "unlit resume <run_id>"` and nothing else;
8. a cancel adds `"escalations"` only when at least one outcome is of kind `escalated`: the primary's
   `escalation_row` first, the primary being the first outcome with `primary=True`, else the first escalated outcome;
   then every other escalated outcome's row, in order. With no escalated outcome the key is absent.

Never present: `escalated`, `failed_phase`, `resume` on a cancel, `paused` on a cancel, `canceled`/`cancelled` on a
pause, `escalations` on a pause.

### 4.4 `escalated_payload(run_id, primary_story, outcomes, warnings)` (`logic/escalated_payload.py`)

`outcomes` in wave order, holding at least one outcome of kind `escalated` (every caller passes one; with none the
function raises `IndexError` as `am` did, and nothing tests it). Returns a new `dict`:

- keys in order `escalated: True`, `run_id`, then the primary's `level`, `story`, `subtask`, `failed_phase`, `detail`,
  then `warnings` (the list given);
- then, each only when its list is non-empty, in this order: `also_escalated` (the `escalation_row` of every other
  escalated outcome, in order), `stopped` (`stopped_row` of every `stopped` outcome, in order), `completed` (the
  `completed` subtasks of the `stopped` outcomes only, flattened in order; a `done` lane's work is not listed);
- the primary: section 4.5.

### 4.5 Which escalation is primary (the defect fixed)

`am` (`orch:236-239`) takes the first escalated outcome whose `story == primary_story`, else the first escalated one.
With `primary_story=None` it therefore picks an escalation tied to no story (the outcome `collect_outcomes` builds for a
foreign error, story `None`) over a real lane's escalation that comes before it, which contradicts its own contract
("a `primary_story` that names no escalated outcome falls back to the first escalation in census order"; `None` names
no story).

`unlit`: the primary is the first escalated outcome whose `story` equals `primary_story` **when `primary_story` is not
`None`**; otherwise, or when none matches, the first escalated outcome in the given order. With only a foreign
escalation and `primary_story=None` the foreign one is still primary (`t:908` keeps passing). A deviation section is
written (section 6.3).

### 4.6 `PlannedStory`, `plan_levels`, `story_tips`

- `PlannedStory` (`domain/supervisor_plan.py`): frozen dataclass `story: StoryPlan`, `level: int`,
  `bases: dict[str, str]`, `tip: str`.
- `plan_levels(stories, *, branch_prefix, base_branch) -> list[list[PlannedStory]]` (`logic/plan_levels.py`):
  1. reads `stories` once (any `Sequence`); runs `assert_no_blocker_cycles` over all of them first, so a cycle raises
     `DependencyCycleError` before any geometry;
  2. `stories_by_id` covers every story, done ones included;
  3. the levels are `compute_levels(stories)` (pending stories only, census order inside a level); each story becomes
     `PlannedStory(story, level=<index of its level>, bases=stack_bases(story, stories_by_id, branch_prefix,
     base_branch), tip=story_tip(story, stories_by_id, branch_prefix, base_branch))`;
  4. consequences pinned by tests: a done first subtask still anchors the second; a story blocked by a done story roots
     on that story's tip; a story with two in-milestone blockers stacks its first subtask on
     `<prefix>/base-<short id>`; a story behind a subtask-less two-blocker story is in wave 0 and stacks on that
     story's base; nothing pending → `[]`.
- `story_tips(stories, *, branch_prefix, base_branch) -> list[dict[str, str]]` (`logic/story_tips.py`):
  `{"story": id, "tip": story_tip(...)}` for every story that has subtasks, in census order, done ones included; a
  story with no subtasks is left out. No cycle check (callers have run it).

### 4.7 `SupervisorPlan`, `supervisor_plan`

- `SupervisorPlan` (`domain/supervisor_plan.py`), frozen dataclass: `stories: tuple[StoryPlan, ...]`,
  `levels: tuple[tuple[PlannedStory, ...], ...]`, `roots: dict[str, RootPlan]`, `tips: dict[str, str]`,
  `rows: dict[str, tuple[StoryRun, dict[str, SubtaskRun]]]` (`runs/domain/models.py`),
  `checkpoints: Mapping[str, Any] = {}` (a fresh dict per instance), `resuming: bool = False`. Property `planned`:
  `{planned.story.id: planned}` over every level in wave order (dict order is wave order).
- `supervisor_plan(stories, levels, rows, *, branch_prefix, base_branch, checkpoints=None) -> SupervisorPlan`
  (`logic/supervisor_plan.py`): `stories` as a tuple in census order; `levels` as tuples; `roots[id] =
  story_root(...)` and `tips[id] = story_tip(...)` for **every** census story, done ones included, against all
  stories; `rows` as given; `checkpoints` copied to a new dict (`{}` for `None`); `resuming` is `checkpoints is not
  None`, so an empty mapping given on a resume still marks it resuming. Refuses nothing (the cycle check is
  `plan_levels`').

### 4.8 `collect_outcomes(plan, succeeded, errors, finished)` (`logic/collect_outcomes.py`)

`plan: SupervisorPlan`, `succeeded: Collection[str]` (the story ids whose graph node produced an output; `am`'s
`node is not None and node.output is not None`), `errors: Sequence[BaseException]` in the order the graph collected
them, `finished: Mapping[str, LaneOutcome]` (each lane's own outcome when it ended clean). Returns `list[LaneOutcome]`:

1. Errors, in order: a `LaneEscalated` gives its outcome, the first `LaneEscalated` of the sequence with
   `primary=True` (a copy; the raised outcome is untouched), later ones as they are; per story the first one counts.
   A `LaneStopped` gives its outcome (first per story). Any other exception becomes
   `LaneOutcome(kind="escalated", story=None, level=None, detail=f"{type(error).__name__}: {error}")`, tied to no
   story, kept in error order.
2. One outcome per planned story, wave order then order within the wave: `finished[id]` when `id in succeeded` and
   `id in finished`; else its escalated outcome; else its stopped outcome; else
   `LaneOutcome(kind="pending", story=id, level=<its PlannedStory.level>)`.
3. Then, for each census story not in `plan.planned` (a base-only lane), in census order: `finished[id]`, else its
   escalated, else its stopped outcome; a story with none of those contributes nothing (`succeeded` is not read here).
4. Then every foreign escalation, in error order.

## 5. Tests

All unit tier. Names are the outcome (standalone) or the rule (table). Helper data comes from
`tests/modules/runs/builders.py`; no test reads a private name.

### 5.0 Builders (`tests/modules/runs/builders.py`, add)

- `a_lane_outcome(kind, story, level=0, **fields) -> LaneOutcome`: a `LaneOutcome` with the given fields.
- A card-shaped plan id: reuse `a_card_uuid(hex8)` (`"{hex8}-0000-4000-8000-000000000000"`), e.g.
  `a_card_uuid(f"{n:08x}")`, and `a_story_plan` / `a_subtask_plan` with those ids (the branch rules refuse other ids).
  `a_story_plan`'s default subtask id is `f"{id}1"`, which is not card-shaped: a test that reaches the branch rules
  passes `subtasks=[...]` built with `a_plan_id` ids explicitly.
  Add `a_plan_id(n: int) -> str` (returns `a_card_uuid(f"{n:08x}")`) if the tests read better with it.

### 5.1 `tests/modules/runs/domain/test_lane.py` (new)

- `test_a_lane_outcome_has_no_base_by_default` (`t:819`), also asserting the other defaults (`subtask`,
  `failed_phase`, `detail`, `before_phase` `None`; `completed`, `warnings` `()`; `primary` `False`).
- `test_lane_errors_carry_their_outcome` (`t:830`): `.outcome is` the given outcome; both are `Exception`s; neither is
  the other.
- `test_a_lane_error_message_names_the_story_and_the_subtask` (added): a table with rows
  `an escalation names its subtask and detail` → `story A escalated at a1: red` and
  `a stop names the subtask it stopped before` → `story B stopped before b1`.

### 5.2 `tests/modules/runs/domain/test_supervisor_plan.py` (new)

- `test_planned_is_every_pending_story_by_id_in_wave_order` (added): a `SupervisorPlan` built by hand with two levels
  whose ids are out of census order; `list(plan.planned)` is the wave order and each value is the `PlannedStory`.
- `test_a_supervisor_plan_has_no_checkpoints_and_is_not_resuming_by_default` (added).

### 5.3 `tests/modules/runs/application/logic/test_lane_rows.py` (new)

- `test_stopped_row_lists_the_story_the_subtask_and_the_phase_it_parked_before` (added; keys and their order).
- `test_escalation_row_lists_level_story_subtask_failed_phase_and_detail` (added; keys and their order).

### 5.4 `tests/modules/runs/application/logic/test_controlled_payload.py` (new)

- `test_a_pause_lists_stopped_completed_pending_and_the_resume_hint` (`t:635`): the full dict, with
  `"resume": "unlit resume run-1"`, and `list(payload)` is the key order of section 4.3.
- `test_a_cancel_lists_escalations_primary_first_and_has_no_resume_hint` (`t:671`, first half): the full dict and key
  order.
- `test_an_unmarked_cancel_leads_with_the_first_escalation` (`t:671`, second half).
- `test_a_control_payload` table (`t:712`): rows `a pause has no escalated or failed phase key`, `a cancel has no
  escalated or failed phase key`, `a cancel with no escalation has no escalations key`, `a cancel has no resume and no
  paused key`, `a cancel is spelled canceled`, `a pause has no canceled key` (columns: command, the absent keys, the
  present key).
- `test_a_cancel_payload_leads_with_the_canceled_status` (`t:732`, the part this card owns): `next(iter(payload)) ==
  "canceled"` and `payload["canceled"] is True`. The board status and the run-end comment are left (section 6.1).

### 5.5 `tests/modules/runs/application/logic/test_escalated_payload.py` (new)

- `test_the_primary_is_named_and_the_rest_are_listed_in_census_order` (`t:548`).
- `test_a_lone_escalation_has_no_also_escalated_stopped_or_completed_key` (`t:597`).
- `test_an_unnamed_primary_falls_back_to_the_first_escalation_in_census_order` (`t:619`).
- `test_completed_lists_only_the_stopped_lanes_work` (added): a `stopped` outcome with `completed=("b1",)` and a
  `done` outcome with `completed=("d1",)` → `"completed": ["b1"]`, after `stopped`.
- `test_an_unnamed_primary_is_never_the_escalation_tied_to_no_story` (added, section 4.5): outcomes `[lane A
  escalated, foreign (story None)]`, `primary_story=None` → `payload["story"] == "A"` and the foreign one is in
  `also_escalated`. Fails on `am`'s rule.
- `test_a_foreign_escalation_alone_is_the_primary` (added): only a foreign outcome → top-level `story`, `subtask`,
  `failed_phase`, `level` all `None`, `detail` its text (the payload half of `t:908`).

### 5.6 `tests/modules/runs/application/logic/test_bases_payload.py` (new)

- `test_the_bases_payload_lists_every_built_base_in_outcome_order` (`t:790`), including `bases_payload([]) == []`.
- `test_the_bases_key_is_added_only_when_a_base_was_built` (`t:812`).

### 5.7 `tests/modules/runs/application/logic/test_plan_levels.py` (new)

- `test_a_done_first_subtask_anchors_the_second_and_a_done_blocker_gives_its_tip` (`t:103`); `remaining` is asked as
  `remaining_subtasks(b_plan.story)`.
- `test_a_two_blocker_story_roots_on_its_merged_base` (`t:125`).
- `test_a_blocker_cycle_is_refused_before_any_geometry` (`t:144`).
- `test_a_story_behind_a_subtask_less_two_blocker_story_stacks_on_that_base` (`t:152`).
- `test_a_milestone_with_nothing_pending_plans_no_levels` (`t:169`).

### 5.8 `tests/modules/runs/application/logic/test_story_tips.py` (new)

- `test_story_tips_name_every_story_with_subtasks_in_census_order` (`t:418`).

### 5.9 `tests/modules/runs/application/logic/test_supervisor_plan.py` (new)

- `test_every_census_story_is_rooted_and_tipped_done_ones_included` (`t:845`).
- `test_checkpoints_given_mark_the_plan_resuming_even_when_empty` (added): `checkpoints={}` → `resuming is True`,
  `checkpoints == {}`; `checkpoints=None` → `resuming is False`; a given mapping is copied (mutating the argument
  after the call does not change the plan).

### 5.10 `tests/modules/runs/application/logic/test_collect_outcomes.py` (new)

- `test_outcomes_follow_the_lanes_in_wave_order` (`t:864`): `succeeded={a.id}`.
- `test_an_error_that_is_no_lane_error_is_escalated_with_its_type_and_message` (`t:908`, the outcome half).
- `test_a_base_only_lanes_outcome_follows_the_waves_in_census_order` (`t:942`, both halves).
- `test_a_finished_outcome_without_a_node_output_is_not_done` (added): `id in finished` but not in `succeeded`, no
  error → `pending`.
- `test_the_primary_mark_does_not_change_the_raised_outcome` (added): after the call the `LaneEscalated`'s
  `.outcome.primary` is still `False`.

## 6. The maps and documents

### 6.1 `docs/project/engine-test-map/test_orchestrate.md` (new)

Format of `test_runs.md` and `test_base_branch.md`: `# Test map: `am` `tests/test_orchestrate.py``; a `Source:` line
(`am` at `74cc2a0`, `tests/test_orchestrate.py`, which tests `src/agent_manager/orchestrate.py`; card `74a873fc`);
an `Abbreviations:` paragraph (one alias per new test file, form `` `XX` is `tests/...py` `` so the meta-test resolves
them); `## Findings`; `## Where each name went`; `## Tests` (`| `am` test | verdict | `unlit` test | note |`, one row
per `def test_` of the file, `name:LINE` with the line of its `def`, in file order); `## Added`.

- **Exactly 376 rows.** The rows are generated from an `ast` walk of the pinned file (every `FunctionDef` and
  `AsyncFunctionDef` named `test_*`, nested ones included), and the implementer checks the count and the names against
  that walk before committing.
- **This card's 26 rows**: `moved`/`reshaped` for `t:103 125 144 152 169 418 548 597 619 635 671 712 790 812 819 830 845
  864 908 942` (20), naming the tests of section 5 (`635` is `reshaped`: the hint text is `unlit resume`); `left` for
  `t:732` (note: `card 03.5.4.5`; the canceled board status is `milestone_status`, and the run-end comment is card
  03.5.2.1's `compose_run_end`; the payload half is `CP::test_a_cancel_payload_leads_with_the_canceled_status`), `t:748`,
  `t:764`, `t:782` (`card 03.5.3.2`: `IntegrateSuccess`/`IntegrateEscalation` and the two payload builders), `t:932`
  (`card 03.5.5.2`: `builds_a_base_alone`), `t:1693` (`card 03.5.5.3`: `Driver`, Finding 3).
- **The other 350 rows** are `left`, each note starting `card 03.5.x.y` and naming the function the test pins. The card
  is the one whose description brings over the function the test is about (its assertions' subject); a test that
  drives a whole run goes to the card of the entry point it calls. Open each test; do not trust the section header when
  the body disagrees:

  | `am` function(s) a test is about | card |
  |---|---|
  | `refresh_git`, `resumable_milestone_run`, `find_run_milestone`, `open_cards`, `resume_point`, `resume_checkpoints`, `reopen_rows`, `stale_story_anchors`, `reroll_stale_stories`, `record_plan` | `03.5.4.2` |
  | `milestone_claims`, `story_claims`, `milestone_card_ids`, `preflight_milestone`, `story_census` | `03.5.4.3` |
  | `preflight_story`; `cli` card preflight (`refuse_claimed`, `run_lease`, `preflight_card`) | `03.5.4.4` |
  | `board_prefixes`, `MilestoneBlockersError`, `milestone_bases`, `board_claims`, `milestone_status`, `preflight_board` | `03.5.4.5` |
  | `StoryRecorder` | `03.5.5.1` |
  | `build_merged_base`, `builds_a_base_alone`, `base_only_lane` | `03.5.5.2` |
  | `lane`, `Driver`, the comments a lane posts | `03.5.5.3` |
  | `run_until_killed`, `build_dag_tree`, `supervise` (and its semaphore) | `03.5.5.4` |
  | `cli` card run (`drive_subtask*`, `run_card*`, `runner_factory_for`) | `03.5.6.1` |
  | `run_story` | `03.5.6.2` |
  | `RecordedMilestoneRun`, `recorded_milestone_run`, `run_milestone_engine` | `03.5.6.3` |
  | `run_milestone`, `run_board_engine`, `run_board` | `03.5.6.4` |
  | `detach_milestone`, `detach_story`, `detach_board`, `cli` detach | `03.5.7.1` |
  | the dry runs | `03.5.7.2` |
  | `pause`, `cancel` (the commands and `request_control`) | `03.5.8.1` |
  | `reset` | `03.5.8.2` |
  | `resume` (the command, `resume_run`) | `03.5.8.3` |
  | harness timeouts and `run`'s flags | `03.5.8.4` |
  | the `run` command, `main`, the envelope | `03.5.8.5` |

  A test that fits no row is `left` with `card 03.5.6.4` and the reason "a whole milestone run".
- **`## Where each name went`**: the table of section 1, plus a line for each name not built here and its card.
- **`## Added`**: one row per `added` test of section 5.

### 6.2 Findings of `test_orchestrate.md` (each ends with a closing the meta-test accepts)

1. `integrated_payload` and `integrate_escalated_payload` are not built: their inputs `IntegrateSuccess` and
   `IntegrateEscalation` belong to `integration.py`, which card `da5cbc72` brings over; defining them here would put
   two definitions of the same values in one module from two parallel branches. Rows `t:748`, `t:764`, `t:782`.
   Closed by card `da5cbc72`.
2. `post_comment` and `post_comment_async` (queue a comment, then flush its card's pending rows, a board failure a
   warning) are not built: the outbox, `RunRecords` and `RunsBoard` are card `bf93cdf1`'s, not in this card's base,
   and the dead-code guard refuses those ports without a user. Their behaviour is proved only by the whole-run comment
   tests (`t:6216` onward), rowed to the lane and engine cards. Closed by card `bf93cdf1`.
3. `Driver` (the keyword signature of one subtask's drive, the seam a lane awaits) is not built: it is a `Protocol`
   whose only user is the lane, and `t:1693` compares it with `cli.drive_subtask_async`, which card `0a562e16` brings
   over. Closed by card `008d8ced`.
4. `escalated_payload` with `primary_story=None` no longer picks an escalation tied to no story over a lane's
   (section 4.5; `test_an_unnamed_primary_is_never_the_escalation_tied_to_no_story`). Closed by `<sha>`: see
   [engine-deviations.md](../engine-deviations.md).

   `<sha>` is the short hash of the commit that lands the fix, filled in once it exists; the entry's last sentence must
   end at the link for the meta-test to accept it.
5. `collect_outcomes` takes the ids of the nodes that produced an output, not the `grafo` nodes; that the adapter gives
   exactly those ids is proved with the real graph. Closed by card `2fe248df`.
6. `t:732` is proved here only for the payload; the board status (`milestone_status`) and the run-end comment
   (`compose_run_end`) are other cards'. Closed by card `321468e4`.

### 6.3 `docs/project/engine-deviations.md` (new section, at the end)

`## `escalated_payload`'s unnamed primary is a lane's`, in the file's style:

- **`am`.** `escalated_payload` picks the first escalated outcome whose `story` equals `primary_story`; with
  `primary_story=None` that is an escalation tied to no story (a foreign error) when one is listed, even after a lane's
  escalation.
- **`unlit`.** `None` names no story: the primary is the first escalated outcome in census order.
- **Differs from.** No recording (a foreign error is not recorded). The pin is
  `tests/modules/runs/application/logic/test_escalated_payload.py::test_an_unnamed_primary_is_never_the_escalation_tied_to_no_story`.
- **Commit.** The commit that lands the fix.
- **Milestone 5.** The replay expects nothing different: no scenario reaches this case.

### 6.4 `docs/project/engine-test-map/README.md`

Add one row to `## Milestone 5: the files mapped`:
`| [test_orchestrate.md](test_orchestrate.md) | `tests/test_orchestrate.py` | `74a873fc` | 376 | 20 | 356 | N |`, with
`N` the number of `added` rows written. Nothing else in the README changes.

## 7. Out of scope

- `integrated_payload`, `integrate_escalated_payload`, `IntegrateSuccess`, `IntegrateEscalation` (card `da5cbc72`).
- `post_comment`, `post_comment_async`, `_utcnow`, the comment composers, the outbox, `RunRecords`, `RunsBoard`
  (cards `96279f00`, `bf93cdf1`).
- `Driver`, `lane`, `StoryRecorder`, `build_merged_base`, `builds_a_base_alone`, `base_only_lane`, `build_dag_tree`,
  `supervise`, `GraphRunner`, `GRAFO_LOGGER`, `MILESTONE_WORKFLOW`, the `TypeVar` `T` (S5 cards).
- `orchestrate.py` from l. 610 on (`refresh_git` and after): the cards of section 6.1's table.
- Any port, adapter, service, controller use case, `contract/` export, composition-root change, scenario file.
- Replacing rows of other map files (`test_comments.md`, `test_cli.md`, ...).

## 8. Tasks for the planner

1. Domain values: `domain/lane.py` and `domain/supervisor_plan.py` with `test_lane.py` and `test_supervisor_plan.py`
   (sections 4.1, 4.6 first bullet, 4.7 first bullet; tests 5.1, 5.2), plus the builders of 5.0.
2. Payloads: `lane_rows.py`, `controlled_payload.py`, `escalated_payload.py` (with the fix of 4.5, failing test first),
   `bases_payload.py` with their tests (5.3-5.6), and the deviation section 6.3 in the same commit as the fix.
3. Planning: `plan_levels.py`, `story_tips.py`, `supervisor_plan.py` with their tests (5.7-5.9).
4. Outcomes: `collect_outcomes.py` with its test (5.10).
5. The map: `test_orchestrate.md` with all 376 rows (generated, then checked by count and names against the `ast`
   walk), its Findings (6.2), and the README row (6.4). The three gates green.

---

# 03.5.4.1 runs: payloads, outcomes and the supervisor plan — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bring over the pure part of `am`'s `orchestrate.py` (l. 109-607) that describes what a milestone's lanes did and what the supervisor schedules, as values in `unlit/modules/runs/domain/` and one-rule files in `unlit/modules/runs/application/logic/`, and map all 376 tests of `am`'s `tests/test_orchestrate.py` in `docs/project/engine-test-map/test_orchestrate.md`.

**Architecture:** Two domain files (`lane.py`: `LaneKind`, `LaneOutcome`, `LaneEscalated`, `LaneStopped`; `supervisor_plan.py`: `PlannedStory`, `SupervisorPlan`) and eight pure logic files (`lane_rows`, `controlled_payload`, `escalated_payload`, `bases_payload`, `plan_levels`, `story_tips`, `supervisor_plan`, `collect_outcomes`), each with a unit test in the folder `xarch where` gives. No port, adapter, service, controller use case or `contract/` name is added. One behaviour change (the unnamed primary of `escalated_payload`) is fixed and recorded in `docs/project/engine-deviations.md`.

**Tech Stack:** Python 3.13, `dataclasses`, pytest (`uv run pytest -q`), ruff, `xarch`.

**Spec:** `docs/superpowers/specs/03-5-4-1-runs-payloads-74a873fc.md` (prepended above this header, verbatim; read it before any task). Its parents: `docs/superpowers/specs/2026-12-03-phase-03-milestone-5-runs-design.md` (M5) and `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (P3). Source (read only, never imported, never edited): `/home/mtts/Code/agent-manager-pin/src/agent_manager/orchestrate.py` l. 109-607 and `/home/mtts/Code/agent-manager-pin/tests/test_orchestrate.py`, `am` at `74cc2a0`.

## Global Constraints

- Gates, all green at the end of every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- No `#` comments in `unlit/` or `tests/` (tool directives `# noqa`, `# type: ignore`, `# pragma:` stay); the `xarch` guard `no-comments` enforces it.
- Docstrings state the contract only: no `am`, no history, no "T6"/"supervisor-tree", no card ids, no comparison with `am`.
- Every file of this card is pure: no port, adapter, service, controller use case, `contract/` export, `Protocol`, composition-root change.
- `runs`' `domain/` may import only its own `domain/`, `kernel/`, `kernel/logic/` and `pydantic`; its `application/logic/` only its own `application/logic/`, `domain/`, `kernel/`, `kernel/logic/` and no library. No file names a `grafo` type. Nothing is imported from `workflow`, `runstore`, `harness`, `board` or `profile`.
- Payload keys, their order and their values are copied key for key from `am`, in the same insertion order. The pause hint is `unlit resume <run_id>`. The cancel key is `CANCELED` from `unlit/kernel/logic/canceled.py` (`"canceled"`, never `"cancelled"`).
- Tests: unit tier only, each in the folder `xarch where` gives it; no private names, no fakes, no mocks, no clock, nothing skipped; standalone tests named for their outcome, table tests named for the rule with sentence `id`s (`pytest.param(..., id="<sentence>")`). Helper data from `tests/modules/runs/builders.py`.
- Never loosen the profile, a guard, a gate or an existing test. Nothing under `tests/scenario/` changes. The pinned `am` checkout is read, never edited.
- ruff: line length 140, import sorting (`I`): run `uv run ruff check --fix` if only the import order is reported.

## Review Focus

1. A **pause** while a lane is escalated: the pause payload must never carry `escalations` (the pause branch returns before the escalation list). Pinned by `test_a_pause_never_lists_escalations` (Task 2).
2. A **`primary_story` that names a lane that did not escalate** (a stopped or pending story): the primary falls back to the first escalation in the order given, never to `None`-story or a crash. Pinned by `test_a_primary_story_that_did_not_escalate_falls_back_to_the_first_escalation` (Task 2).
3. **The same story escalating twice** in the graph's error list: the first `LaneEscalated` per story counts, and only the first of the whole list is primary. Pinned by `test_a_story_escalated_twice_keeps_its_first_outcome` (Task 4).
4. **A base-only lane** (a story in no wave) with a finished outcome but no node output: its outcome is still listed, because `succeeded` is not read for base-only lanes. Pinned by `test_a_base_only_lanes_finished_outcome_counts_without_a_node_output` (Task 4).
5. **The `warnings` list** a payload returns is the caller's own list object (the run appends to it later); a copy would drop late warnings. Pinned by the `payload["warnings"] is warnings` assertions of `test_a_pause_lists_stopped_completed_pending_and_the_resume_hint` and `test_the_primary_is_named_and_the_rest_are_listed_in_census_order` (Task 2).

## File structure

| File | Responsibility |
|---|---|
| `unlit/modules/runs/domain/lane.py` (new) | `LaneKind`, `LaneOutcome`, `LaneEscalated`, `LaneStopped` |
| `unlit/modules/runs/domain/supervisor_plan.py` (new) | `PlannedStory`, `SupervisorPlan` (+ property `planned`) |
| `unlit/modules/runs/application/logic/lane_rows.py` (new) | `stopped_row`, `escalation_row` |
| `unlit/modules/runs/application/logic/controlled_payload.py` (new) | `controlled_payload` |
| `unlit/modules/runs/application/logic/escalated_payload.py` (new) | `escalated_payload` (with the fix) |
| `unlit/modules/runs/application/logic/bases_payload.py` (new) | `bases_payload`, `with_bases` |
| `unlit/modules/runs/application/logic/plan_levels.py` (new) | `plan_levels` |
| `unlit/modules/runs/application/logic/story_tips.py` (new) | `story_tips` |
| `unlit/modules/runs/application/logic/supervisor_plan.py` (new) | `supervisor_plan` |
| `unlit/modules/runs/application/logic/collect_outcomes.py` (new) | `collect_outcomes` |
| `tests/modules/runs/builders.py` (modify, append) | `a_lane_outcome`, `a_plan_id`, `a_plan_subtask`, `a_plan_story` |
| `tests/modules/runs/domain/test_lane.py`, `test_supervisor_plan.py` (new) | unit tests of the domain values |
| `tests/modules/runs/application/logic/test_{lane_rows,controlled_payload,escalated_payload,bases_payload,plan_levels,story_tips,supervisor_plan,collect_outcomes}.py` (new) | unit tests of each rule |
| `docs/project/engine-deviations.md` (modify, append a section) | the unnamed-primary fix |
| `docs/project/engine-test-map/test_orchestrate.md` (new) | the 376-row map |
| `docs/project/engine-test-map/README.md` (modify, one row) | the map's counts |

`uv run xarch where` was run for `domain/lane.py`, `domain/supervisor_plan.py`, `application/logic/lane_rows.py`, `tests/modules/runs/domain/test_lane.py` and `tests/modules/runs/application/logic/test_lane_rows.py`: domain files are "domain/ in module 'runs'" (may import own `domain/`, `kernel/`, `kernel/logic/`; library `pydantic`), logic files are "application/logic/ in module 'runs'" (no library), tests are unit tier mirroring them. Run `uv run xarch where <path>` once more before creating each file; if it says anything else, stop and report.

---

### Task 1: Domain values and builders

**Files:**
- Create: `unlit/modules/runs/domain/lane.py`
- Create: `unlit/modules/runs/domain/supervisor_plan.py`
- Modify: `tests/modules/runs/builders.py` (imports at the top; new builders appended at the end)
- Test: `tests/modules/runs/domain/test_lane.py`, `tests/modules/runs/domain/test_supervisor_plan.py`

**Interfaces:**
- Consumes: `RootPlan` (`unlit/modules/runs/domain/stack.py`), `StoryPlan`, `SubtaskPlan` (`unlit/modules/runs/domain/census.py`), `StoryRun`, `SubtaskRun` (`unlit/modules/runs/domain/models.py`), builders `a_card_uuid(hex8)`, `a_subtask_plan(id, status="todo", title=None)`, `a_story_plan(id, blocked_by=None, status="todo", subtasks=None)`.
- Produces:
  - `LaneKind = Literal["done", "escalated", "stopped", "pending"]`
  - `@dataclass(frozen=True) class LaneOutcome(kind: LaneKind, story: str | None, level: int | None, subtask: str | None = None, failed_phase: str | None = None, detail: str | None = None, before_phase: str | None = None, completed: tuple[str, ...] = (), warnings: tuple[str, ...] = (), primary: bool = False, base: RootPlan | None = None)`
  - `class LaneEscalated(Exception)` and `class LaneStopped(Exception)`, each `__init__(self, outcome: LaneOutcome)`, attribute `.outcome`.
  - `@dataclass(frozen=True) class PlannedStory(story: StoryPlan, level: int, bases: dict[str, str], tip: str)`
  - `@dataclass(frozen=True) class SupervisorPlan(stories: tuple[StoryPlan, ...], levels: tuple[tuple[PlannedStory, ...], ...], roots: dict[str, RootPlan], tips: dict[str, str], rows: dict[str, tuple[StoryRun, dict[str, SubtaskRun]]], checkpoints: Mapping[str, Any] = field(default_factory=dict), resuming: bool = False)` with property `planned -> dict[str, PlannedStory]`.
  - Builders: `a_lane_outcome(kind: LaneKind, story: str | None, level: int | None = 0, **fields: object) -> LaneOutcome`, `a_plan_id(n: int) -> str`, `a_plan_subtask(n: int, status: str = "todo") -> SubtaskPlan`, `a_plan_story(n: int, subtasks: list[SubtaskPlan], status: str = "todo", blocked_by: list[str] | None = None) -> StoryPlan`.

- [ ] **Step 1: Check placement**

Run: `uv run xarch where unlit/modules/runs/domain/lane.py && uv run xarch where unlit/modules/runs/domain/supervisor_plan.py && uv run xarch where tests/modules/runs/domain/test_lane.py && uv run xarch where tests/modules/runs/domain/test_supervisor_plan.py`
Expected: `part: domain/ in module 'runs'` for the two sources, `kind: test, unit tier` mirroring `domain/` for the two tests.

- [ ] **Step 2: Add the builders**

In `tests/modules/runs/builders.py`, the import block becomes:

```python
from pathlib import Path

from unlit.modules.runs.domain.census import StoryPlan, SubtaskPlan
from unlit.modules.runs.domain.lane import LaneKind, LaneOutcome
from unlit.modules.runs.domain.models import Attempt, Dispatch, PhaseRun, Run, RunConfig, StoryRun, SubtaskRun
from unlit.modules.runs.domain.published import CardNode
```

Append at the end of the file:

```python


def a_lane_outcome(kind: LaneKind, story: str | None, level: int | None = 0, **fields: object) -> LaneOutcome:
    return LaneOutcome(kind=kind, story=story, level=level, **fields)


def a_plan_id(n: int) -> str:
    return a_card_uuid(f"{n:08x}")


def a_plan_subtask(n: int, status: str = "todo") -> SubtaskPlan:
    return a_subtask_plan(a_plan_id(n), status, f"subtask {n}")


def a_plan_story(n: int, subtasks: list[SubtaskPlan], status: str = "todo", blocked_by: list[str] | None = None) -> StoryPlan:
    return a_story_plan(a_plan_id(n), blocked_by, status, subtasks)
```

- [ ] **Step 3: Write the failing domain tests**

Create `tests/modules/runs/domain/test_lane.py`:

```python
from dataclasses import replace

import pytest

from tests.modules.runs.builders import a_lane_outcome
from unlit.modules.runs.domain.lane import LaneEscalated, LaneOutcome, LaneStopped


def test_a_lane_outcome_has_no_base_by_default():
    outcome = LaneOutcome(kind="done", story="A", level=0)

    assert outcome.base is None
    assert (outcome.subtask, outcome.failed_phase, outcome.detail, outcome.before_phase) == (None, None, None, None)
    assert (outcome.completed, outcome.warnings, outcome.primary) == ((), (), False)
    assert replace(outcome, primary=True) == LaneOutcome(kind="done", story="A", level=0, primary=True)


def test_lane_errors_carry_their_outcome():
    escalated = a_lane_outcome("escalated", "A", subtask="a1", detail="red")
    stopped = a_lane_outcome("stopped", "B", subtask="b1")

    raised = LaneEscalated(escalated)
    parked = LaneStopped(stopped)

    assert raised.outcome is escalated
    assert parked.outcome is stopped
    assert isinstance(raised, Exception) and isinstance(parked, Exception)
    assert not isinstance(raised, LaneStopped)
    assert not isinstance(parked, LaneEscalated)


@pytest.mark.parametrize("error, message", [
    pytest.param(LaneEscalated(LaneOutcome(kind="escalated", story="A", level=0, subtask="a1", detail="red")),
                 "story A escalated at a1: red", id="an escalation names its subtask and detail"),
    pytest.param(LaneStopped(LaneOutcome(kind="stopped", story="B", level=0, subtask="b1")),
                 "story B stopped before b1", id="a stop names the subtask it stopped before"),
])
def test_a_lane_error_message_names_the_story_and_the_subtask(error, message):
    assert str(error) == message
```

Create `tests/modules/runs/domain/test_supervisor_plan.py`:

```python
from tests.modules.runs.builders import a_story_plan
from unlit.modules.runs.domain.supervisor_plan import PlannedStory, SupervisorPlan


def a_planned(story_id: str, level: int) -> PlannedStory:
    return PlannedStory(story=a_story_plan(story_id), level=level, bases={f"{story_id}1": "main"}, tip=f"m3/{story_id}")


def test_planned_is_every_pending_story_by_id_in_wave_order():
    c, a = a_planned("c", 0), a_planned("a", 0)
    b = a_planned("b", 1)

    plan = SupervisorPlan(stories=(a.story, b.story, c.story), levels=((c, a), (b,)), roots={}, tips={}, rows={})

    assert list(plan.planned) == ["c", "a", "b"]
    assert plan.planned == {"c": c, "a": a, "b": b}


def test_a_supervisor_plan_has_no_checkpoints_and_is_not_resuming_by_default():
    plan = SupervisorPlan(stories=(), levels=(), roots={}, tips={}, rows={})
    other = SupervisorPlan(stories=(), levels=(), roots={}, tips={}, rows={})

    assert plan.checkpoints == {}
    assert plan.resuming is False
    assert plan.checkpoints is not other.checkpoints
```

- [ ] **Step 4: Run them to verify they fail**

Run: `uv run pytest tests/modules/runs/domain/test_lane.py tests/modules/runs/domain/test_supervisor_plan.py -q`
Expected: collection errors, `ModuleNotFoundError: No module named 'unlit.modules.runs.domain.lane'` (and `...supervisor_plan`).

- [ ] **Step 5: Write `domain/lane.py`**

```python
from dataclasses import dataclass
from typing import Literal

from unlit.modules.runs.domain.stack import RootPlan

LaneKind = Literal["done", "escalated", "stopped", "pending"]
"""How one story's lane ended: finished, escalated, stopped (parked by a stop, or saw it before a subtask), or never
started."""


@dataclass(frozen=True)
class LaneOutcome:
    """What one story's lane did.

    `subtask` is the subtask that escalated or that the lane stopped before. `failed_phase` and `detail` describe an
    escalation, `before_phase` a stop. `completed` and `warnings` are this lane's own, in the order they arrived.
    `story` and `level` are `None` only for an error no lane raised, which is tied to no story. `primary` marks the
    escalation that leads the run's result. `base` is the merged base this lane built, or `None` when it built none.
    """

    kind: LaneKind
    story: str | None
    level: int | None
    subtask: str | None = None
    failed_phase: str | None = None
    detail: str | None = None
    before_phase: str | None = None
    completed: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()
    primary: bool = False
    base: RootPlan | None = None


class LaneEscalated(Exception):
    """A lane's escalation, raised so that no story depending on it starts.

    `outcome` is the outcome given, the same object. The message is `story <story> escalated at <subtask>: <detail>`.
    """

    def __init__(self, outcome: LaneOutcome) -> None:
        super().__init__(f"story {outcome.story} escalated at {outcome.subtask}: {outcome.detail}")
        self.outcome = outcome


class LaneStopped(Exception):
    """A lane that parked, or saw the stop before a subtask, raised so that no story depending on it starts.

    `outcome` is the outcome given, the same object. The message is `story <story> stopped before <subtask>`.
    """

    def __init__(self, outcome: LaneOutcome) -> None:
        super().__init__(f"story {outcome.story} stopped before {outcome.subtask}")
        self.outcome = outcome
```

- [ ] **Step 6: Write `domain/supervisor_plan.py`**

```python
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from unlit.modules.runs.domain.census import StoryPlan
from unlit.modules.runs.domain.models import StoryRun, SubtaskRun
from unlit.modules.runs.domain.stack import RootPlan


@dataclass(frozen=True)
class PlannedStory:
    """One pending story with its dispatch level and its stack geometry.

    `bases` maps every subtask of the story's full ordered list, finished ones included, to the branch it stacks on, so
    a finished first subtask still anchors the second. `tip` is the branch the story's stack ends on.
    """

    story: StoryPlan
    level: int
    bases: dict[str, str]
    tip: str


@dataclass(frozen=True)
class SupervisorPlan:
    """What the supervisor schedules.

    `stories` is every census story, finished ones included, in census order; `roots` and `tips` cover all of them,
    keyed by story id. `levels` are the pending stories' waves, and `rows` their recorded story and subtask rows.
    `checkpoints`, keyed by card id, are what a resume continues (empty by default, a new mapping per plan); `resuming`
    marks a resumed run.
    """

    stories: tuple[StoryPlan, ...]
    levels: tuple[tuple[PlannedStory, ...], ...]
    roots: dict[str, RootPlan]
    tips: dict[str, str]
    rows: dict[str, tuple[StoryRun, dict[str, SubtaskRun]]]
    checkpoints: Mapping[str, Any] = field(default_factory=dict)
    resuming: bool = False

    @property
    def planned(self) -> dict[str, PlannedStory]:
        """The pending stories by id, in wave order and, within a wave, in the wave's order."""
        return {planned.story.id: planned for level in self.levels for planned in level}
```

- [ ] **Step 7: Run the tests to verify they pass**

Run: `uv run pytest tests/modules/runs/domain/test_lane.py tests/modules/runs/domain/test_supervisor_plan.py -q`
Expected: `6 passed` (two standalone tests and two table rows in `test_lane.py`, two in `test_supervisor_plan.py`).

- [ ] **Step 8: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. If `xarch check --strict` reports `LaneEscalated`/`LaneStopped` must live in `domain/errors.py`, move both classes there unchanged (same names, same docstrings, `errors.py` then imports `LaneOutcome` from `unlit.modules.runs.domain.lane`), update the imports of `test_lane.py` to `from unlit.modules.runs.domain.errors import LaneEscalated, LaneStopped`, and use that import path in every later task. If it reports the builders as unused (`a_plan_id`, `a_plan_subtask`, `a_plan_story` are first used in Task 2/3), move those three into the Task 2 commit instead.

- [ ] **Step 9: Commit**

```bash
git add unlit/modules/runs/domain/lane.py unlit/modules/runs/domain/supervisor_plan.py tests/modules/runs/builders.py tests/modules/runs/domain/test_lane.py tests/modules/runs/domain/test_supervisor_plan.py
git commit -m "feat(runs): LaneOutcome, the lane errors, PlannedStory and SupervisorPlan"
```

---

### Task 2: The payloads, and the unnamed-primary fix

**Files:**
- Create: `unlit/modules/runs/application/logic/lane_rows.py`
- Create: `unlit/modules/runs/application/logic/controlled_payload.py`
- Create: `unlit/modules/runs/application/logic/escalated_payload.py`
- Create: `unlit/modules/runs/application/logic/bases_payload.py`
- Modify: `docs/project/engine-deviations.md` (append one section at the end)
- Test: `tests/modules/runs/application/logic/test_lane_rows.py`, `test_controlled_payload.py`, `test_escalated_payload.py`, `test_bases_payload.py`

**Interfaces:**
- Consumes: `LaneOutcome` (`unlit.modules.runs.domain.lane`), `RootPlan`, `Command` (`unlit/kernel/stop.py`: `Literal["pause", "cancel"]`), `CANCELED` (`unlit/kernel/logic/canceled.py`), builders `a_lane_outcome`, `a_plan_id`.
- Produces:
  - `stopped_row(outcome: LaneOutcome) -> dict[str, Any]`, `escalation_row(outcome: LaneOutcome) -> dict[str, Any]`
  - `controlled_payload(run_id: str, command: Command, outcomes: Sequence[LaneOutcome], warnings: list[str]) -> dict[str, Any]`
  - `escalated_payload(run_id: str, primary_story: str | None, outcomes: Sequence[LaneOutcome], warnings: list[str]) -> dict[str, Any]`
  - `bases_payload(outcomes: Sequence[LaneOutcome]) -> list[dict[str, Any]]`, `with_bases(payload: dict[str, Any], built: list[dict[str, Any]]) -> dict[str, Any]`

- [ ] **Step 1: Check placement**

Run: `for f in lane_rows controlled_payload escalated_payload bases_payload; do uv run xarch where unlit/modules/runs/application/logic/$f.py; uv run xarch where tests/modules/runs/application/logic/test_$f.py; done`
Expected: `application/logic/ in module 'runs'` and `test, unit tier` for each.

- [ ] **Step 2: Write the failing tests for the rows and the controlled payload**

Create `tests/modules/runs/application/logic/test_lane_rows.py`:

```python
from tests.modules.runs.builders import a_lane_outcome
from unlit.modules.runs.application.logic.lane_rows import escalation_row, stopped_row


def test_stopped_row_lists_the_story_the_subtask_and_the_phase_it_parked_before():
    outcome = a_lane_outcome("escalated", "A", level=3, subtask="a2", before_phase="implement", detail="ignored")

    row = stopped_row(outcome)

    assert row == {"story": "A", "subtask": "a2", "before_phase": "implement"}
    assert list(row) == ["story", "subtask", "before_phase"]


def test_escalation_row_lists_level_story_subtask_failed_phase_and_detail():
    outcome = a_lane_outcome("stopped", "B", level=2, subtask="b1", failed_phase="review", detail="x", before_phase="plan")

    row = escalation_row(outcome)

    assert row == {"level": 2, "story": "B", "subtask": "b1", "failed_phase": "review", "detail": "x"}
    assert list(row) == ["level", "story", "subtask", "failed_phase", "detail"]
```

(The kinds are deliberately the "wrong" ones: neither row looks at `kind`.)

Create `tests/modules/runs/application/logic/test_controlled_payload.py`:

```python
from dataclasses import replace

import pytest

from tests.modules.runs.builders import a_lane_outcome
from unlit.modules.runs.application.logic.controlled_payload import controlled_payload

PARKED = a_lane_outcome("stopped", "A", subtask="a1", before_phase="plan")


def test_a_pause_lists_stopped_completed_pending_and_the_resume_hint():
    parked = a_lane_outcome("stopped", "A", subtask="a2", before_phase="implement", completed=("a1",))
    finished = a_lane_outcome("done", "B", completed=("b1", "b2"))
    between = a_lane_outcome("stopped", "C", level=1, subtask="c1")
    queued = a_lane_outcome("pending", "D", level=1)
    warnings = ["gate warned"]

    payload = controlled_payload("run-1", "pause", [parked, finished, between, queued], warnings)

    assert payload == {
        "paused": True,
        "run_id": "run-1",
        "stopped": [
            {"story": "A", "subtask": "a2", "before_phase": "implement"},
            {"story": "C", "subtask": "c1", "before_phase": None},
        ],
        "completed": ["a1", "b1", "b2"],
        "pending": ["D"],
        "warnings": ["gate warned"],
        "resume": "unlit resume run-1",
    }
    assert list(payload) == ["paused", "run_id", "stopped", "completed", "pending", "warnings", "resume"]
    assert payload["warnings"] is warnings


def test_a_cancel_lists_escalations_primary_first_and_has_no_resume_hint():
    first = a_lane_outcome("escalated", "A", subtask="a1", failed_phase="review", detail="x")
    parked = a_lane_outcome("stopped", "B", subtask="b1", before_phase="implement")
    primary = a_lane_outcome("escalated", "C", subtask="c1", failed_phase="verify", detail="y", primary=True)

    payload = controlled_payload("run-1", "cancel", [first, parked, primary], [])

    assert payload == {
        "canceled": True,
        "run_id": "run-1",
        "stopped": [{"story": "B", "subtask": "b1", "before_phase": "implement"}],
        "completed": [],
        "pending": [],
        "warnings": [],
        "escalations": [
            {"level": 0, "story": "C", "subtask": "c1", "failed_phase": "verify", "detail": "y"},
            {"level": 0, "story": "A", "subtask": "a1", "failed_phase": "review", "detail": "x"},
        ],
    }
    assert list(payload) == ["canceled", "run_id", "stopped", "completed", "pending", "warnings", "escalations"]


def test_an_unmarked_cancel_leads_with_the_first_escalation():
    first = a_lane_outcome("escalated", "A", subtask="a1", failed_phase="review", detail="x")
    primary = a_lane_outcome("escalated", "C", subtask="c1", failed_phase="verify", detail="y", primary=True)

    payload = controlled_payload("run-1", "cancel", [first, replace(primary, primary=False)], [])

    assert [row["story"] for row in payload["escalations"]] == ["A", "C"]


@pytest.mark.parametrize("command, absent, present", [
    pytest.param("pause", ("escalated", "failed_phase"), "paused", id="a pause has no escalated or failed phase key"),
    pytest.param("cancel", ("escalated", "failed_phase"), "canceled", id="a cancel has no escalated or failed phase key"),
    pytest.param("cancel", ("escalations",), "canceled", id="a cancel with no escalation has no escalations key"),
    pytest.param("cancel", ("resume", "paused"), "canceled", id="a cancel has no resume and no paused key"),
    pytest.param("cancel", ("cancelled",), "canceled", id="a cancel is spelled canceled"),
    pytest.param("pause", ("canceled", "cancelled"), "paused", id="a pause has no canceled key"),
])
def test_a_control_payload(command, absent, present):
    payload = controlled_payload("run-1", command, [PARKED], [])

    assert payload[present] is True
    assert [key for key in absent if key in payload] == []


def test_a_cancel_payload_leads_with_the_canceled_status():
    payload = controlled_payload("run-1", "cancel", [PARKED], [])

    assert next(iter(payload)) == "canceled"
    assert payload["canceled"] is True


def test_a_pause_never_lists_escalations():
    escalated = a_lane_outcome("escalated", "A", subtask="a1", failed_phase="review", detail="x", primary=True)

    payload = controlled_payload("run-1", "pause", [escalated, PARKED], [])

    assert "escalations" not in payload
    assert payload["resume"] == "unlit resume run-1"
```

- [ ] **Step 3: Run them to verify they fail**

Run: `uv run pytest tests/modules/runs/application/logic/test_lane_rows.py tests/modules/runs/application/logic/test_controlled_payload.py -q`
Expected: collection errors, `ModuleNotFoundError: No module named 'unlit.modules.runs.application.logic.lane_rows'` (and `...controlled_payload`).

- [ ] **Step 4: Write `logic/lane_rows.py`**

```python
from typing import Any

from unlit.modules.runs.domain.lane import LaneOutcome


def stopped_row(outcome: LaneOutcome) -> dict[str, Any]:
    """A stopped lane as every payload lists it: `story`, `subtask` (the subtask it stopped at) and `before_phase` (the
    phase it parked before, `None` when it stopped between subtasks), in that order. `kind` is not read."""
    return {
        "story": outcome.story,
        "subtask": outcome.subtask,
        "before_phase": outcome.before_phase,
    }


def escalation_row(outcome: LaneOutcome) -> dict[str, Any]:
    """An escalated lane as `also_escalated` and `escalations` list it: `level`, `story`, `subtask`, `failed_phase` and
    `detail`, in that order. `kind` is not read."""
    return {
        "level": outcome.level,
        "story": outcome.story,
        "subtask": outcome.subtask,
        "failed_phase": outcome.failed_phase,
        "detail": outcome.detail,
    }
```

- [ ] **Step 5: Write `logic/controlled_payload.py`**

```python
from collections.abc import Sequence
from typing import Any

from unlit.kernel.logic.canceled import CANCELED
from unlit.kernel.stop import Command
from unlit.modules.runs.application.logic.lane_rows import escalation_row, stopped_row
from unlit.modules.runs.domain.lane import LaneOutcome


def controlled_payload(
    run_id: str,
    command: Command,
    outcomes: Sequence[LaneOutcome],
    warnings: list[str],
) -> dict[str, Any]:
    """The result of a run a `pause` or `cancel` ended, outcomes in wave order; a new dict.

    Keys in order: `paused` (on a pause) or `canceled` (on a cancel), `True`; `run_id`; `stopped` (the `stopped_row` of
    every stopped outcome, in order); `completed` (every outcome's completed subtasks, whatever its kind, in order);
    `pending` (the story of every pending outcome, in order); `warnings` (the list given, the same object). A pause
    adds `resume`, `unlit resume <run_id>`, and nothing else. A cancel adds `escalations` only when an outcome
    escalated: the primary's `escalation_row` first (the first outcome marked `primary`, else the first escalated
    one), then every other escalated outcome's, in order. There is never an `escalated` or `failed_phase` key.
    """
    payload: dict[str, Any] = {
        "paused" if command == "pause" else CANCELED: True,
        "run_id": run_id,
        "stopped": [stopped_row(outcome) for outcome in outcomes if outcome.kind == "stopped"],
        "completed": [subtask for outcome in outcomes for subtask in outcome.completed],
        "pending": [outcome.story for outcome in outcomes if outcome.kind == "pending"],
        "warnings": warnings,
    }
    if command == "pause":
        payload["resume"] = f"unlit resume {run_id}"
        return payload
    escalations = [outcome for outcome in outcomes if outcome.kind == "escalated"]
    if escalations:
        primary = next((outcome for outcome in escalations if outcome.primary), escalations[0])
        payload["escalations"] = [escalation_row(primary)] + [
            escalation_row(outcome) for outcome in escalations if outcome is not primary
        ]
    return payload
```

- [ ] **Step 6: Run them to verify they pass**

Run: `uv run pytest tests/modules/runs/application/logic/test_lane_rows.py tests/modules/runs/application/logic/test_controlled_payload.py -q`
Expected: `13 passed` (2 + 5 standalone + 6 table rows).

- [ ] **Step 7: Write the failing tests for the escalated payload and the bases**

Create `tests/modules/runs/application/logic/test_escalated_payload.py`:

```python
from tests.modules.runs.builders import a_lane_outcome
from unlit.modules.runs.application.logic.escalated_payload import escalated_payload


def test_the_primary_is_named_and_the_rest_are_listed_in_census_order():
    also = a_lane_outcome("escalated", "A", level=2, subtask="a1", failed_phase="review", detail="reviewer found a blocker")
    parked = a_lane_outcome("stopped", "B", level=2, subtask="b2", before_phase="implement")
    primary = a_lane_outcome("escalated", "C", level=2, subtask="c1", failed_phase=None, detail="RuntimeError: boom")
    done = a_lane_outcome("done", "D", level=2, completed=("d1",))
    queued = a_lane_outcome("pending", "E", level=2)
    warnings = ["gate warned"]

    payload = escalated_payload("run-1", "C", [also, parked, primary, done, queued], warnings)

    assert payload == {
        "escalated": True,
        "run_id": "run-1",
        "level": 2,
        "story": "C",
        "subtask": "c1",
        "failed_phase": None,
        "detail": "RuntimeError: boom",
        "warnings": ["gate warned"],
        "also_escalated": [
            {"level": 2, "story": "A", "subtask": "a1", "failed_phase": "review", "detail": "reviewer found a blocker"},
        ],
        "stopped": [{"story": "B", "subtask": "b2", "before_phase": "implement"}],
    }
    assert list(payload) == [
        "escalated", "run_id", "level", "story", "subtask", "failed_phase", "detail", "warnings", "also_escalated", "stopped",
    ]
    assert payload["warnings"] is warnings


def test_a_lone_escalation_has_no_also_escalated_stopped_or_completed_key():
    only = a_lane_outcome("escalated", "A", subtask="a1", failed_phase="verify", detail="red")
    queued = a_lane_outcome("pending", "B")

    payload = escalated_payload("run-1", "A", [only, queued], [])

    assert payload == {
        "escalated": True,
        "run_id": "run-1",
        "level": 0,
        "story": "A",
        "subtask": "a1",
        "failed_phase": "verify",
        "detail": "red",
        "warnings": [],
    }


def test_an_unnamed_primary_falls_back_to_the_first_escalation_in_census_order():
    first = a_lane_outcome("escalated", "A", level=1, subtask="a1", failed_phase="review", detail="x")
    second = a_lane_outcome("escalated", "B", level=1, subtask="b1", failed_phase="verify", detail="y")

    payload = escalated_payload("run-1", None, [first, second], [])

    assert (payload["story"], payload["subtask"]) == ("A", "a1")
    assert payload["also_escalated"] == [{"level": 1, "story": "B", "subtask": "b1", "failed_phase": "verify", "detail": "y"}]


def test_completed_lists_only_the_stopped_lanes_work():
    primary = a_lane_outcome("escalated", "A", subtask="a1", failed_phase="verify", detail="red")
    parked = a_lane_outcome("stopped", "B", subtask="b2", before_phase="plan", completed=("b1",))
    done = a_lane_outcome("done", "D", completed=("d1",))

    payload = escalated_payload("run-1", "A", [primary, parked, done], [])

    assert payload["completed"] == ["b1"]
    assert list(payload)[-2:] == ["stopped", "completed"]


def test_an_unnamed_primary_is_never_the_escalation_tied_to_no_story():
    lane = a_lane_outcome("escalated", "A", subtask="a1", failed_phase="verify", detail="red")
    foreign = a_lane_outcome("escalated", None, level=None, detail="RuntimeError: grafo broke")

    payload = escalated_payload("run-1", None, [lane, foreign], [])

    assert payload["story"] == "A"
    assert payload["also_escalated"] == [
        {"level": None, "story": None, "subtask": None, "failed_phase": None, "detail": "RuntimeError: grafo broke"},
    ]


def test_a_foreign_escalation_alone_is_the_primary():
    queued = a_lane_outcome("pending", "A")
    foreign = a_lane_outcome("escalated", None, level=None, detail="RuntimeError: grafo broke")

    payload = escalated_payload("run-1", None, [queued, foreign], [])

    assert (payload["story"], payload["subtask"], payload["failed_phase"], payload["level"]) == (None, None, None, None)
    assert payload["detail"] == "RuntimeError: grafo broke"


def test_a_primary_story_that_did_not_escalate_falls_back_to_the_first_escalation():
    parked = a_lane_outcome("stopped", "A", subtask="a1", before_phase="plan")
    first = a_lane_outcome("escalated", "B", subtask="b1", failed_phase="review", detail="x")

    payload = escalated_payload("run-1", "A", [parked, first], [])

    assert (payload["story"], payload["subtask"]) == ("B", "b1")
    assert "also_escalated" not in payload
```

Create `tests/modules/runs/application/logic/test_bases_payload.py`:

```python
from tests.modules.runs.builders import a_lane_outcome, a_plan_id
from unlit.modules.runs.application.logic.bases_payload import bases_payload, with_bases
from unlit.modules.runs.domain.stack import RootPlan


def test_the_bases_payload_lists_every_built_base_in_outcome_order():
    first = RootPlan("merged", "m3/base-00000003", (a_plan_id(2), a_plan_id(1)))
    second = RootPlan("merged", "m3/base-00000005", (a_plan_id(4), a_plan_id(3)))
    outcomes = [
        a_lane_outcome("done", a_plan_id(1)),
        a_lane_outcome("done", a_plan_id(3), level=1, base=first),
        a_lane_outcome("escalated", a_plan_id(5), level=2, subtask=a_plan_id(51), base=second),
        a_lane_outcome("pending", a_plan_id(6), level=2),
    ]

    assert bases_payload(outcomes) == [
        {"story": a_plan_id(3), "branch": "m3/base-00000003", "blockers": [a_plan_id(2), a_plan_id(1)]},
        {"story": a_plan_id(5), "branch": "m3/base-00000005", "blockers": [a_plan_id(4), a_plan_id(3)]},
    ]
    assert bases_payload([]) == []


def test_the_bases_key_is_added_only_when_a_base_was_built():
    entry = {"story": a_plan_id(3), "branch": "m3/base-00000003", "blockers": [a_plan_id(1)]}

    assert with_bases({"done": True}, []) == {"done": True}
    assert with_bases({"done": True}, [entry]) == {"done": True, "bases": [entry]}
```

- [ ] **Step 8: Run them to verify they fail**

Run: `uv run pytest tests/modules/runs/application/logic/test_escalated_payload.py tests/modules/runs/application/logic/test_bases_payload.py -q`
Expected: collection errors, `ModuleNotFoundError` for `escalated_payload` and `bases_payload`.

- [ ] **Step 9: Write `logic/bases_payload.py`**

```python
from collections.abc import Sequence
from typing import Any

from unlit.modules.runs.domain.lane import LaneOutcome


def bases_payload(outcomes: Sequence[LaneOutcome]) -> list[dict[str, Any]]:
    """Every merged base a lane built, in the order of `outcomes`: `story`, `branch` (the base's branch) and `blockers`
    (the base's blockers, in the order their tips were merged). An outcome with no base adds nothing, whatever its
    kind."""
    return [
        {
            "story": outcome.story,
            "branch": outcome.base.branch,
            "blockers": list(outcome.base.blockers),
        }
        for outcome in outcomes
        if outcome.base is not None
    ]


def with_bases(payload: dict[str, Any], built: list[dict[str, Any]]) -> dict[str, Any]:
    """`payload` itself, with `bases` set to `built` only when `built` is not empty."""
    if built:
        payload["bases"] = built
    return payload
```

- [ ] **Step 10: Write `logic/escalated_payload.py` with `am`'s rule first (to see the defect)**

```python
from collections.abc import Sequence
from typing import Any

from unlit.modules.runs.application.logic.lane_rows import escalation_row, stopped_row
from unlit.modules.runs.domain.lane import LaneOutcome


def escalated_payload(
    run_id: str,
    primary_story: str | None,
    outcomes: Sequence[LaneOutcome],
    warnings: list[str],
) -> dict[str, Any]:
    escalations = [outcome for outcome in outcomes if outcome.kind == "escalated"]
    primary = next((outcome for outcome in escalations if outcome.story == primary_story), escalations[0])
    payload: dict[str, Any] = {
        "escalated": True,
        "run_id": run_id,
        "level": primary.level,
        "story": primary.story,
        "subtask": primary.subtask,
        "failed_phase": primary.failed_phase,
        "detail": primary.detail,
        "warnings": warnings,
    }
    also = [escalation_row(outcome) for outcome in escalations if outcome is not primary]
    stopped = [stopped_row(outcome) for outcome in outcomes if outcome.kind == "stopped"]
    completed = [subtask for outcome in outcomes if outcome.kind == "stopped" for subtask in outcome.completed]
    if also:
        payload["also_escalated"] = also
    if stopped:
        payload["stopped"] = stopped
    if completed:
        payload["completed"] = completed
    return payload
```

- [ ] **Step 11: Run the tests: only the deviation test fails**

Run: `uv run pytest tests/modules/runs/application/logic/test_escalated_payload.py tests/modules/runs/application/logic/test_bases_payload.py -q`
Expected: `1 failed, 8 passed`; the failure is `test_an_unnamed_primary_is_never_the_escalation_tied_to_no_story` with `assert None == 'A'`.

- [ ] **Step 12: Apply the fix and the docstring**

Replace the two lines that compute `escalations` and `primary` with the fixed rule, and add the docstring, so the function head reads:

```python
def escalated_payload(
    run_id: str,
    primary_story: str | None,
    outcomes: Sequence[LaneOutcome],
    warnings: list[str],
) -> dict[str, Any]:
    """The result of a run a lane escalated, outcomes in wave order holding at least one escalated outcome; a new dict.

    The primary is the first escalated outcome whose story is `primary_story` when `primary_story` is not `None`;
    otherwise, or when none matches, the first escalated outcome. Keys in order: `escalated` (`True`), `run_id`, the
    primary's `level`, `story`, `subtask`, `failed_phase` and `detail`, then `warnings` (the list given, the same
    object). Then, each only when its list is not empty: `also_escalated` (the `escalation_row` of every other escalated
    outcome, in order), `stopped` (the `stopped_row` of every stopped outcome, in order) and `completed` (the completed
    subtasks of the stopped outcomes only, in order). With no escalated outcome it raises `IndexError`.
    """
    escalations = [outcome for outcome in outcomes if outcome.kind == "escalated"]
    named = [outcome for outcome in escalations if primary_story is not None and outcome.story == primary_story]
    primary = (named or escalations)[0]
```

The rest of the body (from `payload: dict[str, Any] = {` on) is unchanged.

- [ ] **Step 13: Run the tests to verify they pass**

Run: `uv run pytest tests/modules/runs/application/logic/test_escalated_payload.py tests/modules/runs/application/logic/test_bases_payload.py -q`
Expected: `9 passed`.

- [ ] **Step 14: Append the deviation section**

Append at the end of `docs/project/engine-deviations.md` (one blank line before the heading):

```markdown

## `escalated_payload`'s unnamed primary is a lane's

- **`am`.** `escalated_payload` picks the first escalated outcome whose `story` equals `primary_story`; with
  `primary_story=None` that is an escalation tied to no story (a foreign error) when one is listed, even after a lane's
  escalation.
- **`unlit`.** `None` names no story: the primary is the first escalated outcome in census order.
- **Differs from.** No recording (a foreign error is not recorded). The pin is
  `tests/modules/runs/application/logic/test_escalated_payload.py::test_an_unnamed_primary_is_never_the_escalation_tied_to_no_story`.
- **Commit.** The commit that lands the fix.
- **Milestone 5.** The replay expects nothing different: no scenario reaches this case.
```

(Task 5 replaces "The commit that lands the fix." with this commit's short hash.)

- [ ] **Step 15: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 16: Commit**

```bash
git add unlit/modules/runs/application/logic/lane_rows.py unlit/modules/runs/application/logic/controlled_payload.py unlit/modules/runs/application/logic/escalated_payload.py unlit/modules/runs/application/logic/bases_payload.py tests/modules/runs/application/logic/test_lane_rows.py tests/modules/runs/application/logic/test_controlled_payload.py tests/modules/runs/application/logic/test_escalated_payload.py tests/modules/runs/application/logic/test_bases_payload.py docs/project/engine-deviations.md
git commit -m "feat(runs): the lane rows and the controlled, escalated and bases payloads

An unnamed primary_story no longer picks an escalation tied to no story
over a lane's: see docs/project/engine-deviations.md."
```

---

### Task 3: Planning: `plan_levels`, `story_tips`, `supervisor_plan`

**Files:**
- Create: `unlit/modules/runs/application/logic/plan_levels.py`
- Create: `unlit/modules/runs/application/logic/story_tips.py`
- Create: `unlit/modules/runs/application/logic/supervisor_plan.py`
- Test: `tests/modules/runs/application/logic/test_plan_levels.py`, `test_story_tips.py`, `test_supervisor_plan.py`

**Interfaces:**
- Consumes: `assert_no_blocker_cycles(stories: list[StoryPlan]) -> None` (`logic/assert_no_blocker_cycles.py`), `compute_levels(stories: list[StoryPlan]) -> list[list[StoryPlan]]` (`logic/story_levels.py`), `stack_bases(story, stories_by_id, prefix, base_branch) -> dict[str, str]`, `story_tip(story, stories_by_id, prefix, base_branch) -> str`, `story_root(story, stories_by_id, prefix, base_branch) -> RootPlan`, `subtask_branch(prefix, subtask) -> str` (`logic/stack_geometry.py`), `remaining_subtasks(story) -> list[SubtaskPlan]` (`logic/story_doneness.py`), `DependencyCycleError` (`domain/errors.py`), `PlannedStory`, `SupervisorPlan` (Task 1), builders `a_plan_id`, `a_plan_subtask`, `a_plan_story` (Task 1).
- Produces:
  - `plan_levels(stories: Sequence[StoryPlan], *, branch_prefix: str, base_branch: str) -> list[list[PlannedStory]]`
  - `story_tips(stories: Sequence[StoryPlan], *, branch_prefix: str, base_branch: str) -> list[dict[str, str]]`
  - `supervisor_plan(stories: Sequence[StoryPlan], levels: Sequence[Sequence[PlannedStory]], rows: dict[str, tuple[StoryRun, dict[str, SubtaskRun]]], *, branch_prefix: str, base_branch: str, checkpoints: Mapping[str, Any] | None = None) -> SupervisorPlan`

- [ ] **Step 1: Check placement**

Run: `for f in plan_levels story_tips supervisor_plan; do uv run xarch where unlit/modules/runs/application/logic/$f.py; uv run xarch where tests/modules/runs/application/logic/test_$f.py; done`
Expected: `application/logic/ in module 'runs'` and `test, unit tier` for each.

- [ ] **Step 2: Write the failing tests**

Create `tests/modules/runs/application/logic/test_plan_levels.py`:

```python
import pytest

from tests.modules.runs.builders import a_plan_id, a_plan_story, a_plan_subtask
from unlit.modules.runs.application.logic.plan_levels import plan_levels
from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
from unlit.modules.runs.application.logic.story_doneness import remaining_subtasks
from unlit.modules.runs.domain.census import SubtaskPlan
from unlit.modules.runs.domain.errors import DependencyCycleError

PREFIX = "m3"
BASE = "main"


def branch_of(subtask: SubtaskPlan) -> str:
    return subtask_branch(PREFIX, subtask)


def test_a_done_first_subtask_anchors_the_second_and_a_done_blocker_gives_its_tip():
    a = a_plan_story(1, [a_plan_subtask(11, "done"), a_plan_subtask(12, "done")], status="done")
    b = a_plan_story(2, [a_plan_subtask(21, "done"), a_plan_subtask(22)], blocked_by=[a.id])
    c = a_plan_story(3, [a_plan_subtask(31)], blocked_by=[b.id])

    levels = plan_levels([a, b, c], branch_prefix=PREFIX, base_branch=BASE)

    assert [[planned.story.id for planned in level] for level in levels] == [[b.id], [c.id]]
    b_plan, c_plan = levels[0][0], levels[1][0]
    assert (b_plan.level, c_plan.level) == (0, 1)
    assert b_plan.bases == {a_plan_id(21): branch_of(a.subtasks[-1]), a_plan_id(22): branch_of(b.subtasks[0])}
    assert b_plan.tip == branch_of(b.subtasks[-1])
    assert [subtask.id for subtask in remaining_subtasks(b_plan.story)] == [a_plan_id(22)]
    assert c_plan.bases == {a_plan_id(31): branch_of(b.subtasks[-1])}
    assert c_plan.tip == branch_of(c.subtasks[-1])


def test_a_two_blocker_story_roots_on_its_merged_base():
    a = a_plan_story(1, [a_plan_subtask(11)])
    b = a_plan_story(2, [a_plan_subtask(21)])
    c = a_plan_story(3, [a_plan_subtask(31), a_plan_subtask(32)], blocked_by=[b.id, "outside", a.id])

    levels = plan_levels([a, b, c], branch_prefix=PREFIX, base_branch=BASE)

    assert [[planned.story.id for planned in level] for level in levels] == [[a.id, b.id], [c.id]]
    c_plan = levels[1][0]
    assert c_plan.bases == {a_plan_id(31): "m3/base-00000003", a_plan_id(32): branch_of(c.subtasks[0])}
    assert c_plan.tip == branch_of(c.subtasks[-1])


def test_a_blocker_cycle_is_refused_before_any_geometry():
    a = a_plan_story(1, [a_plan_subtask(11)], blocked_by=[a_plan_id(2)])
    b = a_plan_story(2, [a_plan_subtask(21)], blocked_by=[a_plan_id(1)])

    with pytest.raises(DependencyCycleError):
        plan_levels([a, b], branch_prefix=PREFIX, base_branch=BASE)


def test_a_story_behind_a_subtask_less_two_blocker_story_stacks_on_that_base():
    a = a_plan_story(1, [a_plan_subtask(11)])
    b = a_plan_story(2, [a_plan_subtask(21)])
    joined = a_plan_story(3, [], blocked_by=[a.id, b.id])
    d = a_plan_story(4, [a_plan_subtask(41)], blocked_by=[joined.id])

    levels = plan_levels((a, b, joined, d), branch_prefix=PREFIX, base_branch=BASE)

    assert [[planned.story.id for planned in level] for level in levels] == [[a.id, b.id, d.id]]
    assert levels[0][2].bases == {a_plan_id(41): "m3/base-00000003"}


def test_a_milestone_with_nothing_pending_plans_no_levels():
    a = a_plan_story(1, [a_plan_subtask(11, "done")], status="done")

    assert plan_levels([a], branch_prefix=PREFIX, base_branch=BASE) == []
```

Create `tests/modules/runs/application/logic/test_story_tips.py`:

```python
from tests.modules.runs.builders import a_plan_story, a_plan_subtask
from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
from unlit.modules.runs.application.logic.story_tips import story_tips


def test_story_tips_name_every_story_with_subtasks_in_census_order():
    a = a_plan_story(1, [a_plan_subtask(11, "done"), a_plan_subtask(12, "done")], status="done")
    empty = a_plan_story(2, [], blocked_by=[a.id])
    c = a_plan_story(3, [a_plan_subtask(31)], blocked_by=[a.id])

    tips = story_tips([a, empty, c], branch_prefix="m3", base_branch="main")

    assert tips == [
        {"story": a.id, "tip": subtask_branch("m3", a.subtasks[-1])},
        {"story": c.id, "tip": subtask_branch("m3", c.subtasks[-1])},
    ]
```

Create `tests/modules/runs/application/logic/test_supervisor_plan.py`:

```python
from tests.modules.runs.builders import a_plan_story, a_plan_subtask
from unlit.modules.runs.application.logic.plan_levels import plan_levels
from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
from unlit.modules.runs.application.logic.supervisor_plan import supervisor_plan
from unlit.modules.runs.domain.stack import RootPlan

PREFIX = "m3"
BASE = "main"


def test_every_census_story_is_rooted_and_tipped_done_ones_included():
    a = a_plan_story(1, [a_plan_subtask(11, "done")], status="done")
    b = a_plan_story(2, [a_plan_subtask(21)], blocked_by=[a.id])
    levels = plan_levels([a, b], branch_prefix=PREFIX, base_branch=BASE)

    plan = supervisor_plan([a, b], levels, {}, branch_prefix=PREFIX, base_branch=BASE)

    assert plan.stories == (a, b)
    assert plan.levels == ((levels[0][0],),)
    assert plan.roots[a.id] == RootPlan("base", "main", ())
    assert plan.roots[b.id] == RootPlan("tip", subtask_branch(PREFIX, a.subtasks[-1]), (a.id,))
    assert plan.tips == {a.id: subtask_branch(PREFIX, a.subtasks[-1]), b.id: subtask_branch(PREFIX, b.subtasks[-1])}
    assert list(plan.planned) == [b.id]
    assert plan.planned[b.id].level == 0


def test_checkpoints_given_mark_the_plan_resuming_even_when_empty():
    a = a_plan_story(1, [a_plan_subtask(11)])
    levels = plan_levels([a], branch_prefix=PREFIX, base_branch=BASE)
    given = {"x": "checkpoint"}

    resumed = supervisor_plan([a], levels, {}, branch_prefix=PREFIX, base_branch=BASE, checkpoints={})
    fresh = supervisor_plan([a], levels, {}, branch_prefix=PREFIX, base_branch=BASE)
    copied = supervisor_plan([a], levels, {}, branch_prefix=PREFIX, base_branch=BASE, checkpoints=given)
    given["y"] = "later"

    assert (resumed.resuming, resumed.checkpoints) == (True, {})
    assert (fresh.resuming, fresh.checkpoints) == (False, {})
    assert (copied.resuming, copied.checkpoints) == (True, {"x": "checkpoint"})
```

- [ ] **Step 3: Run them to verify they fail**

Run: `uv run pytest tests/modules/runs/application/logic/test_plan_levels.py tests/modules/runs/application/logic/test_story_tips.py tests/modules/runs/application/logic/test_supervisor_plan.py -q`
Expected: collection errors, `ModuleNotFoundError` for `plan_levels`, `story_tips`, `supervisor_plan`.

- [ ] **Step 4: Write `logic/plan_levels.py`**

```python
from collections.abc import Sequence

from unlit.modules.runs.application.logic.assert_no_blocker_cycles import assert_no_blocker_cycles
from unlit.modules.runs.application.logic.stack_geometry import stack_bases, story_tip
from unlit.modules.runs.application.logic.story_levels import compute_levels
from unlit.modules.runs.domain.census import StoryPlan
from unlit.modules.runs.domain.supervisor_plan import PlannedStory


def plan_levels(stories: Sequence[StoryPlan], *, branch_prefix: str, base_branch: str) -> list[list[PlannedStory]]:
    """The pending stories' dispatch levels, each story planned with its level, its stack bases and its tip.

    `stories` is read once. A blocker cycle raises `DependencyCycleError` before any branch is derived. The levels are
    `compute_levels`' (pending stories only, census order within a level); bases and tips are derived against every
    story, finished ones included, so a story blocked by a finished story roots on that story's tip, and a story rooted
    on a merged base stacks its first subtask on that base's branch. Nothing pending gives `[]`.
    """
    stories = list(stories)
    assert_no_blocker_cycles(stories)
    stories_by_id = {story.id: story for story in stories}
    return [
        [
            PlannedStory(
                story=story,
                level=index,
                bases=stack_bases(story, stories_by_id, branch_prefix, base_branch),
                tip=story_tip(story, stories_by_id, branch_prefix, base_branch),
            )
            for story in level
        ]
        for index, level in enumerate(compute_levels(stories))
    ]
```

- [ ] **Step 5: Write `logic/story_tips.py`**

```python
from collections.abc import Sequence

from unlit.modules.runs.application.logic.stack_geometry import story_tip
from unlit.modules.runs.domain.census import StoryPlan


def story_tips(stories: Sequence[StoryPlan], *, branch_prefix: str, base_branch: str) -> list[dict[str, str]]:
    """`{"story": id, "tip": <the branch its stack ends on>}` for every story that has subtasks, finished ones
    included, in census order. A story with no subtasks is left out. Run `assert_no_blocker_cycles` first."""
    stories = list(stories)
    stories_by_id = {story.id: story for story in stories}
    return [
        {"story": story.id, "tip": story_tip(story, stories_by_id, branch_prefix, base_branch)}
        for story in stories
        if story.subtasks
    ]
```

- [ ] **Step 6: Write `logic/supervisor_plan.py`**

```python
from collections.abc import Mapping, Sequence
from typing import Any

from unlit.modules.runs.application.logic.stack_geometry import story_root, story_tip
from unlit.modules.runs.domain.census import StoryPlan
from unlit.modules.runs.domain.models import StoryRun, SubtaskRun
from unlit.modules.runs.domain.supervisor_plan import PlannedStory, SupervisorPlan


def supervisor_plan(
    stories: Sequence[StoryPlan],
    levels: Sequence[Sequence[PlannedStory]],
    rows: dict[str, tuple[StoryRun, dict[str, SubtaskRun]]],
    *,
    branch_prefix: str,
    base_branch: str,
    checkpoints: Mapping[str, Any] | None = None,
) -> SupervisorPlan:
    """A `SupervisorPlan`: every census story's root and tip beside the pending waves and their rows.

    `stories` becomes a tuple in census order and `levels` tuples; `roots` and `tips` cover every story, finished ones
    included, derived against all of them; `rows` is kept as given. `checkpoints` is copied into a new dict (`{}` for
    `None`), and the plan is `resuming` whenever `checkpoints` is given, even empty. Refuses nothing: run
    `plan_levels`, which checks for blocker cycles, first.
    """
    stories = tuple(stories)
    by_id = {story.id: story for story in stories}
    return SupervisorPlan(
        stories=stories,
        levels=tuple(tuple(level) for level in levels),
        roots={story.id: story_root(story, by_id, branch_prefix, base_branch) for story in stories},
        tips={story.id: story_tip(story, by_id, branch_prefix, base_branch) for story in stories},
        rows=rows,
        checkpoints=dict(checkpoints or {}),
        resuming=checkpoints is not None,
    )
```

- [ ] **Step 7: Run them to verify they pass**

Run: `uv run pytest tests/modules/runs/application/logic/test_plan_levels.py tests/modules/runs/application/logic/test_story_tips.py tests/modules/runs/application/logic/test_supervisor_plan.py -q`
Expected: `8 passed`.

- [ ] **Step 8: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 9: Commit**

```bash
git add unlit/modules/runs/application/logic/plan_levels.py unlit/modules/runs/application/logic/story_tips.py unlit/modules/runs/application/logic/supervisor_plan.py tests/modules/runs/application/logic/test_plan_levels.py tests/modules/runs/application/logic/test_story_tips.py tests/modules/runs/application/logic/test_supervisor_plan.py
git commit -m "feat(runs): plan_levels, story_tips and supervisor_plan"
```

---

### Task 4: Outcomes: `collect_outcomes`

**Files:**
- Create: `unlit/modules/runs/application/logic/collect_outcomes.py`
- Test: `tests/modules/runs/application/logic/test_collect_outcomes.py`

**Interfaces:**
- Consumes: `LaneOutcome`, `LaneEscalated`, `LaneStopped` (Task 1; from `domain/errors.py` if Task 1 moved the errors), `SupervisorPlan` (Task 1), `plan_levels`, `supervisor_plan` (Task 3), builders `a_lane_outcome`, `a_plan_id`, `a_plan_story`, `a_plan_subtask`.
- Produces: `collect_outcomes(plan: SupervisorPlan, succeeded: Collection[str], errors: Sequence[BaseException], finished: Mapping[str, LaneOutcome]) -> list[LaneOutcome]`

- [ ] **Step 1: Check placement**

Run: `uv run xarch where unlit/modules/runs/application/logic/collect_outcomes.py && uv run xarch where tests/modules/runs/application/logic/test_collect_outcomes.py`
Expected: `application/logic/ in module 'runs'`, `test, unit tier`.

- [ ] **Step 2: Write the failing tests**

Create `tests/modules/runs/application/logic/test_collect_outcomes.py`:

```python
from dataclasses import replace

from tests.modules.runs.builders import a_lane_outcome, a_plan_id, a_plan_story, a_plan_subtask
from unlit.modules.runs.application.logic.collect_outcomes import collect_outcomes
from unlit.modules.runs.application.logic.plan_levels import plan_levels
from unlit.modules.runs.application.logic.supervisor_plan import supervisor_plan
from unlit.modules.runs.domain.census import StoryPlan
from unlit.modules.runs.domain.lane import LaneEscalated, LaneOutcome, LaneStopped
from unlit.modules.runs.domain.supervisor_plan import SupervisorPlan


def a_supervisor_plan(stories: list[StoryPlan]) -> SupervisorPlan:
    levels = plan_levels(stories, branch_prefix="m3", base_branch="main")
    return supervisor_plan(stories, levels, {}, branch_prefix="m3", base_branch="main")


def test_outcomes_follow_the_lanes_in_wave_order():
    a = a_plan_story(1, [a_plan_subtask(11)])
    b = a_plan_story(2, [a_plan_subtask(21)])
    c = a_plan_story(3, [a_plan_subtask(31)])
    e = a_plan_story(5, [a_plan_subtask(51)])
    d = a_plan_story(4, [a_plan_subtask(41)], blocked_by=[a.id])
    plan = a_supervisor_plan([a, b, c, d, e])
    done_a = a_lane_outcome("done", a.id, completed=(a_plan_id(11),))
    b_escalated = a_lane_outcome("escalated", b.id, subtask=a_plan_id(21), failed_phase="review", detail="b")
    c_escalated = a_lane_outcome("escalated", c.id, subtask=a_plan_id(31), failed_phase="verify", detail="c")
    e_stopped = a_lane_outcome("stopped", e.id, subtask=a_plan_id(51), before_phase="implement")
    errors = [LaneEscalated(c_escalated), LaneStopped(e_stopped), LaneEscalated(b_escalated)]

    outcomes = collect_outcomes(plan, {a.id}, errors, {a.id: done_a})

    assert outcomes == [
        done_a,
        b_escalated,
        replace(c_escalated, primary=True),
        e_stopped,
        LaneOutcome(kind="pending", story=d.id, level=1),
    ]


def test_an_error_that_is_no_lane_error_is_escalated_with_its_type_and_message():
    a = a_plan_story(1, [a_plan_subtask(11)])
    plan = a_supervisor_plan([a])

    outcomes = collect_outcomes(plan, set(), [RuntimeError("grafo broke")], {})

    assert outcomes == [
        LaneOutcome(kind="pending", story=a.id, level=0),
        LaneOutcome(kind="escalated", story=None, level=None, detail="RuntimeError: grafo broke"),
    ]


def test_a_base_only_lanes_outcome_follows_the_waves_in_census_order():
    a = a_plan_story(1, [a_plan_subtask(11)])
    b = a_plan_story(2, [a_plan_subtask(21)])
    joined = a_plan_story(3, [], blocked_by=[a.id, b.id])
    d = a_plan_story(4, [a_plan_subtask(41)], blocked_by=[joined.id])
    plan = a_supervisor_plan([a, b, joined, d])
    done_a = a_lane_outcome("done", a.id)
    done_b = a_lane_outcome("done", b.id)
    done_d = a_lane_outcome("done", d.id)
    built = a_lane_outcome("done", joined.id, level=None, base=plan.roots[joined.id])
    every = {a.id, b.id, joined.id, d.id}

    assert collect_outcomes(plan, every, [], {a.id: done_a, b.id: done_b, d.id: done_d, joined.id: built}) == [
        done_a, done_b, done_d, built,
    ]

    failed = a_lane_outcome("escalated", joined.id, level=None, failed_phase="base", detail="broke")

    assert collect_outcomes(plan, {a.id, b.id}, [LaneEscalated(failed)], {a.id: done_a, b.id: done_b}) == [
        done_a,
        done_b,
        LaneOutcome(kind="pending", story=d.id, level=0),
        replace(failed, primary=True),
    ]


def test_a_finished_outcome_without_a_node_output_is_not_done():
    a = a_plan_story(1, [a_plan_subtask(11)])
    plan = a_supervisor_plan([a])

    outcomes = collect_outcomes(plan, set(), [], {a.id: a_lane_outcome("done", a.id)})

    assert outcomes == [LaneOutcome(kind="pending", story=a.id, level=0)]


def test_the_primary_mark_does_not_change_the_raised_outcome():
    a = a_plan_story(1, [a_plan_subtask(11)])
    plan = a_supervisor_plan([a])
    raised = LaneEscalated(a_lane_outcome("escalated", a.id, subtask=a_plan_id(11), failed_phase="verify", detail="red"))

    outcomes = collect_outcomes(plan, set(), [raised], {})

    assert outcomes[0].primary is True
    assert raised.outcome.primary is False


def test_a_story_escalated_twice_keeps_its_first_outcome():
    a = a_plan_story(1, [a_plan_subtask(11)])
    b = a_plan_story(2, [a_plan_subtask(21)])
    plan = a_supervisor_plan([a, b])
    first = a_lane_outcome("escalated", b.id, subtask=a_plan_id(21), failed_phase="review", detail="first")
    again = a_lane_outcome("escalated", b.id, subtask=a_plan_id(21), failed_phase="verify", detail="again")
    later = a_lane_outcome("escalated", a.id, subtask=a_plan_id(11), failed_phase="verify", detail="later")

    outcomes = collect_outcomes(plan, set(), [LaneEscalated(first), LaneEscalated(again), LaneEscalated(later)], {})

    assert outcomes == [later, replace(first, primary=True)]


def test_a_base_only_lanes_finished_outcome_counts_without_a_node_output():
    a = a_plan_story(1, [a_plan_subtask(11)])
    b = a_plan_story(2, [a_plan_subtask(21)])
    joined = a_plan_story(3, [], blocked_by=[a.id, b.id])
    plan = a_supervisor_plan([a, b, joined])
    done_a = a_lane_outcome("done", a.id)
    done_b = a_lane_outcome("done", b.id)
    built = a_lane_outcome("done", joined.id, level=None, base=plan.roots[joined.id])

    outcomes = collect_outcomes(plan, {a.id, b.id}, [], {a.id: done_a, b.id: done_b, joined.id: built})

    assert outcomes == [done_a, done_b, built]
```

- [ ] **Step 3: Run them to verify they fail**

Run: `uv run pytest tests/modules/runs/application/logic/test_collect_outcomes.py -q`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.runs.application.logic.collect_outcomes'`.

- [ ] **Step 4: Write `logic/collect_outcomes.py`**

```python
from collections.abc import Collection, Mapping, Sequence
from dataclasses import replace

from unlit.modules.runs.domain.lane import LaneEscalated, LaneOutcome, LaneStopped
from unlit.modules.runs.domain.supervisor_plan import SupervisorPlan


def collect_outcomes(
    plan: SupervisorPlan,
    succeeded: Collection[str],
    errors: Sequence[BaseException],
    finished: Mapping[str, LaneOutcome],
) -> list[LaneOutcome]:
    """One outcome per lane after the graph ran: the planned stories in wave order, then the base-only lanes in census
    order, then every error no lane raised, in error order.

    `succeeded` holds the ids of the stories whose node produced an output; `errors` are the graph's errors in the order
    it collected them; `finished` is each lane's own outcome when it ended clean. A `LaneEscalated` gives its outcome,
    the first of `errors` marked `primary` (a copy; the raised outcome is untouched); a `LaneStopped` gives its outcome;
    per story the first of each counts. Any other error becomes an escalated outcome tied to no story (`story` and
    `level` `None`) with `detail` `"<Type>: <message>"`. A planned story is its finished outcome when it is in
    `succeeded` and in `finished`, else its escalated, else its stopped outcome, else `pending` at its level. A story
    in no wave is its finished, else its escalated, else its stopped outcome, and adds nothing when it has none.
    """
    escalated: dict[str | None, LaneOutcome] = {}
    stopped: dict[str | None, LaneOutcome] = {}
    foreign: list[LaneOutcome] = []
    for error in errors:
        if isinstance(error, LaneEscalated):
            outcome = error.outcome if escalated else replace(error.outcome, primary=True)
            escalated.setdefault(outcome.story, outcome)
        elif isinstance(error, LaneStopped):
            stopped.setdefault(error.outcome.story, error.outcome)
        else:
            foreign.append(
                LaneOutcome(kind="escalated", story=None, level=None, detail=f"{type(error).__name__}: {error}")
            )
    outcomes: list[LaneOutcome] = []
    for level in plan.levels:
        for planned in level:
            story_id = planned.story.id
            if story_id in succeeded and story_id in finished:
                outcomes.append(finished[story_id])
            elif story_id in escalated:
                outcomes.append(escalated[story_id])
            elif story_id in stopped:
                outcomes.append(stopped[story_id])
            else:
                outcomes.append(LaneOutcome(kind="pending", story=story_id, level=planned.level))
    planned_ids = plan.planned
    for story in plan.stories:
        if story.id in planned_ids:
            continue
        if story.id in finished:
            outcomes.append(finished[story.id])
        elif story.id in escalated:
            outcomes.append(escalated[story.id])
        elif story.id in stopped:
            outcomes.append(stopped[story.id])
    return outcomes + foreign
```

Note on `test_a_story_escalated_twice_keeps_its_first_outcome`: the first `LaneEscalated` (story B) is primary; the second for B is dropped by `setdefault`; the third (story A) is not primary. Planned order is wave 0 `[a, b]`, so the result is `[later, replace(first, primary=True)]`.

- [ ] **Step 5: Run them to verify they pass**

Run: `uv run pytest tests/modules/runs/application/logic/test_collect_outcomes.py -q`
Expected: `7 passed`.

- [ ] **Step 6: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runs/application/logic/collect_outcomes.py tests/modules/runs/application/logic/test_collect_outcomes.py
git commit -m "feat(runs): collect_outcomes, one outcome per lane after the graph ran"
```

---

### Task 5: The test map `test_orchestrate.md`, its Findings and the README row

**Files:**
- Create: `docs/project/engine-test-map/test_orchestrate.md`
- Modify: `docs/project/engine-test-map/README.md` (one row in `## Milestone 5: the files mapped`, after the `test_cli.md` row, l. 1273)
- Modify: `docs/project/engine-deviations.md` (the `**Commit.**` line of the section Task 2 appended)
- Check script (outside the repository): `/tmp/orchestrate_map/check_map.py`

**Interfaces:**
- Consumes: every test name of Tasks 1-4 (the map names them; the meta-test `tests/architecture/test_map_rows_name_real_tests.py` resolves each `XX::test_name` through the aliases of the `Abbreviations:` paragraph), the short hash of Task 2's commit.
- Produces: the map; nothing in code.

The 376 rows below were generated from an `ast` walk of `/home/mtts/Code/agent-manager-pin/tests/test_orchestrate.py` (every `FunctionDef`/`AsyncFunctionDef` named `test_*`, nested ones included, ordered by line). The 350 `left` rows outside this card were classified by opening each test and applying the spec's section 6.1 table (the card whose description brings over the function the test's assertions are about; a whole-run test goes to its entry point's card). Step 4 re-checks the count, names and lines against that walk.

- [ ] **Step 1: Find Task 2's commit hash**

Run: `git log --format=%h -1 --grep="the lane rows and the controlled"`
Expected: one short hash, for example `1a2b3c4`. Call it `FIX_SHA` below.

- [ ] **Step 2: Record the hash in the deviation section**

In `docs/project/engine-deviations.md`, in the section `` ## `escalated_payload`'s unnamed primary is a lane's ``, replace the line

```markdown
- **Commit.** The commit that lands the fix.
```

with (the real hash in place of `FIX_SHA`):

```markdown
- **Commit.** `FIX_SHA`.
```

- [ ] **Step 3: Write the map**

Create `docs/project/engine-test-map/test_orchestrate.md` with exactly this content, then replace the one `FIX_SHA` in Finding 4 with the hash of Step 1 (`sed -i "s/FIX_SHA/<hash>/" docs/project/engine-test-map/test_orchestrate.md`):

````markdown
# Test map: `am` `tests/test_orchestrate.py`

Source: `am` at `74cc2a0`, `tests/test_orchestrate.py`, which tests `src/agent_manager/orchestrate.py`. Card `74a873fc`.

Abbreviations: `LN` is `tests/modules/runs/domain/test_lane.py`, `SP` is `tests/modules/runs/domain/test_supervisor_plan.py`,
`LR` is `tests/modules/runs/application/logic/test_lane_rows.py`, `CP` is
`tests/modules/runs/application/logic/test_controlled_payload.py`, `EP` is
`tests/modules/runs/application/logic/test_escalated_payload.py`, `BP` is
`tests/modules/runs/application/logic/test_bases_payload.py`, `PL` is
`tests/modules/runs/application/logic/test_plan_levels.py`, `ST` is
`tests/modules/runs/application/logic/test_story_tips.py`, `SV` is
`tests/modules/runs/application/logic/test_supervisor_plan.py`, `CO` is
`tests/modules/runs/application/logic/test_collect_outcomes.py`.

## Findings

1. `integrated_payload` and `integrate_escalated_payload` are not built: their inputs `IntegrateSuccess` and
   `IntegrateEscalation` belong to `integration.py`, which card `da5cbc72` brings over; defining them here would put
   two definitions of the same values in one module from two parallel branches. Rows `t:748`, `t:764`, `t:782`.
   Closed by card `da5cbc72`.
2. `post_comment` and `post_comment_async` (queue a comment, then flush its card's pending rows, a board failure a
   warning) are not built: the outbox, `RunRecords` and `RunsBoard` are card `bf93cdf1`'s, not in this card's base,
   and the dead-code guard refuses those ports without a user. Their behaviour is proved only by the whole-run comment
   tests (`t:6216` onward), rowed to the lane and engine cards. Closed by card `bf93cdf1`.
3. `Driver` (the keyword signature of one subtask's drive, the seam a lane awaits) is not built: it is a `Protocol`
   whose only user is the lane, and `t:1693` compares it with `cli.drive_subtask_async`, which card `0a562e16` brings
   over. Closed by card `008d8ced`.
4. `escalated_payload` with `primary_story=None` no longer picks an escalation tied to no story over a lane's
   (`EP::test_an_unnamed_primary_is_never_the_escalation_tied_to_no_story`). Closed by `FIX_SHA`: see
   [engine-deviations.md](../engine-deviations.md).
5. `collect_outcomes` takes the ids of the nodes that produced an output, not the `grafo` nodes; that the adapter gives
   exactly those ids is proved with the real graph. Closed by card `2fe248df`.
6. `t:732` is proved here only for the payload; the board status (`milestone_status`) and the run-end comment
   (`compose_run_end`) are other cards'. Closed by card `321468e4`.

## Where each name went

| `am` name (`orchestrate.py` line) | What it is | `unlit` place |
|---|---|---|
| `LaneKind` (109), `LaneOutcome` (118) | how one story's lane ended, and what it did | `runs/domain/lane.py` |
| `LaneEscalated` (140), `LaneStopped` (150) | the exceptions a lane raises so its dependents never start, each carrying its outcome | `runs/domain/lane.py` |
| `stopped_row` (158), `escalation_row` (167) | the row shapes every payload lists a stopped or escalated lane in | `runs/application/logic/lane_rows.py` |
| `controlled_payload` (178) | the result of a run a `pause` or `cancel` ended | `runs/application/logic/controlled_payload.py` |
| `escalated_payload` (213) | the result of a run a lane escalated | `runs/application/logic/escalated_payload.py` |
| `bases_payload` (313), `with_bases` (331) | the `bases` key every result carries when a merged base was built | `runs/application/logic/bases_payload.py` |
| `PlannedStory` (406) | one pending story with its level, stack bases and tip; its `remaining` property is `remaining_subtasks(planned.story)` | `runs/domain/supervisor_plan.py` |
| `plan_levels` (428) | the pending stories' waves, each story planned | `runs/application/logic/plan_levels.py` |
| `story_tips` (466) | every story with subtasks and the branch its stack ends on | `runs/application/logic/story_tips.py` |
| `SupervisorPlan` (490) | what the supervisor schedules; `checkpoints` is `Mapping[str, Any]` | `runs/domain/supervisor_plan.py` |
| `supervisor_plan` (522) | a `SupervisorPlan` from the census, the waves and the store rows | `runs/application/logic/supervisor_plan.py` |
| `collect_outcomes` (553) | one outcome per lane after the graph ran; takes the ids of the nodes with an output | `runs/application/logic/collect_outcomes.py` |

Not built here:

- `integrated_payload` (281), `integrate_escalated_payload` (296): card `da5cbc72` (Finding 1).
- `_utcnow` (340), `post_comment` (346), `post_comment_async` (364): card `bf93cdf1` (Finding 2).
- `Driver` (371): card `008d8ced` (Finding 3).

## Tests

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_plan_levels_stacks_on_the_full_list_and_roots_on_a_done_blockers_tip:103` | reshaped | `PL::test_a_done_first_subtask_anchors_the_second_and_a_done_blocker_gives_its_tip` | `PlannedStory.remaining` is asked as `remaining_subtasks(planned.story)`: the domain may not import logic |
| `test_plan_levels_roots_a_two_blocker_story_on_its_merged_base:125` | moved | `PL::test_a_two_blocker_story_roots_on_its_merged_base` |  |
| `test_plan_levels_refuses_a_blocker_cycle_before_any_geometry:144` | moved | `PL::test_a_blocker_cycle_is_refused_before_any_geometry` |  |
| `test_plan_levels_roots_a_story_behind_a_subtask_less_two_blocker_story_on_that_base:152` | moved | `PL::test_a_story_behind_a_subtask_less_two_blocker_story_stacks_on_that_base` | the stories given as a tuple |
| `test_a_milestone_with_nothing_pending_plans_no_levels:169` | moved | `PL::test_a_milestone_with_nothing_pending_plans_no_levels` |  |
| `test_build_dag_tree_single_blocker_wires_edge:217` | left | — | card 03.5.5.4: `build_dag_tree`: a single blocker wires one forwarding edge |
| `test_build_dag_tree_multi_blocker_gets_an_edge_from_every_parent:238` | left | — | card 03.5.5.4: `build_dag_tree`: a multi-blocker item gets an edge per parent |
| `test_build_dag_tree_no_forward_connects_without_kwarg:260` | left | — | card 03.5.5.4: `build_dag_tree`: no `forward` connects without a kwarg |
| `test_build_dag_tree_forward_returning_none_connects_without_kwarg:277` | left | — | card 03.5.5.4: `build_dag_tree`: `forward` returning None skips that edge's kwarg |
| `test_build_dag_tree_roots_follow_items_order:298` | left | — | card 03.5.5.4: `build_dag_tree`: roots are zero-blocker items in items order |
| `test_build_dag_tree_merged_item_still_forwards_to_its_dependent:313` | left | — | card 03.5.5.4: `build_dag_tree`: a merged item still forwards to its dependent |
| `test_build_dag_tree_empty_items:331` | left | — | card 03.5.5.4: `build_dag_tree`: empty items give no nodes and no roots |
| `test_build_dag_tree_never_runs_an_item_whose_blocker_raised:335` | left | — | card 03.5.5.4: `build_dag_tree`: an item whose blocker raised never runs |
| `test_build_dag_tree_four_node_shape_completes:370` | left | — | card 03.5.5.4: `build_dag_tree`: the four-node shape completes under grafo |
| `test_story_tips_name_every_story_with_subtasks_in_census_order:418` | moved | `ST::test_story_tips_name_every_story_with_subtasks_in_census_order` |  |
| `test_milestone_claims_lists_milestone_remaining_subtasks_then_integration_branch:431` | left | — | card 03.5.4.3: `milestone_claims`: milestone, remaining subtasks, then integration branch |
| `test_milestone_claims_has_no_duplicates:451` | left | — | card 03.5.4.3: `milestone_claims`: a card under two stories is claimed once |
| `test_story_claims_lists_milestone_story_remaining_subtasks_then_their_branches:467` | left | — | card 03.5.4.3: `story_claims`: milestone, story, remaining subtasks, then their branches |
| `test_story_claims_of_a_closed_story_are_the_milestone_and_story_cards_only:495` | left | — | card 03.5.4.3: `story_claims`: a closed story claims milestone and story only |
| `test_story_claims_has_no_duplicates:509` | left | — | card 03.5.4.3: `story_claims`: a repeated subtask is claimed once |
| `test_milestone_card_ids_cover_the_milestone_every_story_and_every_subtask:526` | left | — | card 03.5.4.3: `milestone_card_ids`: milestone, every story and every subtask |
| `test_the_escalated_payload_names_the_primary_and_lists_the_rest_in_census_order:548` | moved | `EP::test_the_primary_is_named_and_the_rest_are_listed_in_census_order` | also the key order and the `warnings` object |
| `test_a_lone_escalation_payload_is_exactly_the_sequential_one:597` | moved | `EP::test_a_lone_escalation_has_no_also_escalated_stopped_or_completed_key` |  |
| `test_an_unnamed_primary_falls_back_to_the_first_escalation_in_census_order:619` | moved | `EP::test_an_unnamed_primary_falls_back_to_the_first_escalation_in_census_order` |  |
| `test_controlled_payload_on_pause_lists_stopped_completed_pending_and_the_resume_hint:635` | reshaped | `CP::test_a_pause_lists_stopped_completed_pending_and_the_resume_hint` | the hint reads `unlit resume run-1` |
| `test_controlled_payload_on_cancel_has_no_resume_and_lists_escalations_primary_first:671` | reshaped | `CP::test_a_cancel_lists_escalations_primary_first_and_has_no_resume_hint`, `CP::test_an_unmarked_cancel_leads_with_the_first_escalation` | split in two: the marked and the unmarked primary |
| `test_controlled_payload_on_cancel_without_escalations_omits_escalations_and_never_has_escalated:712` | reshaped | `CP::test_a_control_payload` | a table, one row per set of absent keys |
| `test_a_controlled_cancel_payload_reads_as_canceled_on_board_and_comment:732` | left | — | card 03.5.4.5: the canceled board status is `milestone_status`, and the run-end comment is card 03.5.2.1's `compose_run_end`; the payload half is `CP::test_a_cancel_payload_leads_with_the_canceled_status` (Finding 6) |
| `test_the_integrated_payload_is_plain_json_with_the_worktree_as_a_string:748` | left | — | card 03.5.3.2: `IntegrateSuccess` and `integrated_payload` (Finding 1) |
| `test_the_integrate_escalation_payload_names_the_phase_story_and_files:764` | left | — | card 03.5.3.2: `IntegrateEscalation` and `integrate_escalated_payload` (Finding 1) |
| `test_a_final_verification_escalation_payload_has_no_story:782` | left | — | card 03.5.3.2: `IntegrateEscalation` and `integrate_escalated_payload` (Finding 1) |
| `test_the_bases_payload_lists_every_built_base_in_outcome_order:790` | moved | `BP::test_the_bases_payload_lists_every_built_base_in_outcome_order` |  |
| `test_the_bases_key_is_added_only_when_a_base_was_built:812` | moved | `BP::test_the_bases_key_is_added_only_when_a_base_was_built` |  |
| `test_a_lane_outcome_has_no_base_by_default:819` | moved | `LN::test_a_lane_outcome_has_no_base_by_default` | also the other defaults |
| `test_lane_errors_carry_their_outcome:830` | moved | `LN::test_lane_errors_carry_their_outcome` |  |
| `test_the_supervisor_plan_roots_and_tips_every_census_story_done_ones_included:845` | moved | `SV::test_every_census_story_is_rooted_and_tipped_done_ones_included` |  |
| `test_outcomes_follow_t6_in_wave_order:864` | reshaped | `CO::test_outcomes_follow_the_lanes_in_wave_order` | the ids of the nodes with an output in place of the `grafo` nodes (Finding 5) |
| `test_an_error_that_is_no_lane_error_is_escalated_with_its_type_and_message:908` | reshaped | `CO::test_an_error_that_is_no_lane_error_is_escalated_with_its_type_and_message`, `EP::test_a_foreign_escalation_alone_is_the_primary` | the outcome half and the payload half; node ids (Finding 5) |
| `test_only_an_open_subtask_less_story_on_a_merged_root_builds_a_base_alone:932` | left | — | card 03.5.5.2: `builds_a_base_alone` |
| `test_a_base_only_lanes_outcome_follows_the_waves_in_census_order:942` | reshaped | `CO::test_a_base_only_lanes_outcome_follows_the_waves_in_census_order` | node ids in place of the `grafo` nodes (Finding 5) |
| `test_subtasks_run_in_order_each_stacked_on_the_one_before:1517` | left | — | card 03.5.6.4: `run_milestone`: subtasks driven in order, stacked, then integrated |
| `test_the_whole_plan_is_recorded_pending_before_the_first_subtask_is_driven:1599` | left | — | card 03.5.4.2: `record_plan`: whole plan recorded pending before the first subtask |
| `test_a_done_subtask_is_skipped_but_still_anchors_the_next_base:1626` | left | — | card 03.5.6.4: `run_milestone`: a done subtask is skipped but anchors the next base |
| `test_a_story_blocked_by_a_done_story_roots_on_that_storys_tip:1644` | left | — | card 03.5.6.4: `run_milestone`: a story behind a done story roots on its tip |
| `test_every_drivers_warnings_reach_the_result_in_order:1665` | left | — | card 03.5.6.4: `run_milestone`: every driver's warnings reach the result in order |
| `test_no_driver_resolves_to_cli_drive_subtask_async_at_call_time:1676` | left | — | card 03.5.6.4: `run_milestone`: no driver resolves to `cli.drive_subtask_async` at call time |
| `test_the_driver_protocol_mirrors_drive_subtask_async:1693` | left | — | card 03.5.5.3: `Driver`, compared with `cli.drive_subtask_async` (Finding 3) |
| `test_no_runner_factory_gives_integrate_cli_default_runner_factory_at_call_time:1703` | left | — | card 03.5.6.4: `run_milestone`: no runner factory gives Integrate the cli default |
| `test_the_engine_selecting_modules_never_import_pygents:1735` | left | — | card 03.5.6.1: import guard: `cli`, `orchestrate`, `integration` never import pygents (engine selection) |
| `test_an_integrate_escalation_is_recorded_and_reported_with_its_story_and_files:1747` | left | — | card 03.5.6.4: `run_milestone`: an Integrate escalation is recorded and reported |
| `test_an_integrate_that_raises_propagates_and_the_run_is_never_recorded_done:1782` | left | — | card 03.5.6.4: `run_milestone`: an Integrate that raises leaves the run not done |
| `test_a_clean_milestone_is_integrated_before_the_run_is_recorded_done:1799` | left | — | card 03.5.6.4: `run_milestone`: a clean milestone is integrated before recorded done |
| `test_an_integrate_escalation_records_the_run_escalated_and_leaves_the_branch:1837` | left | — | card 03.5.6.4: `run_milestone`: an Integrate escalation records escalated, keeps the branch |
| `test_an_all_done_milestone_runs_no_lane_and_still_integrates:1887` | left | — | card 03.5.6.4: `run_milestone`: an all-done milestone runs no lane, still integrates |
| `test_a_relaunch_after_an_integrate_escalation_retries_integrate:1925` | left | — | card 03.5.6.4: `run_milestone`: a relaunch after an Integrate escalation retries Integrate |
| `test_relaunching_a_finished_integrated_milestone_leaves_the_integration_tip:1973` | left | — | card 03.5.6.4: `run_milestone`: relaunching an integrated milestone keeps the integration tip |
| `test_a_milestone_with_nothing_pending_still_records_a_done_run:2007` | left | — | card 03.5.6.4: `run_milestone`: nothing pending still records a done run |
| `test_an_escalation_stops_the_run_before_the_next_story:2035` | left | — | card 03.5.6.4: `run_milestone`: an escalation stops the run before the next story |
| `test_an_escalation_in_a_later_level_reports_that_level:2073` | left | — | card 03.5.6.4: `run_milestone`: an escalation in a later level reports that level |
| `test_a_driver_that_raises_is_recorded_as_an_escalation:2093` | left | — | card 03.5.5.3: `lane`: a driver that raises is recorded as an escalation |
| `test_a_keyboard_interrupt_from_the_driver_is_not_swallowed:2117` | left | — | card 03.5.5.3: `lane`: a KeyboardInterrupt from the driver is not swallowed |
| `test_a_repo_with_no_origin_prunes_worktrees_and_never_fetches:2129` | left | — | card 03.5.4.2: `refresh_git`: no origin prunes worktrees and never fetches |
| `test_an_origin_remote_is_fetched_exactly_once_before_the_prune:2142` | left | — | card 03.5.4.2: `refresh_git`: an origin remote is fetched once before the prune |
| `test_a_remote_that_is_not_literally_origin_is_not_fetched:2164` | left | — | card 03.5.4.2: `refresh_git`: a remote not literally origin is not fetched |
| `test_a_failed_fetch_propagates_and_leaves_no_run_behind:2180` | left | — | card 03.5.4.2: `refresh_git`: a failed fetch propagates and records no run |
| `test_refresh_git_prunes_under_the_git_lock:2214` | left | — | card 03.5.4.2: `refresh_git`: prunes under the git lock |
| `test_a_git_lock_timeout_in_refresh_git_propagates_before_any_git_call:2236` | left | — | card 03.5.4.2: `refresh_git`: a git lock timeout propagates before any git call |
| `test_only_a_stale_story_is_anchored_and_on_its_last_done_subtask:2253` | left | — | card 03.5.4.2: `stale_story_anchors`: only a stale story, on its last done subtask |
| `test_a_stale_story_is_rolled_up_to_done_and_so_is_the_milestone:2270` | left | — | card 03.5.4.2: `reroll_stale_stories`: a stale story and its milestone roll up to done |
| `test_a_failed_stale_rollup_is_a_warning_and_the_run_goes_on:2290` | left | — | card 03.5.4.2: `reroll_stale_stories`: a failed stale rollup is a warning, run goes on |
| `test_a_board_read_that_fails_inside_a_lane_is_an_escalation_of_that_subtask:2316` | left | — | card 03.5.5.3: `lane`: a board read failing inside a lane escalates that subtask |
| `test_a_bound_below_one_is_refused_before_anything_is_written:2360` | left | — | card 03.5.6.4: `run_milestone`: a bound below one is refused before any write |
| `test_the_bound_is_recorded_in_the_run_config:2374` | left | — | card 03.5.6.4: `run_milestone`: the bound is recorded in the run config |
| `test_a_fresh_run_records_its_milestones_full_id:2384` | left | — | card 03.5.6.4: `run_milestone`: a fresh run records its milestone's full id |
| `test_every_story_of_a_level_runs_at_once_and_each_keeps_its_subtask_order:2394` | left | — | card 03.5.5.4: `supervise`: every story of a level runs at once, subtasks in order |
| `test_at_most_max_concurrent_lanes_run:2434` | left | — | card 03.5.5.4: `supervise`: at most `max_concurrent` lanes run |
| `test_two_supervise_calls_sharing_one_semaphore_never_exceed_it_combined:2534` | left | — | card 03.5.5.4: `supervise`: two calls sharing one semaphore never exceed it |
| `test_an_escalation_in_one_sharing_call_leaves_the_other_its_slots:2598` | left | — | card 03.5.5.4: `supervise`: an escalation in one sharing call leaves the other its slots |
| `test_the_async_core_takes_run_milestones_parameters_plus_slots:2658` | left | — | card 03.5.6.4: `_run_milestone_async`: takes `run_milestone`'s parameters plus `slots` |
| `test_run_milestone_refuses_bad_arguments_before_starting_an_event_loop:2675` | left | — | card 03.5.6.4: `run_milestone`: bad arguments refused before an event loop starts |
| `test_the_async_core_awaited_in_a_running_loop_is_bounded_by_the_callers_semaphore:2701` | left | — | card 03.5.6.4: `_run_milestone_async`: bounded by the caller's semaphore in a running loop |
| `test_cancelling_the_async_core_mid_integrate_waits_for_integrate_before_closing_the_store:2779` | left | — | card 03.5.6.4: `_run_milestone_async`: a cancel mid-Integrate waits before closing the store |
| `test_an_escalation_parks_the_other_lane_and_its_dependent_stays_pending:2837` | left | — | card 03.5.5.4: `supervise`: an escalation parks the other lane, dependent stays pending |
| `test_a_lane_between_subtasks_sees_the_stop_and_never_drives_the_next:2882` | left | — | card 03.5.5.3: `lane`: sees the stop between subtasks and never drives the next |
| `test_two_escalations_in_one_tick_give_one_primary:2913` | left | — | card 03.5.6.4: `run_milestone`: two escalations in one tick give one primary |
| `test_a_lane_that_raises_escalates_and_parks_its_sibling:2967` | left | — | card 03.5.5.3: `lane`: a lane that raises escalates and parks its sibling |
| `test_stop_while_waiting_for_a_slot_ends_stopped:3002` | left | — | card 03.5.5.4: `supervise`: a lane stopped while waiting for a slot ends stopped |
| `test_a_keyboard_interrupt_in_one_lane_cancels_the_other_and_propagates:3037` | left | — | card 03.5.5.4: `run_until_killed`: a KeyboardInterrupt in one lane cancels the other |
| `test_a_plain_base_exception_in_one_lane_cancels_the_other_and_propagates:3123` | left | — | card 03.5.5.4: `run_until_killed`: a plain BaseException in one lane cancels the other |
| `test_cancelling_run_until_killed_cancels_the_work_it_awaits:3166` | left | — | card 03.5.5.4: `run_until_killed`: cancelling the caller cancels the awaited work |
| `test_warnings_and_completed_follow_census_order_not_finish_order:3195` | left | — | card 03.5.6.4: `run_milestone`: warnings and completed follow census order, not finish order |
| `test_a_story_starts_when_its_blocker_finishes_not_its_level:3223` | left | — | card 03.5.5.4: `supervise`: a story starts when its blocker finishes, not its level |
| `test_a_chain_finishes_with_one_slot:3255` | left | — | card 03.5.5.4: `supervise`: a chain finishes with one slot, no deadlock |
| `test_a_story_behind_a_subtask_less_story_waits_for_the_blocker_beneath:3279` | left | — | card 03.5.5.4: `supervise`: a story behind a subtask-less story waits for the blocker beneath |
| `test_a_milestone_with_no_stories_finishes_without_a_tree:3301` | left | — | card 03.5.5.4: `supervise`: a milestone with no stories finishes without a tree |
| `test_a_lane_bug_becomes_escalated_with_type_and_message:3317` | left | — | card 03.5.5.3: `lane`: a lane bug becomes escalated with type and message |
| `test_every_node_has_no_timeout:3344` | left | — | card 03.5.5.4: `supervise`: every node is built with no timeout |
| `test_each_blocker_forwards_its_tip_to_its_dependent:3371` | left | — | card 03.5.5.4: `supervise`: each blocker forwards its tip to its dependent |
| `test_a_lane_outlives_the_default_node_timeout:3420` | left | — | card 03.5.5.4: `supervise`: a lane outlives grafo's default node timeout |
| `test_report_keeps_levels_as_waves:3442` | left | — | card 03.5.6.4: `run_milestone`: the report keeps levels as waves |
| `test_only_orchestrate_imports_grafo:3460` | left | — | card 03.5.5.4: import guard: only `orchestrate` imports grafo (`supervise`, `build_dag_tree`) |
| `test_a_lane_bug_keeps_stdout_one_json_line:3479` | left | — | card 03.5.5.4: `supervise`: grafo's logger silenced, stdout stays one JSON line |
| `test_an_escalation_parks_running_lanes_and_blocks_new_ones:3559` | left | — | card 03.5.5.3: `lane`: an escalation parks running pygents lanes and blocks new ones |
| `test_a_pygents_relaunch_continues_a_matching_open_checkpoint_and_starts_the_rest_fresh:3710` | left | — | card 03.5.5.3: `lane`: a relaunch continues a matching open checkpoint, rest fresh |
| `test_a_checkpoint_lookup_that_fails_escalates_that_subtask:3740` | left | — | card 03.5.5.3: `lane`: a failing checkpoint lookup escalates that subtask |
| `test_a_relaunch_after_am_reset_starts_the_card_fresh_at_worktree:3799` | left | — | card 03.5.8.2: `reset`: a relaunch after `reset_run` starts the card fresh at worktree |
| `test_a_relaunch_after_am_reset_does_not_fall_back_to_an_older_runs_open_row:3839` | left | — | card 03.5.8.2: `reset`: a relaunch after reset ignores an older run's open row |
| `test_a_relaunch_after_am_reset_continues_the_run_open_in_names:3861` | left | — | card 03.5.8.2: `reset`: a relaunch after reset continues the run `open_in` names |
| `test_a_merged_root_story_builds_its_base_after_both_blockers_and_runs_on_it:3964` | left | — | card 03.5.5.2: `build_merged_base`: built after both blockers, the story runs on it |
| `test_a_merged_root_story_with_one_escalated_blocker_is_never_driven:4014` | left | — | card 03.5.5.2: `build_merged_base`: one escalated blocker means no base, never driven |
| `test_a_merged_root_story_behind_an_edge_child_completes_instead_of_hanging:4047` | left | — | card 03.5.5.4: `supervise`: a merged root behind an edge child completes, no hang |
| `test_a_given_runner_factory_reaches_the_base_builder:4085` | left | — | card 03.5.5.2: `build_merged_base`: a given runner factory reaches the base builder |
| `test_a_done_blockers_existing_tip_goes_into_the_base:4096` | left | — | card 03.5.5.2: `build_merged_base`: a done blocker's existing tip goes into the base |
| `test_a_run_with_no_merged_root_builds_no_base_and_reports_no_bases:4120` | left | — | card 03.5.5.2: `build_merged_base`: no merged root builds no base, no `bases` key |
| `test_a_lane_that_escalates_after_building_its_base_still_lists_it:4133` | left | — | card 03.5.6.4: `run_milestone`: a lane escalated after its base still lists it |
| `test_an_integrate_escalation_still_lists_the_bases_built:4150` | left | — | card 03.5.6.4: `run_milestone`: an Integrate escalation still lists the bases built |
| `test_a_failed_base_escalates_the_story_at_base_and_parks_a_running_sibling:4168` | left | — | card 03.5.5.2: `build_merged_base`: a failed base escalates at `base`, parks a sibling |
| `test_a_base_whose_resolver_was_stopped_ends_stopped_not_escalated:4226` | left | — | card 03.5.5.2: `build_merged_base`: a stopped resolver ends the story stopped |
| `test_a_merged_lane_that_finds_the_stop_fired_never_builds_its_base:4281` | left | — | card 03.5.5.2: `build_merged_base`: a merged lane finding the stop fired never builds |
| `test_any_other_error_from_the_base_is_a_lane_escalation_with_no_subtask:4309` | left | — | card 03.5.5.3: `lane`: any other base error is a lane escalation with no subtask |
| `test_a_failed_blocker_leaves_the_merged_story_pending_and_builds_no_base:4334` | left | — | card 03.5.5.2: `build_merged_base`: a failed blocker leaves the merged story pending, no base |
| `test_a_subtask_less_story_on_two_blockers_builds_its_base_and_its_dependent_stacks_on_it:4356` | left | — | card 03.5.5.2: `base_only_lane`: a subtask-less two-blocker story builds a base its dependent stacks on |
| `test_a_subtask_less_storys_failed_base_escalates_the_run_and_its_dependent_stays_pending:4393` | left | — | card 03.5.5.2: `base_only_lane`: a failed base escalates the run, dependent stays pending |
| `test_a_closed_subtask_less_story_builds_no_base:4437` | left | — | card 03.5.5.2: `builds_a_base_alone`: a closed subtask-less story builds no base |
| `test_a_merged_storys_dependent_stays_pending_when_a_blocker_failed:4455` | left | — | card 03.5.5.4: `supervise`: a merged story's dependent stays pending when a blocker failed |
| `test_a_subtask_less_merged_storys_dependent_stays_pending_when_a_blocker_failed:4480` | left | — | card 03.5.5.2: `base_only_lane`: no base after a failed blocker, dependent stays pending |
| `test_a_done_merged_storys_dependent_waits_for_its_blockers:4506` | left | — | card 03.5.5.4: `supervise`: a done merged story's dependent waits for its blockers |
| `test_a_resumable_milestone_run_is_the_recorded_run:4600` | left | — | card 03.5.4.2: `resumable_milestone_run`: returns the recorded milestone run |
| `test_a_finished_milestone_run_is_refused_with_the_relaunch_remedy:4611` | left | — | card 03.5.4.2: `resumable_milestone_run`: a finished run is refused with the relaunch remedy |
| `test_a_task_run_and_an_unknown_run_are_not_milestone_resumes:4623` | left | — | card 03.5.4.2: `resumable_milestone_run`: a task run or unknown run is refused |
| `test_a_milestone_run_of_another_repo_is_an_unknown_run:4633` | left | — | card 03.5.4.2: `resumable_milestone_run`: another repo's run is an unknown run |
| `test_resume_refuses_run_canceled_in_either_spelling:4651` | left | — | card 03.5.4.2: `resumable_milestone_run`: a canceled run refused in either spelling |
| `test_a_resumed_run_names_its_milestone_by_the_short_id_in_its_run_id:4684` | left | — | card 03.5.4.2: `find_run_milestone`: falls back to the run id's short id |
| `test_two_milestones_whose_short_ids_collide_each_resume_by_their_recorded_id:4703` | left | — | card 03.5.4.2: `find_run_milestone`: colliding short ids resolve by the recorded id |
| `test_a_recorded_milestone_id_no_root_carries_is_refused_without_the_short_id_fallback:4727` | left | — | card 03.5.4.2: `find_run_milestone`: a recorded id no root carries is refused, no fallback |
| `test_the_open_cards_are_the_remaining_subtasks_and_every_open_merged_roots_resolver:4754` | left | — | card 03.5.4.2: `open_cards`: remaining subtasks and every open merged root's resolver |
| `test_each_open_card_resumes_from_its_newest_row_or_the_turn_it_failed_in:4766` | left | — | card 03.5.4.2: `resume_checkpoints`: each open card resumes from its newest row or failed turn |
| `test_a_subtask_saved_under_another_task_refuses_naming_the_card_and_both_digests:4795` | left | — | card 03.5.4.2: `resume_checkpoints`: a subtask under another TASK refuses naming both digests |
| `test_a_resolver_is_judged_against_integrate_not_task:4816` | left | — | card 03.5.4.2: `resume_checkpoints`: a resolver is judged against INTEGRATE, not TASK |
| `test_an_escalation_with_no_turn_row_left_starts_the_card_fresh:4833` | left | — | card 03.5.4.2: `resume_point`: an escalation with no turn row left starts fresh |
| `test_reopening_marks_orphans_harness_error_and_open_rows_started:4860` | left | — | card 03.5.4.2: `reopen_rows`: orphans marked `harness_error`, open rows `started` |
| `test_a_resume_reuses_the_recorded_settings_and_hands_each_open_checkpoint_on:4982` | left | — | card 03.5.6.4: `run_milestone` resume: reuses recorded settings, hands each checkpoint on |
| `test_a_resume_hands_a_subtask_less_storys_resolver_checkpoint_to_its_base:5031` | left | — | card 03.5.5.2: `base_only_lane`: a resumed resolver checkpoint reaches its base build |
| `test_a_stale_resolver_checkpoint_refuses_the_whole_resume_and_writes_nothing:5061` | left | — | card 03.5.6.3: `recorded_milestone_run`: a stale resolver checkpoint refuses before any write |
| `test_a_merged_base_from_the_interrupted_run_is_reused_and_not_merged_again:5101` | left | — | card 03.5.6.4: `run_milestone` resume: an interrupted run's merged base is reused |
| `test_a_card_finished_by_hand_since_the_interrupt_is_neither_checked_nor_driven:5134` | left | — | card 03.5.6.4: `run_milestone` resume: a card finished by hand is neither checked nor driven |
| `test_a_resume_after_an_integrate_escalation_retries_integrate:5154` | left | — | card 03.5.6.4: `run_milestone` resume: after an Integrate escalation retries Integrate |
| `test_an_escalated_resume_still_says_it_resumed:5177` | left | — | card 03.5.6.4: `run_milestone` resume: an escalated resume still says it resumed |
| `test_a_fresh_run_without_a_prefix_is_refused_before_anything:5190` | left | — | card 03.5.6.4: `run_milestone`: a fresh run without a prefix is refused |
| `test_a_run_with_no_control_integrates_as_before:5256` | left | — | card 03.5.6.4: `run_milestone`: a run with no control integrates as before |
| `test_the_lease_is_released_and_its_window_closed_when_run_milestone_returns:5272` | left | — | card 03.5.6.3: `recorded_milestone_run`: lease held through Integrate, released on return |
| `test_a_crash_after_a_pause_propagates_releases_the_lease_and_records_neither:5299` | left | — | card 03.5.6.4: `run_milestone`: a crash after a pause propagates, releases the lease |
| `test_a_refused_resume_never_takes_a_lease:5324` | left | — | card 03.5.6.3: `recorded_milestone_run`: a refused resume never takes a lease |
| `test_resuming_a_run_recorded_before_milestone_id_stamps_it:5345` | left | — | card 03.5.6.4: `run_milestone` resume: a pre-`milestone_id` run gets it stamped |
| `test_a_request_left_under_an_earlier_lease_never_reaches_the_resumed_run:5368` | left | — | card 03.5.6.4: `run_milestone` resume: a request under an earlier lease never reaches it |
| `test_an_integrate_that_raises_still_releases_the_lease:5386` | left | — | card 03.5.6.3: `recorded_milestone_run`: an Integrate that raises still releases the lease |
| `test_a_paused_milestone_parks_records_stopped_and_skips_integrate:5399` | left | — | card 03.5.6.4: `run_milestone`: a pause parks, records stopped, skips Integrate |
| `test_a_pause_applied_after_the_last_lane_already_finished_still_skips_integrate:5436` | left | — | card 03.5.6.4: `run_milestone`: a pause after the last lane finished still skips Integrate |
| `test_a_lane_waiting_for_a_slot_ends_stopped_on_a_pause:5473` | left | — | card 03.5.5.4: `supervise`: a lane waiting for a slot ends stopped on a pause |
| `test_a_cancelled_milestone_records_cancelled_and_skips_integrate:5512` | left | — | card 03.5.6.4: `run_milestone`: a cancel records canceled and skips Integrate |
| `test_milestone_cancel_journals_canceled:5559` | left | — | card 03.5.6.4: `run_milestone`: a cancel journals `canceled`, never the legacy spelling |
| `test_cancel_after_pause_wins_and_records_cancelled:5577` | left | — | card 03.5.6.4: `run_milestone`: a cancel after a pause wins |
| `test_an_escalation_under_pause_stays_escalated_and_carries_control_pause:5603` | left | — | card 03.5.6.4: `run_milestone`: an escalation under pause stays escalated with the control |
| `test_a_cancel_with_an_escalated_lane_records_cancelled_and_lists_escalations:5648` | left | — | card 03.5.6.4: `run_milestone`: a cancel with an escalated lane lists escalations |
| `test_a_resumed_paused_run_reports_resumed_and_bases_through_report:5698` | left | — | card 03.5.6.4: `run_milestone` resume: a paused resume reports resumed and bases |
| `test_a_pause_lets_the_running_phase_finish_and_parks_before_the_next:5724` | left | — | card 03.5.5.3: `lane`: a pause lets the running phase finish and parks before the next |
| `test_a_milestone_run_is_refused_while_a_live_run_claims_one_of_its_cards:5912` | left | — | card 03.5.4.3: `preflight_milestone`: refused while a live run claims one of its cards |
| `test_a_milestone_run_is_refused_while_a_live_run_claims_its_integration_branch:5947` | left | — | card 03.5.4.3: `preflight_milestone`: refused while a live run claims its integration branch |
| `test_a_dead_claim_does_not_refuse_a_milestone_run:5979` | left | — | card 03.5.4.3: `preflight_milestone`: a dead claim does not refuse the run |
| `test_a_milestone_run_holds_its_claims_while_driving:6002` | left | — | card 03.5.4.3: `milestone_claims`: exactly these are held by the lease mid-run |
| `test_a_milestone_run_releases_its_claims_on_every_exit:6032` | left | — | card 03.5.6.3: `recorded_milestone_run`: claims released with the lease on every exit |
| `test_a_milestone_resume_is_refused_before_the_store_opens_while_a_live_run_claims_its_card:6071` | left | — | card 03.5.4.3: `preflight_milestone`: a resume refused before the store opens on a live claim |
| `test_refresh_git_and_first_write_run_inside_the_lease_on_resume:6103` | left | — | card 03.5.6.3: `recorded_milestone_run`: a resume refreshes git and writes under the lease |
| `test_a_milestone_resume_excludes_its_own_claims_and_reports_took_over:6151` | left | — | card 03.5.4.3: `preflight_milestone`: a resume excludes its own claims, reports `took_over` |
| `test_a_still_live_milestone_run_refuses_its_resume_before_touching_git:6185` | left | — | card 03.5.6.3: `recorded_milestone_run`: a still-live run refuses its resume before git |
| `test_a_clean_run_leaves_one_done_comment_on_each_subtask_and_none_on_a_story:6245` | left | — | card 03.5.5.3: `lane`: one done comment per subtask, none on a story |
| `test_a_clean_run_leaves_one_done_run_end_comment_on_the_milestone:6274` | left | — | card 03.5.6.4: `run_milestone`: a clean run leaves one done run-end comment |
| `test_an_integrate_escalation_leaves_an_integrate_failed_run_end_comment:6296` | left | — | card 03.5.6.4: `run_milestone`: an Integrate escalation leaves an integrate-failed run-end comment |
| `test_a_lane_escalation_leaves_an_escalated_run_end_comment_naming_the_parked:6323` | left | — | card 03.5.6.4: `run_milestone`: a lane escalation's run-end comment names the parked |
| `test_an_escalation_comments_only_the_escalated_subtask_and_the_milestone:6367` | left | — | card 03.5.5.3: `lane`: an escalation comments only the escalated subtask |
| `test_a_second_life_escalating_at_the_same_phase_adds_a_second_escalation_comment:6407` | left | — | card 03.5.5.3: `lane`: a second life at the same phase adds a second escalation comment |
| `test_a_resume_after_the_fix_keeps_the_escalation_and_adds_done_resumed_at_review:6431` | left | — | card 03.5.5.3: `lane`: a resume after the fix adds done, resumed at review |
| `test_a_lane_whose_walk_declined_its_checkpoint_posts_done_without_resumed_at:6462` | left | — | card 03.5.5.3: `lane`: a walk that declined its checkpoint posts done without resumed-at |
| `test_a_failed_merged_base_comments_on_its_story:6486` | left | — | card 03.5.5.3: `lane`: a failed merged base comments on its story |
| `test_a_subtask_less_storys_failed_base_comments_on_that_story:6510` | left | — | card 03.5.5.2: `base_only_lane`: a subtask-less story's failed base comments on it |
| `test_a_base_whose_resolver_was_stopped_gets_no_base_failed_comment:6535` | left | — | card 03.5.5.3: `lane`: a stopped resolver's base gets no base-failed comment |
| `test_a_board_that_is_down_changes_only_warnings_and_a_relaunch_posts_the_rows:6581` | left | — | card 03.5.6.4: `run_milestone`: a board down changes only warnings, relaunch posts rows |
| `test_a_start_flush_that_fails_reports_its_warnings_and_the_run_goes_on:6619` | left | — | card 03.5.6.4: `run_milestone`: a failing start flush reports warnings, run goes on |
| `test_an_escalation_comment_the_board_refuses_is_a_warning_on_the_run:6643` | left | — | card 03.5.5.3: `lane`: a refused escalation comment is a warning on the run |
| `test_a_failed_base_comment_the_board_refuses_is_a_warning_on_the_run:6662` | left | — | card 03.5.5.3: `lane`: a refused base-failed comment is a warning on the run |
| `test_a_subtask_less_storys_refused_base_comment_is_a_warning_on_the_run:6682` | left | — | card 03.5.5.2: `base_only_lane`: a refused base-failed comment is a warning on the run |
| `test_a_cancel_comments_each_parked_subtask_and_the_milestone:6709` | left | — | card 03.5.6.4: `run_milestone`: a cancel comments each parked subtask and the milestone |
| `test_a_cancel_with_an_escalated_lane_comments_only_the_parked_subtask_as_cancelled:6758` | left | — | card 03.5.6.4: `run_milestone`: a cancel comments only the parked subtask as cancelled |
| `test_a_cancel_on_a_lane_waiting_for_a_slot_comments_its_subtask_without_a_phase:6796` | left | — | card 03.5.6.4: `run_milestone`: a cancel comments a slot-waiting subtask without a phase |
| `test_a_cancel_while_a_base_builds_comments_no_story_and_still_ends_the_run:6831` | left | — | card 03.5.6.4: `run_milestone`: a cancel while a base builds comments no story |
| `test_a_cancel_whose_comments_the_board_refuses_is_still_cancelled_with_warnings:6862` | left | — | card 03.5.6.4: `run_milestone`: refused cancel comments still cancel, with warnings |
| `test_a_pause_leaves_exactly_one_paused_run_end_on_the_milestone:6890` | left | — | card 03.5.6.4: `run_milestone`: a pause leaves exactly one paused run-end comment |
| `test_a_paused_then_resumed_run_leaves_a_paused_then_a_done_run_end:6920` | left | — | card 03.5.6.4: `run_milestone` resume: a paused then resumed run leaves two run-ends |
| `test_board_prefixes_maps_each_milestone_to_its_callers_prefix_in_order:6980` | left | — | card 03.5.4.5: `board_prefixes`: maps each milestone to its caller's prefix in order |
| `test_board_prefixes_refuses_a_blank_prefix:6989` | left | — | card 03.5.4.5: `board_prefixes`: refuses a blank prefix |
| `test_board_prefixes_refuses_two_milestones_on_one_prefix:6994` | left | — | card 03.5.4.5: `board_prefixes`: refuses two milestones on one prefix |
| `test_board_prefixes_keys_a_done_blocker_root_after_the_given_milestones:7015` | left | — | card 03.5.4.5: `board_prefixes`: keys a done blocker root after the given milestones |
| `test_board_prefixes_keys_a_blocker_root_of_any_non_open_status:7034` | left | — | card 03.5.4.5: `board_prefixes`: keys a blocker root of any non-open status |
| `test_board_prefixes_never_derives_a_root_nobody_blocks_on:7045` | left | — | card 03.5.4.5: `board_prefixes`: never derives a root nobody blocks on |
| `test_board_prefixes_keys_only_direct_blockers_of_the_given_milestones:7066` | left | — | card 03.5.4.5: `board_prefixes`: keys only direct blockers |
| `test_board_prefixes_ignores_a_blocker_id_that_is_not_a_root:7077` | left | — | card 03.5.4.5: `board_prefixes`: ignores a blocker id that is not a root |
| `test_board_prefixes_keys_a_blocker_named_twice_once:7087` | left | — | card 03.5.4.5: `board_prefixes`: keys a blocker named twice once |
| `test_board_prefixes_refuses_a_blank_prefix_for_a_blocker_root:7107` | left | — | card 03.5.4.5: `board_prefixes`: refuses a blank prefix for a blocker root |
| `test_board_prefixes_refuses_a_blocker_root_sharing_an_open_milestones_prefix:7118` | left | — | card 03.5.4.5: `board_prefixes`: refuses a blocker root sharing an open milestone's prefix |
| `test_board_prefixes_with_roots_but_no_non_open_blocker_is_todays_result:7138` | left | — | card 03.5.4.5: `board_prefixes`: roots without a non-open blocker change nothing |
| `test_a_blocker_keeps_its_prefix_once_done_and_milestone_bases_stacks_on_it:7153` | left | — | card 03.5.4.5: `board_prefixes`: a done blocker keeps its prefix for `milestone_bases` |
| `test_board_claims_unions_each_milestones_claims_first_occurrence_first:7170` | left | — | card 03.5.4.5: `board_claims`: unions each milestone's claims, first occurrence first |
| `test_board_claims_takes_each_milestones_keys_from_milestone_claims:7186` | left | — | card 03.5.4.5: `board_claims`: takes each milestone's keys from `milestone_claims` |
| `test_milestone_status_reads_a_run_milestone_payload:7206` | left | — | card 03.5.4.5: `milestone_status`: reads a `run_milestone` payload |
| `test_milestone_status_reads_either_cancel_key:7223` | left | — | card 03.5.4.5: `milestone_status`: reads either cancel key |
| `test_milestone_status_never_returns_the_legacy_spelling:7227` | left | — | card 03.5.4.5: `milestone_status`: never returns the legacy spelling |
| `test_milestone_bases_puts_unblocked_open_milestones_on_the_base_branch_in_input_order:7252` | left | — | card 03.5.4.5: `milestone_bases`: unblocked open milestones on the base branch, input order |
| `test_milestone_bases_of_no_open_milestones_is_empty:7263` | left | — | card 03.5.4.5: `milestone_bases`: no open milestones is empty |
| `test_milestone_bases_ignores_a_landed_blocker_without_checking_its_branch:7278` | left | — | card 03.5.4.5: `milestone_bases`: a landed blocker is ignored without a branch check |
| `test_milestone_bases_stacks_on_one_open_blocker_without_checking_its_branch:7293` | left | — | card 03.5.4.5: `milestone_bases`: stacks on one open blocker without a branch check |
| `test_milestone_bases_stacks_on_a_done_blocker_whose_integrate_branch_exists:7304` | left | — | card 03.5.4.5: `milestone_bases`: stacks on a done blocker whose integrate branch exists |
| `test_milestone_bases_treats_a_done_blocker_without_its_branch_as_landed:7316` | left | — | card 03.5.4.5: `milestone_bases`: a done blocker without its branch counts as landed |
| `test_milestone_bases_refuses_a_milestone_with_two_open_blockers:7328` | left | — | card 03.5.4.5: `milestone_bases`: refuses a milestone with two open blockers |
| `test_milestone_bases_refuses_an_open_blocker_plus_a_done_blocker_with_its_branch:7345` | left | — | card 03.5.4.5: `milestone_bases`: refuses an open plus a done-with-branch blocker |
| `test_milestone_bases_stacks_on_the_one_open_blocker_when_the_others_are_satisfied:7364` | left | — | card 03.5.4.5: `milestone_bases`: stacks on the one open blocker, others satisfied |
| `test_milestone_bases_stacks_a_chain_of_open_milestones:7380` | left | — | card 03.5.4.5: `milestone_bases`: stacks a chain of open milestones |
| `test_milestone_bases_stacks_a_chain_whose_head_is_done_with_its_branch:7396` | left | — | card 03.5.4.5: `milestone_bases`: stacks a chain whose head is done with its branch |
| `test_milestone_bases_ignores_a_blocker_that_is_not_a_milestone:7408` | left | — | card 03.5.4.5: `milestone_bases`: ignores a blocker that is not a milestone |
| `test_milestone_bases_counts_a_duplicated_blocker_once:7419` | left | — | card 03.5.4.5: `milestone_bases`: counts a duplicated blocker once |
| `test_milestone_bases_reads_blocker_statuses_in_any_case:7429` | left | — | card 03.5.4.5: `milestone_bases`: reads blocker statuses in any case |
| `test_milestone_bases_gives_non_open_milestones_no_key:7447` | left | — | card 03.5.4.5: `milestone_bases`: non-open milestones get no key |
| `test_milestone_bases_refuses_a_needed_blocker_with_no_prefix:7471` | left | — | card 03.5.4.5: `milestone_bases`: refuses a needed blocker with no prefix |
| `test_milestone_bases_refuses_a_blank_prefix_for_a_needed_blocker:7486` | left | — | card 03.5.4.5: `milestone_bases`: refuses a blank prefix for a needed blocker |
| `test_milestone_bases_needs_no_prefix_for_a_landed_blocker:7498` | left | — | card 03.5.4.5: `milestone_bases`: needs no prefix for a landed blocker |
| `test_milestone_bases_treats_a_todo_blocker_with_nothing_open_like_done:7513` | left | — | card 03.5.4.5: `milestone_bases`: a todo blocker with nothing open counts as done |
| `test_milestone_bases_a_repeated_milestone_checks_its_blocker_branch_once:7525` | left | — | card 03.5.4.5: `milestone_bases`: a repeated milestone checks its blocker branch once |
| `test_milestone_bases_does_not_depend_on_input_order_for_classification:7539` | left | — | card 03.5.4.5: `milestone_bases`: classification does not depend on input order |
| `test_milestone_bases_refuses_the_first_offending_milestone_naming_blockers_in_blocked_by_order:7555` | left | — | card 03.5.4.5: `milestone_bases`: refuses the first offender, blockers in `blocked_by` order |
| `test_milestone_bases_leaves_its_inputs_alone:7573` | left | — | card 03.5.4.5: `milestone_bases`: leaves its inputs alone |
| `test_run_board_refuses_bad_arguments_before_it_reads_the_board:7669` | left | — | card 03.5.4.5: `preflight_board` via `run_board`: bad arguments refused before the board read |
| `test_run_board_refuses_a_blank_or_shared_branch_prefix_before_any_claim_check:7687` | left | — | card 03.5.4.5: `preflight_board` via `run_board`: blank or shared prefix refused before claims |
| `test_run_board_lets_a_milestone_cycle_propagate_before_any_claim_check:7699` | left | — | card 03.5.4.5: `preflight_board` via `run_board`: a milestone cycle propagates before claims |
| `test_run_board_on_a_board_with_nothing_open_is_ok_and_runs_nothing:7712` | left | — | card 03.5.6.4: `run_board`: nothing open is ok and runs nothing |
| `test_run_board_checks_every_open_milestones_claims_once_in_level_order:7722` | left | — | card 03.5.4.5: `preflight_board` via `run_board`: every open milestone's claims checked once |
| `test_run_board_starts_no_milestone_when_the_upfront_claim_check_refuses:7745` | left | — | card 03.5.4.5: `preflight_board` via `run_board`: a refused claim check starts no milestone |
| `test_run_board_runs_every_milestone_on_one_shared_semaphore:7761` | left | — | card 03.5.6.4: `run_board`: every milestone runs on one shared semaphore |
| `test_run_board_forwards_every_run_shaping_argument_to_each_milestone:7788` | left | — | card 03.5.6.4: `run_board`: forwards every run-shaping argument to each milestone |
| `test_run_board_isolates_a_milestone_that_raises_and_blocks_only_its_dependents:7817` | left | — | card 03.5.6.4: `run_board`: a raising milestone is isolated, only its dependents blocked |
| `test_run_board_blocks_the_dependent_of_a_milestone_that_did_not_finish_done:7850` | left | — | card 03.5.6.4: `run_board`: a milestone not finished done blocks its dependent |
| `test_run_board_async_runs_a_two_blocker_milestone_only_after_both_finish_done:7889` | left | — | card 03.5.6.4: `_run_board_async`: a two-blocker milestone runs after both finish done |
| `test_run_board_async_blocks_a_two_blocker_milestone_on_only_its_unclean_blocker:7901` | left | — | card 03.5.6.4: `_run_board_async`: a two-blocker milestone blocked on its unclean blocker |
| `test_run_board_treats_an_already_done_blocker_as_satisfied:7918` | left | — | card 03.5.6.4: `run_board`: an already done blocker counts as satisfied |
| `test_run_board_payload_has_one_run_per_milestone_and_no_board_level_run:7931` | left | — | card 03.5.6.4: `run_board`: payload has one run per milestone, no board-level run |
| `test_run_board_ends_on_a_base_exception_instead_of_hanging:7970` | left | — | card 03.5.6.4: `run_board`: ends on a BaseException instead of hanging |
| `test_run_board_stacks_a_blocked_milestone_on_its_open_blockers_integrate_branch:7993` | left | — | card 03.5.4.5: `milestone_bases` via `run_board`: stacks on an open blocker's integrate branch |
| `test_run_board_stacks_a_three_milestone_chain_each_on_the_one_before:8012` | left | — | card 03.5.4.5: `milestone_bases` via `run_board`: a three-milestone chain stacks in order |
| `test_run_board_refuses_a_two_open_blocker_milestone_before_any_claim_check:8029` | left | — | card 03.5.4.5: `milestone_bases` via `run_board`: two open blockers refused before claims |
| `test_run_board_stacks_on_an_unlanded_done_blockers_integrate_branch_only_when_it_exists:8048` | left | — | card 03.5.4.5: `milestone_bases` via `run_board`: an unlanded done blocker's branch used if present |
| `test_run_board_never_asks_git_about_a_landed_blocker:8070` | left | — | card 03.5.4.5: `milestone_bases` via `run_board`: never asks git about a landed blocker |
| `test_run_board_refuses_an_open_and_an_unlanded_blocker_with_its_branch:8083` | left | — | card 03.5.4.5: `milestone_bases` via `run_board`: refuses an open and an unlanded blocker |
| `test_run_board_refuses_a_cycle_before_two_blockers:8101` | left | — | card 03.5.4.5: `preflight_board` via `run_board`: a cycle refused before two blockers |
| `test_run_board_refuses_a_shared_prefix_before_two_blockers:8116` | left | — | card 03.5.4.5: `preflight_board` via `run_board`: a shared prefix refused before two blockers |
| `test_run_board_refuses_two_blockers_before_the_claims_check:8130` | left | — | card 03.5.4.5: `preflight_board` via `run_board`: two blockers refused before the claims check |
| `test_run_board_checks_a_non_open_blocker_roots_prefix_before_any_claim_check:8147` | left | — | card 03.5.4.5: `preflight_board` via `run_board`: a done blocker root's prefix checked first |
| `test_preflight_board_returns_the_state_the_engine_runs_on:8186` | left | — | card 03.5.4.5: `preflight_board`: returns the state the engine runs on |
| `test_preflight_board_refuses_bad_arguments_before_it_reads_the_board:8217` | left | — | card 03.5.4.5: `preflight_board`: bad arguments refused before the board read |
| `test_preflight_board_refuses_each_board_problem_before_the_claim_check:8262` | left | — | card 03.5.4.5: `preflight_board`: each board problem refused before the claim check |
| `test_preflight_board_lets_a_claim_conflict_propagate_with_nothing_started:8274` | left | — | card 03.5.4.5: `preflight_board`: a claim conflict propagates with nothing started |
| `test_preflight_board_lets_a_git_failure_from_the_branch_check_propagate:8291` | left | — | card 03.5.4.5: `preflight_board`: a git failure from the branch check propagates |
| `test_preflight_board_on_a_board_with_nothing_open_skips_the_claim_check:8318` | left | — | card 03.5.4.5: `preflight_board`: nothing open skips the claim check |
| `test_preflight_board_never_starts_an_event_loop:8332` | left | — | card 03.5.4.5: `preflight_board`: never starts an event loop |
| `test_run_board_engine_runs_a_preflight_without_reading_the_board_again:8347` | left | — | card 03.5.6.4: `run_board_engine`: runs a preflight without reading the board again |
| `test_run_board_engine_gives_the_same_payload_run_board_gives:8377` | left | — | card 03.5.6.4: `run_board_engine`: gives the same payload `run_board` gives |
| `test_run_board_engine_uses_the_preflights_lane_bound_and_forwards_run_arguments:8398` | left | — | card 03.5.6.4: `run_board_engine`: uses the preflight's bound, forwards run arguments |
| `test_run_board_engine_on_an_empty_preflight_starts_no_event_loop:8437` | left | — | card 03.5.6.4: `run_board_engine`: an empty preflight starts no event loop |
| `test_local_branch_exists_answers_only_for_local_branches:8478` | left | — | card 03.5.4.5: `_local_branch_exists` (for `preflight_board`): answers only for local branches |
| `test_local_branch_exists_propagates_a_git_error_that_is_not_an_answer:8489` | left | — | card 03.5.4.5: `_local_branch_exists` (for `preflight_board`): a git error propagates |
| `test_preflight_milestone_refuses_a_blocker_cycle_before_refreshing_git:8528` | left | — | card 03.5.4.3: `preflight_milestone`: a blocker cycle refused before refreshing git |
| `test_preflight_milestone_refuses_an_ambiguous_needle_before_refreshing_git:8551` | left | — | card 03.5.4.3: `preflight_milestone`: an ambiguous needle refused before refreshing git |
| `test_preflight_milestone_refuses_a_claimed_key_before_refreshing_git:8565` | left | — | card 03.5.4.3: `preflight_milestone`: a claimed key refused before refreshing git |
| `test_a_fresh_milestone_preflight_refreshes_git_once_after_every_refusal:8589` | left | — | card 03.5.4.3: `preflight_milestone`: a fresh run refreshes git once after every refusal |
| `test_preflight_milestone_records_the_suite_and_the_opt_out:8624` | left | — | card 03.5.4.3: `preflight_milestone`: records the suite and the opt-out |
| `test_preflight_story_selects_a_story_by_exact_id_under_its_milestone:8715` | left | — | card 03.5.4.4: `preflight_story`: selects a story by exact id under its milestone |
| `test_preflight_story_records_the_suite_and_the_opt_out:8747` | left | — | card 03.5.4.4: `preflight_story`: records the suite and the opt-out |
| `test_every_fresh_milestone_story_and_board_entry_hands_the_suite_to_its_preflight:8771` | left | — | card 03.5.6.4: `run_milestone` and sibling entries hand the suite to their preflight |
| `test_preflight_milestone_records_the_launcher_and_its_warning:8823` | left | — | card 03.5.4.3: `preflight_milestone`: records the launcher and its warning |
| `test_a_resumed_milestone_preflight_applies_a_passed_launcher_and_keeps_the_record_otherwise:8846` | left | — | card 03.5.4.3: `preflight_milestone`: a resume applies a passed launcher, else keeps the record |
| `test_preflight_story_records_the_launcher_and_its_warning:8873` | left | — | card 03.5.4.4: `preflight_story`: records the launcher and its warning |
| `test_every_fresh_entry_hands_the_launcher_and_its_warning_to_its_preflight:8895` | left | — | card 03.5.6.4: `run_milestone` and sibling entries hand the launcher to their preflight |
| `test_a_resumed_run_milestone_hands_the_launcher_to_its_preflight:8941` | left | — | card 03.5.6.4: `run_milestone`: a resume hands the launcher to its preflight |
| `test_preflight_story_selects_a_story_by_title_piece_with_the_default_driver:8967` | left | — | card 03.5.4.4: `preflight_story`: selects by title piece with the default driver |
| `test_preflight_story_refuses_a_needle_that_is_not_one_story_before_refreshing_git:8991` | left | — | card 03.5.4.4: `preflight_story`: a needle not naming one story refused before git |
| `test_preflight_story_refuses_a_blocker_cycle_elsewhere_in_the_milestone_before_refreshing_git:9007` | left | — | card 03.5.4.4: `preflight_story`: a blocker cycle elsewhere refused before git |
| `test_preflight_story_restricts_the_plan_levels_and_tips_to_the_selected_story:9034` | left | — | card 03.5.4.4: `preflight_story`: restricts plan, levels and tips to the story |
| `test_preflight_story_roots_a_story_with_no_blockers_on_the_base_branch:9053` | left | — | card 03.5.4.4: `preflight_story`: a story with no blockers roots on the base branch |
| `test_preflight_story_returns_nothing_to_run_for_a_finished_story:9072` | left | — | card 03.5.4.4: `preflight_story`: a finished story has nothing to run |
| `test_preflight_story_returns_an_empty_plan_for_an_out_of_play_story:9093` | left | — | card 03.5.4.4: `preflight_story`: an out-of-play story gives an empty plan |
| `test_preflight_story_claims_are_story_claims_and_never_the_integration_branch:9113` | left | — | card 03.5.4.4: `preflight_story`: claims are `story_claims`, never the integration branch |
| `test_preflight_story_is_refused_while_a_live_run_claims_one_of_its_keys:9136` | left | — | card 03.5.4.4: `preflight_story`: refused while a live run claims one of its keys |
| `test_a_story_preflight_refreshes_git_once_after_every_refusal:9169` | left | — | card 03.5.4.4: `preflight_story`: refreshes git once after every refusal |
| `test_preflight_story_roots_on_a_done_blockers_tip_when_its_branch_exists:9193` | left | — | card 03.5.4.4: `preflight_story`: roots on a done blocker's tip when its branch exists |
| `test_preflight_story_roots_on_a_merged_base_for_two_done_blockers_with_tips:9224` | left | — | card 03.5.4.4: `preflight_story`: two done blockers with tips root on a merged base |
| `test_preflight_story_drops_a_done_blocker_whose_tip_branch_is_absent:9245` | left | — | card 03.5.4.4: `preflight_story`: drops a done blocker whose tip branch is absent |
| `test_preflight_story_drops_a_merged_blocker_without_a_branch_lookup:9263` | left | — | card 03.5.4.4: `preflight_story`: drops a merged blocker without a branch lookup |
| `test_preflight_story_counts_only_kept_blockers_toward_a_merged_base:9280` | left | — | card 03.5.4.4: `preflight_story`: only kept blockers count toward a merged base |
| `test_preflight_story_ignores_an_out_of_play_blocker:9300` | left | — | card 03.5.4.4: `preflight_story`: ignores an out-of-play blocker |
| `test_preflight_story_refuses_a_story_with_an_open_blocker_before_anything_is_written:9316` | left | — | card 03.5.4.4: `preflight_story`: an open blocker refused before anything is written |
| `test_preflight_story_refuses_a_blocker_brd_reports_as_blocked:9343` | left | — | card 03.5.4.4: `preflight_story`: refuses a blocker brd reports as blocked |
| `test_preflight_story_names_every_open_blocker_and_looks_up_no_branch:9363` | left | — | card 03.5.4.4: `preflight_story`: names every open blocker, looks up no branch |
| `test_preflight_story_ignores_a_blocker_outside_the_milestone:9388` | left | — | card 03.5.4.4: `preflight_story`: ignores a blocker outside the milestone |
| `test_preflight_story_with_nothing_to_run_is_not_refused_for_an_open_blocker:9409` | left | — | card 03.5.4.4: `preflight_story`: nothing to run is not refused for an open blocker |
| `test_preflight_story_counts_a_blocker_listed_twice_once:9432` | left | — | card 03.5.4.4: `preflight_story`: counts a blocker listed twice once |
| `test_preflight_story_reads_blocker_statuses_case_insensitively:9450` | left | — | card 03.5.4.4: `preflight_story`: reads blocker statuses case-insensitively |
| `test_preflight_story_drops_a_done_blocker_with_no_subtasks_without_a_lookup:9473` | left | — | card 03.5.4.4: `preflight_story`: drops a done blocker with no subtasks unasked |
| `test_preflight_story_propagates_a_git_error_from_the_done_rule_lookup:9490` | left | — | card 03.5.4.4: `preflight_story`: a git error from the done-rule lookup propagates |
| `test_preflight_story_judges_only_direct_blockers:9516` | left | — | card 03.5.4.4: `preflight_story`: judges only direct blockers |
| `test_inside_recorded_milestone_run_the_plan_is_recorded_and_leased_but_nothing_driven:9571` | left | — | card 03.5.6.3: `recorded_milestone_run`: plan recorded and leased, nothing driven |
| `test_leaving_recorded_milestone_run_on_an_error_releases_claims_and_lease_before_closing:9599` | left | — | card 03.5.6.3: `recorded_milestone_run`: an error releases claims and lease before closing |
| `test_a_resumed_milestone_preflight_leaves_refresh_git_to_the_recorded_stage:9618` | left | — | card 03.5.4.3: `preflight_milestone`: a resume leaves `refresh_git` to the recorded stage |
| `test_a_resumed_milestone_keeps_its_recorded_stacked_base:9648` | left | — | card 03.5.4.3: `preflight_milestone`: a resume keeps its recorded stacked base |
| `test_a_resumed_milestone_preflight_writes_the_passed_suite_into_the_record:9668` | left | — | card 03.5.4.3: `preflight_milestone`: a resume writes the passed suite into the record |
| `test_a_resume_checkpoint_under_another_digest_is_refused_before_the_lease:9690` | left | — | card 03.5.6.3: `recorded_milestone_run`: a checkpoint under another digest refused before the lease |
| `test_the_milestone_engine_drives_a_recorded_run_under_its_lease:9717` | left | — | card 03.5.6.3: `run_milestone_engine`: drives a recorded run under its lease |
| `test_a_crashing_milestone_engine_still_releases_its_lease_before_closing:9765` | left | — | card 03.5.6.3: `recorded_milestone_run`: a crashing engine still releases the lease first |
| `test_run_milestone_hands_the_engine_the_lease_of_the_recorded_stage:9784` | left | — | card 03.5.6.4: `run_milestone`: hands the engine the recorded stage's lease and store |
| `test_an_ambiguous_milestone_is_refused_the_same_with_or_without_detach:9875` | left | — | card 03.5.7.1: `cli` detach: an ambiguous milestone refused the same with `--detach` |
| `test_a_blocker_cycle_is_refused_the_same_with_or_without_detach:9897` | left | — | card 03.5.7.1: `cli` detach: a blocker cycle refused the same with `--detach` |
| `test_a_detached_milestone_run_records_and_leases_the_plan_and_drives_nothing_here:9923` | left | — | card 03.5.7.1: `detach_milestone`: records and leases the plan, drives nothing here |
| `test_the_detached_milestone_child_drives_the_recorded_plan_and_reports_it:9963` | left | — | card 03.5.7.1: `detach_milestone`: the child drives the recorded plan and reports it |
| `test_detach_board_refuses_in_the_foreground_and_forks_nothing:10090` | left | — | card 03.5.7.1: `detach_board`: refuses in the foreground and forks nothing |
| `test_detach_board_hands_the_board_to_a_child_and_reports_where_its_files_go:10112` | left | — | card 03.5.7.1: `detach_board`: hands the board to a child, reports file locations |
| `test_the_detached_board_child_writes_the_envelope_a_foreground_board_run_prints:10144` | left | — | card 03.5.7.1: `detach_board`: the child writes the envelope a foreground run prints |
| `test_the_detached_board_child_forwards_the_run_arguments:10169` | left | — | card 03.5.7.1: `detach_board`: the child forwards the run arguments |
| `test_the_detached_board_child_reports_an_escalated_milestone_inside_an_ok_envelope:10210` | left | — | card 03.5.7.1: `detach_board`: an escalated milestone reported inside an ok envelope |
| `test_the_detached_board_child_reports_a_handled_engine_error_as_an_error_envelope:10232` | left | — | card 03.5.7.1: `detach_board`: a handled engine error is an error envelope |
| `test_the_detached_board_child_writes_no_report_for_an_unhandled_engine_error:10254` | left | — | card 03.5.7.1: `detach_board`: an unhandled engine error writes no report |
| `test_detach_board_on_a_board_with_nothing_open_still_hands_off:10273` | left | — | card 03.5.7.1: `detach_board`: nothing open still hands off |
| `test_detach_board_refuses_a_log_that_already_exists_and_forks_nothing:10292` | left | — | card 03.5.7.1: `detach_board`: refuses an existing log and forks nothing |
| `test_run_story_propagates_a_preflight_refusal_with_nothing_written:10327` | left | — | card 03.5.6.2: `run_story`: a preflight refusal propagates with nothing written |
| `test_run_story_drives_only_the_selected_storys_subtasks_in_order:10349` | left | — | card 03.5.6.2: `run_story`: drives only the selected story's subtasks in order |
| `test_a_story_run_never_calls_integrate:10367` | left | — | card 03.5.6.2: `run_story`: never calls Integrate |
| `test_a_story_run_with_the_real_integrate_leaves_no_integration_branch:10379` | left | — | card 03.5.6.2: `run_story`: the real Integrate leaves no integration branch |
| `test_a_story_runs_report_and_record_are_a_milestone_runs_without_integrate:10401` | left | — | card 03.5.6.2: `run_story`: report and record are a milestone run's without Integrate |
| `test_a_finished_story_runs_nothing_and_is_recorded_done:10427` | left | — | card 03.5.6.2: `run_story`: a finished story runs nothing, recorded done |
| `test_an_out_of_play_story_runs_nothing_and_is_recorded_done:10445` | left | — | card 03.5.6.2: `run_story`: an out-of-play story runs nothing, recorded done |
| `test_a_story_run_on_a_done_blocker_names_only_its_own_story_in_levels_and_tips:10464` | left | — | card 03.5.6.2: `run_story`: on a done blocker names only its own story |
| `test_a_cancelled_story_run_records_cancelled_skips_integrate_and_is_not_resumable:10490` | left | — | card 03.5.6.2: `run_story`: a cancel records canceled, skips Integrate, not resumable |
| `test_a_resumed_story_run_cuts_its_plan_to_the_recorded_story:10561` | left | — | card 03.5.4.3: `preflight_milestone`: a resumed story run cuts its plan to the story |
| `test_a_resumed_story_preflight_writes_the_passed_suite_and_keeps_its_story:10596` | left | — | card 03.5.4.3: `preflight_milestone`: a resumed story run writes the suite, keeps its story |
| `test_a_resumed_story_run_roots_on_the_base_when_its_blockers_tip_is_gone:10619` | left | — | card 03.5.4.3: `preflight_milestone`: a resumed story run roots on base when the tip is gone |
| `test_a_resumed_milestone_run_without_a_story_keeps_the_whole_milestone_plan:10638` | left | — | card 03.5.4.3: `preflight_milestone`: a resumed run without a story keeps the whole plan |
| `test_a_resumed_story_run_whose_story_left_the_milestone_is_not_resumable:10660` | left | — | card 03.5.4.3: `preflight_milestone`: a resumed story run whose story left is refused |
| `test_a_resumed_story_run_whose_blocker_was_reopened_is_refused_before_git:10682` | left | — | card 03.5.4.3: `preflight_milestone`: a resumed story run with a reopened blocker refused |
| `test_am_resume_of_an_escalated_story_run_finishes_only_that_story:10702` | left | — | card 03.5.6.4: `run_milestone` resume: an escalated story run finishes only that story |
| `test_a_paused_story_run_parks_and_its_resume_finishes_only_that_story:10728` | left | — | card 03.5.6.4: `run_milestone` resume: a paused story run's resume finishes only that story |
| `test_resuming_a_story_run_whose_escalated_subtask_was_finished_by_hand_is_a_no_op:10762` | left | — | card 03.5.6.4: `run_milestone` resume: a story run whose subtask was finished by hand is a no-op |
| `test_story_census_is_the_preflight_storys_plan_on_a_done_blockers_tip:10798` | left | — | card 03.5.4.3: `story_census`: is `preflight_story`'s plan on a done blocker's tip |
| `test_story_census_of_an_out_of_play_story_is_empty_as_the_preflights_plan:10824` | left | — | card 03.5.4.3: `story_census`: an out-of-play story is empty, as the preflight's plan |
| `test_the_detached_story_child_drives_only_the_story_and_reports_no_integrate:10842` | left | — | card 03.5.7.1: `detach_story`: the child drives only the story, no Integrate |
| `test_detach_story_refuses_an_open_blocker_before_any_fork_or_write:10901` | left | — | card 03.5.7.1: `detach_story`: an open blocker refused before any fork or write |
| `test_a_detached_story_run_records_and_leases_the_plan_and_drives_nothing_here:10943` | left | — | card 03.5.7.1: `cli` detach: `--story --detach` records and leases the plan, drives nothing |
| `test_a_refused_detached_story_run_forks_nothing:10995` | left | — | card 03.5.7.1: `cli` detach: a refused `--story --detach` forks nothing |
| `test_a_board_run_hands_the_launcher_and_its_warning_to_every_milestone:11017` | left | — | card 03.5.6.4: `run_board` and `detach_board`: the launcher reaches every milestone |
| `test_preflight_milestone_records_the_harness_timeouts:11043` | left | — | card 03.5.8.4: harness timeouts: `preflight_milestone` records them |
| `test_preflight_story_records_the_harness_timeouts:11064` | left | — | card 03.5.8.4: harness timeouts: `preflight_story` records them |
| `test_milestone_and_story_entry_points_forward_harness_timeouts_to_their_preflight:11104` | left | — | card 03.5.8.4: harness timeouts: milestone and story entries forward them to their preflight |
| `test_run_board_forwards_harness_timeouts_to_each_milestone:11126` | left | — | card 03.5.8.4: harness timeouts: `run_board` forwards them to each milestone |
| `test_run_board_without_harness_timeouts_forwards_none:11139` | left | — | card 03.5.8.4: harness timeouts: `run_board` without them forwards None |
| `test_the_detached_board_child_forwards_harness_timeouts_to_each_milestone:11149` | left | — | card 03.5.8.4: harness timeouts: the detached board child forwards them to each milestone |
| `test_a_resumed_milestone_preflight_keeps_or_replaces_the_harness_timeouts:11208` | left | — | card 03.5.8.4: harness timeouts: a resumed milestone preflight keeps or replaces them |
| `test_a_resumed_story_preflight_keeps_or_replaces_the_harness_timeouts:11233` | left | — | card 03.5.8.4: harness timeouts: a resumed story preflight keeps or replaces them |
| `test_a_fresh_milestone_preflight_ignores_harness_override:11251` | left | — | card 03.5.8.4: harness timeouts: a fresh milestone preflight ignores `harness_override` |
| `test_run_milestone_forwards_harness_override_to_preflight:11269` | left | — | card 03.5.8.4: harness timeouts: `run_milestone` forwards `harness_override` to preflight |
| `test_the_milestone_engine_hands_on_no_factory_when_no_timeout_is_recorded:11319` | left | — | card 03.5.8.4: harness timeouts: the engine hands on no factory when none recorded |
| `test_the_milestone_engine_binds_the_recorded_timeouts_for_lanes_and_integrate:11330` | left | — | card 03.5.8.4: harness timeouts: the engine binds recorded timeouts for lanes and Integrate |
| `test_the_milestone_engine_hands_an_injected_factory_on_unchanged:11349` | left | — | card 03.5.8.4: harness timeouts: the engine hands an injected factory on unchanged |

## Added

| `unlit` test | what it adds |
|---|---|
| `LN::test_a_lane_error_message_names_the_story_and_the_subtask` | the messages of `LaneEscalated` and `LaneStopped` |
| `SP::test_planned_is_every_pending_story_by_id_in_wave_order` | `planned` is keyed by story id in wave order |
| `SP::test_a_supervisor_plan_has_no_checkpoints_and_is_not_resuming_by_default` | the defaults, a new mapping per plan |
| `LR::test_stopped_row_lists_the_story_the_subtask_and_the_phase_it_parked_before` | the stopped row's keys and order; `kind` is not read |
| `LR::test_escalation_row_lists_level_story_subtask_failed_phase_and_detail` | the escalation row's keys and order; `kind` is not read |
| `CP::test_a_pause_never_lists_escalations` | a pause with an escalated lane has no `escalations` |
| `EP::test_completed_lists_only_the_stopped_lanes_work` | a `done` lane's work is not in `completed` |
| `EP::test_an_unnamed_primary_is_never_the_escalation_tied_to_no_story` | the fix (Finding 4) |
| `EP::test_a_foreign_escalation_alone_is_the_primary` | the payload half of `t:908` |
| `EP::test_a_primary_story_that_did_not_escalate_falls_back_to_the_first_escalation` | a `primary_story` that is stopped, not escalated |
| `SV::test_checkpoints_given_mark_the_plan_resuming_even_when_empty` | `resuming` and the copy of `checkpoints` |
| `CO::test_a_finished_outcome_without_a_node_output_is_not_done` | a finished outcome counts only with a node output |
| `CO::test_the_primary_mark_does_not_change_the_raised_outcome` | the primary is a copy |
| `CO::test_a_story_escalated_twice_keeps_its_first_outcome` | the first escalation per story counts |
| `CO::test_a_base_only_lanes_finished_outcome_counts_without_a_node_output` | a base-only lane needs no node output |
````

- [ ] **Step 4: Check the rows against the `ast` walk**

Create `/tmp/orchestrate_map/check_map.py` (outside the repository):

```python
import ast
import re
import sys
from pathlib import Path

pin = Path("/home/mtts/Code/agent-manager-pin/tests/test_orchestrate.py")
tree = ast.parse(pin.read_text())
walked = sorted(
    (node.lineno, node.name)
    for node in ast.walk(tree)
    if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef) and node.name.startswith("test_")
)
text = Path(sys.argv[1]).read_text()
tests = text.split("## Tests", 1)[1].split("## Added", 1)[0]
rows = re.findall(r"^\| `(test_\w+):(\d+)` \| (\w+) \|", tests, re.MULTILINE)
listed = [(int(line), name) for name, line, _ in rows]
verdicts = [verdict for _, _, verdict in rows]
added = text.split("## Added", 1)[1]
print("walked", len(walked), "rows", len(rows), "mapped", sum(v != "left" for v in verdicts), "left", verdicts.count("left"))
print("added rows", len(re.findall(r"^\| `[A-Z]{2}::", added, re.MULTILINE)))
assert len(walked) == 376
assert listed == walked, [pair for pair in zip(listed, walked, strict=False) if pair[0] != pair[1]][:5]
assert sum(v != "left" for v in verdicts) == 20
assert verdicts.count("left") == 356
assert "FIX_SHA" not in text
print("ok")
```

Run: `python3 -I /tmp/orchestrate_map/check_map.py docs/project/engine-test-map/test_orchestrate.md`
Expected:

```
walked 376 rows 376 mapped 20 left 356
added rows 15
ok
```

- [ ] **Step 5: Add the README row**

In `docs/project/engine-test-map/README.md`, in `## Milestone 5: the files mapped`, insert after the line
``| [test_cli.md](test_cli.md) | `tests/test_cli.py`, its milestone-5 rows | `7cccc24d`, `ad21bc77` | 13 | 13 | 0 | 0 |``:

```markdown
| [test_orchestrate.md](test_orchestrate.md) | `tests/test_orchestrate.py` | `74a873fc` | 376 | 20 | 356 | 15 |
```

Nothing else in the README changes.

- [ ] **Step 6: Run the three map meta-tests**

Run: `uv run pytest tests/architecture/test_map_rows_name_real_tests.py tests/architecture/test_findings_name_their_closing.py tests/architecture/test_no_wall_clock.py -q`
Expected: all pass. A failure names the map line and the reference that does not resolve: fix the map (a typo in a test name or alias), never the meta-test.

- [ ] **Step 7: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 8: Commit**

```bash
git add docs/project/engine-test-map/test_orchestrate.md docs/project/engine-test-map/README.md docs/project/engine-deviations.md
git commit -m "docs(test-map): test_orchestrate.md, every am test of test_orchestrate.py rowed"
```
<!-- task-pipeline: validated -->
