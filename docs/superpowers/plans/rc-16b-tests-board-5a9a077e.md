# RC.16b tests(board): block_card, add_card, open_issue run the real code

Card `5a9a077e`, a subtask of story SC "Board onto real code" (milestone M09 "Real-code tests"). The plan is Story C,
Task 16, cut by files into RC.16a (`534ce939`, landed as `81fadd0d`) and RC.16b (this card), with "The migration
recipe" applied whole. RC.14 (`277430a2`) wrote the rig `tests/modules/board/application/wired.py`; RC.15
(`8e2584e8`) and RC.16a gave it every keyword this card's files use.

Parent design: `docs/superpowers/specs/2026-12-09-real-code-tests-design.md` on the branch `docs/real-code-tests-spec`
(commit `f649c345`), called "the design" below. The plan is `docs/superpowers/plans/2026-12-09-real-code-tests.md` on
the same branch, called "the plan".

## 1. Goal

These three files in `tests/modules/board/application/` drive their use case through the real `BoardController` that
`bootstrap/` builds, over `wired(...)`, with real SQLite and real disk in the sandbox and only the edges fake:

`test_block_card.py` (27 collected ids), `test_add_card.py` (31), `test_open_issue.py` (29): 406 lines, 87 ids.

Every test keeps its path, its function name and its ids. No id is expected to go. `wired.py` does not change.

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| Tests run real code and fake only the edges (the ten of 4.1 plus `Mock(spec=Reexec)`); disk and SQLite are real in the sandbox; no fake is added for own code, disk or SQLite. | design 3.1 (l. 53-91), 4.1-4.4 (l. 215-299) |
| `wired(**given)` / `controller(**given)` write the state through the real controllers and `App.ports`; every root and every path of a row is under `SANDBOX`. | design 5.2-5.3 (l. 341-402); plan Story C "Interfaces" (l. 546-569) |
| A test keeps its path, its name and its row ids; an id that goes is named under `Dropped:` as `<id>: fake-only` or `<id>: moved to <test id>`. | design 7 (l. 457-475); plan recipe step 6 (l. 96 ff.) |
| An assertion on what an own-code fake recorded becomes an assertion on the `Result` or on a real read. | design 7; plan recipe step 5; plan Story C l. 570 |
| Each file is seen failing with its expected outcome flipped, one row per `Result` variant. | plan recipe step 4; plan Review Focus 2 (l. 38 ff.) |
| A fake or helper with no user left is deleted with its port test and its `LEGACY_BOARD` entry. | plan recipe step 7 |
| Any test over 1 s in `--durations=10` is fixed or named in the report. | design 8 (l. 476-494); plan recipe step 8 |
| No `#` comments; docstrings state the contract only; no wall clock; profile, guards, gates, existing tests not loosened. | plan Global Constraints (l. 20-37); `CLAUDE.md` |
| Test code imports only from `tests/modules/board/` and `tests/fakes/` (and `bootstrap/`). | `uv run xarch where tests/modules/board/application/test_add_card.py` |

## 3. What exists now (verified in this checkout)

- All three files import `controller` (and `test_open_issue.py` also `wired`) from `helpers.py`, the fake rig.
- All three define `HERE = Path("/r/home")`; `test_add_card.py` and `test_open_issue.py` also `ELSEWHERE =
  Path("/elsewhere")`; `test_block_card.py` writes `Path("/elsewhere")` inline.
- Rows with `"current": None`: `test_block_card.py:80` (the `Outside` row), `test_add_card.py:80` and `:82`,
  `test_open_issue.py:71`, `:73` and `:99` (six rows in all). Their `cwd` is `/elsewhere`.
- `wired.py` exports `ROOT = REPO / "home"`, `AWAY_ROOT`, `Wired(board, app)`, `wired`, `controller`, and accepts
  every keyword these files use: `cards`, `others` (`D1_DOC`, `I1_OPEN` of `builders.py`), `issues`, `edges`, `refs`,
  `documents`.
