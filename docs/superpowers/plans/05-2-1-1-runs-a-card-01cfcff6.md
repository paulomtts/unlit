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

---

# 05.2.1.1 runs: a card run refuses a card that is not a subtask Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `unlit run --card <id>` (and `--detach`) refuses a story and a card below a subtask with `CardShapeError`, before the claim check, leaving nothing written and the clock unread.

**Architecture:** One change in `CardPreflightService.preflight`: after the parent is read, a story (parent has no parent) is refused without a third read; otherwise the parent's parent is read with `show` and a card whose parent's parent has a parent is refused. The controller already maps a `ValueError` to `RunRefused(str(error), type(error).__name__)`, so the CLI envelope follows with no change outside `runs/application/services/` and two docstrings.

**Tech Stack:** Python 3, pytest, ruff, xarch; `uv run` for every command.

**Spec:** `docs/superpowers/specs/05-2-1-1-runs-a-card-01cfcff6.md` (prepended above, verbatim). Parent spec: `docs/superpowers/specs/2026-12-08-phase-05-card-rules-design.md`.

## Global Constraints

- Gates, all green with this card alone: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- No `#` comments in `unlit/` or `tests/` (tool directives `# noqa`, `# type: ignore`, `# pragma:` stay).
- Docstrings state the contract only: no history, implementation or comparison with `am`.
- Nothing under `tests/scenario/` is edited. The pinned `am` checkout is read, never edited.
- Never loosen the profile, a guard, a gate or an existing test. The only two existing tests that turn are
  `test_a_card_under_a_root_card_is_run_with_that_root_as_its_story` (replaced) and
  `test_a_card_run_returns_the_run_it_would_record_and_writes_nothing` (board calls and call directories grow to three,
  every other part of its assertion unchanged). Any other red test is a stop: report it, do not edit it.
- The two refusal texts, exactly, each one line (em dash `—`, backticks included):
  - `card shape: card "<title>" (<id>) is a story of milestone "<parent title>" (<parent id>), not a subtask — `run --card` drives a subtask of a story; run it with `unlit run --story`, or give the card a story for a parent`
  - `card shape: card "<title>" (<id>) sits under subtask "<parent title>" (<parent id>) — `run --card` drives a subtask of a story; move the card under a story and run again`
- `<parent title>`/`<parent id>` are the card's **own** parent in both texts; the word stays `subtask` at any depth.
- No status is read for the rule; whether the card has children is not read.
- `ClosedCardError` keeps refusing `merged`, `canceled` **and** `archived` (the code wins over M05.2 §3.3).
- Nothing under `runs/contract/`, the controller or `unlit/cli/` changes. No change to `card_run_service.py` or
  `detach_run_service.py`. No edit to `assert_card_shape`, `misplaced_cards` or any other logic helper.
- Never run `git commit` with `--no-verify`; never use `pkill`/`killall`; bound long commands with `timeout`.
- Never start an `unlit` run, board or engine command against the real data folder. Acceptance tests run on a temporary
  data folder and are fine.
- Line length is 140 (`ruff.toml`).

## Review Focus

1. **A story with no subtask (a two-level board).** It is refused with the story text exactly like a story with
   children; the rule never reads children. Pinned by row `a story with no subtask` of
   `test_a_story_is_refused_before_a_third_card_or_the_clock_is_read` (Task 1).
2. **A story a person has closed.** `ClosedCardError` keeps winning over the shape refusal (refusal 3 before 5), with
   one `show`. Pinned by `test_a_closed_story_is_refused_as_closed_before_its_shape_is_judged` (Task 1).
3. **A subtask whose story and milestone are closed.** It still runs: no status above the card is read; the accepted
   run reads three cards. Pinned by `test_a_subtask_runs_whatever_status_its_story_and_milestone_show` (Task 1).
4. **A milestone whose parent id is the empty string, not `None`.** Its child is still a story (a falsy parent id is no
   parent). Pinned by row `a story whose milestone's parent id is empty` of
   `test_a_story_is_refused_before_a_third_card_or_the_clock_is_read` (Task 1).
5. **A live claim on a card below a subtask.** The shape refusal wins over `ClaimedError` and the clock stays unread,
   as for a story. Pinned by row `a card below a subtask` of `test_a_misplaced_card_is_refused_before_a_claim_is_asked`
   (Task 1).

---

## File Structure

