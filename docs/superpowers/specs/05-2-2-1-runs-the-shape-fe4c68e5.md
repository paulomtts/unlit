# 05.2.2.1 runs: the shape check service

Card `fe4c68e5`, the first subtask of story S2 ("The check command", `963c6291`) of milestone M05.2 ("card rules").
The parent design is `docs/superpowers/specs/2026-12-08-phase-05-card-rules-design.md`, cited below as "design l. N";
the milestone plan is `docs/superpowers/plans/2026-12-08-phase-05-card-rules.md`, cited as "plan l. N".

This card adds one service and its integration tests. Nothing calls the service yet: card 05.2.2.2 does (design
l. 254-256, l. 264-265).

Where the card, the design and the code meet, they agree, with one exception settled by the code (section 6): a cycle
among the stories' blockers is always found by `flatten_milestone` first, so `assert_no_blocker_cycles` never raises
after it, and the plan's row "stories' blockers" can only expect `CensusOrderError`.

## 1. Inherited constraints

| Constraint | Source |
|---|---|
| Per judged milestone, in this order: `CensusOrderError` from `flatten_milestone`; `DependencyCycleError` from `assert_no_blocker_cycles` over its stories; `CardShapeError` from `assert_card_shape`, the same texts as `run --milestone <it> --dry-run` | design l. 142-147 |
| A named milestone is judged whatever its status; with no name, the open milestones (`milestone_is_open`) in `board_levels`' order, and a cycle among the milestones is `board_levels`' `DependencyCycleError`, raised before any milestone is judged | design l. 149-153 |
| A cycle is raised at once and nothing further is judged; shape problems are collected across every judged milestone | design l. 155-156 |
| Not judged: a branch prefix, a base branch, `MilestoneBlockersError`, a claim, a story's open blocker | design l. 158-159 |
| Reads the board once (`roots`, each root with its whole subtree) and locates the repository; reads no clock, no git, no run; takes no claim, no lease; writes nothing | design l. 159-161; design l. 219-220 |
| Answer `{"milestones": [{"milestone_id": "<id>", "title": "<title>"}, ...]}` in judged order, `[]` when no milestone is open | design l. 165-171 |
| Refusals: the store's (unlocatable `repo_dir`, as for `reset`); `BoardError`; `MilestoneNotFoundError` (`find_milestone`'s); `DependencyCycleError`, `CensusOrderError`; `CardShapeError`: one milestone gives exactly `assert_card_shape`'s text, several give each text in judged order joined by a newline | design l. 173-181 |
| `ShapeCheckService(records: RunRecords, board: RunsBoard)`, `check(repo_dir: Path, milestone: str \| None) -> dict[str, object]` in `unlit/modules/runs/application/services/shape_check_service.py`; the service raises and builds no envelope | design l. 193, l. 201-202 |
| No new error type, exit code, event, flag, help text; no change to any existing text | design l. 217-221; card |
| Integration test file `tests/modules/runs/application/services/test_shape_check_service.py`, over `FakeRunsBoard` and `FakeRunRecords`, with the twelve tests the plan names | design l. 234; plan l. 66-91 |
| Reused unchanged: `assert_card_shape`, `misplaced_cards`, `unchained_subtasks`, `flatten_milestone`, `assert_no_blocker_cycles`, `find_milestone`, `board_levels`, `milestone_is_open`, `CardShapeError`, `CardNode` | card |
| Placement (`uv run xarch where`, run on both paths by the explorer): the service in `application/services/` of `runs` (may import its module's services, logic, domain, ports, contract and `kernel`; no library; no `Path.resolve`/`absolute`/`cwd`/`expanduser`, no `os.environ`); the test in the integration tier (may import `tests/fakes/` and test code under `tests/modules/runs/`) | `AGENTS.md`; explore |
| A refusal's or an answer's test is written before its code and fails for the right reason; no test reaches a private name; nothing skipped or xfail; no wall-clock assertion | design l. 241; `CLAUDE.md`; card |
| No `#` comments in `unlit/` or `tests/`; docstrings state the contract only | `CLAUDE.md` |
| Gates green when the card ends: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` | `CLAUDE.md`; card |

## 2. Scope

In scope:

1. `unlit/modules/runs/application/services/shape_check_service.py` (new): `ShapeCheckService`.
2. `tests/modules/runs/application/services/test_shape_check_service.py` (new): section 5.

No pure piece is split out to `application/logic/`: the service's only own decision is the newline join of the
collected texts, one expression. If the implementer finds the selection-and-judgement body grows past what one method
reads plainly, a pure function `shape_check(roots, milestone) -> list[CardNode]` (the judged milestones) may go to
`application/logic/shape_check.py` with a unit test in `tests/modules/runs/application/logic/test_shape_check.py`
(run `uv run xarch where` on both paths first); the service tests below stay as they are either way.

Out of scope:

- `CheckShape`, `ShapeChecked`, `CheckRefused`, `CheckResult`, `RunsController.check`, the wiring in
  `unlit/bootstrap/app.py` and the tests' controller helper (card 05.2.2.2; design l. 194-196, l. 199-202).
- The command `unlit/cli/commands/check.py`, its registration, the root help, the replay's help pin and the
  deviations' help section (card 05.2.2.3; design l. 197, l. 204-213).
- The card run's refusal and `CardPreflightService` (card 05.2.1.1; design section 3).
- `README.md` and every other doc (card 05.2.3.1; design l. 268).
- Acceptance tests (`tests/acceptance/test_check.py`; cards 05.2.2.3 and later; design l. 238).
- Any edit to the reused functions or their texts, to `domain/errors.py`, to `tests/fakes/`, to `board_seeds.py`
  or `builders.py`. A seed the tests need and `board_seeds.py` lacks lives in the new test file.
- Everything of design section 9 (l. 301-308): a blocker outside a subtask's story refused for itself, short-id
  uniqueness, a rule that needs judgement, a check at `add` or `block` time, a resumed card run judged, a `--story` or
  `--card` form of `check`, a structured list of problems, a warning that is not a refusal.

## 3. The service

```python
class ShapeCheckService:
    def __init__(self, records: RunRecords, board: RunsBoard) -> None: ...
    def check(self, repo_dir: Path, milestone: str | None) -> dict[str, object]: ...
```

The constructor takes exactly these two ports: no `Clock`, no git port, no run reader. That is how "no clock, no
git, no run" holds.

### 3.1 Behavior of `check`, in order

1. **Locate.** `root = records.locate(repo_dir)`. A `RecordsRefusedError` propagates unchanged; the board is not read.
2. **Read the board once.** `roots = board.roots(repo_dir=root)`, with the located `root`, not `repo_dir` as typed. A
   `BoardError` propagates unchanged. No other board operation (`tree`, `show`, comments, lock) is called.
3. **Pick the judged milestones.**
   - `milestone is not None`: `[find_milestone(roots, milestone)]`. `MilestoneNotFoundError` propagates (no match, or
     an ambiguous substring). The milestone's own status is not read: a `done`, `merged`, `canceled` or `archived`
     root named by the caller is judged. `board_levels` is not called, so a cycle among other milestones does not
     matter.
   - `milestone is None`: the levels of `board_levels(roots)` flattened, level after level, each level in its own
     order. A milestone that `milestone_is_open` refuses is absent. A cycle among the open milestones' blockers raises
     `DependencyCycleError` before any milestone is judged.
   - The empty string is a name, not "no name" (`find_milestone` reads it); only `None` means every open milestone.
4. **Judge each milestone, in judged order.**
   1. `census = flatten_milestone(node)`; a `CensusOrderError` propagates at once.
   2. `assert_no_blocker_cycles(census.stories)`; a `DependencyCycleError` propagates at once.
   3. `assert_card_shape(node)`; a `CardShapeError` is caught and its `str` appended to a list; the next milestone is
      judged. Only `CardShapeError` is caught: anything else `assert_card_shape` raises (a `CensusOrderError` from
      `unchained_subtasks`) propagates.
   A cycle met in a later milestone wins over shape problems already collected from earlier ones: they are discarded
   with the exception.
5. **Answer or refuse.**
   - At least one text collected: `raise CardShapeError("\n".join(texts))`. One text gives exactly that text, with no
     trailing newline. The raised error is a new `CardShapeError`, not the caught one re-raised.
   - None: `return {"milestones": [{"milestone_id": node.id, "title": node.title} for node in judged]}`, the keys
     exactly these two, the values as the cards carry them, in judged order; `{"milestones": []}` when no milestone is
     open.

The service writes nothing: no record, checkpoint, claim, lease, board write, comment or event. The only records call
is `locate`; the only board call is one `roots`.

### 3.2 Docstrings

The class docstring states what the service judges and that it changes nothing. The `check` docstring lists, in the
order above, the refusals (`RecordsRefusedError`, `BoardError`, `MilestoneNotFoundError`, `DependencyCycleError` among
milestones, then per milestone `CensusOrderError`, `DependencyCycleError`, and the collected `CardShapeError` with its
join), the answer's shape, and "reads the board once, writes nothing". No history, no comparison with `am`, no
implementation detail beyond the contract. Model: `ResetService.reset`'s docstring
(`unlit/modules/runs/application/services/reset_service.py:25-37`).

## 4. Error paths, summarized

| Input | Outcome | Board calls |
|---|---|---|
| `repo_dir` the records refuse | `RecordsRefusedError`, as given | none |
| board down | `BoardError("the board is down")` | none recorded (the fake raises before recording) |
| name matches no root, or several by substring | `MilestoneNotFoundError` with `find_milestone`'s text | one `roots` |
| no name, open milestones cycle | `DependencyCycleError("dag: dependency cycle among milestones #…")` | one `roots` |
| a judged milestone whose stories cycle, or whose story's subtasks cycle | `CensusOrderError` with `order_siblings`' text, whatever else is misshapen, before or after it | one `roots` |
| one judged milestone misshapen | `CardShapeError`, text equal to `assert_card_shape(node)`'s | one `roots` |
| several misshapen | `CardShapeError`, the texts in judged order joined by `"\n"` | one `roots` |
| all well shaped | `{"milestones": [...]}` | one `roots` |

## 5. Tests

All in `tests/modules/runs/application/services/test_shape_check_service.py`, **integration tier**: the folder
mirrors `application/services/`, and each test drives the real service over the fakes of its two ports, as the
sibling service tests do (`test_reset_service.py`, `test_dry_run_service.py`). Standalone tests are named for their
outcome; a parametrized test's rows are `pytest.param(..., id="<the outcome>")` with no branch in the body
(`docs/project/testing.md` §5.2, §5.3, §8.2).

Shared arrangement: `board = FakeRunsBoard()`, seeded through `board.board` with the helpers of
`tests/modules/runs/application/services/board_seeds.py` (`seed_milestone`, `seed_story`, `seed_board_milestone`,
`seed_misshapen_story`, `seed_misshapen_board_milestone`, `shape_problem`, `shape_refusal`, `MILESTONE`,
`MILESTONE_TITLE`) and `a_plan_id` from `tests/modules/runs/builders.py`; `records = FakeRunRecords()` (located
`Path("/repo")`); the service is `ShapeCheckService(records, board)`. Expected refusal texts come from `shape_refusal`
and `shape_problem`, the same texts `assert_card_shape` gives for that tree (the dry-run tests pin them the same way).

For a misshapen *finished* milestone (tests 3 and 5), no helper takes a status: add the root with
`board.board.add_card(..., status="done")`, then `seed_misshapen_story` under it. The story stays `todo`: the rules
report no missing subtask and no unchained subtask of a finished story, so a `done` story would make the test vacuous.

| # | Test | Proves |
|---|---|---|
| 1 | `test_a_well_shaped_milestone_passes_and_is_named` | a named chained milestone answers `{"milestones": [{"milestone_id": MILESTONE, "title": MILESTONE_TITLE}]}`; named by id and by a title substring give the same answer (two rows) |
| 2 | `test_a_misshapen_milestone_is_refused_with_the_runs_own_text` | rows "no subtask", "unchained", "deep card": `CardShapeError` whose `str` equals `shape_refusal(MILESTONE, MILESTONE_TITLE, shape_problem(n, shape))`; one row with two misshapen stories in one milestone gives one line naming both, `has 2 problem(s)`, and no newline |
| 3 | `test_a_named_finished_milestone_is_still_judged` | a `done` milestone whose story is misshapen, named, is refused with its text; a `done` well-shaped one, named, passes and is named |
| 4 | `test_no_name_judges_every_open_milestone_in_level_order` | three open milestones where the first-created is blocked by the last: the answer lists them in `board_levels`' order, not creation order |
| 5 | `test_no_name_skips_a_milestone_that_is_not_open` | with no name, a `done` milestone that is misshapen and a `canceled` one are absent from the answer and not refused |
| 6 | `test_a_board_with_no_open_milestone_passes_with_none` | an empty board and a board of only finished milestones both answer `{"milestones": []}` (two rows) |
| 7 | `test_every_misshapen_milestone_is_in_the_one_refusal` | two open misshapen milestones and one well-shaped one between them: one `CardShapeError` whose `str` is the two `shape_refusal` texts in level order joined by `"\n"` |
| 8 | `test_a_cycle_is_raised_at_once_whatever_else_is_misshapen` | rows (see 5.1): stories' order → `CensusOrderError`; stories' blockers → `CensusOrderError` (section 6); a story's subtasks → `CensusOrderError`; the milestones → `DependencyCycleError`; each on a board that also holds a misshapen open milestone (in the first three rows judged **before** the cycle; in the milestones row never judged), so the error type and its text (matched) prove the cycle wins |
| 9 | `test_a_name_that_matches_no_milestone_or_several_is_refused` | rows: a name matching no root; a substring matching two roots: `MilestoneNotFoundError` with `find_milestone`'s text |
| 10 | `test_a_repository_that_cannot_be_located_is_refused_before_the_board_is_read` | `FakeRunRecords(located=RecordsRefusedError("RepoDirError", …))`: that very error is raised and `board.board.calls == []` |
| 11 | `test_a_board_that_is_down_is_its_own_refusal` | `board.down = True`: `BoardError` with `"the board is down"`; `records.located_from == [the repo_dir given]` |
| 12 | `test_a_check_reads_the_board_once_and_writes_nothing` | after a passing check and after a `CardShapeError` refusal (two rows): `board.board.calls == [("roots", False)]`, `board.board.call_dirs == [Path("/repo")]` (the located root, while the caller passed another path), `board.board.writes == []`, `records.journal == []` |

### 5.1 Row 8, the seeds

Each row seeds a misshapen open milestone, then the cycle:

- **stories' order**: a second milestone (blocked by the first, so it is judged after it) whose two stories block each
  other. Expect `CensusOrderError`, text matching `cyclic blocked_by among siblings: <s1>, <s2>`.
- **stories' blockers**: a second milestone with one story that blocks itself. Expect `CensusOrderError` (section 6),
  text matching `cyclic blocked_by among siblings: <s>`.
- **a story's subtasks**: a second milestone whose story's two subtasks block each other (seed as
  `a_misshapen_story_whose_subtasks_cycle` in `test_dry_run_service.py:270-273`, copied into the new file). Expect
  `CensusOrderError` matching the two subtask ids.
- **the milestones**: two further open milestones that block each other. Expect `DependencyCycleError` matching
  `dag: dependency cycle among milestones`; here no milestone is judged at all.

The first three rows need the misshapen milestone to come first in level order: make the cycle's milestone blocked by
the misshapen one (`seed_board_milestone(..., blocked_by=[n])` or `add_card(..., blocked_by=[...])`).

## 6. Where the code wins over the design

Design l. 146 and the plan's row "stories' blockers" (plan l. 87-88) expect a `DependencyCycleError` from
`assert_no_blocker_cycles`. That cannot happen after `flatten_milestone`: it orders the same live stories with
`order_siblings` over the same live-to-live `blocked_by` edges
(`unlit/modules/runs/application/logic/flatten_milestone.py:35-50`,
`unlit/modules/runs/application/logic/order_siblings.py`), and `order_siblings` raises `CensusOrderError` for any
cycle, a self-block included. The service still calls `assert_no_blocker_cycles`, in the design's place, so it stays
identical to the dry run if either function changes. Row "stories' blockers" asserts what the code raises
(`CensusOrderError`), and the card's report says so. No reused function is changed or mocked to reach the other
outcome. This is not a deviation from `am` (no recording or behavior changes), so `docs/project/engine-deviations.md`
is not touched.

## 7. Plan handoff

The plan for this card follows the writing-plans format; its Global Constraints are section 1, its files are section 2.
Two tasks, each a test cycle:

1. **The answer and its refusals before the judgement**: tests 1, 4, 5, 6, 9, 10, 11, 12 (row "passes") red, then
   the service with locate, one `roots`, the milestone selection and the answer; green.
2. **The judgement**: tests 2, 3, 7, 8, 12 (row "refused") red, then `flatten_milestone`, `assert_no_blocker_cycles`,
   `assert_card_shape` with the collection and the join; green. Then all three gates.

Review Focus the plan should carry (each with its test in the owning task):

- A cycle in a milestone judged after a misshapen one must still win (row 8's seeds put the misshapen one first).
- The board is read with the located root, not `repo_dir` as typed (test 12 passes a path other than `/repo`).
- A one-milestone refusal carries no newline and is byte-equal to `assert_card_shape`'s text (test 2).
- With a name, a cycle among other milestones is not raised (add a row to test 1: the named well-shaped milestone
  beside two open milestones that block each other passes).
- `milestone=""` is a name, not "every open milestone" (add a row to test 9: `""` on a board with two roots is
  `MilestoneNotFoundError`, ambiguous).
