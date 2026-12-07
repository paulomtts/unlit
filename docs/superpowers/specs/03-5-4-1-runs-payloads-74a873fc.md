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