- Modify `unlit/modules/runs/application/services/card_preflight_service.py`: the two refusals and the third `show`
  inside `preflight`, and its docstring.
- Modify `unlit/modules/runs/domain/errors.py:40-42`: `CardShapeError`'s docstring.
- Modify `tests/modules/runs/application/services/test_card_preflight_service.py`: new tests, one replaced test, one
  turned assertion.
- Modify `tests/modules/runs/application/test_run.py`: two `RUN` rows, a given-helper, two ids in
  `REFUSED_BEFORE_THE_HAND_OFF`.
- Modify `tests/modules/runs/application/services/test_detach_run_service.py`: one row.
- Modify `tests/acceptance/test_engine_commands.py`: one acceptance test.
- Modify `docs/project/engine-test-map/test_cli.md:1176`: the replaced test's row.
- Modify `docs/project/engine-deviations.md`: a new last section (Task 2, after the code commit, since it names it).

No new file in `unlit/` or `tests/`, so `xarch where` has nothing new to place; run `uv run xarch where
unlit/modules/runs/application/services/card_preflight_service.py` once to confirm the part before editing.

---

### Task 1: The card preflight refuses a story and a card below a subtask

**Files:**
- Modify: `unlit/modules/runs/application/services/card_preflight_service.py` (imports at line 13, `preflight`'s
  docstring and body after `parent = self._board.show(...)`)
- Modify: `unlit/modules/runs/domain/errors.py:40-42`
- Modify: `docs/project/engine-test-map/test_cli.md:1176`
- Test: `tests/modules/runs/application/services/test_card_preflight_service.py`
- Test: `tests/modules/runs/application/test_run.py`
- Test: `tests/modules/runs/application/services/test_detach_run_service.py`
- Test: `tests/acceptance/test_engine_commands.py`

**Interfaces:**
- Consumes: `RunsBoard.show(card_id: str, *, repo_dir: Path | None) -> Card` (`Card` has `id: str`, `title: str`,
  `parent_id: str | None`); `CardShapeError(ValueError)` from `unlit.modules.runs.domain.errors`, built with one
  message, `str(error)` exactly that message.
- Produces: `CardPreflightService.preflight(...)` keeps its signature and its `CardPreflight` answer; it now raises
  `CardShapeError` for a story and for a card below a subtask, and an accepted run makes three `show` calls with
  `repo_dir=root`.

- [ ] **Step 1: Read before touching**

Read `CLAUDE.md`, `AGENTS.md`, the spec above, and the four test files named in this task in full. Run:

```bash
uv run xarch where unlit/modules/runs/application/services/card_preflight_service.py
uv run xarch where tests/modules/runs/application/services/test_card_preflight_service.py
```

Expected: the service is in the `runs` application services part; the test is integration tier.

- [ ] **Step 2: Write the failing service tests**

In `tests/modules/runs/application/services/test_card_preflight_service.py`:

(a) Add `CardShapeError` to the errors import, keeping it alphabetical:

```python
from unlit.modules.runs.domain.errors import (
    BoardError,
    CardBranchError,
    CardShapeError,
    ClaimedError,
    ClosedCardError,
    ParentlessCardError,
)
```

`MILESTONE`, `MILESTONE_TITLE` and `seed_story` are already imported from `board_seeds`; keep them.

(b) Below `SUBTASK = a_plan_id(11)` add:

```python
DEEP = a_plan_id(111)
DEEPER = a_plan_id(1111)
```

(c) Below `forget_the_parent` add these helpers:

```python
def forget_the_milestone(rig: Rig) -> None:
    del rig.board.board.cards[MILESTONE]


def a_card_below(rig: Rig) -> str:
    return rig.board.board.add_card("Deep card", parent_id=SUBTASK, card_id=DEEP)


def a_card_two_below(rig: Rig) -> str:
    a_card_below(rig)
    return rig.board.board.add_card("Deeper card", parent_id=DEEP, card_id=DEEPER)


def a_story_with_no_subtask(rig: Rig) -> str:
    story, _chain = seed_story(rig.board.board, MILESTONE, 2, subtasks=0)
    return story


def a_milestone_with_an_empty_parent(rig: Rig) -> str:
    rig.board.board.cards[MILESTONE].parent_id = ""
    return STORY


def story_refusal(card_id: str, title: str) -> str:
    return (
        f'card shape: card "{title}" ({card_id}) is a story of milestone "{MILESTONE_TITLE}" ({MILESTONE}), not a subtask'
        " — `run --card` drives a subtask of a story; run it with `unlit run --story`, or give the card a story for a parent"
    )


def below_refusal(card_id: str, title: str, parent_id: str, parent_title: str) -> str:
    return (
        f'card shape: card "{title}" ({card_id}) sits under subtask "{parent_title}" ({parent_id})'
        " — `run --card` drives a subtask of a story; move the card under a story and run again"
    )
```

