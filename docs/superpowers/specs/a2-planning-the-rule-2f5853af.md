# A2 planning: the rule STRUCTURE: design

Card `2f5853af` (milestone M10 `unlit plan` v2, story A "types"). It is the parent plan's Task 2 (A2). It consumes
what cards A1a (`fc9b00a8`) and A1b (`764258c4`, `a3733725`) made: `CardDraft`, `Proposal` and `KINDS` in
`unlit/modules/planning/domain/proposal.py`, `Finding` in `unlit/modules/planning/domain/published.py`, and the test
builders `milestone`, `story`, `subtask`, `proposal` in `tests/modules/planning/builders.py`. It changes none of them.
Parent spec: `docs/superpowers/specs/2026-12-16-unlit-plan-v2-design.md`, called **PV2** below. Parent plan:
`docs/superpowers/plans/2026-12-16-unlit-plan-v2.md`, called **PP** below. Neither file is in this checkout's tree;
read them with `git show docs/unlit-plan-v2-spec:<path>`. Line numbers below are of those files at that branch head.

## 0. Step limit (read first)

In every step of this card (spec, plan, implement, review) **never run the whole suite** (no `uv run pytest -q -n 4`)
and never a whole folder such as `tests/`, `tests/modules/` or `tests/modules/planning/`. A step has a 30-minute
limit, and the whole suite with the run's temp folder on disk does not fit in it; steps of two earlier milestones were
killed for this. Run only the test file this card names:

```
uv run pytest -q tests/modules/planning/application/logic/test_structure_rule.py
```

plus `uv run ruff check` and `uv run xarch check --strict`. The run's own verify step runs the full gate after review.
The reviewer does not run the suite either.

The plan written from this spec must open with this exact first line:

```
STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.
```

Where PP's "Global Constraints" (PP lines 21-22) or PP Task 2 Step 4 (PP line 213, "Gates") say to run more than
that, this section wins.

## 1. Goal

A pure function judges the shape of a read proposal: the tree of milestone, stories and subtasks that its `parent`
and `blocked_by` fields draw, and which level carries the subtask fields. It returns every breach as a `Finding` with
rule `"STRUCTURE"` and the path of the field at fault, and raises nothing. Requirement served: PV2 **V3** (PV2 line
46): "rule STRUCTURE (section 6)".

## 2. Inherited constraints

- PV2 section 6, line 158 (the STRUCTURE row): the full rule; section 3 below turns each sentence into checks.
- PV2 section 6, lines 151-152: a rule is one pure function in `planning/application/logic/`, one file per rule,
  from a `Proposal` to a list of `Finding(rule, path, message)`.
- PV2 section 6, lines 152-155: `judge_proposal` runs STRUCTURE first, and when STRUCTURE reports nothing else runs.
  So no other rule depends on what STRUCTURE leaves out; but every shape STRUCTURE passes must be a tree the other
  rules can walk (one milestone, stories under it, subtasks under stories, chains without cycles).
- PV2 section 6, lines 167-174 ("held twice, not shared"): STRUCTURE is written in `planning` and does not import
  `runs` (a module may not import another module); the shape check of `unlit check` stays in `runs`. Every shape
  `unlit check` refuses on a board (subtasks not chained, a card under a subtask, a story with no subtask) must be a
  STRUCTURE finding as a file. The round trip test that ties the two is V14 (PV2 lines 61-62), Task 12, not this card.
- PV2 section 6, lines 175-177 ("the chain is stricter than `unlit check`"): a story's subtasks must form a plain
  path; an extra edge (the third subtask blocked by the first and the second) that `unlit check` accepts is a
  STRUCTURE finding here.
- PV2 section 5, lines 125-127: a card's level comes from `parent`: `null` is the milestone, a card under the
  milestone is a story, a card under a story is a subtask. Lines 134-137: subtasks carry `files`, `est_lines`, `kind`,
  `spec_refs`; a milestone or a story carries none of them. `Proposal.level` (A1a) already computes the level and
  answers `None` for a parent that names no card, a card under a subtask or a loop of parents.
- PV2 section 10, lines 246-248, 254-255: the file is reached by a unit test of its tier; a function that
  `no-duplicates` reports as a copy of one in another module is not renamed to pass: stop and escalate.
