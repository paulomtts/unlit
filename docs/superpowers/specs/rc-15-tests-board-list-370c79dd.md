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