(d) In `test_a_card_run_returns_the_run_it_would_record_and_writes_nothing`, change only the last line of the expected
tuple from

```python
        "task", ([], [], 1), ["show", "show"], [ROOT, ROOT],
```

to

```python
        "task", ([], [], 1), ["show", "show", "show"], [ROOT, ROOT, ROOT],
```

Every other part of that assertion stays as it is.

(e) Delete `test_a_card_under_a_root_card_is_run_with_that_root_as_its_story` (lines 223-230) and put in its place:

```python
@pytest.mark.parametrize("arrange, title", [
    pytest.param(lambda rig: STORY, "Story 1", id="a story with a subtask"),
    pytest.param(a_story_with_no_subtask, "Story 2", id="a story with no subtask"),
    pytest.param(a_milestone_with_an_empty_parent, "Story 1", id="a story whose milestone's parent id is empty"),
])
def test_a_story_is_refused_before_a_third_card_or_the_clock_is_read(arrange, title):
    rig = a_rig()
    card_id = arrange(rig)

    with pytest.raises(CardShapeError) as raised:
        rig.run(card_id)

    assert (str(raised.value), rig.behind(), rig.shown()) == (
        story_refusal(card_id, title), ([], [], 0), ["show", "show"],
    )


@pytest.mark.parametrize("arrange, title, parent_id, parent_title", [
    pytest.param(a_card_below, "Deep card", SUBTASK, "Story 1 subtask 1", id="a card one level below a subtask"),
    pytest.param(a_card_two_below, "Deeper card", DEEP, "Deep card",
                 id="a card two levels below a subtask names its own parent"),
])
def test_a_card_below_a_subtask_is_refused_leaving_nothing_written(arrange, title, parent_id, parent_title):
    rig = a_rig()
    card_id = arrange(rig)

    with pytest.raises(CardShapeError) as raised:
        rig.run(card_id)

    assert (str(raised.value), rig.behind(), rig.shown()) == (
        below_refusal(card_id, title, parent_id, parent_title), ([], [], 0), ["show", "show", "show"],
    )


def test_a_parents_parent_the_board_does_not_show_is_a_board_error():
    rig = a_rig()
    forget_the_milestone(rig)

    with pytest.raises(BoardError) as raised:
        rig.run()

    assert (raised.value.message, rig.behind(), rig.shown()) == (
        f"no card, issue, or document with id {MILESTONE}", ([], [], 0), ["show", "show", "show"],
    )


@pytest.mark.parametrize("arrange", [
    pytest.param(lambda rig: STORY, id="a story"),
    pytest.param(a_card_below, id="a card below a subtask"),
])
def test_a_misplaced_card_is_refused_before_a_claim_is_asked(arrange):
    rig = a_rig()
    card_id = arrange(rig)
    rig.records.claims = (a_holder(f"card:{card_id}"),)

    with pytest.raises(CardShapeError):
        rig.run(card_id)

    assert rig.behind() == ([], [], 0)


def test_a_closed_story_is_refused_as_closed_before_its_shape_is_judged():
    rig = a_rig()
    rig.board.board.cards[STORY].status = "merged"

    with pytest.raises(ClosedCardError) as raised:
        rig.run(STORY)

    assert (str(raised.value), rig.behind(), rig.shown()) == (
        f"card {STORY} is merged, so `run --card` does not run it; set its status to todo to run it again",
        ([], [], 0), ["show"],
    )


def test_a_subtask_runs_whatever_status_its_story_and_milestone_show():
    rig = a_rig()
    rig.board.board.cards[STORY].status = "merged"
    rig.board.board.cards[MILESTONE].status = "archived"

    pre = rig.run()

    assert (pre.card.id, pre.parent.id, rig.shown()) == (SUBTASK, STORY, ["show", "show", "show"])
```