- Real store facts: `blocked_by.blocks_on_id` and `refs.dst_id` carry no foreign key, so the edge `(P1_ID, GHOST)`,
  the link ref `(C1_ID, GHOST)` and the explicit ref `(C2_ID, AN_ID)` (to a card not yet added) are stored as given.
- The one fake read: `test_open_issue.py` `test_a_refused_ref_writes_no_issue_and_no_reference` asserts on
  `wiring.refs.stored`, the fake ref repo's set.
- The explore trial (a scratch copy, with only the import, `HERE` and `current` edits of section 5) passed 86 of 87
  over the real app in 6.2 s, slowest test 0.09 s; the one failure was that fake read.
- No row of `docs/project/engine-test-map/` names any of the three files.
- `helpers.py` and every board fake keep users after this card (the files of Tasks 17-19).

## 4. Behavior: `wired.py`

Unchanged. No keyword is added.

## 5. Behavior: the three files

Common to all three:

- Import `controller` (and `wired`, `Wired` where used) and `ROOT` from `tests.modules.board.application.wired` in
  place of `helpers`. `HERE = Path("/r/home")` becomes `HERE = ROOT`. Every other name still comes from `builders`,
  which does not change.
- Every `"current": None` key is removed; a row that held only it becomes `{}`. The row keeps its `/elsewhere` `cwd`,
  which is outside both sandbox roots, so the real registry answers `Outside("/elsewhere")`.
- Every parametrized row keeps its `given` (minus `current`), its `when` and its `then`.

Per file:

| File | Ids | Keywords used | Change beyond the common ones |
|---|---|---|---|
| `test_block_card.py` | 27 | cards, others (`D1_DOC`), edges, refs | none; the refused-block and stored-block tests already read through `show` |
| `test_add_card.py` | 31 | cards, others (`D1_DOC`, `I1_OPEN`), edges (to `GHOST`), refs (explicit, to `AN_ID`), documents | none; the four standalone tests already read through the `Result` or `show` |
| `test_open_issue.py` | 29 | cards, issues, refs (link, to `GHOST`) | the read of section 5.1 |

### 5.1 `test_open_issue.py`: `test_a_refused_ref_writes_no_issue_and_no_reference`

The read of `wiring.refs.stored` becomes a real read of the stored refs through
`wiring.app.ports.board.refs.outgoing_in(project_id)` for both `HOME.id` and `AWAY.id`, merged into one mapping, the
same private helper `_stored_refs(wiring: Wired) -> dict[str, tuple[Reference, ...]]` that `test_add_ref.py` defines.
The expected value is `{C1_ID: (Reference(GHOST, None, None, "link"),)}`: only the given link ref, and nothing from
`AN_ID`, the issue a refused open would have created in `HOME`. The rest of the assertion (`list_issues` answers
`Filed(())`, `show` answers C1 with that one ref) stays.

The helper stays private to `test_open_issue.py`; it is not moved to `wired.py` (two users, each three lines; moving
it would change `wired.py`, which this card does not need).

## 6. Error paths

- A given the real stores refuse fails inside `wired(...)` with the store's error; it is not skipped. None is
  expected: the explore trial stored every given.
- An unknown keyword (`current` left behind) raises `TypeError` from `wired`, so a missed `"current": None` shows at
  once.
- Refusals each file covers over the real service: block -> `Outside`, `Missing`, `Foreign`, `Unknown`, `Unfit`,
  `Looped`; add -> `Missing` (including an empty parent id, and parent before blockers), `Foreign`, `Unknown`,
  `Unfit`, `Outside` (before a bad parent and a bad blocker); open_issue -> `Outside` (before a bad ref), `Missing`,
  `Nowhere` (refs before blocks, first missing ref named, a prefix is no id). Each refused-write test reads the real
  store after the refusal.

## 7. Tests that prove it

Every test is an integration test of `tests/modules/board/application/` (tier: integration; it drives the real
`BoardController` from `bootstrap/` over real SQLite in the sandbox, per design 5 and `AGENTS.md`). No unit test and
no new test function is added; the proof is the existing 87 ids passing over real code, each seen failing first.

