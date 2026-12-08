# 05.2.1.1 runs: a card run refuses a card that is not a subtask

Card `01cfcff6-5231-424f-ad5b-ed4f6d576c56`, subtask of story S1 (`c674bbb5`). Parent design spec:
`docs/superpowers/specs/2026-12-08-phase-05-card-rules-design.md` (below, *M05.2 §n:Lx*). Milestone plan:
`docs/superpowers/plans/2026-12-08-phase-05-card-rules.md`, this card's part at lines 29-64 (below, *plan:Lx*).

The parent spec decides every case and pins every text; this spec narrows it to this card. Card, parent spec, plan
and code were read against each other and agree; where this spec quotes the code it is the code on this branch
(`141c1b79`). One difference, where the code wins: M05.2 §3.3 says `ClosedCardError` is for a merged or canceled card,
the code (and its docstring) also refuses an `archived` one; that stays, in the docstring too.

## 1. What changes, observably

`unlit run --card <id>` (and its `--detach` form) drives only a **subtask**: a card whose parent has a parent and whose
parent's parent has none (M05.2 §3.1:L44-50). Two kinds of card that run today are now refused with the existing
`CardShapeError` (M05.2 §3.2:L61, open question 6 at L319):

- a **story**, a card whose parent is a root card. This holds whether or not the story has children, so a two-level
  board no longer runs with `--card` (M05.2 §3.1:L55-57; the owner answered open question 1 "reject it", L6 and L314);
- a card **below a subtask**, at any depth (M05.2 §3.1:L49).

No status is read for this rule, not the card's nor any card's above it; whether the card has children is not read;
the story's chain is not judged (M05.2 §3.1:L52-53).

## 2. The refusal texts

Exactly these, each one line, em dash and backticks included (M05.2 §3.2:L64-67):

```
card shape: card "<title>" (<id>) is a story of milestone "<parent title>" (<parent id>), not a subtask — `run --card` drives a subtask of a story; run it with `unlit run --story`, or give the card a story for a parent
card shape: card "<title>" (<id>) sits under subtask "<parent title>" (<parent id>) — `run --card` drives a subtask of a story; move the card under a story and run again
```

- `<title>`, `<id>`: the card asked for, as the board shows it.
- `<parent title>`, `<parent id>`: the card's **own** parent in both texts. In the second text the word stays
  `subtask` at any depth (M05.2 §3.2:L69-70): a card two levels below a subtask names its parent (itself below a
  subtask), not the subtask.
- `str(error)` is exactly the text (the existing contract of `CardShapeError`, `unlit/modules/runs/domain/errors.py:40-42`).

Worked example on the test rig's board (milestone `MILESTONE`, title `MILESTONE_TITLE` → story `a_plan_id(1)`
"Story 1" → subtask `a_plan_id(11)` "Story 1 subtask 1"): `run --card a_plan_id(1)` answers
`card shape: card "Story 1" (<a_plan_id(1)>) is a story of milestone "<MILESTONE_TITLE>" (<MILESTONE>), not a subtask — …`.

## 3. Where and in what order

Only in `CardPreflightService.preflight` (`unlit/modules/runs/application/services/card_preflight_service.py`), the
one place a fresh card run and its `--detach` form both pass (M05.2 §3.3:L74). Its callers
(`card_run_service.py:72`, `detach_run_service.py:69`) do not change.

The refusal order, an earlier refusal winning, each leaving **nothing written and the clock unread**
(M05.2 §3.3:L75-85):

| # | Refusal | Board reads made |
|---|---|---|
| 1 | `ValueError`, relative root | none |
| 2 | `BoardError`, the card not shown | `show` |
| 3 | `ParentlessCardError`, then `ClosedCardError` (unchanged) | `show` |
| 4 | `BoardError`, the parent not shown | `show`, `show` |
| 5 | **`CardShapeError`, story text** — the parent has no parent; the parent's parent is not read | `show`, `show` |
| 6 | **`BoardError`, the parent's parent not shown** — the board's own error and message, propagated | `show` ×3 |
| 7 | **`CardShapeError`, below-a-subtask text** — the parent's parent has a parent | `show` ×3 |
| 8 | `ClaimedError`, then what `CardBranchService.refuse_misfit` raises (unchanged) | `show` ×3 |

Steps 5-7 are new; every other refusal keeps its text and its place (M05.2 §5:L221). Steps 5-7 come **before** the
claim check, so a live claim on a story or a card below a subtask loses to the shape refusal, and the clock (which the
claim refusal reads) stays unread.