- [ ] **Step 3: Run the service tests to verify they fail for the right reason**

Run: `timeout 300 uv run pytest tests/modules/runs/application/services/test_card_preflight_service.py -q`

Expected FAILs, and only these:
- `test_a_card_run_returns_the_run_it_would_record_and_writes_nothing`: `['show', 'show']` where three are pinned.
- every row of `test_a_story_is_refused_before_a_third_card_or_the_clock_is_read`: `DID NOT RAISE CardShapeError`.
- both rows of `test_a_card_below_a_subtask_is_refused_leaving_nothing_written`: `DID NOT RAISE`.
- `test_a_parents_parent_the_board_does_not_show_is_a_board_error`: `DID NOT RAISE BoardError`.
- both rows of `test_a_misplaced_card_is_refused_before_a_claim_is_asked`: `ClaimedError` raised instead.
- `test_a_subtask_runs_whatever_status_its_story_and_milestone_show`: two `show` where three are pinned.

`test_a_closed_story_is_refused_as_closed_before_its_shape_is_judged` PASSES already: it pins that refusal 3 keeps its
place ahead of the new ones, and must stay green through Step 8. Every other test in the file passes. A failure for any
other reason (an import error, a fake that refuses `add_card`) is fixed in the test before going on.

- [ ] **Step 4: Write the failing use-case row tests**

In `tests/modules/runs/application/test_run.py`:

(a) Below `S1 = a_plan_id(511)` add:

```python
DEEP = a_plan_id(111)
```

(b) Below `def a_claimed_card() -> Rig:` (after its `return rig`) add:

```python
def a_card_below_a_subtask() -> Rig:
    rig = a_rig()
    rig.board.board.add_card("Deep card", parent_id=A1, card_id=DEEP)
    return rig
```

(c) Below the `PARENTLESS = (...)` constant add:

```python
STORY_CARD = (
    f'card shape: card "Story 1" ({A}) is a story of milestone "{MILESTONE_TITLE}" ({MILESTONE}), not a subtask'
    " — `run --card` drives a subtask of a story; run it with `unlit run --story`, or give the card a story for a parent"
)
BELOW_A_SUBTASK = (
    f'card shape: card "Deep card" ({DEEP}) sits under subtask "Story 1 subtask 1" ({A1})'
    " — `run --card` drives a subtask of a story; move the card under a story and run again"
)
```

(d) In `RUN`, right after the row `id="a card with no parent"`, add:

```python
    pytest.param(a_rig, start(RunCard(A, PREFIX)), RunRefused(STORY_CARD, "CardShapeError"), id="a card run of a story"),
    pytest.param(a_card_below_a_subtask, start(RunCard(DEEP, PREFIX)), RunRefused(BELOW_A_SUBTASK, "CardShapeError"),
                 id="a card run of a card below a subtask"),
```

(e) In `REFUSED_BEFORE_THE_HAND_OFF`, after `"a card with no parent",` add:

```python
    "a card run of a story",
    "a card run of a card below a subtask",
```

The row `a misshapen story` is a story run; leave it as it is.

In `tests/modules/runs/application/services/test_detach_run_service.py`:

(f) Add `CardShapeError` to the errors import, alphabetical:

```python
from unlit.modules.runs.domain.errors import (
    CardShapeError,
    CensusOrderError,
    ClaimedError,
    DetachRefusedError,
    MilestoneNotFoundError,
    ParentlessCardError,
    StoryBlockedError,
    StoryNotFoundError,
)
```

(g) In the parametrize list of `test_a_card_preflight_refusal_opens_and_detaches_nothing` add a third row (`A` and
`a_rig` are already imported from `story_rig`):

```python
@pytest.mark.parametrize("make, card_id, error", [
    pytest.param(a_rig, MILESTONE, ParentlessCardError, id="parentless"),
    pytest.param(a_claimed_card, A1, ClaimedError, id="claimed"),
    pytest.param(a_rig, A, CardShapeError, id="a story"),
])
```

- [ ] **Step 5: Run them to verify they fail for the right reason**

Run:

```bash
timeout 300 uv run pytest tests/modules/runs/application/test_run.py tests/modules/runs/application/services/test_detach_run_service.py -q
```

Expected FAIL:
- `test_run[a card run of a story]` and `test_run[a card run of a card below a subtask]`: a `RunReported(...)` answer
  where `RunRefused(..., 'CardShapeError')` is pinned.