1. The 87 ids pass over real code: `uv run pytest -q --durations=10 tests/modules/board/application/test_block_card.py
   tests/modules/board/application/test_add_card.py tests/modules/board/application/test_open_issue.py`.
2. Recipe step 4, by hand and not committed: flip one row per `Result` variant and read the failure, which must show
   the real outcome the id names; then restore it. Variants:
   - block_card: `Blocked`, `Outside`, `Missing`, `Foreign`, `Unknown`, `Unfit`, `Looped`, plus one id of
     `test_a_refused_block_writes_nothing` and `test_a_block_is_stored_and_does_not_stamp_the_card`;
   - add_card: `Added`, `Missing`, `Foreign`, `Unknown`, `Unfit`, `Outside`, plus each of the four standalone tests;
   - open_issue: `Opened`, `Outside`, `Missing`, `Nowhere`, plus each of the five standalone tests (for
     `test_a_refused_ref_writes_no_issue_and_no_reference`, expect `{}` from `_stored_refs`).
   A row that still passes flipped does not reach its path; its `given` is fixed (Review Focus 2).
3. Rows that prove the real store takes givens the fake took: "a child of a blocked parent is added blocked" (edge to
   `GHOST`), the explicit ref to `AN_ID` row of `test_add_card.py`, the `GHOST_STEM` document row, and
   `test_a_refused_ref_writes_no_issue_and_no_reference` (link ref to `GHOST`).
4. `uv run pytest -q tests/modules/board/application`: the files still on `helpers.py` and those already moved pass.
5. `uv run pytest -q tests/architecture`: the fakes guard and the map rows.

## 8. Checks (recipe steps 1, 7, 8, 9)

- Before: `uv run pytest --collect-only -q <the three files> > /tmp/before.txt`; after, the same into
  `/tmp/after.txt`, then `diff`. Expected: empty. Any line gone is listed under `Dropped:`.
- Step 7: `grep -rlw <Fake> tests` for `FakeCardRepo`, `FakeIssueRepo`, `FakeRefRepo`, `FakeDocumentRepo`,
  `FakeCurrentProject`, and `grep -rl "application.helpers" tests`: each still has users; nothing is deleted and
  `LEGACY_BOARD` stays.