An accepted card run reads the board three times — `show` of the card, its parent, its parent's parent — each with
`repo_dir=root`, where it read twice. Nothing else of the answer (`CardPreflight`, its records, the claims, the branch)
changes (M05.2 §3.3:L87-88, §5:L222).

Through the controller, a `ValueError` already becomes `RunRefused(str(error), type(error).__name__)`
(`unlit/modules/runs/application/controller.py:161-162`), so the CLI prints
`{"ok": false, "error": {"type": "CardShapeError", "message": "<text>"}}` and exits 3, with no new result variant,
error type, exit code, event or flag (M05.2 §3.3:L90-91, §5:L217-220). Nothing under `runs/contract/`, in the
controller or in `unlit/cli/` changes.

Unchanged by this card: `run --card --dry-run` is still refused for its own reason before the board is read
(M05.2 §3.3:L94); `unlit resume` of a card run is not judged (M05.2 §3.3:L92-93, open question 2 at L315).

## 4. Docstrings

- `CardPreflightService.preflight`: the refusal list in the order of section 3 of this spec, naming the two new
  `CardShapeError` cases and the parent's-parent `BoardError`, and saying the accepted run reads the card, its parent
  and its parent's parent. Contract only, no history (`CLAUDE.md`, rules).
- `CardShapeError`: also the refusal of a card run asked for a card that is not a subtask (M05.2 §3.2:L61-62).

## 5. Tests that prove it

All written before the code, each first failing for the right reason (the run not refused, or two board reads where
three are pinned). Single tuple assertions in the file's style; parametrize ids as sentences; no test reaches a private
name or the wall clock. Tiers follow M05.2 §6:L229-237.

### 5.1 Integration: `tests/modules/runs/application/services/test_card_preflight_service.py`

Integration tier because the service reads the board and the store through ports; the fakes (`FakeRunsBoard`,
`FakeRunRecords`, `FakeClock`) record every read and write, so order, reads and "nothing written" are observable.
`Rig.behind()` is `(journal, board writes, clock reads)`; `Rig.shown()` is the board calls by name.

1. `test_a_story_is_refused_before_a_third_card_or_the_clock_is_read` — **replaces**
   `test_a_card_under_a_root_card_is_run_with_that_root_as_its_story` (M05.2 §3.4:L115-116): `rig.run(STORY)` raises
   `CardShapeError`; `(str(error), rig.behind(), rig.shown()) == (<story text whole, naming STORY "Story 1" and
   MILESTONE/MILESTONE_TITLE>, ([], [], 0), ["show", "show"])`.
2. `test_a_card_below_a_subtask_is_refused_leaving_nothing_written`, two rows: a card added under `SUBTASK` (one level
   below), and a card added under that card (two levels below). Each: `CardShapeError` with the below-a-subtask text
   naming the card's own parent (`SUBTASK` "Story 1 subtask 1" in the first row; the first-level card in the second),
   `behind() == ([], [], 0)`, `shown() == ["show", "show", "show"]`.
3. `test_a_parents_parent_the_board_does_not_show_is_a_board_error`: the milestone is removed from the fake board, the
   story still naming it as parent; `rig.run(SUBTASK)` raises `BoardError` with the board's message
   `no card, issue, or document with id <MILESTONE>`, `behind() == ([], [], 0)`, `shown()` three `show`. It may be a row
   of `test_a_board_refusal_leaves_nothing_behind` beside `forget_the_parent`, but under this name (plan:L48-49).
4. `test_a_misplaced_card_is_refused_before_a_claim_is_asked`: `rig.records.claims = (a_holder(f"card:{STORY}"),)`;
   `rig.run(STORY)` raises `CardShapeError` (not `ClaimedError`), `behind() == ([], [], 0)` — the clock unread.
5. Turned, not weakened: in `test_a_card_run_returns_the_run_it_would_record_and_writes_nothing` only
   `["show", "show"]` becomes `["show", "show", "show"]` and `[ROOT, ROOT]` becomes `[ROOT, ROOT, ROOT]`; every other
   part of its assertion stays (M05.2 §3.4:L113-114).

`MILESTONE_TITLE` stays imported (the story text uses it).

### 5.2 Integration: `tests/modules/runs/application/test_run.py`

Integration tier: the use case through the controller with fakes, proving the refusal reaches the caller as
`RunRefused` and nothing is recorded or launched.

- Row `a card run of a story` of `test_run`: `a_rig`, `RunCard(A, …)`, answer `RunRefused(<story text>, "CardShapeError")`.
- Row `a card run of a card below a subtask`: a given-helper beside `a_claimed_card` adds a card under `A1`; answer
  `RunRefused(<below-a-subtask text naming A1>, "CardShapeError")`.
