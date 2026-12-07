# 05.1.3.2 runs: the refusal in the preflights

Card `eff7756a`, the second subtask of story S3 ("The refusal", `2bedc329`) of milestone M05.1 ("card-shape rules a
run checks before it starts"), blocked by 05.1.3.1 (`b158edc7`, which added `CardShapeError` and `assert_card_shape`).
The parent design is `docs/superpowers/specs/2026-12-07-m051-card-shape-rules-design.md`, cited below as "design l. N".
Where this card and the design disagree, the design wins (card). No disagreement was found; section 4.5 names the
points the design leaves open and how this spec settles them.

This card wires the existing check into the three preflights that a milestone, a story and a board run go through, so
those runs (fresh and resumed) and the story and board dry runs refuse a misshapen milestone before anything starts,
and it writes the deviation. The milestone dry run is the next card's.

## 1. Inherited constraints

| Constraint | Source |
|---|---|
| The two rules (chain, depth) and the refusal text are `assert_card_shape`'s, from 05.1.3.1; reused, not edited | card; design l. 36-101 |
| `assert_card_shape(milestone, only=None)` judges the milestone's stories, only `only` when given; a cycle among a judged story's live subtasks raises `CensusOrderError` unchanged | `unlit/modules/runs/application/logic/assert_card_shape.py:7-21` |
| Where it fires: milestone run (fresh or resumed) in `MilestonePreflightService`, every story, after `CensusOrderError`/`DependencyCycleError`, before `ClaimedError` and the git refresh | design l. 106-108 |
| Story run (fresh or resumed) and its dry run in `StoryCensusService.story_census`, the named story only, after `StoryNotFoundError` and the two cycle refusals, before `StoryBlockedError` and any branch lookup | design l. 109 |
| Board run and its dry run in `BoardPreflightService.read`, every story of every open milestone, milestones in level order, the first misshapen one the refusal; after `MilestoneBlockersError` and all before it, before `ClaimedError` | design l. 110 |
| Each place is before any claim check, clock read, git call (refresh), write or launch | design l. 103-104 |
| A resume is judged like a fresh run and reports the refusal as any refusal | design l. 113-114 |
| A story run judges its own story, not its siblings; the cycle checks stay milestone-wide | design l. 115-116 |
| A board run is refused whole when one open milestone is misshapen | design l. 117-118 |
| `--card` is not judged | design l. 119, l. 210 |
| The refusal reaches the caller as `RunRefused` / `ResumeRefused` with type `CardShapeError`, exit 3; no change under `runs/contract/`, `unlit/cli/` or the controller | design l. 123-125; card |
| Nothing is written: no run row, claim, lease, event, comment, branch, worktree or file | design l. 126-127 |
| Every other refusal keeps its text and its place; a well-shaped board plans exactly as before | design l. 128-131 |
| The deviation section, in `engine-deviations.md`'s style: what `am` does, what `unlit` does, what it differs from, the commit, what the replay expects | design l. 134-139 |
| Tests: integration tier in `tests/modules/runs/application/services/test_{milestone_preflight,story_census,board_preflight,dry_run}_service.py` (the place among the other refusals, nothing read or written after it) and in `tests/modules/runs/application/test_run.py`, `test_resume.py` (one row per kind of run, nothing recorded, no git, no launch) | design l. 168-169 |
| Frozen: the envelope, exit codes 0/1/3, the event line and its ten kinds; the one new error type is `CardShapeError` | card; design l. 121-127 |
| `tests/scenario/` is not touched by this card | card; `CLAUDE.md` |
| No `#` comments in `unlit/` or `tests/`; docstrings state the contract only; no test reaches a private name; nothing skipped or xfail; no wall-clock assertion | `CLAUDE.md`; card |
| An existing test that turns red is read first; a misshapen board built on purpose for something else gets the right shape, the assertion kept | card |
| Placement: every test file named here exists and is in the integration tier (`uv run xarch where` on `test_story_census_service.py` and `test_run.py`: "test, integration tier", fakes from `tests/fakes/`, test code from `tests/modules/runs/` only); no new file | `AGENTS.md` |
| Gates, all green when the card ends: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` | `CLAUDE.md`; card |

## 2. Scope

In scope:

1. `unlit/modules/runs/application/services/milestone_preflight_service.py`: call the check, docstring of `preflight`.
2. `unlit/modules/runs/application/services/story_census_service.py`: call the check, docstring of `story_census`.
3. `unlit/modules/runs/application/services/board_preflight_service.py`: call the check, docstrings of `preflight` and
   `read`.
4. Docstrings only: `DryRunService.story` and `DryRunService.board` (`dry_run_service.py`), and
   `StoryPreflightService.preflight` (`story_preflight_service.py`), whose refusal lists would otherwise be stale. The
   card does not name the last one; updating it is a docstring change only, stated in the hand-off.
5. Tests, section 5.
6. `docs/project/engine-deviations.md`: one section appended at the end, section 6.

Out of scope:

- `DryRunService.milestone` (code and docstring), the replay's expectation and seam, the acceptance tests, the test-map
  row of `contract_run`: card 05.1.3.3 (design l. 111, l. 148-159, l. 195-196).
- `README.md`: card 05.1.3.4 (design l. 197-198).
- Any edit to `assert_card_shape`, `misplaced_cards`, `unchained_subtasks`, `CardShapeError`, `order_siblings`,
  `card_status`, `story_doneness`, `flatten_milestone`, `CardNode`.
- `runs/contract/`, `controller.py`, `unlit/cli/`, `reported_errors.py`: a `ValueError` already becomes `RunRefused`
  (`controller.py:161-162`) or `ResumeRefused` (`controller.py:256-258`) with its class name as the type.
- `CardPreflightService` and `run --card` (design l. 119, l. 210).
- Any extra check: no story-level cycle check in the board preflight, no flatten added there (section 4.5).
- Everything in design section 9 (l. 206-216).
- `tests/scenario/` (any file).

## 3. Observable behavior

`CardShapeError` below is the error `assert_card_shape` raises, with its exact text. In each service, "nothing behind"
means: no write through any port, no claim or lease asked, the clock unread, no git refresh, nothing launched.

### 3.1 Milestone run, fresh or resumed (`MilestonePreflightService.preflight`)

A fresh milestone run, and a resumed run whose `config.story_id` is `None`, judge every story of the milestone's tree
(`assert_card_shape(tree)`). Refusal order of `preflight` becomes:

`ValueError` (relative root, missing input) → on a resume `UnknownRunError` / `NotResumableError` → `BoardError` →
`MilestoneNotFoundError` / `NotResumableError` (milestone not on the board) → `CensusOrderError` /
`DependencyCycleError` → **`CardShapeError`** → `ClaimedError` → (fresh only) git refresh.

A resumed run whose `config.story_id` is set is a resumed story run: it judges only that story, through
`StoryCensusService.story_plan` (3.2), so its order is ... → `NotResumableError` (its story is no longer a child) →
`CensusOrderError` / `DependencyCycleError` → **`CardShapeError`** (its story only) → `StoryBlockedError` → branch
lookups → `ClaimedError`. A misshapen sibling story does not refuse it.

After `CardShapeError`: nothing behind (`live_claim` not asked, `refresh_git` not called, clock unread, no record).

### 3.2 Story run, fresh or resumed, and its dry run (`StoryCensusService.story_census`)

`story_census(tree, story, ...)` judges `story` alone (`assert_card_shape(tree, only=story.id)`), after the whole
tree's census and blocker-cycle check and before the open-blocker check and any `ref_exists`. Its refusal order:
`CensusOrderError` → `DependencyCycleError` → **`CardShapeError`** → `StoryBlockedError` → `WorkflowStepError` of a
lookup. A story out of play is judged as nothing (the rules answer nothing for it) and still gives no stories and asks
no git.

Through it, unchanged in code:

- `StoryPreflightService.preflight` (fresh story run): `ValueError` → `BoardError` → `StoryNotFoundError` →
  `BoardError` of the tree → the two cycles → **`CardShapeError`** → `StoryBlockedError` → lookup failure →
  `ClaimedError` → git refresh. After `CardShapeError`: nothing behind.
- The resumed story run (3.1).
- `DryRunService.story`: same order up to the lookups; after `CardShapeError` no lookup, nothing written.

A misshapen **sibling** of the named story (another story of the same milestone, unchained, without subtask or with a
card below a subtask) does not refuse a story run or a story preview.

### 3.3 Board run and its dry run (`BoardPreflightService.read`)

After `milestone_bases` and before the answer is built, `read` judges each open milestone in level order (the
`milestones` list it already holds, which `board_levels` built from open milestones only), `assert_card_shape(card)` on
each root's full subtree; the first that raises is the refusal. `preflight` calls `read` then the claim check, so its
order becomes:

`ValueError` (bound, base, root) → `BoardError` → `DependencyCycleError` (among milestones) → whatever the prefix
function raises → `ValueError` (missing, blank or shared prefix) → `WorkflowStepError` of a lookup →
`MilestoneBlockersError` → **`CardShapeError`** (or `CensusOrderError`, 4.5) for the first misshapen open milestone in
level order → `ClaimedError`.

- A finished (or out-of-play) milestone is not in `milestones`, so its shape is never judged and it never refuses a
  board run, however misshapen.
- The branch lookups made before the check stay as they are (design l. 110 puts the check after
  `MilestoneBlockersError`, which needs them); "no git" after the refusal means no refresh and no write.
- After the refusal: the claims are not asked, the clock is unread, nothing is written.
- `DryRunService.board` raises what `read` raises, so the board preview gets the same refusal, with nothing written.

### 3.4 Through the controller (`run`, `resume`)

| Kind | Command | Answer |
|---|---|---|
| milestone | `run --milestone M` on a misshapen M | `RunRefused(<text>, "CardShapeError")` |
| story | `run --story S` on a misshapen S | `RunRefused(<text>, "CardShapeError")` |
| board | `run --board` with a misshapen open milestone | `RunRefused(<text>, "CardShapeError")` |
| resumed milestone run | `resume <id>` after M became misshapen | `ResumeRefused("CardShapeError", <text>)` |
| resumed story run | `resume <id>` of a story run after S became misshapen | `ResumeRefused("CardShapeError", <text>)` |

In every row: no run recorded, no claim, no event, no launch, no detach, no git refresh. With `--dry-run`, the story
and board kinds answer the same `RunRefused` (the existing "same with or without dry run" property). The milestone dry
run is untouched by this card and still previews (05.1.3.3).

Note the constructor orders: `RunRefused(message, kind)` (`contract/results.py:77-83`), `ResumeRefused(kind, message)`
(`contract/results.py:238-243`).

### 3.5 Unchanged

- A well-shaped board: every existing test passes unchanged (design l. 128-131 reports a prototype doing exactly this).
- Every other refusal's text and relative place.
- `CardPreflightService` / `--card`.

## 4. Implementation constraints (for the planner)

### 4.1 Milestone preflight

In `_plan`, in the whole-milestone branch (`resumed is None or story_id is None`) only: call
`assert_card_shape(tree)` right after `plan_levels(...)` (which raises `DependencyCycleError`) and before `story_tips`
and the keys. Do **not** call it in `preflight` for every case: the resumed story run must judge its story only, which
it does through `story_plan` → `story_census`.

### 4.2 Story census

In `story_census`, right after `assert_no_blocker_cycles(full.stories)` and before the `selected is None` return:
`assert_card_shape(tree, only=story.id)`.

### 4.3 Board preflight

In `read`, after `bases = milestone_bases(...)`: `for card in milestones: assert_card_shape(card)`.

### 4.4 Docstrings

Contract only, each list of refusals brought up to date with `CardShapeError` in the place of section 3:
`MilestonePreflightService.preflight` (after the cycles, before `ClaimedError`; for a resumed story run after
`NotResumableError` and before `StoryBlockedError`), `StoryCensusService.story_census` (after the cycles, before
`StoryBlockedError`: "for `story` alone, a misshapen sibling being no refusal"), `StoryPreflightService.preflight`,
`DryRunService.story` (in its list of `story_census`' raises), `BoardPreflightService.preflight` (after
`MilestoneBlockersError`: "the first open milestone in level order whose stories are misshapen, or `CensusOrderError`
for a cycle among a judged story's subtasks"), `BoardPreflightService.read` ("the refusals are `preflight`'s up to
`CardShapeError`"), `DryRunService.board` (unchanged wording "raises what `read` raises" is enough; review it). No
docstring mentions `am`, history or the implementation.

### 4.5 Points the design leaves open, settled here

- **`CensusOrderError` in a board run.** `assert_card_shape` raises `CensusOrderError` for a cycle among a judged
  story's live subtasks. `read` did not flatten before, so a board run's preflight can now raise `CensusOrderError` at
  the card-shape place. Settled: accepted and documented in the docstrings and pinned by one test (5.4, test 6); no extra
  cycle check is added. A cycle among a milestone's *stories* is not seen by `read`, so a milestone that is both
  story-cyclic and misshapen answers `CardShapeError` in a board run (not pinned; the design asks for no new check).
- **The resumed story run.** Judged through `story_census`, so only its story, like a fresh story run (design l. 113,
  l. 115).
- **Board lookups before the refusal.** Allowed: the design's table places the check after `MilestoneBlockersError`,
  which depends on them.
- **`StoryPreflightService` docstring.** Updated though the card does not list it (card says "each touched
  docstring's list of refusals"; it lists a story run's refusals in order and would be stale).

## 5. Tests (written first, each failing for the right reason before its code)

All in the integration tier: the folder gives it (`xarch where`), the services are driven through `tests/fakes/`, and
the controller tests assert the `Result`. Shapes, built with `tests/modules/runs/application/services/board_seeds.py`
(`seed_story` chains its subtasks):

- **unchained**: a story seeded with one subtask, plus a second `add_card(parent_id=story)` with no `blocked_by`;
- **no subtask**: `seed_story(..., subtasks=0)` on an open story;
- **deep card**: an open `add_card(parent_id=<a subtask id>)`.

Tables follow `docs/project/testing.md` (one test named for the rule, `pytest.param(..., id=<outcome>)`, no
`if`/`for`/`try` in the body). Assertions pin the exact message where a test pins the refusal (or a `match=` on the
full text); the place tests may match on the error type.

### 5.1 `tests/modules/runs/application/services/test_milestone_preflight_service.py`

1. Table `test_a_misshapen_milestone_is_refused_leaving_nothing_behind`, one row per shape, on a fresh run: raises
   `CardShapeError` with the exact text, `behind() == ([], [], 0)`, `live_claim` not asked, no git refresh.
2. `test_a_sibling_cycle_is_refused_before_a_misshapen_story`: a milestone with two stories blocking each other and an
   unchained story → `CensusOrderError`.
3. `test_a_misshapen_milestone_is_refused_before_a_live_claim`: misshapen milestone and a live claim holder on its
   keys → `CardShapeError`, the clock unread.
4. `test_a_resumed_milestone_run_is_refused_when_its_milestone_became_misshapen`: a recorded resumable run, board
   then misshapen → `CardShapeError`, nothing behind.
5. `test_a_resumed_story_run_judges_only_its_story`: a recorded story run (`story_id` set) whose *sibling* is
   misshapen resumes normally (answer as for a well-shaped board); the same with its own story misshapen →
   `CardShapeError`.
6. `test_a_resumed_story_run_is_refused_for_its_shape_before_an_open_blocker`: its story misshapen and blocked by a
   reopened story → `CardShapeError`.

### 5.2 `tests/modules/runs/application/services/test_story_census_service.py`

1. Table `test_a_misshapen_story_is_refused_before_any_git`, one row per shape: `CardShapeError` with the exact text,
   `steps.journal == []`.
2. `test_a_misshapen_sibling_does_not_refuse_the_story`: the census of a well-shaped story whose sibling is unchained
   (and a row/second test with a sibling with no subtask) is what it was without the sibling's fault.
3. `test_a_misshapen_story_is_refused_before_its_open_blocker`: → `CardShapeError`, not `StoryBlockedError`, no
   lookup.
4. `test_a_cycle_elsewhere_wins_over_a_misshapen_story`: stories blocking each other plus the named story unchained →
   `CensusOrderError`, no lookup.

### 5.3 `tests/modules/runs/application/services/test_story_preflight_service.py`

1. `test_a_misshapen_story_is_refused_leaving_nothing_behind`: `CardShapeError`, `behind()` empty (no refresh, no
   clock, no record).
2. `test_a_misshapen_story_is_refused_before_a_live_claim`.
3. `test_a_cycle_is_refused_before_a_misshapen_story`.
4. `test_a_misshapen_sibling_does_not_refuse_a_story_run`: preflight answers as for a well-shaped milestone.

### 5.4 `tests/modules/runs/application/services/test_board_preflight_service.py`

1. Table `test_a_misshapen_open_milestone_is_refused_before_the_claim_check`, one row per shape, through `preflight`
   with `hold_every_card()`: `CardShapeError` with the exact text naming that milestone, the clock unread, nothing
   written, no refresh.
2. `test_the_first_misshapen_milestone_in_level_order_is_the_refusal`: two misshapen open milestones, the one board
   order lists first at the later level → the message names the earlier-level one.
3. `test_a_finished_misshapen_milestone_is_not_judged`: beside a well-shaped open milestone, a milestone root card
   whose own status is `done` (so `milestone_is_open` drops it, `milestone_is_open.py:13-23`, whatever is under it)
   holding an open story with two unchained open subtasks, which `assert_card_shape` alone would refuse →
   `preflight` answers normally, with only the open milestone in `milestones`.
4. `test_a_milestone_cycle_wins_over_a_misshapen_milestone` → `DependencyCycleError`.
5. `test_two_open_blockers_win_over_a_misshapen_milestone` → `MilestoneBlockersError`.
6. `test_a_subtask_cycle_in_an_open_milestone_is_refused_before_the_claim_check` → `CensusOrderError` (4.5).
7. A `CardShapeError` row in the existing `read`/`preflight` parity table (around l. 496-520), so `read` raises the same.

### 5.5 `tests/modules/runs/application/services/test_dry_run_service.py`

1. `test_a_story_preview_refuses_a_misshapen_story_before_any_lookup`: `CardShapeError`, `rig.journal == []`,
   `behind(rig) == NOTHING_WRITTEN`.
2. `test_a_story_preview_ignores_a_misshapen_sibling`: previews the story as before.
3. A row in the board refusal table (around l. 610-632): a misshapen open milestone → `CardShapeError`,
   `rig.journal == []`, nothing written (a board needing no lookup).
4. `DryRunService.milestone` gets no test here (05.1.3.3).

### 5.6 `tests/modules/runs/application/test_run.py`

1. Three rows in the `run` table: `a_misshapen_milestone` + `start(MILESTONE_RUN)`, `a_misshapen_story` +
   `start(RunStory(<story>, PREFIX))`, `a_misshapen_board_milestone` + `start(RunBoard())`, each answering
   `RunRefused(<exact text>, "CardShapeError")`. The two property tests do not iterate `RUN`; each picks its rows from
   an explicit list of ids. Add all three new ids to `REFUSED_BEFORE_THE_HAND_OFF` (same with or without detach), and
   only the story and board ids to `REFUSED_ALIKE_BY_A_DRY_RUN`: the milestone dry run previews until 05.1.3.3.
2. `test_a_misshapen_run_records_nothing_and_launches_nothing`, parametrized over the three kinds: after `run`, no
   run in the records, no claim, no event, nothing launched or detached, no git refresh.

### 5.7 `tests/modules/runs/application/test_resume.py`

1. Two rows in the `test_resume` table: a milestone resume rig (`a_milestone_resume_rig`) whose board is then made
   misshapen, and the same with `config.story_id` set to a story made misshapen (`a_milestone_resume_rig(story_id=...)`;
   each row passes its own builder as `rigged`'s `build`, the board reshaped inside it); each answers
   `ResumeRefused("CardShapeError", <exact text>)`.
2. `test_a_misshapen_resume_records_nothing_and_launches_nothing`: the recorded run is unchanged (status not
   `started`), no event, nothing launched.

### 5.8 Existing tests

If one turns red, read it first: if it built a misshapen board to prove something else, give its board the right shape
and keep its assertion (card). The design reports none turned (l. 128-130); the hand-off names any that did.

### 5.9 The meta-tests

`tests/architecture/` runs in the gate; no test-map row changes on this card (05.1.3.3 owns `replay.md`).

## 6. The deviation

Append at the end of `docs/project/engine-deviations.md` (after "A board preflight derives every prefix ..."), in the
file's style (bold-labelled bullets):

```
## A misshapen milestone is refused before anything starts

- **`am`.** <runs a story's unchained subtasks in creation order, stacked in that order (order_siblings, stack_bases);
  plans nothing for an open story with no subtask and reports it already done; ignores an open card below a subtask,
  while milestone_is_open counts it, so a board run calls that milestone open for ever> (design l. 23-30, l. 136)
- **`unlit`.** <a milestone, story or board run, fresh or resumed, and the story and board dry runs refuse with
  `CardShapeError` before any claim, clock read, git refresh, write or launch; the text; where each run judges
  (whole milestone / named story only / every open milestone in level order)>
- **Differs from.** No recording: no recorded milestone, story or board run has such a board; the one recorded dry run
  of one (`contract_run`, `dry-run-creates-nothing`) is card 05.1.3.3's. The pins are
  `tests/modules/runs/application/services/<file>::<test>` (at least one per service, and the `run`/`resume` rows).
- **Commit.** `<short hash of the code commit>`.
- **Milestone 5.** The replay expects nothing different yet.
```

The commit hash is the code commit's, so the code is committed before the doc section is written.

## 7. Done when

- The three calls are in place exactly as in section 4; the docstrings of 4.4 are up to date with `CardShapeError` in its place.
- Every test of section 5 exists, was red before its code and is green.
- The deviation section is appended with a real commit hash and real test names.
- `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` are green; nothing under `tests/scenario/`,
  `runs/contract/`, `controller.py` or `unlit/cli/` changed.
