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