- Both ids added to `REFUSED_BEFORE_THE_HAND_OFF`, so `test_a_refusal_is_the_same_with_or_without_detach` covers them.

The existing row `a misshapen story` is a story run and is not touched.

### 5.3 Integration: `tests/modules/runs/application/services/test_detach_run_service.py`

A row `a story` of `test_a_card_preflight_refusal_opens_and_detaches_nothing` (`a_rig`, `A`, `CardShapeError`):
the `--detach` path opens and detaches nothing. Integration tier because it is a service tested through fakes.

### 5.4 Acceptance: `tests/acceptance/test_engine_commands.py`

`test_a_card_run_of_a_story_is_refused_and_creates_nothing`: through `bootstrap/` on a real board in a temporary data
folder (the file's `app`/`repo` fixtures, `seeded(app)`), `run --card <id of "Story 1">` with a branch prefix, base
branch, a `--verify` command and `--repo-dir` (and `--isolation none` if the host probe would otherwise play a part)
prints the envelope with type `CardShapeError`, exits 3, creates no `runs.db`, and leaves the data folder's tree as it
was. Acceptance tier because only the real wiring proves the controller maps this `ValueError` to the envelope; shape
after `test_a_milestone_dry_run_refuses_unchained_subtasks_and_creates_nothing`.

### 5.5 Not needed

`tests/modules/runs/domain/test_errors.py` gets no row: the error's class and `str` contract do not change, only its
docstring (M05.2 §6:L233 makes it conditional).

### 5.6 Outside the gates

`uv run pytest tests/scenario/test_replay_runs.py -q -k "one_card_run or wiring_card_run or contract_status or
contract_runs or multi_claimed_card_refused or board_claim_refused"` is run and stays green; the report says what it
printed. M05.2 §3.4:L101-108 counts every recorded `--card` command and finds none that reaches the new refusal: if a
replay differs, the engineer stops and says so. Nothing under `tests/scenario/` is edited.

## 6. Docs of this card

- `docs/project/engine-deviations.md`: a new **last** section, after `## A card a person has closed is neither run nor
  resumed`, titled `## A card run refuses a card that is not a subtask`, in the file's style (read three sections
  first, `misshapen milestone` among them): what `am` does (drives any card with a parent), what `unlit` does (the two
  refusals, section 3), what it differs from (no `am` test, no recording: M05.2 §3.4:L101-108), the tests that pin it
  (full paths), the commit (short hash of the code commit, so written after it), and that the replay expects nothing
  different.
- `docs/project/engine-test-map/test_cli.md:1176`, `## Added` table: the row of
  `CF::test_a_card_under_a_root_card_is_run_with_that_root_as_its_story` names
  `CF::test_a_story_is_refused_before_a_third_card_or_the_clock_is_read` and says it pins that a story-level card run
  is refused before a third card or the clock is read. Changed in the same commit as the test, or
  `tests/architecture/test_map_rows_name_real_tests.py` fails.

## 7. Error paths not to break

- A card that does not exist, a parentless card, a closed card, a missing parent: same type, text and reads as today.
- A claimed subtask: still `ClaimedError` with the clock read once; now after three board reads.
- A subtask whose branch does not fit the base: still refused by `refuse_misfit`, clock unread.
- Every refusal: no journal entry, no board write, no clock read (except `ClaimedError`, as today).

## 8. Out of scope

Explicitly not this card:

- `unlit check`, its service, use case, command and acceptance test: cards 05.2.2.1-05.2.2.3 (M05.2 §4, §7:L253-257).
- `README.md` and any usage doc: card 05.2.3.1 (M05.2 §7:L268).
- A resumed card run judged by the depth rule (M05.2 §9:L304, open question 2).
- Any change to `run`'s help, flags, the envelope, exit codes, events, the store, role files, `unlit.toml`,
  `runs/contract/`, the controller or `unlit/cli/` (M05.2 §5, §9:L307).
- The rules left by M05.2 §2:L33-37 (a blocker outside a story, short-id uniqueness, judgement rules, checks at
  `add`/`block` time); the `setup-milestone` skill and `docs/roadmap.html` (M05.2 §8, §9:L308).
- Any edit to the logic helpers named reusable (`assert_card_shape`, `misplaced_cards`, …): no text they give changes.
- Any recording or file under `tests/scenario/`.

## 9. Gates

`uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green with this card alone. The only two
existing tests that turn are the two named in M05.2 §3.4:L110-116; any other red test is a stop.