- the same two ids of `test_a_refusal_is_the_same_with_or_without_detach`: a `RunDetached(...)` answer.
- `test_a_card_preflight_refusal_opens_and_detaches_nothing[a story]`: `DID NOT RAISE CardShapeError`.

Every other test in the two files passes.

- [ ] **Step 6: Write the failing acceptance test**

In `tests/acceptance/test_engine_commands.py`, right after
`test_a_milestone_dry_run_refuses_unchained_subtasks_and_creates_nothing`, add:

```python
def test_a_card_run_of_a_story_is_refused_and_creates_nothing(app: App, repo: Path) -> None:
    ids = seeded(app)
    before = tree(app.settings.data_dir)

    code, envelope = invoke(app, "run", "--card", ids["Story 1"], "--branch-prefix", "m5", "--base-branch", "main",
                            "--isolation", "none", "--verify", "git rev-parse --verify HEAD", "--repo-dir", str(repo))

    assert (code, envelope["ok"], envelope["error"]["type"], envelope["error"]["message"]) == (
        3, False, "CardShapeError",
        f'card shape: card "Story 1" ({ids["Story 1"]}) is a story of milestone "Milestone 5" ({ids["Milestone 5"]}),'
        " not a subtask — `run --card` drives a subtask of a story; run it with `unlit run --story`, or give the card a"
        " story for a parent",
    )
    assert ((app.settings.data_dir / "runs.db").exists(), tree(app.settings.data_dir)) == (False, before)
```

- [ ] **Step 7: Run it to verify it fails, without starting a real agent**

Before the code, this command really starts a card run of `Story 1` in the test's temporary repository, and the
harness would launch `claude`. Put a stand-in that fails at once ahead of the real one on `PATH`, so nothing reaches a
real agent:

```bash
RED_BIN=$(mktemp -d)
printf '#!/bin/sh\nexit 1\n' > "$RED_BIN/claude"
chmod +x "$RED_BIN/claude"
PATH="$RED_BIN:$PATH" timeout 300 uv run pytest tests/acceptance/test_engine_commands.py -q -k test_a_card_run_of_a_story_is_refused_and_creates_nothing
rm -rf "$RED_BIN"
```

Expected: FAIL — the exit code is not 3, or the envelope's type is not `CardShapeError` (the run was started and
failed), or `timeout` ended it (exit 124). Any of these is the right reason. Everything it wrote is under pytest's
`tmp_path`.

- [ ] **Step 8: Write the implementation**

In `unlit/modules/runs/application/services/card_preflight_service.py`:

(a) Change the errors import to:

```python
from unlit.modules.runs.domain.errors import CardShapeError, ClaimedError, ClosedCardError, ParentlessCardError
```

(b) Replace the first paragraph of `preflight`'s docstring (the one starting `In this order,`) and the opening words
of the second paragraph so the docstring reads, from its first line to the end:

```python
        """What stage 1 of a run of the card `card_id` read and decided, in the repository at `root`, an absolute path.

        In this order, an earlier refusal winning and each leaving nothing written and the clock unread: `ValueError`
        for a relative `root`, the board not asked; `BoardError` for a card the board does not show;
        `ParentlessCardError` for a card with no parent card, the parent not read; `ClosedCardError` for a card the board
        shows `merged`, `canceled` or `archived` (a `done` card runs again), the parent not read; `BoardError` for a
        parent the board does not show; `CardShapeError` for a story, a card whose parent has no parent card, the
        parent's parent not read; `BoardError` for a parent's parent the board does not show; `CardShapeError` for a card
        below a subtask, one whose parent's parent has a parent card; then `ClaimedError`, the clock read once, when any
        run's live lease claims the card; then what `CardBranchService.refuse_misfit` raises for the card's task branch
        and `base_branch`. The shape is judged on parent links alone: no card's status and no child of the card is read
        for it.

        A run it does not refuse reads the board three times, each in `root`: the card, its parent and its parent's
        parent. It then reads the clock once for the run's id, minted from the card's id, and answers the card's task
        branch `<branch_prefix>/task-<stem>`, its worktree under `root`, the claim `card:<card_id>`, and three `started`
        records: the run (`workflow` `task`, no milestone, its config the given suite, opt-out, launcher (`direct`
        when `None`), warning, harness timeouts and limit wait, every other knob its default), the parent's story row at level 0
        whose tip is the card's branch, and the card's subtask row on that branch, from `base_branch`, in that worktree.
        """
```