- `--durations=10`: no test over 1 s, or it is named in the report.
- Gates: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`.
- Commit (by the executor): `tests(board): block_card, add_card, open_issue run the real code`, body `Dropped: none`
  (or the dropped ids) and the decisions of section 9, with the `Plan-Hash` trailer.

## 9. Decisions

- **D1.** `"current": None` is removed rather than reproduced: the real `CurrentProject` answers `Outside` for
  `/elsewhere`, as RC.15 and RC.16a did.
- **D2.** The fake set `refs.stored` is replaced by `refs.outgoing_in` over both projects, the read `test_add_ref.py`
  uses; it sees every stored ref whose source belongs to a registered project, which covers the would-be issue.
- **D3.** If `--collect-only` disagrees with the counts in section 1, the collected ids win.

## 10. Out of scope

- RC.16a's files and the board files of Tasks 17-19; `helpers.py`, the eleven board fakes, their port tests and
  `LEGACY_BOARD` (all still have users).
- `wired.py` (no keyword needed), `tests/modules/board/builders.py`, `tests/fakes/edges.py`,
  `tests/fakes/scripted_agent.py`, `tests/fakes/fake_board_port.py`.
- Any change in `unlit/`, unless a real-code test finds a bug (then fixed with a test and, if it deviates from `am`,
  written up in `docs/project/engine-deviations.md`). None is expected.
- `architecture/unlit/unlit.yaml`, `tests/architecture/test_rules.py`, `tests/scenario/`, `tests/soak/`,
  `tests/acceptance/`, `tests/cli/`, `docs/project/engine-test-map/` (no row names these files).

## 11. Size

One pass: import and `HERE` edits in three files, six `current` keys removed, one assertion rewritten with a three-line
helper. Each step fits well inside 30 minutes. If step 4 shows rows that need new givens, the executor fixes them; if
that grows past the card, it reports the split instead of dropping cases.

---

# RC.16b tests(board): block_card, add_card, open_issue run the real code — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Three board use-case test files drive the real `BoardController` over `wired(...)`, with real SQLite in the sandbox, every one of their 87 ids kept.

**Architecture:** No rig change: `tests/modules/board/application/wired.py` already accepts every keyword these files use. Each file swaps its `helpers` import for `wired`, sets `HERE = ROOT` and drops `"current": None`; `test_open_issue.py` also replaces its one read of a fake (`wiring.refs.stored`) with real reads through `wiring.app.ports.board.refs`.

**Tech Stack:** Python 3.13, pytest, SQLite (real, sandboxed), `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/rc-16b-tests-board-5a9a077e.md` (prepended above).

## Global Constraints

- No `#` comments in `unlit/` or `tests/`; tool directives (`# noqa`, `# type: ignore`, `# pragma:`) stay.
- Docstrings state the contract only (what a caller can rely on).
- A test keeps its path, its name and its row ids. An id that goes is named under `Dropped:` as `<id>: fake-only` or `<id>: moved to <test id>`.
- An assertion on what an own-code fake recorded becomes an assertion on the `Result` or on a real read.
- Tests run real code and fake only the edges; disk and SQLite are real in the sandbox; no fake is added for own code, disk or SQLite.
- Every root and every path of a row is under `SANDBOX` (`HERE = ROOT`); `Path("/elsewhere")` stays as the outside `cwd`.
- Test code imports only from `tests/modules/board/` and `tests/fakes/` (and `bootstrap/`).
- `wired.py`, `helpers.py`, `builders.py`, `conftest.py`, every fake, `LEGACY_BOARD` and everything under `unlit/` stay unchanged.
- Never loosen the profile, a guard, a gate or an existing test. No wall clock in a test.
- Line length limit (ruff): 140.
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` all green.
- Never use `pkill`, `killall` or `kill` with a pattern; stop a stuck test with `timeout`.

## Review Focus

1. **A refused open that writes the would-be issue's refs although the issue row is not stored**: `outgoing_in(project_id)` joins `refs.src_id` on `entities`, so a ref row from `AN_ID` with no entity row is invisible to `_stored_refs`. A reader expects "no reference" to mean none at all. Pinned in Step 4 by also asserting `wiring.app.ports.board.refs.outgoing(str(AN_ID)) == ()` (a read keyed on the source id, no join on `entities`).
2. **`cwd` outside every root after `"current": None` is removed**: `Path("/elsewhere")` must stay outside both sandbox roots so the real registry answers `Outside("/elsewhere")`, before any other check. Pinned by the six "outside" rows passing in Step 5 and by Step 7's flips showing `Outside(start='/elsewhere')` as the real value (5 in block_card, 10 in add_card, 15 in open_issue: each failing line prints it on both sides of the `!=` or names it once per row).
3. **A given the real store refuses** (an edge to `GHOST`, an explicit ref to the not-yet-added `AN_ID`, a link ref to `GHOST`): the fake took them; the real store must too, or the row fails inside `wired`. Pinned by the rows "a child of a blocked parent is added blocked", "the detail answers its references" (add_card), "an unknown id is never read as a stem" and `test_a_refused_ref_writes_no_issue_and_no_reference` passing in Step 5.
4. **A row that passes over real code without reaching its path** (the given no longer sets up what the id names): pinned by Step 7, every id of every file failing with `==` flipped and the real value named by the id.
5. **A `"current"` key left behind**: `wired` takes keyword-only arguments and raises `TypeError` on an unknown one, so a missed key fails its row at once. Pinned by Step 3's grep returning nothing and Step 5 passing.

## File Structure

- Modify: `tests/modules/board/application/test_block_card.py` — import swap, `HERE = ROOT`, one `"current": None` removed.
- Modify: `tests/modules/board/application/test_add_card.py` — import swap, `HERE = ROOT`, two `"current": None` removed.
- Modify: `tests/modules/board/application/test_open_issue.py` — import swap, `HERE = ROOT`, three `"current": None` removed, `_stored_refs` helper, the real reads in `test_a_refused_ref_writes_no_issue_and_no_reference`.
- Unchanged: `wired.py`, `helpers.py`, `builders.py`, `conftest.py`, every fake, `LEGACY_BOARD`, everything under `unlit/`.

---

### Task 1: Three board files on `wired.py`

One task: the three files are one mechanical migration and are committed once, with the message the spec gives (section 8).

**Files:**
- Modify: `tests/modules/board/application/test_block_card.py:7,43,80`
- Modify: `tests/modules/board/application/test_add_card.py:7,31,80,82`
- Modify: `tests/modules/board/application/test_open_issue.py:7,44,53,71,73,99,133-138`

**Interfaces:**
- Consumes (unchanged, from `tests/modules/board/application/wired.py`): `ROOT: Path` (`REPO / "home"`, the root of
  `builders.HOME`), `Wired(board: BoardController, app: App)`, `wired(**given) -> Wired`,
  `controller(**given) -> BoardController`. Keywords used: `cards`, `others`, `issues`, `edges`, `refs`, `documents`.
- Consumes (real, unchanged): `wiring.app.ports.board.refs.outgoing_in(project_id: str) -> Mapping[str, tuple[Reference, ...]]`
  (refs whose source entity belongs to the project, keyed by source id);
  `wiring.app.ports.board.refs.outgoing(entity_id: str) -> tuple[Reference, ...]` (refs whose `src_id` is the id, no
  join on the source's entity). An unknown destination reads as `Reference(<id>, None, None, <origin>)`.
- Produces: the private helper `_stored_refs(wiring: Wired) -> dict[str, tuple[Reference, ...]]` in
  `test_open_issue.py` only.

- [ ] **Step 1: Record the id baseline**

Run:
```bash
uv run pytest --collect-only -q tests/modules/board/application/test_{block_card,add_card,open_issue}.py > /tmp/before.txt; tail -1 /tmp/before.txt
```
Expected: `87 tests collected in ...`. If the count differs, the collected ids win (spec D3).

- [ ] **Step 2: Swap the imports and `HERE` in the three files**

In `tests/modules/board/application/test_block_card.py` and `tests/modules/board/application/test_add_card.py`,
replace
```python
from tests.modules.board.application.helpers import controller
```
with
```python
from tests.modules.board.application.wired import ROOT, controller
```

In `tests/modules/board/application/test_open_issue.py`, replace
```python
from tests.modules.board.application.helpers import controller, wired
```
with
```python
from tests.modules.board.application.wired import ROOT, Wired, controller, wired
```

In all three files replace
```python
HERE = Path("/r/home")
```
with
```python
HERE = ROOT
```
Keep `from pathlib import Path`: every file still uses `Path` (`ELSEWHERE = Path("/elsewhere")`, or `_block(..., cwd: Path = HERE)` and
`Path("/elsewhere")` in `test_block_card.py`).

- [ ] **Step 3: Remove every `"current": None`**

`test_block_card.py`, the row with id "outside every project, before any other check":
```python
    pytest.param({"cards": _home(C1), "current": None}, _block(UNKNOWN, UNKNOWN, Path("/elsewhere")), Outside("/elsewhere"),
```
becomes
```python
    pytest.param({"cards": _home(C1)}, _block(UNKNOWN, UNKNOWN, Path("/elsewhere")), Outside("/elsewhere"),
```

`test_add_card.py`, the rows "outside every project (brd test_cli.py:395)" and "outside wins over a bad parent and a bad blocker":
```python
    pytest.param({"current": None}, AddCard(ELSEWHERE, "X", None, None, ()), Outside("/elsewhere"),
```
becomes
```python
    pytest.param({}, AddCard(ELSEWHERE, "X", None, None, ()), Outside("/elsewhere"),
```
and
```python
    pytest.param({"current": None}, AddCard(ELSEWHERE, "X", None, "nope", (GHOST,)), Outside("/elsewhere"),
```
becomes
```python
    pytest.param({}, AddCard(ELSEWHERE, "X", None, "nope", (GHOST,)), Outside("/elsewhere"),
```

`test_open_issue.py`, the rows "outside every project", "outside wins over a bad id" and "outside wins over a bad ref":
```python
    pytest.param({"cards": ((HOME.id, C1),), "current": None}, OpenIssue(ELSEWHERE, "q", None, (C1_ID,)), Outside("/elsewhere"),
```
becomes
```python
    pytest.param({"cards": ((HOME.id, C1),)}, OpenIssue(ELSEWHERE, "q", None, (C1_ID,)), Outside("/elsewhere"),
```
```python
    pytest.param({"current": None}, OpenIssue(ELSEWHERE, "q", None, (GHOST,)), Outside("/elsewhere"),
```
becomes
```python
    pytest.param({}, OpenIssue(ELSEWHERE, "q", None, (GHOST,)), Outside("/elsewhere"),
```
```python
    pytest.param({"current": None}, OpenIssue(ELSEWHERE, "q", None, (), ("nope",)), Outside("/elsewhere"),
```
becomes
```python
    pytest.param({}, OpenIssue(ELSEWHERE, "q", None, (), ("nope",)), Outside("/elsewhere"),
```
The `id=` line under each row stays as it is.

Check none is left and nothing still imports `helpers`:
```bash
grep -n '"current"\|application.helpers' tests/modules/board/application/test_{block_card,add_card,open_issue}.py
```
Expected: no output.

- [ ] **Step 4: See the fake read fail, then replace it with real reads (RED, then GREEN)**

Run:
```bash
timeout 120 uv run pytest -q tests/modules/board/application/test_open_issue.py::test_a_refused_ref_writes_no_issue_and_no_reference 2>&1 | tail -3
```
Expected: FAIL with `AttributeError: 'Wired' object has no attribute 'refs'` (the real `Wired` has only `board` and `app`).

In `tests/modules/board/application/test_open_issue.py`, after the line
```python
TO_C1 = Reference(C1_ID, "card", "Work", "explicit")
```
add (two blank lines before and after, as ruff and the file's style want):
```python


def _stored_refs(wiring: Wired) -> dict[str, tuple[Reference, ...]]:
    refs = wiring.app.ports.board.refs
    return {**refs.outgoing_in(HOME.id), **refs.outgoing_in(AWAY.id)}
```

Replace the whole of `test_a_refused_ref_writes_no_issue_and_no_reference`:
```python
def test_a_refused_ref_writes_no_issue_and_no_reference():
    wiring = wired(cards=((HOME.id, C1),), refs=((C1_ID, GHOST, "link"),))
    wiring.board.open_issue(OpenIssue(HERE, "q", None, (C1_ID,), (C1_ID, "nope")))
    shown = wiring.board.show(ShowCard(HERE, C1_ID))
    assert (wiring.board.list_issues(ListIssues(HERE, None)), wiring.refs.stored, shown) == (
        Filed(()), {(C1_ID, GHOST, "link")}, Shown(a_shown_detail(C1, refs=(Reference(GHOST, None, None, "link"),))))
```
with
```python
def test_a_refused_ref_writes_no_issue_and_no_reference():
    wiring = wired(cards=((HOME.id, C1),), refs=((C1_ID, GHOST, "link"),))
    wiring.board.open_issue(OpenIssue(HERE, "q", None, (C1_ID,), (C1_ID, "nope")))
    shown = wiring.board.show(ShowCard(HERE, C1_ID))
    to_ghost = Reference(GHOST, None, None, "link")
    stored = (_stored_refs(wiring), wiring.app.ports.board.refs.outgoing(str(AN_ID)))
    assert (wiring.board.list_issues(ListIssues(HERE, None)), stored, shown) == (
        Filed(()), ({C1_ID: (to_ghost,)}, ()), Shown(a_shown_detail(C1, refs=(to_ghost,))))
```
`_stored_refs` sees every stored ref whose source is an entity of HOME or AWAY (spec D2); `outgoing(str(AN_ID))` sees
a ref from the would-be issue even if its entity row was not written (Review Focus 1). `AN_ID`, `AWAY`, `GHOST`,
`HOME`, `Reference` are already imported by the file.

Run:
```bash
timeout 120 uv run pytest -q tests/modules/board/application/test_open_issue.py::test_a_refused_ref_writes_no_issue_and_no_reference 2>&1 | tail -1
```
Expected: `1 passed`.

- [ ] **Step 5: The 87 ids pass over real code, ids unchanged, no slow test**

Run:
```bash
timeout 300 uv run pytest -q --durations=10 tests/modules/board/application/test_{block_card,add_card,open_issue}.py 2>&1 | tail -14
uv run pytest --collect-only -q tests/modules/board/application/test_{block_card,add_card,open_issue}.py > /tmp/after.txt
diff <(grep -v 'collected in' /tmp/before.txt) <(grep -v 'collected in' /tmp/after.txt)
```
Expected: `87 passed` (about 6 s; slowest about 0.1 s, none over 1 s) and an empty `diff`. A test over 1 s is fixed
or named in the commit body. A line gone from the diff is named under `Dropped:` in Step 9.

If a row fails inside `wired(...)` with a store error, the real store refuses a given the fake took: report it, do
not skip the row (spec section 6). None is expected.

- [ ] **Step 6: Ruff and the rest of the board application tests**

Run:
```bash
uv run ruff check tests/modules/board/application
timeout 300 uv run pytest -q tests/modules/board/application tests/architecture 2>&1 | tail -1
```
Expected: `All checks passed!` and all passed (about 1227 tests, under a minute).

- [ ] **Step 7: See every file fail with its outcome flipped (recipe step 4), then restore**

Stage the work so the flip can be undone from the index:
```bash
git add tests/modules/board/application/test_{block_card,add_card,open_issue}.py
```

Flip every top-level assertion of one file at a time (the last ` == ` of each `    assert` line becomes ` != `), run
it, read the failures, and restore it from the index:
```bash
cd tests/modules/board/application
for f in test_block_card test_add_card test_open_issue; do
  sed -i 's/^\(    assert .*\) == /\1 != /' $f.py
  timeout 120 uv run pytest -q --tb=line $f.py > /tmp/flip-$f.txt 2>&1; echo "$f: $(tail -1 /tmp/flip-$f.txt)"
  git checkout -- $f.py
done
cd -
git status --short
```
Expected: `test_block_card: 27 failed`, `test_add_card: 31 failed`, `test_open_issue: 29 failed` (every id fails, none
passes), and `git status` shows the three files staged (`M `) with no unstaged change.

Read `/tmp/flip-<file>.txt` for one row per `Result` variant and check the real value on the `!=` line is the one the
id names:
- block_card: `Blocked`, `Outside`, `Missing`, `Foreign`, `Unknown`, `Unfit`, `Looped`, plus one id of
  `test_a_refused_block_writes_nothing` and `test_a_block_is_stored_and_does_not_stamp_the_card`;
- add_card: `Added`, `Missing`, `Foreign`, `Unknown`, `Unfit`, `Outside`, plus each of the four standalone tests
  (`test_a_new_card_is_created_and_updated_at_the_same_moment`, `test_an_added_card_is_then_shown_in_its_project`,
  `test_a_new_child_is_listed_by_its_parent`, `test_an_added_card_keeps_its_blockers`) and one id of
  `test_a_refused_card_is_not_stored`;
- open_issue: `Opened`, `Outside`, `Missing`, `Nowhere`, plus each of the five standalone tests; for
  `test_a_refused_ref_writes_no_issue_and_no_reference` the real value shows `({'<C1_ID>': (Reference(id='<GHOST>',
  kind=None, title=None, origin='link'),)}, ())`.
Useful filter:
```bash
grep -o "Outside([^)]*)" /tmp/flip-test_*.txt | sort | uniq -c
```
Expected: only `Outside(start='/elsewhere')` (5 in block_card, 10 in add_card, 15 in open_issue).

A row whose real value is not the variant its id names does not reach its path: fix its given (not its `then`) and
repeat. If several rows need new givens, stop and report the split instead of dropping cases.

- [ ] **Step 8: Fakes still have users (recipe step 7), then the gates**

Run:
```bash
for fake in FakeCardRepo FakeIssueRepo FakeRefRepo FakeDocumentRepo FakeCurrentProject; do
  echo "$fake: $(grep -rlw $fake tests | grep -v '^tests/fakes/' | tr '\n' ' ')"; done
grep -rl "application.helpers" tests/modules/board | head -3
```
Expected: each fake line names `tests/modules/board/application/helpers.py` (and
`tests/architecture/test_fakes_are_edges.py`); the second command lists board files still on `helpers.py` (for
example `test_add_document.py`). Nothing is deleted; `LEGACY_BOARD` stays.

Then:
```bash
timeout 600 uv run pytest -q 2>&1 | tail -1
uv run ruff check
uv run xarch check --strict 2>&1 | tail -1
uv run xarch where tests/modules/board/application/test_add_card.py | grep -i tier
```
Expected: all pass (about 16000 tests, about 3.5 min), `All checks passed!`, `OK: no violations`; the tier line reads
`kind: test, integration tier`.

- [ ] **Step 9: Commit**

```bash
git add tests/modules/board/application/test_{block_card,add_card,open_issue}.py
git commit -F - <<'EOF'
tests(board): block_card, add_card, open_issue run the real code

The three files drive the real BoardController over wired(...); HERE
is the sandbox root ROOT, and "current": None is removed: the real
CurrentProject answers Outside for /elsewhere.

test_a_refused_ref_writes_no_issue_and_no_reference reads the stored
refs through App.ports.board.refs: outgoing_in over both projects,
merged (as test_add_ref.py does), and outgoing of the would-be issue's
id, which sees a ref even without the issue's entity row.

Dropped: none

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Plan-Hash: <the Plan-Hash of the commit that added this plan>
EOF
```
Use the `Plan-Hash` value from the trailer of the `docs: add spec and plan for RC.16b ...` commit
(`git log -1 --format=%B -- docs/superpowers/plans/rc-16b-tests-board-5a9a077e.md | grep Plan-Hash`).
Replace the `Co-Authored-By:` line with the attribution line your own harness gives for commits (the model that runs
this step), if it gives one. If Step 5 found a dropped id, replace `Dropped: none` with one `<id>: fake-only` or
`<id>: moved to <test id>` line per id. If a test was over 1 s in Step 5, name it in the body.

---

## Self-review against the spec

- §5 common edits (import from `wired`, `HERE = ROOT`, `"current": None` removed, a row of only it → `{}`, `/elsewhere`
  kept): Steps 2-3. Six rows: block_card 1, add_card 2, open_issue 3.
- §5.1 `_stored_refs` private to `test_open_issue.py`, expected `{C1_ID: (Reference(GHOST, None, None, "link"),)}`,
  `Filed(())` and the `show` kept: Step 4. Added beyond the spec, as a strengthening: `outgoing(str(AN_ID)) == ()`
  (Review Focus 1), since `outgoing_in` joins on the source's entity row.
- §4 / §10: `wired.py` and everything out of scope untouched (File Structure, Global Constraints).
- §6 error paths: store refusal not skipped, a left `current` raises `TypeError` (Step 3 grep, Step 5); refusals per
  file read in Step 7.
- §7.1: Step 5. §7.2 flips: Step 7. §7.3: Step 5 and Review Focus 3. §7.4-7.5: Step 6. §8: Steps 1, 5, 8, 9. §9 D1:
  Step 3; D2: Step 4; D3: Step 1.
- Verified before writing: these exact edits were applied in this worktree and then reverted: 87 passed in 6.4 s
  (slowest 0.11 s), ids identical, each file's ids all fail under the Step 7 flip (27, 31, 29) with
  `Outside(start='/elsewhere')` counts 5/10/15, `tests/modules/board/application` + `tests/architecture` 1227 passed,
  ruff and `xarch check --strict` clean, every fake still has `helpers.py` as a user.
<!-- task-pipeline: validated -->
