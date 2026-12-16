# RC.15 tests(board): nine use-case files run the real code

Card `370c79dd`, the second card of story SC "Board onto real code" (milestone M09 "Real-code tests"). The plan is
Story C, Task 15, with "The migration recipe" applied to nine files. RC.14 (`601c5afe`, commit `277430a2`) wrote the
rig `tests/modules/board/application/wired.py` and moved `test_list_tags.py` onto it.

Parent design: `docs/superpowers/specs/2026-12-09-real-code-tests-design.md` on the branch `docs/real-code-tests-spec`
(commit `f649c345`), called "the design" below. The plan is `docs/superpowers/plans/2026-12-09-real-code-tests.md` on
the same branch, called "the plan".

## 1. Goal

These nine files in `tests/modules/board/application/` drive their use case through the real `BoardController` that
`bootstrap/` builds, over `wired(...)`, with real SQLite and disk in the sandbox and only the edges fake:

`test_list_issues.py`, `test_remove_ref.py`, `test_remove_tags.py`, `test_add_tags.py`, `test_list_comments.py`,
`test_unblock_card.py`, `test_add_ref.py`, `test_show_tree.py`, `test_reopen_issue.py` (560 lines, 125 collected ids
today).

Every test keeps its path, its function name and its ids. No id is expected to go. `wired.py` gains the keywords these
files need, and nothing else.

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| `wired(**given)` / `controller(**given)` keep the table keyword names where the state means the same thing, and write the state through the real controllers and `App.ports`. A keyword a file needs is added to `wired.py` in the task that needs it. | design 5.3, l.398-401; plan "The migration recipe", step 3 |
| `Wired` holds `board` and `app`. Cards, blocking edges, issues, comments, documents, tags and refs are written through `app.ports.board`. Every root is under `SANDBOX`. | plan, Story C "Interfaces" |
| A test keeps its path, its name and its row ids. An id that goes is named under `Dropped:` as `<id>: fake-only` or `<id>: moved to <test id>`. | design 7, l.459-468; plan recipe step 6 |
| An assertion on what an own-code fake recorded becomes an assertion on the `Result` or on a real read (the board controller, or a port of `App.ports`). | design 7, l.461-463; plan recipe step 5 |
| Each row is seen failing with its expected outcome flipped, one row per `Result` variant. | plan recipe step 4; plan Review Focus 2 |
| A fake with no user left is deleted with its port test and its `LEGACY_BOARD` entry. | plan recipe step 7 |
| Disk and SQLite are real in the sandbox. No fake is added for `unlit`'s own code. | design 4.2-4.4, l.230-299 |
| Any test over 1 s in `--durations=10` is fixed or named in the report. | design 8, l.485-487; plan recipe step 8 |
| `wired.py` may not import `unlit.modules.projects`; projects are registered through `app.ports.projects.repo`. | RC.14 spec, D1 (code wins over the plan's "through `app.projects`") |

## 3. What exists now (verified in this checkout)

- `wired.py` (75 lines) takes `registered`, `cards`, `others` (kind `"document"` only, any other kind raises
  `ValueError`), `tags`, `now`, `ids`, `author`. It writes projects, cards, others, tags in that order. It exports
  `ROOT = REPO / "home"`, `AWAY_ROOT = REPO / "away"`, `HOME_RECORD`, `AWAY_RECORD`, `Wired`, `wired`, `controller`.
- `conftest.py` has the autouse `fresh_sandbox()` fixture.
- All nine files import `controller` (and four of them `wired`) from `helpers.py`. Five define
  `HERE = Path("/r/home")`; four import `ROOT` (= `/r/home`) from `builders`. Neither path is under `SANDBOX`.
- The real ports (`unlit/modules/board/application/ports/`):
  `IssueRepo.open(project_id, issue, blocks=(), refs=())`, `CommentRepo.add(comment)`,
  `CardRepo.block(card_id, blocker_id)`, `RefRepo.add(src, dst)` (an `explicit` row),
  `RefRepo.relink(src, dst_ids)` (replaces all `link` rows of `src`), `RefRepo.outgoing_in(project_id)`,
  `TagRepo.in_project(project_id)` (`EntityTag(entity_id, tag)` rows).
- Foreign keys are on. `cards.parent_id` references `cards(id)`; `board_comments.entity_id`, `refs.src_id`,
  `blocked_by.card_id` and `tags.entity_id` reference `entities(id)`. `refs.dst_id` and `blocked_by.blocks_on_id` have
  no foreign key, so a ref or an edge to `GHOST` (no entity) is storable. `refs` has the primary key
  `(src_id, dst_id, origin)`, so an `explicit` and a `link` row for one pair can both be stored.
- No row of `docs/project/engine-test-map/` names any of the nine files.
- `helpers.py` is still used by 18 other files after this card; every board fake keeps a user.

## 4. Behavior: `wired.py` after the card

### 4.1 New keywords

| Keyword | Shape | Written with |
|---|---|---|
| `issues` | `Iterable[tuple[str, Issue]]` (project id, issue) | `app.ports.board.issues.open(project_id, issue)` |
| `comments` | `Iterable[Comment]` | `app.ports.board.comments.add(comment)` |
| `edges` | `Iterable[tuple[str, str]]` (card id, blocker id) | `app.ports.board.cards.block(card_id, blocker_id)` |
| `refs` | `Iterable[tuple[str, str, str]]` (src, dst, origin) | `explicit`: `refs.add(src, dst)`. `link`: one `refs.relink(src, <every link dst of src, in the given order>)` per source |

### 4.2 `others` of kind `"issue"`

A row `(project_id, entity_id, "issue", title, status)` is written as
`issues.open(project_id, Issue(id=entity_id, title=title, body=None, status=status, close_reason=None,
created_at=OLD, updated_at=OLD))`. This serves `builders.I1_OPEN`, used by `test_show_tree.py`. A kind other than
`"document"` and `"issue"` still raises `ValueError` that names it. The docstring of `wired` names both kinds.

### 4.3 Cards are written parents first

`cards` are written so that a card's parent is stored before the card, whatever order the row gives; cards with no
parent among the given cards keep their given order. A card whose parent is never given is written last and the store
refuses it with its own foreign-key error (no silent skip). Reason: `test_show_tree`'s row "the whole board, roots
oldest first" gives `(K1, P1, C2, C1)` with the child first; the row's meaning ("whatever the order given") must stay,
so the given is not reordered.

### 4.4 Write order

projects, cards (parents first), others, issues, comments, edges, tags, refs. Entities exist before anything that
references them.

### 4.5 Unchanged

`now`, `ids`, `author`, `registered`, the exported names and `controller`. Keywords not listed here (`owners`,
`current`, `documents`, `sources`, `links`, `backups`, `roots`, `files`, `refusal`, `folders`) are still not accepted.

## 5. Behavior: the nine files

Common to all nine:

- Import `controller` (and `wired` where used) and `ROOT` (and `AWAY_ROOT` where needed) from
  `tests.modules.board.application.wired`. `HERE = Path("/r/home")` becomes `HERE = ROOT` (or is replaced by `ROOT`);
  the `ROOT` import moves off `builders`. Every other name still comes from `builders`, which does not change.
- Every `"current": None` key is removed; the row keeps its `Path("/elsewhere")` `cwd`, which is outside every sandbox
  root, so the real registry answers `Outside("/elsewhere")`. In `test_add_ref.py` the row `{"current": None}` becomes
  `{}`.
- The `then` of every parametrized row stays as it is.

Per file:

| File | Ids | Keywords used | Changes beyond the common ones |
|---|---|---|---|
| `test_list_issues.py` | 12 | issues, cards, edges, refs (explicit and link) | none |
| `test_remove_ref.py` | 13 | cards, others (document), refs | `test_a_refused_remove_of_a_foreign_source_keeps_its_row` reads the whole store (section 5.1): `{F1_ID: (Reference(C1_ID, "card", "A", "explicit"),)}` instead of `wiring.refs.stored` |
| `test_remove_tags.py` | 13 | others (document), cards, issues, tags | `test_a_refused_remove_leaves_the_tags_as_they_were` reads the whole store (section 5.1); `kept` keeps its rows: `{(D1_ID, "a"), (D1_ID, "b")}` and `{(DA_ID, "t")}` |
| `test_add_tags.py` | 20 | others (document), cards, issues, tags | `test_a_refused_add_leaves_the_tags_as_they_were` reads the whole store (section 5.1); `kept` keeps its values (`{(D1_ID, "one")}`, `{(DA_ID, "t")}`). The rows "a card" and "an unknown id" add `"others": (D1,)` to their given, because a tag on an entity that does not exist is refused by the real store. Ids stay. |
| `test_list_comments.py` | 10 | cards, issues, others (document), comments | none |
| `test_unblock_card.py` | 11 | cards, edges, refs | none; `test_a_refused_unblock_keeps_the_edge` already reads through `show` |
| `test_add_ref.py` | 24 | cards, others (document), issues, refs | `test_a_refused_add_leaves_the_references_as_they_were` reads the whole store (section 5.1): `{C1_ID: (Reference(C2_ID, "card", "B", "link"),)}` instead of `wiring.refs.stored`. Its row "outside every project" drops `current` |
| `test_show_tree.py` | 13 | cards (child before parent), edges, others (issue) | none |
| `test_reopen_issue.py` | 9 | issues, cards, refs, edges, now | none; the two standalone tests already read through `show` and `next_cards` |

(Id counts verified with `uv run pytest --collect-only -q`: 125 in all. Step 1 records the baseline.)

### 5.1 How each refused-write test reads after the card

The four tests that read a fake's `.stored` set read the whole store, as before, through the ports of
`App.ports.board`, a real read of SQLite after the call. A read of one entity (`tags.on(when.id)`,
`refs.outgoing(<source>)`) is not enough: it would miss a refused write that lands on another entity (for example
`test_add_ref[a foreign source ...]`, whose refused add would store `F1 -> C1`, never seen by `outgoing(C1_ID)`; or
`test_add_tags[a card]`, whose refused add would tag C1, never seen by `tags.on(D1_ID)`).

- Tags: `{(t.entity_id, t.tag) for project in (HOME.id, AWAY.id) for t in ports.tags.in_project(project)}` equals
  `kept`, the set the row already gives.
- Refs: `{**ports.refs.outgoing_in(HOME.id), **ports.refs.outgoing_in(AWAY.id)}` equals the expected mapping of source
  id to its `Reference` tuple (both `explicit` and `link` rows are in it).

Every entity of these rows belongs to HOME or AWAY, so the two projects cover the whole store. A small local helper in
the test file is allowed for the read; nothing is added to `wired.py` for it.

## 6. Error paths

- A given the real stores refuse (an entity of an unregistered project, a tag/comment/ref source/edge card with no
  entity, a card whose parent is never given) fails inside `wired(...)` with the store's own error. It is not skipped.
- An `others` kind other than `"document"` or `"issue"` raises `ValueError` naming the kind.
- An unknown keyword raises `TypeError`.

## 7. Tests that prove the card

All are in the **integration tier**: they drive a use case through the real controller as `bootstrap/` wires it
(`uv run xarch where` on each file: integration tier).

1. The nine files, every id green over `wired`. This proves that the new keywords write issues, comments, edges, refs
   (both origins) and issue-kind others in a form the real repositories and the real graph read back, and that
   parents-first ordering lets a child-first given load.
2. Recipe step 4, by hand and not committed: in each file flip one row per `Result` variant the file asserts and read
   the failure, which must show the real outcome the id names; then restore it. Variants per file:
   - list_issues: `Filed`, `Outside`, `Invalid`;
   - remove_ref: `Unreferenced`, `Outside`, `Nowhere`, `Alien`, plus the standalone test;
   - remove_tags: `Untagged`, `Outside`, `Nowhere`, `Untaggable`, `Alien`, `Malformed`, plus one `kept` row;
   - add_tags: `Tagged`, `Outside`, `Nowhere`, `Untaggable`, `Alien`, `Malformed`, plus one `kept` row;
   - list_comments: `Thread`, `Outside`, `Nowhere`, `Alien`;
   - unblock_card: `Unblocked`, `Outside`, `Missing`, `Foreign`, plus the standalone test;
   - add_ref: `Referenced`, `Outside`, `Nowhere`, `Alien`, `Reflexive`, plus one refused-add row;
   - show_tree: `Grown`, `Outside`, `Missing`, `Foreign`;
   - reopen_issue: `Reopened`, `Outside`, `Absent`, `Elsewhere`, plus both standalone tests.
   A row that still passes with its outcome flipped does not reach its path; its given is fixed (Review Focus 2).
3. The rows that prove the new rig branches:
   - parents first: `test_show_tree[the whole board, roots oldest first ...]` (given `K1, P1, C2, C1`);
   - issue-kind others: `test_show_tree[a foreign blocker shows its project ...]` and `[an issue id is no card]`;
   - `link` refs through `relink`: `test_list_issues[each issue answers its references both ways]`,
     `test_remove_ref[a link row for the pair is kept]`, `test_add_ref[keeps a link row beside it]`;
   - edges to no entity: `test_unblock_card[an edge to an id that is not found is removed ...]`,
     `test_show_tree[blockers on nodes, not-found included, ascending ...]`;
   - comment order on equal times: `test_list_comments[equal times keep the order stored, not the id order]`;
   - issue order on equal times: `test_list_issues[equal times keep insertion order]`.
   No dedicated test of `wired.py` is added: it is test support, proved through the tests that use it (design 3.3,
   l.161). The `ValueError` branch stays unreached, as in RC.14.
4. `uv run pytest -q tests/modules/board/application`: the 18 files still on `helpers.py` and `test_list_tags.py` still
   pass.
5. `uv run pytest -q tests/architecture`: the fakes guard (`wired.py` imports no own-code fake) and the map rows.

## 8. Checks (recipe steps 1, 7, 8, 9)

- Before: `uv run pytest --collect-only -q <the nine files> > /tmp/before.txt`; after, the same into `/tmp/after.txt`,
  then `diff`. Expected: empty. Any line gone is listed under `Dropped:`.
- Step 7: `grep -rlw <Fake> tests` for `FakeCardRepo`, `FakeIssueRepo`, `FakeCommentRepo`, `FakeRefRepo`,
  `FakeTagRepo`, `FakeDocumentRepo`, `FakeCurrentProject`: each still has users through `helpers.py`; nothing is
  deleted and `LEGACY_BOARD` stays.
- `uv run pytest -q --durations=10 <the nine files>`: all pass; no test over 1 s, or it is named in the report.
- Gates: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`.
- Commit (by the executor): `tests(board): list_issues, remove_ref, remove_tags, add_tags, list_comments, unblock_card,
  add_ref, show_tree, reopen_issue run the real code`, body naming the deviations of section 9 and `Dropped: none`
  (or the dropped ids), with the `Plan-Hash` trailer.

## 9. Decisions and deviations from the card's text

- **D1.** `refs` with origin `link` are written with `relink`, grouped per source, because `RefRepo` has no single
  "add a link row" call and `relink` replaces a source's link rows.
- **D2.** Parents-first card writing lives in `wired`, not in the test's given, so the row "whatever the order given"
  keeps its meaning.
- **D3.** Two `kept` rows of `test_add_tags.py` gain `"others": (D1,)`; the real store refuses a tag on a missing
  entity, which the fake allowed. Ids stay. This is a given fix, not a drop.
- **D4.** The refused-write tests read through `App.ports.board` ports (`tags.in_project`, `refs.outgoing_in`, over
  HOME and AWAY), not the fakes' `.stored` sets; each assertion states the whole stored set, as the old one did, so no
  test is weakened.
- **D5.** If `uv run pytest --collect-only` disagrees with the counts in section 5, the collected ids win.

## 10. Out of scope

- The other board files (`test_update_issue.py` … `test_import_board.py`, Tasks 16-19), `helpers.py`, the eleven board
  fakes, their port tests and `LEGACY_BOARD` (all still have users).
- Keywords `owners`, `current`, `documents`, `sources`, `links`, `backups`, `roots`, `files`, `refusal`, `folders`
  (added by the card that first needs them).
- `tests/modules/board/builders.py`, `tests/fakes/edges.py`, `tests/fakes/scripted_agent.py`,
  `tests/fakes/fake_board_port.py`.
- Any change in `unlit/`, unless a real-code test finds a bug (then it is fixed with a test and, if it deviates from
  `am`, written up in `docs/project/engine-deviations.md`). None is expected.
- The profile `architecture/unlit/unlit.yaml`, `tests/architecture/test_rules.py`, `tests/scenario/`, `tests/soak/`,
  `tests/acceptance/`, `tests/cli/`.

## 11. Size

One pass: about 40 lines added to `wired.py` and import/given edits in nine files. Each step fits inside 30 minutes. If
step 4 shows several rows that need new givens, the executor reports the split instead of dropping cases.

---

# RC.15 tests(board): nine use-case files run the real code — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Nine board use-case test files drive the real `BoardController` over `wired(...)`, with real SQLite and disk in the sandbox, every one of their 125 ids kept.

**Architecture:** `tests/modules/board/application/wired.py` gains the keywords `issues`, `comments`, `edges`, `refs`, an `others` kind `"issue"`, and parents-first card writing; all state goes through `app.ports.board`. Each of the nine files swaps its import from `helpers.py` to `wired.py`, uses the sandbox `ROOT`, drops `"current": None`, and the four tests that read a fake's `.stored` set read the whole store through `App.ports.board` instead.

**Tech Stack:** Python 3, pytest, SQLite (real, sandboxed), `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/rc-15-tests-board-list-370c79dd.md` (prepended above).

## Global Constraints

- No `#` comments in `unlit/` or `tests/`; tool directives (`# noqa`, `# type: ignore`, `# pragma:`) stay.
- Docstrings state the contract only (what a caller can rely on).
- A test keeps its path, its name and its row ids. An id that goes is named under `Dropped:` as `<id>: fake-only` or `<id>: moved to <test id>`.
- An assertion on what an own-code fake recorded becomes an assertion on the `Result` or on a real read (the board controller, or a port of `App.ports`).
- Disk and SQLite are real in the sandbox. No fake is added for `unlit`'s own code.
- `wired.py` may not import `unlit.modules.projects`; projects are registered through `app.ports.projects.repo`.
- `wired.py` gains the keywords these files need, and nothing else.
- Never loosen the profile, a guard, a gate or an existing test.
- Line length limit (ruff): 140.
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` all green.
- Never use `pkill`, `killall` or `kill` with a pattern; stop a stuck test with `timeout`.

## Review Focus

1. **A child card given before its parent** (`test_show_tree[the whole board, roots oldest first ...]`, given `K1, P1, C2, C1`): a reader expects the tree to come out the same whatever order the row lists the cards; the foreign key `cards.parent_id` would refuse K1 if it were written first. Pinned by that row in Step 6 (it fails with `IntegrityError` until `_parents_first` lands).
2. **A refused write that would land on another entity** (`test_add_ref[a foreign source]` would store `F1 -> C1`; `test_add_tags[a card]` would tag C1): reading one entity's refs or tags would miss it. Pinned by the whole-store reads `_stored_refs` / `_stored_tags` over HOME and AWAY in Steps 9-10.
3. **An `explicit` and a `link` row for the same pair** (`test_remove_ref[a link row for the pair is kept]`, `test_add_ref[keeps a link row beside it]`): both rows must be stored, and `relink` must not wipe the `explicit` one. Pinned by those rows passing in Steps 8 and 10.
4. **An edge or a ref to an id that is no entity** (`GHOST`): a reader expects `not-found` / `None` kind, not a load failure. Pinned by `test_unblock_card[an edge to an id that is not found is removed ...]`, `test_show_tree[blockers on nodes, not-found included, ascending ...]` and `test_remove_ref[the other references are kept]` passing in Steps 6-8.
5. **`cwd` outside every root after `"current": None` is removed**: `Path("/elsewhere")` must stay outside every sandbox root so the real registry answers `Outside("/elsewhere")`. Pinned by every "outside every project" row in the nine files passing, and by the negation flips of Step 12 showing `Outside('/elsewhere')` as the real value.

## File Structure

- Modify: `tests/modules/board/application/wired.py` — the rig: four new keywords, `others` of kind `"issue"`, parents-first cards, a fixed write order.
- Modify: `tests/modules/board/application/test_list_issues.py`, `test_list_comments.py`, `test_unblock_card.py`, `test_show_tree.py`, `test_reopen_issue.py` — import swap, `HERE = ROOT`, `"current"` removed.
- Modify: `tests/modules/board/application/test_remove_ref.py`, `test_add_ref.py`, `test_remove_tags.py`, `test_add_tags.py` — the same, plus a whole-store read helper for the refused-write tests; two `test_add_tags` givens gain `D1`.
- Unchanged: `helpers.py`, `builders.py`, `conftest.py`, every fake, `LEGACY_BOARD`, everything under `unlit/`.

---

### Task 1: Nine board files on `wired.py`

One task: the rig keywords and the files that need them land together and are committed once, with the message the spec gives (section 8).

**Files:**
- Modify: `tests/modules/board/application/wired.py` (whole file, 75 → ~130 lines)
- Modify: `tests/modules/board/application/test_list_issues.py:6,10,34`
- Modify: `tests/modules/board/application/test_list_comments.py:6,29,54`
- Modify: `tests/modules/board/application/test_unblock_card.py:6,22,50`
- Modify: `tests/modules/board/application/test_show_tree.py:7,27,64`
- Modify: `tests/modules/board/application/test_reopen_issue.py:8,38,55`
- Modify: `tests/modules/board/application/test_remove_ref.py:6-7,15-16,34,47`
- Modify: `tests/modules/board/application/test_add_ref.py:6-7,19-20,37-38,59,69`
- Modify: `tests/modules/board/application/test_remove_tags.py:6-7,16-17,24,48`
- Modify: `tests/modules/board/application/test_add_tags.py:6-7,16-17,27,29,54-55,60`

**Interfaces:**
- Consumes (real ports on `app.ports.board`, unchanged):
  `cards.add(project_id: str, card: Card)`, `cards.block(card_id: str, blocker_id: str)`,
  `documents.add(project_id: str, document: Document)`,
  `issues.open(project_id: str, issue: Issue, blocks=(), refs=())`, `comments.add(comment: Comment)`,
  `tags.add(entity_id: str, tags: Sequence[str])`, `tags.in_project(project_id: str) -> tuple[EntityTag, ...]`
  (`EntityTag.entity_id`, `EntityTag.tag`),
  `refs.add(src_id: str, dst_id: str)` (an `explicit` row), `refs.relink(src_id: str, dst_ids: Sequence[str])` (replaces
  every `link` row of `src_id`), `refs.outgoing_in(project_id: str) -> Mapping[str, tuple[Reference, ...]]`.
- Produces (in `tests/modules/board/application/wired.py`):
  `wired(*, registered=(HOME_RECORD, AWAY_RECORD), cards=(), others=(), issues: Iterable[tuple[str, Issue]] = (),
  comments: Iterable[Comment] = (), edges: Iterable[tuple[str, str]] = (), tags=(),
  refs: Iterable[tuple[str, str, str]] = (), now=builders.NOW, ids=(builders.AN_ID,), author="alice") -> Wired`;
  `controller(**given) -> BoardController`; `ROOT`, `AWAY_ROOT`, `HOME_RECORD`, `AWAY_RECORD`, `Wired(board, app)`
  unchanged.

- [ ] **Step 1: Record the id baseline**

Run:
```bash
uv run pytest --collect-only -q tests/modules/board/application/test_{list_issues,remove_ref,remove_tags,add_tags,list_comments,unblock_card,add_ref,show_tree,reopen_issue}.py > /tmp/before.txt; tail -1 /tmp/before.txt
```
Expected: `125 tests collected in ...`.

- [ ] **Step 2: Move `test_list_issues.py` onto `wired` (RED)**

In `tests/modules/board/application/test_list_issues.py`:

Replace line 6
```python
from tests.modules.board.application.helpers import controller
```
with
```python
from tests.modules.board.application.wired import ROOT, controller
```

Replace line 10
```python
HERE = Path("/r/home")
```
with
```python
HERE = ROOT
```

Replace (line 34)
```python
    pytest.param({"current": None}, ListIssues(Path("/elsewhere"), "opne"), Outside("/elsewhere"),
```
with
```python
    pytest.param({}, ListIssues(Path("/elsewhere"), "opne"), Outside("/elsewhere"),
```

`Path` is still used by the `/elsewhere` row; keep `from pathlib import Path`.

- [ ] **Step 3: Run it to see it fail**

Run: `timeout 300 uv run pytest -q tests/modules/board/application/test_list_issues.py 2>&1 | tail -15`
Expected: FAIL. Rows with `issues`, `edges` or `refs` in their given fail with
`TypeError: wired() got an unexpected keyword argument 'issues'` (or `'edges'`/`'refs'`); only `none` and
`outside every project, before the status check` pass.

- [ ] **Step 4: Write the new `wired.py`**

Replace the whole of `tests/modules/board/application/wired.py` with:

```python
"""The board's controller as `bootstrap/` wires it, over the edge fakes, from a starting state written through the
real stores in the sandbox."""
import hashlib
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, replace
from datetime import datetime
from typing import Any
from uuid import UUID

from tests.fakes.edges import REPO, fake_edges, wired_app
from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_id_source import FakeIdSource
from tests.modules.board import builders
from unlit.bootstrap.app import App
from unlit.modules.board.application.controller import BoardController
from unlit.modules.board.domain.published import Card, Comment, Document, Issue, ProjectRecord

ROOT = REPO / "home"
"""The sandbox root of `builders.HOME`; a `cwd` at or under it makes HOME the current project."""

AWAY_ROOT = REPO / "away"
"""The sandbox root of `builders.AWAY`; neither root is above the other."""

HOME_RECORD = replace(builders.HOME_RECORD, root_path=str(ROOT))
"""HOME as the registry stores it, rooted at `ROOT`."""

AWAY_RECORD = replace(builders.AWAY_RECORD, root_path=str(AWAY_ROOT))
"""AWAY as the registry stores it, rooted at `AWAY_ROOT`."""

_EMPTY_HASH = hashlib.sha256(b"").hexdigest()


@dataclass(frozen=True)
class Wired:
    """The board's real controller and the app it was wired in, whose `ports` a test may read after the call."""

    board: BoardController
    app: App


def wired(
    *,
    registered: Sequence[ProjectRecord] = (HOME_RECORD, AWAY_RECORD),
    cards: Iterable[tuple[str, Card]] = (),
    others: Iterable[tuple[str, str, str, str, str | None]] = (),
    issues: Iterable[tuple[str, Issue]] = (),
    comments: Iterable[Comment] = (),
    edges: Iterable[tuple[str, str]] = (),
    tags: Iterable[tuple[str, str]] = (),
    refs: Iterable[tuple[str, str, str]] = (),
    now: datetime = builders.NOW,
    ids: tuple[UUID, ...] = (builders.AN_ID,),
    author: str | None = "alice",
) -> Wired:
    """The app over `fake_edges` whose clock reads `now` and whose id source answers `ids`, with `registered` in the
    registry, and written through the real stores in this order: each `(project_id, card)` of `cards`, a card's parent
    before the card whatever the order given and a card whose parent is not given last; each
    `(project_id, entity_id, kind, title, status)` of `others`; each `(project_id, issue)` of `issues`; each comment of
    `comments`; each `(card_id, blocker_id)` edge of `edges`; each `(entity_id, tag)` of `tags`; each
    `(src_id, dst_id, origin)` of `refs`, an `explicit` one added and the `link` ones of a source stored together in the
    order given.

    An `others` kind other than `"document"` or `"issue"`, and a `refs` origin other than `"explicit"` or `"link"`, raise
    `ValueError`; a state the stores refuse raises the store's error."""
    app = wired_app(fake_edges(clock=FakeClock(now), ids=FakeIdSource(*ids)), author=author)
    for record in registered:
        app.ports.projects.repo.register(record)
    for project_id, card in _parents_first(cards):
        app.ports.board.cards.add(project_id, card)
    for project_id, entity_id, kind, title, status in others:
        _write_other(app, project_id, entity_id, kind, title, status)
    for project_id, issue in issues:
        app.ports.board.issues.open(project_id, issue)
    for comment in comments:
        app.ports.board.comments.add(comment)
    for card_id, blocker_id in edges:
        app.ports.board.cards.block(card_id, blocker_id)
    for entity_id, tag in tags:
        app.ports.board.tags.add(entity_id, (tag,))
    _write_refs(app, refs)
    return Wired(board=app.board, app=app)


def _parents_first(cards: Iterable[tuple[str, Card]]) -> list[tuple[str, Card]]:
    pending = list(cards)
    ordered: list[tuple[str, Card]] = []
    placed: set[str] = set()
    while pending:
        ready = [row for row in pending if row[1].parent_id is None or row[1].parent_id in placed]
        if not ready:
            return ordered + pending
        ordered.extend(ready)
        placed.update(card.id for _, card in ready)
        pending = [row for row in pending if row[1].id not in placed]
    return ordered


def _write_other(app: App, project_id: str, entity_id: str, kind: str, title: str, status: str | None) -> None:
    if kind == "document":
        app.ports.board.documents.add(project_id, Document(
            id=entity_id, title=title, source_path=f"{entity_id}.md", stem=entity_id, content_hash=_EMPTY_HASH,
            created_at=builders.OLD, updated_at=builders.OLD,
        ))
    elif kind == "issue":
        app.ports.board.issues.open(project_id, Issue(
            id=entity_id, title=title, body=None, status=status, close_reason=None,
            created_at=builders.OLD, updated_at=builders.OLD,
        ))
    else:
        raise ValueError(f"wired() cannot write an entity of kind {kind!r}")


def _write_refs(app: App, refs: Iterable[tuple[str, str, str]]) -> None:
    links: dict[str, list[str]] = {}
    for src_id, dst_id, origin in refs:
        if origin == "explicit":
            app.ports.board.refs.add(src_id, dst_id)
        elif origin == "link":
            links.setdefault(src_id, []).append(dst_id)
        else:
            raise ValueError(f"wired() cannot write a reference of origin {origin!r}")
    for src_id, dst_ids in links.items():
        app.ports.board.refs.relink(src_id, dst_ids)


def controller(**given: Any) -> BoardController:
    """The board controller of `wired(**given)`."""
    return wired(**given).board
```

Notes for the implementer:
- `_parents_first` writes every card whose parent is `None` or already placed, round after round, keeping the given
  order inside a round; when a round finds nothing ready (a parent never given, or a cycle) the rest is written in
  the given order and the store raises its own foreign-key error. Nothing is skipped.
- `link` refs are grouped per source and stored with one `relink` call per source, in the given order, after every
  `explicit` one (spec D1). `relink` replaces a source's `link` rows, so calling it once per `link` row would keep
  only the last.
- An `others` row of kind `"issue"` keeps its `status` as given (`builders.I1_OPEN` gives `"open"`).

- [ ] **Step 5: Run `test_list_issues.py` to see it pass (GREEN)**

Run: `timeout 300 uv run pytest -q tests/modules/board/application/test_list_issues.py`
Expected: `12 passed`.

- [ ] **Step 6: Move `test_list_comments.py`, `test_unblock_card.py`, `test_show_tree.py`, `test_reopen_issue.py`**

Each file: the `helpers` import becomes a `wired` import of `ROOT, controller`; `HERE = Path("/r/home")` becomes
`HERE = ROOT`; the `"current": None` key goes. `Path` stays imported in each (the `/elsewhere` rows use it).

`test_list_comments.py`:
- line 6: `from tests.modules.board.application.helpers import controller` →
  `from tests.modules.board.application.wired import ROOT, controller`
- line 29: `HERE = Path("/r/home")` → `HERE = ROOT`
- line 54:
  ```python
      pytest.param({**MINE, "current": None}, ListComments(Path("/elsewhere"), C1_ID), Outside("/elsewhere"),
  ```
  →
  ```python
      pytest.param(MINE, ListComments(Path("/elsewhere"), C1_ID), Outside("/elsewhere"),
  ```

`test_unblock_card.py`:
- line 6: `from tests.modules.board.application.helpers import controller` →
  `from tests.modules.board.application.wired import ROOT, controller`
- line 22: `HERE = Path("/r/home")` → `HERE = ROOT`
- line 50:
  ```python
      pytest.param({"cards": _home(C1), "current": None}, _unblock(C1_ID, C2_ID, Path("/elsewhere")), Outside("/elsewhere"),
  ```
  →
  ```python
      pytest.param({"cards": _home(C1)}, _unblock(C1_ID, C2_ID, Path("/elsewhere")), Outside("/elsewhere"),
  ```

`test_show_tree.py`:
- line 7: `from tests.modules.board.application.helpers import controller` →
  `from tests.modules.board.application.wired import ROOT, controller`
- line 27: `HERE = Path("/r/home")` → `HERE = ROOT`
- line 64:
  ```python
      pytest.param({"cards": _home(C1), "current": None}, ShowTree(Path("/elsewhere"), UNKNOWN), Outside("/elsewhere"),
  ```
  →
  ```python
      pytest.param({"cards": _home(C1)}, ShowTree(Path("/elsewhere"), UNKNOWN), Outside("/elsewhere"),
  ```

`test_reopen_issue.py`:
- line 8: `from tests.modules.board.application.helpers import controller` →
  `from tests.modules.board.application.wired import ROOT, controller`
- line 38: `HERE = Path("/r/home")` → `HERE = ROOT`
- line 55:
  ```python
      pytest.param({**_home(), "current": None}, ReopenIssue(Path("/elsewhere"), I1_ID), Outside("/elsewhere"),
  ```
  →
  ```python
      pytest.param(_home(), ReopenIssue(Path("/elsewhere"), I1_ID), Outside("/elsewhere"),
  ```

Run:
```bash
timeout 300 uv run pytest -q tests/modules/board/application/test_{list_comments,unblock_card,show_tree,reopen_issue}.py
```
Expected: `43 passed` (10 + 11 + 13 + 9). If `test_show_tree[the whole board, roots oldest first ...]` fails with
`sqlite3.IntegrityError: FOREIGN KEY constraint failed`, `_parents_first` is not in use: check Step 4.

- [ ] **Step 7: Move `test_remove_ref.py` (RED on the store read)**

In `tests/modules/board/application/test_remove_ref.py`:

Replace lines 6-7
```python
from tests.modules.board.application.helpers import controller, wired
from tests.modules.board.builders import AWAY, C1_ID, C2_ID, DA_ID, F1_ID, GHOST, HOME, ROOT, a_card
```
with
```python
from tests.modules.board.application.wired import ROOT, Wired, controller, wired
from tests.modules.board.builders import AWAY, C1_ID, C2_ID, DA_ID, F1_ID, GHOST, HOME, a_card
```

Replace (line 34)
```python
    pytest.param({**MINE, "current": None}, RemoveRef(Path("/elsewhere"), C1_ID, C2_ID), Outside("/elsewhere"),
```
with
```python
    pytest.param(MINE, RemoveRef(Path("/elsewhere"), C1_ID, C2_ID), Outside("/elsewhere"),
```

Run: `timeout 300 uv run pytest -q tests/modules/board/application/test_remove_ref.py 2>&1 | tail -5`
Expected: `1 failed, 12 passed`; the failure is
`test_a_refused_remove_of_a_foreign_source_keeps_its_row` with `AttributeError: 'Wired' object has no attribute 'refs'`.

- [ ] **Step 8: Read the whole store in `test_remove_ref.py` (GREEN)**

After the line `LINKED = Reference(C2_ID, "card", "B", "link")` add (two blank lines before and after, as ruff and
the file's style need):

```python


def _stored_refs(wiring: Wired) -> dict[str, tuple[Reference, ...]]:
    refs = wiring.app.ports.board.refs
    return {**refs.outgoing_in(HOME.id), **refs.outgoing_in(AWAY.id)}
```

Replace the last line of the file
```python
    assert wiring.refs.stored == {(F1_ID, C1_ID, "explicit")}
```
with
```python
    assert _stored_refs(wiring) == {F1_ID: (Reference(C1_ID, "card", "A", "explicit"),)}
```

Run: `timeout 300 uv run pytest -q tests/modules/board/application/test_remove_ref.py`
Expected: `13 passed`.

- [ ] **Step 9: Move `test_add_ref.py`**

In `tests/modules/board/application/test_add_ref.py`:

Replace lines 6-7
```python
from tests.modules.board.application.helpers import controller, wired
from tests.modules.board.builders import AWAY, C1_ID, C2_ID, D1_ID, DA_ID, F1_ID, GHOST, HOME, IA_ID, ROOT, a_card, an_issue_value
```
with
```python
from tests.modules.board.application.wired import ROOT, Wired, controller, wired
from tests.modules.board.builders import AWAY, C1_ID, C2_ID, D1_ID, DA_ID, F1_ID, GHOST, HOME, IA_ID, a_card, an_issue_value
```

After the line `TO_C2 = Reference(C2_ID, "card", "B", "explicit")` add:

```python


def _stored_refs(wiring: Wired) -> dict[str, tuple[Reference, ...]]:
    refs = wiring.app.ports.board.refs
    return {**refs.outgoing_in(HOME.id), **refs.outgoing_in(AWAY.id)}
```

Replace (lines 37-38)
```python
    pytest.param({**MINE, "current": None}, AddRef(ELSEWHERE, C1_ID, C2_ID), Outside("/elsewhere"), id="outside every project"),
    pytest.param({"current": None}, AddRef(ELSEWHERE, GHOST, GHOST), Outside("/elsewhere"), id="outside wins over a bad source"),
```
with
```python
    pytest.param(MINE, AddRef(ELSEWHERE, C1_ID, C2_ID), Outside("/elsewhere"), id="outside every project"),
    pytest.param({}, AddRef(ELSEWHERE, GHOST, GHOST), Outside("/elsewhere"), id="outside wins over a bad source"),
```

Replace (line 59)
```python
    pytest.param({**MINE, "current": None}, AddRef(ELSEWHERE, C1_ID, C2_ID), id="outside every project"),
```
with
```python
    pytest.param(MINE, AddRef(ELSEWHERE, C1_ID, C2_ID), id="outside every project"),
```

Replace the last line of the file
```python
    assert wiring.refs.stored == set(SEEDED)
```
with
```python
    assert _stored_refs(wiring) == {C1_ID: (Reference(C2_ID, "card", "B", "link"),)}
```

Run: `timeout 300 uv run pytest -q tests/modules/board/application/test_add_ref.py`
Expected: `24 passed`.

- [ ] **Step 10: Move `test_remove_tags.py` and `test_add_tags.py`**

`tests/modules/board/application/test_remove_tags.py`:

Replace lines 6-7
```python
from tests.modules.board.application.helpers import controller, wired
from tests.modules.board.builders import AWAY, C1_ID, D1_ID, DA_ID, F1_ID, HOME, I1_ID, ROOT, a_card, an_issue_value
```
with
```python
from tests.modules.board.application.wired import ROOT, Wired, controller, wired
from tests.modules.board.builders import AWAY, C1_ID, D1_ID, DA_ID, F1_ID, HOME, I1_ID, a_card, an_issue_value
```

After the line `FAR_CARD = {"cards": ((AWAY.id, a_card(id=F1_ID)),)}` add:

```python


def _stored_tags(wiring: Wired) -> set[tuple[str, str]]:
    tags = wiring.app.ports.board.tags
    return {(row.entity_id, row.tag) for project in (HOME.id, AWAY.id) for row in tags.in_project(project)}
```

Replace (line 24)
```python
    pytest.param({**AB, "current": None}, RemoveTags(Path("/elsewhere"), D1_ID, ("a",)), Outside("/elsewhere"),
```
with
```python
    pytest.param(AB, RemoveTags(Path("/elsewhere"), D1_ID, ("a",)), Outside("/elsewhere"),
```

Replace the last line of the file
```python
    assert wiring.tags.stored == kept
```
with
```python
    assert _stored_tags(wiring) == kept
```

`tests/modules/board/application/test_add_tags.py`:

Replace lines 6-7
```python
from tests.modules.board.application.helpers import controller, wired
from tests.modules.board.builders import AWAY, C1_ID, D1_ID, DA_ID, F1_ID, HOME, I1_ID, ROOT, a_card, an_issue_value
```
with
```python
from tests.modules.board.application.wired import ROOT, Wired, controller, wired
from tests.modules.board.builders import AWAY, C1_ID, D1_ID, DA_ID, F1_ID, HOME, I1_ID, a_card, an_issue_value
```

After the line `FAR_CARD = {"cards": ((AWAY.id, a_card(id=F1_ID)),)}` add:

```python


def _stored_tags(wiring: Wired) -> set[tuple[str, str]]:
    tags = wiring.app.ports.board.tags
    return {(row.entity_id, row.tag) for project in (HOME.id, AWAY.id) for row in tags.in_project(project)}
```

Replace (lines 27 and 29, the two `"current": None` rows)
```python
    pytest.param({**MINE, "current": None}, AddTags(Path("/elsewhere"), D1_ID, ("x",)), Outside("/elsewhere"),
```
```python
    pytest.param({**MINE, "current": None}, AddTags(Path("/elsewhere"), D1_ID, ("bad tag",)), Outside("/elsewhere"),
```
with
```python
    pytest.param(MINE, AddTags(Path("/elsewhere"), D1_ID, ("x",)), Outside("/elsewhere"),
```
```python
    pytest.param(MINE, AddTags(Path("/elsewhere"), D1_ID, ("bad tag",)), Outside("/elsewhere"),
```

Replace the rows "a card" and "an unknown id" of `test_a_refused_add_leaves_the_tags_as_they_were` (lines 54-55)
```python
    pytest.param({**CARD, "tags": ((D1_ID, "one"),)}, AddTags(ROOT, C1_ID, ("x",)), {(D1_ID, "one")}, id="a card"),
    pytest.param({"tags": ((D1_ID, "one"),)}, AddTags(ROOT, "nope", ("x",)), {(D1_ID, "one")}, id="an unknown id"),
```
with (spec D3: the real store refuses a tag on an entity that does not exist, so the given now writes D1)
```python
    pytest.param({**CARD, **MINE, "tags": ((D1_ID, "one"),)}, AddTags(ROOT, C1_ID, ("x",)), {(D1_ID, "one")}, id="a card"),
    pytest.param({**MINE, "tags": ((D1_ID, "one"),)}, AddTags(ROOT, "nope", ("x",)), {(D1_ID, "one")}, id="an unknown id"),
```

Replace the last line of the file
```python
    assert wiring.tags.stored == kept
```
with
```python
    assert _stored_tags(wiring) == kept
```

Run: `timeout 300 uv run pytest -q tests/modules/board/application/test_remove_tags.py tests/modules/board/application/test_add_tags.py`
Expected: `33 passed` (13 + 20).

- [ ] **Step 11: Ids, durations, lint**

Run:
```bash
uv run pytest --collect-only -q tests/modules/board/application/test_{list_issues,remove_ref,remove_tags,add_tags,list_comments,unblock_card,add_ref,show_tree,reopen_issue}.py > /tmp/after.txt
diff /tmp/before.txt /tmp/after.txt
timeout 300 uv run pytest -q --durations=10 tests/modules/board/application/test_{list_issues,remove_ref,remove_tags,add_tags,list_comments,unblock_card,add_ref,show_tree,reopen_issue}.py
uv run ruff check
grep -rn "helpers import\|\"current\"\|/r/home" tests/modules/board/application/test_{list_issues,remove_ref,remove_tags,add_tags,list_comments,unblock_card,add_ref,show_tree,reopen_issue}.py
```
Expected: the `diff` shows only the `collected in N.NNs` timing line (no id line); `125 passed`, every duration
under 1 s (about 0.15 s at most); `All checks passed!`; the `grep` prints nothing. Any id line in the diff goes under
`Dropped:` in the commit body.

- [ ] **Step 12: See every row fail with its outcome flipped (recipe step 4), then restore**

Stage the work so the flip can be undone from the index:
```bash
git add tests/modules/board/application/wired.py tests/modules/board/application/test_{list_issues,remove_ref,remove_tags,add_tags,list_comments,unblock_card,add_ref,show_tree,reopen_issue}.py
```

Flip every assertion of one file at a time (`==` becomes `!=` on each top-level `assert`), run it, read the
failures, and restore it from the index:
```bash
cd tests/modules/board/application
for f in test_list_issues test_remove_ref test_remove_tags test_add_tags test_list_comments test_unblock_card test_add_ref test_show_tree test_reopen_issue; do
  sed -i 's/^\(    assert .*\) == /\1 != /' $f.py
  timeout 120 uv run pytest -q --tb=line $f.py > /tmp/flip-$f.txt 2>&1; tail -1 /tmp/flip-$f.txt
  git checkout -- $f.py
done
cd -
git status --short
```
Expected, one line per file: `12 failed`, `13 failed`, `13 failed`, `20 failed`, `10 failed`, `11 failed`,
`24 failed`, `13 failed`, `9 failed` (every id fails, none passes), and `git status` shows the ten files as staged
(`M `) with no unstaged change.

Read `/tmp/flip-<file>.txt` for one row per `Result` variant and check the real value on the `!=` line is the one
the id names:
- list_issues: `Filed`, `Outside`, `Invalid`;
- remove_ref: `Unreferenced`, `Outside`, `Nowhere`, `Alien`, plus the standalone test (the `{F1_ID: ...}` mapping);
- remove_tags: `Untagged`, `Outside`, `Nowhere`, `Untaggable`, `Alien`, `Malformed`, plus one `kept` row;
- add_tags: `Tagged`, `Outside`, `Nowhere`, `Untaggable`, `Alien`, `Malformed`, plus one `kept` row;
- list_comments: `Thread`, `Outside`, `Nowhere`, `Alien`;
- unblock_card: `Unblocked`, `Outside`, `Missing`, `Foreign`, plus the standalone test;
- add_ref: `Referenced`, `Outside`, `Nowhere`, `Alien`, `Reflexive`, plus one refused-add row;
- show_tree: `Grown`, `Outside`, `Missing`, `Foreign`;
- reopen_issue: `Reopened`, `Outside`, `Absent`, `Elsewhere`, plus both standalone tests.

A row whose real value is not the variant its id names does not reach its path: fix its given (not its `then`) and
repeat. If several rows need new givens, stop and report the split instead of dropping cases.

- [ ] **Step 13: Fakes still have users (recipe step 7)**

Run:
```bash
for fake in FakeCardRepo FakeIssueRepo FakeCommentRepo FakeRefRepo FakeTagRepo FakeDocumentRepo FakeCurrentProject; do
  echo "$fake: $(grep -rlw $fake tests | grep -v '^tests/fakes/' | tr '\n' ' ')"; done
```
Expected: each line names `tests/modules/board/application/helpers.py` (18 other files still import `helpers`).
Nothing is deleted; `LEGACY_BOARD` stays.

- [ ] **Step 14: Gates**

Run:
```bash
timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict
uv run xarch where tests/modules/board/application/test_show_tree.py | grep -i tier
```
Expected: pytest all pass, `All checks passed!`, `OK: no violations`; the tier line names the
integration tier.

- [ ] **Step 15: Commit**

```bash
git add tests/modules/board/application/wired.py tests/modules/board/application/test_{list_issues,remove_ref,remove_tags,add_tags,list_comments,unblock_card,add_ref,show_tree,reopen_issue}.py
git commit -F - <<'EOF'
tests(board): list_issues, remove_ref, remove_tags, add_tags, list_comments, unblock_card, add_ref, show_tree, reopen_issue run the real code

wired.py gains issues, comments, edges and refs, and an others kind
"issue", all written through App.ports.board after the cards and
others. Cards are written parents first, so a row that gives a child
before its parent keeps its meaning. A link ref is stored with one
relink per source, since RefRepo has no call that adds a single link
row.

The refused-write tests of remove_ref, add_ref, remove_tags and
add_tags read the whole store through App.ports.board (refs.outgoing_in
and tags.in_project over HOME and AWAY) instead of a fake's stored set.
Two add_tags rows ("a card", "an unknown id") write D1 in their given:
the real store refuses a tag on an entity that does not exist.

Dropped: none

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Plan-Hash: <the Plan-Hash of the commit that added this plan>
EOF
```
Use the `Plan-Hash` value from the trailer of the `docs: add spec and plan for RC.15 ...` commit
(`git log -1 --format=%B -- docs/superpowers/plans/rc-15-tests-board-list-370c79dd.md | grep Plan-Hash`).
If Step 11 found a dropped id, replace `Dropped: none` with one `<id>: fake-only` or `<id>: moved to <test id>` line
per id.

---

## Self-review against the spec

- §4.1 keywords `issues`, `comments`, `edges`, `refs` with the given writers: Step 4. §4.2 `others` kind `"issue"`,
  `ValueError` naming any other kind, docstring names both kinds: Step 4. §4.3 parents first, a card with a missing
  parent written last and refused by the store: Step 4 (`_parents_first`). §4.4 write order: Step 4. §4.5 unchanged
  names, unknown keyword → `TypeError` (keyword-only signature): Step 4.
- §5 common edits and per-file table: Steps 2, 6-10. §5.1 whole-store reads: Steps 8-10. D3 (`"others": (D1,)` on two
  rows): Step 10.
- §7.1-7.5: Steps 5-11, 14. §7.2 flips: Step 12. §8 before/after ids, step 7, durations, gates, commit: Steps 1, 11,
  13-15.
- One addition beyond the spec's text: a `refs` origin other than `"explicit"` or `"link"` raises `ValueError` naming
  it, the same guard the spec asks for `others` kinds, so a typo in a given cannot store an `explicit` row silently.
- Verified before writing: this exact `wired.py` and these edits were applied in this worktree and then reverted:
  125 passed, ids identical, ruff and `xarch check --strict` clean, every file's ids all fail under the Step 12 flip.
<!-- task-pipeline: validated -->