(c) In the body, right after

```python
        parent = self._board.show(card.parent_id, repo_dir=root)
```

insert:

```python
        if not parent.parent_id:
            raise CardShapeError(
                f'card shape: card "{card.title}" ({card.id}) is a story of milestone "{parent.title}" ({parent.id}), not a'
                " subtask — `run --card` drives a subtask of a story; run it with `unlit run --story`, or give the card a"
                " story for a parent"
            )
        grandparent = self._board.show(parent.parent_id, repo_dir=root)
        if grandparent.parent_id:
            raise CardShapeError(
                f'card shape: card "{card.title}" ({card.id}) sits under subtask "{parent.title}" ({parent.id})'
                " — `run --card` drives a subtask of a story; move the card under a story and run again"
            )
```

The rest of the body (`branch = task_branch(...)` onwards) is unchanged.

In `unlit/modules/runs/domain/errors.py`, replace the `CardShapeError` docstring (lines 41-42) with:

```python
class CardShapeError(ValueError):
    """A milestone whose cards have a shape a run would plan wrongly: a story's subtasks are not one chain, or work sits
    at the wrong depth; or a card run asked for a card that is not a subtask: a story, or a card below a subtask. The
    message is the caller's and names every problem; `str(error)` is exactly that message."""
```

- [ ] **Step 9: Point the test map at the replacing test**

In `docs/project/engine-test-map/test_cli.md`, line 1176, replace

```
| `CF::test_a_card_under_a_root_card_is_run_with_that_root_as_its_story` | a story-level card run keys its story row by the root card |
```

with

```
| `CF::test_a_story_is_refused_before_a_third_card_or_the_clock_is_read` | a story-level card run is refused before a third card or the clock is read |
```

Then confirm nothing else names the deleted test:

```bash
grep -rn "test_a_card_under_a_root_card_is_run_with_that_root_as_its_story" docs tests unlit | grep -v "^docs/superpowers"
```

Expected: no output.

- [ ] **Step 10: Run every test of this task to verify they pass**

```bash
timeout 600 uv run pytest -q tests/modules/runs/application/services/test_card_preflight_service.py tests/modules/runs/application/test_run.py tests/modules/runs/application/services/test_detach_run_service.py tests/acceptance/test_engine_commands.py tests/architecture/test_map_rows_name_real_tests.py
```

Expected: all PASS. If the acceptance test fails only on `runs.db` existing or on the data folder's tree, the store is
touched before the preflight; that contradicts the spec (section 5.4): stop and report it, do not loosen the assertion.

- [ ] **Step 11: Run the three gates**

```bash
timeout 900 uv run pytest -q
uv run ruff check
uv run xarch check --strict
```

Expected: all green. A red test other than the ones this task wrote or turned is a stop: report it.

- [ ] **Step 12: Commit**

```bash
git add unlit/modules/runs/application/services/card_preflight_service.py unlit/modules/runs/domain/errors.py \
  tests/modules/runs/application/services/test_card_preflight_service.py tests/modules/runs/application/test_run.py \
  tests/modules/runs/application/services/test_detach_run_service.py tests/acceptance/test_engine_commands.py \
  docs/project/engine-test-map/test_cli.md
git commit -m "runs: a card run refuses a card that is not a subtask

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 2: Record the deviation and check the replay

**Files:**
- Modify: `docs/project/engine-deviations.md` (append after the last section, `## A card a person has closed is
  neither run nor resumed`)

**Interfaces:**
- Consumes: the short hash of Task 1's commit.
- Produces: nothing code reads.

- [ ] **Step 1: Read the file's style**

Read three sections of `docs/project/engine-deviations.md`: `## A misshapen milestone is refused before anything
starts`, `## A card run is refused on a branch that does not fit its base`, and `## A card a person has closed is neither run nor resumed`.

- [ ] **Step 2: Get the code commit's short hash**

```bash
git log -1 --format=%h -- unlit/modules/runs/application/services/card_preflight_service.py
```

Use the printed hash as `<hash>` below.

- [ ] **Step 3: Append the section**

Append to the end of `docs/project/engine-deviations.md` (one blank line before the heading, file ends with a newline):