- PP Task 2, lines 175-214: files, interface, paths, guard wiring, the test list, the walk ("depth first from each
  card in file order and reports the first cycle of each sibling group"), split point and commit line.
- PP "Global Constraints", lines 19-40, and the card's M10 constraints: at most about 300 changed lines; `xarch where`
  before each new file; never loosen the profile, a guard, a gate or an existing test; no `#` comments in `unlit/` or
  `tests/` (tool directives stay); docstrings state the contract only; no Pydantic in `unlit/modules/planning/`;
  frozen dataclasses and pure functions; table rows are `pytest.param` with an `id`; a table test has no `if`,
  `match`, `try`, `for` or `while`; temporary files only through `tmp_path`/`tempfile` (this card needs none); no test
  asserts on the wall clock; no new `Fake*` class, no fake or mock of a planning port (this card touches no port).

## 3. Behavior

### 3.1 The files and where they live

`uv run xarch where` answers (checked while writing this spec):

| File | Place | Tier and test |
|---|---|---|
| `unlit/modules/planning/application/logic/structure_rule.py` (new) | `application/logic/` in module `planning`: pure functions over the module's domain objects, one file per rule; may import its own `application/logic/` and `domain/`, `kernel/`, `kernel/logic/`; libraries: none; no clock and no I/O | unit, `tests/modules/planning/application/logic/test_structure_rule.py` |
| `tests/modules/planning/application/logic/test_structure_rule.py` (new) | test of the file above; imports from `tests/modules/planning/builders.py` and the planning domain | unit |

### 3.2 `structure_findings(proposal: Proposal) -> list[Finding]`

Pure: no I/O, no clock, no global state; it never raises for any `Proposal` the A1a types can hold (duplicate keys,
no milestone, unknown parents, loops of parents, an empty `cards`). Every finding has `rule == "STRUCTURE"`. An empty
list means the proposal's shape is accepted.

Terms used below:

- **level**: `proposal.level(card)`: `"milestone"`, `"story"`, `"subtask"` or `None`.
- **placed card**: a card whose level is not `None`.
- **a key resolves** to `proposal.card(key)`, the first card with that key.
- **sibling group**: the placed stories, all together, form one group; the placed subtasks whose `parent` is the same
  key form one group each. Groups are taken in the file order of their first card.
- **sibling edge**: an entry `b` of `card.blocked_by` that drew no finding under 3.4: `b` resolves to another card of
  the same group.

Keys are written in messages with double quotes; `<i>` is a card's index.

### 3.3 The milestone, keys and parents

**No milestone.** When no card has `parent` `null` (also when `cards` is empty), the result is exactly one finding
and no other check runs, since every other check walks from the milestone:

| Path | Message |
|---|---|
| `cards` | `no card has parent null; a proposal has exactly one milestone` |

Otherwise, for each card in file order:

| Condition | Path | Message |
|---|---|---|
| the key was already used by an earlier card at index `<i0>` (reported at the second and every later card) | `cards[<i>].key` | `"<key>" is already the key of cards[<i0>]` |
| `parent` is `null` and an earlier card at index `<i0>`, key `<k0>`, also has `parent` `null` | `cards[<i>].parent` | `a second milestone: "<k0>" (cards[<i0>]) already has parent null` |
| `parent` is `null` and `blocked_by` is not empty (every milestone, the first included; its entries are not judged further) | `cards[<i>].blocked_by` | `the milestone has no blocker` |
| `parent` names no card | `cards[<i>].parent` | `names no card: "<parent>"` |
| `parent` resolves to a subtask | `cards[<i>].parent` | `"<parent>" is a subtask; no card sits under a subtask` |
| `parent` resolves to a card whose level is `None` (a loop of parents, a card under a card that is itself not placed, a card that is its own parent) | `cards[<i>].parent` | `"<parent>" is not under the milestone` |

A card that is not placed draws only its `parent` finding: none of 3.4 to 3.7 judges it, and it is in no sibling group.
A card with a duplicated key is judged like any other; a key always resolves to its first card.

### 3.4 Blockers

For each placed card that is not a milestone, each entry `blocked_by[j]` = `b` is judged in order; the first row that
matches gives the entry's one finding, at path `cards[<i>].blocked_by[<j>]`:

| Condition | Message |
|---|---|
| `b` names no card | `names no card: "<b>"` |
| `b` is the card's own key | `a card is not blocked by itself` |
| `b` equals an earlier entry of the same `blocked_by` | `"<b>" is named twice` |
| `b`'s level differs from the card's | `"<b>" is <what>; <suffix>` |
| the card is a subtask and `b` is a subtask under another parent `<other>` | `"<b>" is a subtask of "<other>"; <suffix>` |

`<what>` is `a milestone`, `a story`, `a subtask` or `not under the milestone` (level `None`). `<suffix>` is
`a story is blocked only by stories` for a story and `a subtask is blocked only by subtasks of its story` for a
subtask.

### 3.5 Cycles

Within each sibling group, over sibling edges only, the walk is depth first from each card of the group in file order,
following `blocked_by` entries in their order. When it reaches a card already on its trail it stops for that group and
reports one finding; the next group is walked afresh. The trail runs from that card along the edges back to itself.

| Path | Message |
|---|---|
| `cards[<i>].blocked_by`, `<i>` the index of the first card of the trail | `cycle: <k1> -> <k2> -> ... -> <k1>` |

Example (PP lines 202-203): stories `a` blocked by `c`, `b` by `a`, `c` by `b`, in that file order: one finding at `a`'s
`blocked_by`, message `cycle: a -> c -> b -> a`. A self-block is not an edge (3.4 reported it), so it is never a
cycle of one.

The walk returns the trail as a finding and raises nothing. It is not shared with
`unlit/modules/runs/application/logic/assert_no_blocker_cycles.py` (PV2 lines 167-168).

### 3.6 Stories and their chain

For each placed story in file order:

| Condition | Path | Message |
|---|---|---|
| no placed subtask has this story as `parent` | `cards[<i>]` | `the story has no subtask` |

For each story's subtask group with at least one subtask, the chain checks run only when the group drew no finding
under 3.4 and no cycle under 3.5 (those already say what is wrong, and a group with no root always holds a cycle).
Counting sibling edges only, in file order of the subtasks:

| Condition | Path | Message |
|---|---|---|
| the subtask has no blocker and an earlier subtask `<first>` of the group has none either (reported at the second and every later one) | `cards[<i>].blocked_by` | `"<first>" is already the subtask of "<story>" with no blocker; subtasks are one chain` |
| the subtask has two or more blockers | `cards[<i>].blocked_by` | `blocked by <n> siblings; a subtask is blocked by exactly one` |
| the subtask has exactly one blocker `<b>`, and an earlier subtask `<other>` with exactly one blocker has the same one | `cards[<i>].blocked_by` | `"<b>" already blocks "<other>"; a subtask blocks at most one sibling` |

A group that passes is one plain path, whatever the file order of its cards (PV2 lines 175-177; section 12, Q4, lines 286-287). The checks are not
run among stories: stories may form any graph without a cycle.

### 3.7 The subtask fields

For each placed card, by level:

| Condition | Path | Message |
|---|---|---|
| a subtask with `kind` `None` | `cards[<i>].kind` | `missing; a subtask has a kind` |
| a subtask with `est_lines` `None` | `cards[<i>].est_lines` | `missing; a subtask has est_lines` |
| a milestone or story with `files` not `()` | `cards[<i>].files` | `a <level> has no files` |
| a milestone or story with `est_lines` not `None` | `cards[<i>].est_lines` | `a <level> has no est_lines` |
| a milestone or story with `kind` not `None` | `cards[<i>].kind` | `a <level> has no kind` |
| a milestone or story with `spec_refs` not `()` | `cards[<i>].spec_refs` | `a <level> has no spec_refs` |

The values themselves (a kind out of `KINDS`, a negative number, paths in `files`) are the reader's (A1b) and the
rules FILES and SIZE's (Task 3). PP's path list (PP lines 185-186) names `cards[i].kind` and `cards[i].est_lines`;
`cards[i].files` and `cards[i].spec_refs` follow the same form for the other two of the four fields.

### 3.8 Order of the findings

The findings come in file order of the card at fault (PP line 185). Within one card, in this order of the path:
`cards[<i>]`, `.key`, `.parent`, `.blocked_by[<j>]` by `j`, `.blocked_by`, `.files`, `.est_lines`, `.kind`,
`.spec_refs`. Two findings at the same path keep the order of the sections above (3.5, then 3.6 rows top to bottom).

## 4. Error paths

There are none to the caller: every breach is a `Finding`. The function does not raise on any value of `Proposal`;
in particular a loop of parents, a cycle of blockers, duplicate keys and an empty `cards` all terminate and give
findings as above.

## 5. Tests

All in `tests/modules/planning/application/logic/test_structure_rule.py`, **unit tier**: `structure_rule.py` is a
pure function in `application/logic/`, which `xarch where` places in the unit tier (3.1); it touches no port, edge or
wiring, so no `wired_app` and no fake. Proposals are built with the builders of `tests/modules/planning/builders.py`
(`dataclasses.replace` or `subtask(..., kind=None)` for the field cases). Each test asserts the whole result list
with `==` against `Finding("STRUCTURE", path, message)` values, so the paths, messages and order of section 3 are
pinned, not only the count. Table tests are `pytest.mark.parametrize` over `pytest.param(..., id=...)` rows with no
`if`, `match`, `try`, `for` or `while`.

From the card and PP lines 194-209:

1. `test_a_well_shaped_proposal_has_no_finding`: a milestone, two stories one blocked by the other, two chained
   subtasks under each: `[]`.
2. `test_a_key_used_twice_is_reported_at_the_second_card`: one finding at the second card's `.key` (3.3).
3. `test_a_proposal_needs_exactly_one_milestone` (table): none (only the `cards` finding, though other cards are
   broken too); two (the second at `.parent`). An empty `cards` is a row too.
4. `test_a_milestone_with_a_blocker_is_reported`.
5. `test_a_parent_that_names_no_card_is_reported`; `test_a_card_under_a_subtask_is_reported`.
6. `test_a_blocker_must_be_a_card_of_the_same_level` (table): a key that names no card, the card itself, a story
   blocked by a subtask, a subtask blocked by a subtask of another story; plus a row for a blocker named twice (3.4).
7. `test_a_cycle_among_stories_is_reported_with_its_trail`: `a` by `c`, `b` by `a`, `c` by `b`; exactly one finding,
   `cycle: a -> c -> b -> a` at `a`'s `.blocked_by`.
8. `test_a_cycle_among_a_story_s_subtasks_is_reported`: one cycle finding and no chain finding for that story.
9. `test_a_story_without_subtasks_is_reported`: at `cards[<i>]`.
10. `test_a_story_s_subtasks_are_one_chain` (table). Reported: two subtasks with no blocker; one subtask blocked by
    two siblings (the third by the first and the second, the PV2 line 176 case: one finding, the "blocked by 2
    siblings" one); two subtasks blocked by the same sibling. Not reported: one subtask; three in a path written in
    file order and in a shuffled order.
11. `test_a_subtask_without_kind_or_est_lines_is_reported`.
12. `test_a_story_or_milestone_with_a_subtask_field_is_reported` (table: each of the four fields on a story, and one
    on the milestone).

Added by this spec, for the inputs section 3 fixes that the list above does not reach:

13. `test_a_loop_of_parents_is_reported`: with a valid milestone, `x` under `y` and `y` under `x`: one `.parent`
    finding each, `is not under the milestone`, and the walk terminates.
14. `test_findings_come_in_the_file_order_of_the_card_at_fault`: a proposal with breaches at several cards and two at
    one card, written so that the order of the checks differs from file order; the list follows 3.8.

## 6. Out of scope

- The rules FILES and SIZE and `domain/limits.py` (Task 3, A3); the other rules, the metrics and `judge_proposal`
  (story S, Task 7a); the commands; the round trip with `unlit check` (V14, Task 12).
- Any change to `builders.py`, a package file (`__init__.py`), `proposal.py`, `published.py`, `read_proposal.py` or
  any other file of story A; any change to the modules `runs`, `runstore`, `workflow`, `kernel`, the profile or
  `tests/architecture/`.
- Sharing the cycle walk with `runs`. If `xarch check --strict` (`no-duplicates`) reports `structure_rule.py` as a copy
  of `runs/application/logic/assert_no_blocker_cycles.py` after the walk is written as 3.5 says, and its `fix:` line
  asks for a function in `kernel/logic/` that `runs` would also use: **stop and escalate**. Do not rename, pad or
  move code to get past it.

## 7. Size and split

About 250 changed lines (PP line 177). If the count clearly passes 300, or a step nears 30 minutes, stop and escalate
with the split point of PP line 177: the chain and cycle checks (3.5, 3.6 chain rows), with tests 7, 8 and 10, as
`application/logic/chain_rule.py`. Do not split without escalating.

## 8. Commit

One commit, message `planning: the structure rule of a proposal`, with the `Co-Authored-By` trailer and the
`Plan-Hash` trailer the run's commit step requires.