```markdown
## A card run refuses a card that is not a subtask

- **`am`.** `run --card` drives any card that has a parent: a story (a card under a root card) is run as a subtask
  with the root card as its story, and a card below a subtask, at any depth, is run with its own parent as its story.
- **`unlit`.** `run --card` and its `--detach` form refuse both with `CardShapeError`, nothing written and the clock
  unread, before the claim is checked. A story is refused after two board reads, its parent's parent not read; a card
  below a subtask after three, its text naming the card's own parent; a parent's parent the board does not show is the
  board's `BoardError`. No card's status and no child is read for the rule, so a story with no children is refused
  too. The CLI prints the `CardShapeError` envelope and exits 3.
- **Differs from.** No `am` test and no recording: no recorded `--card` command names a story or a card below a
  subtask. The pins are
  `tests/modules/runs/application/services/test_card_preflight_service.py::test_a_story_is_refused_before_a_third_card_or_the_clock_is_read`,
  `tests/modules/runs/application/services/test_card_preflight_service.py::test_a_card_below_a_subtask_is_refused_leaving_nothing_written`,
  `tests/modules/runs/application/services/test_card_preflight_service.py::test_a_parents_parent_the_board_does_not_show_is_a_board_error`,
  `tests/modules/runs/application/services/test_card_preflight_service.py::test_a_misplaced_card_is_refused_before_a_claim_is_asked`,
  the rows `a card run of a story` and `a card run of a card below a subtask` of
  `tests/modules/runs/application/test_run.py::test_run`, the row `a story` of
  `tests/modules/runs/application/services/test_detach_run_service.py::test_a_card_preflight_refusal_opens_and_detaches_nothing`,
  and `tests/acceptance/test_engine_commands.py::test_a_card_run_of_a_story_is_refused_and_creates_nothing`.
- **Commit.** `<hash>`.
- **Milestone 5.** The replay need expect nothing.
```

Replace `<hash>` with the hash from Step 2. Match the line wrapping of the neighbouring sections (they wrap at about
120 characters; the long test paths stay on one line each, as in the sections above).

- [ ] **Step 4: Run the replay outside the gates**

```bash
timeout 900 uv run pytest tests/scenario/test_replay_runs.py -q -k "one_card_run or wiring_card_run or contract_status or contract_runs or multi_claimed_card_refused or board_claim_refused"
```

Expected: all selected tests pass. Keep the summary line pytest prints (for example `N passed, M deselected in …`)
for the report. If any replay differs, stop and say so with its output: the spec expects none. Nothing under
`tests/scenario/` is edited.

- [ ] **Step 5: Run the three gates**

```bash
timeout 900 uv run pytest -q
uv run ruff check
uv run xarch check --strict
```

Expected: all green.

- [ ] **Step 6: Commit**

```bash
git add docs/project/engine-deviations.md
git commit -m "docs: record that a card run refuses a card that is not a subtask

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

Report: the two commits, the gates' results, and the replay's printed summary line.

---

## Self-review against the spec

- §1 (story refused, card below a subtask refused at any depth, no status/children read): Task 1 Steps 2, 8; Review
  Focus 1, 3.
- §2 (texts exact, own parent, `str(error)`): Task 1 Steps 2(c), 4(c), 6, 8(c); two-level row names `DEEP`.
- §3 (only in `preflight`; order 1-8; nothing written, clock unread; three reads each `repo_dir=root`; controller,
  contract, CLI unchanged; dry-run and resume untouched): Task 1 Step 8; order pinned by Steps 2(e) tests and
  `test_a_closed_story_is_refused_as_closed_before_its_shape_is_judged`; call dirs by Step 2(d).
- §4 (docstrings): Task 1 Step 8(b) and the `errors.py` edit; `archived` kept.
- §5.1 items 1-5: Step 2(e) and 2(d); `MILESTONE_TITLE` stays imported (used by `story_refusal`).
- §5.2: Step 4(a)-(e). §5.3: Step 4(f)-(g). §5.4: Step 6. §5.5: no `test_errors.py` row. §5.6: Task 2 Step 4.
- §6: Task 2 Step 3 (deviation, last, hash after the code commit); Task 1 Step 9 (test map in the same commit).
- §7: existing refusal tests kept unchanged; Step 11 runs them all.
- §8: no file outside the lists above is touched.
- §9: Task 1 Step 11 and Task 2 Step 5.
<!-- task-pipeline: validated -->
