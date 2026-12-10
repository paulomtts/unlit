# RC.02 docs: tests run real code and fake only the edges — spec

Card `5791b097`, story A (Foundations) of milestone M09 (Real-code tests), plan Task 2. Built on RC.01 (`755bb18d`,
landed as `558c9074`: `xarch` 0.4.1 pinned, `fakes.only` and `tiers.integration.imports.also` in the profile).

Parent design: `docs/superpowers/specs/2026-12-09-real-code-tests-design.md` at commit `f649c345` (branch
`docs/real-code-tests-spec`), cited as *design* by line. Parent plan: `docs/superpowers/plans/2026-12-09-real-code-tests.md`
at the same commit, cited as *plan* by line. Neither file is in this checkout's tree; read them with
`git show f649c345:<path>`.

## Intent

The two documents that tell a contributor (human or agent) how a test is written state the new rule in the design's
words: a test runs `unlit`'s real code, wired by `bootstrap/`, and fakes only the edges (the `claude` CLI and every
other child process, `git`, the clock and sleeping, random ids); disk and SQLite are real, in the sandbox folder.

Observable result: a reader of `AGENTS.md` or `docs/project/testing.md` finds no sentence that tells them to fake a
port of `unlit`'s own code, a repository, or disk; every sentence that names `Fake<Port>` or "faked" names an edge.
The worked code example under the 8.1 table (lines 313-336: `controller(...)` built over `FakeDocumentRepo`,
`FakeContentReview` and `FakeClock`, and the `[!NOTE]` at lines 338-339) is not in the design's section 3.3, so this
card leaves it as it is; plan Task 78 Step 1 (`grep -rn "Fake[A-Z][A-Za-z]*" docs ...`) rewrites it. The reviewer does
not count it against this card.

This card changes text only. No code, test, profile or other document changes.

## Inherited constraints

| Constraint | Source |
|---|---|
| The `AGENTS.md` line is replaced by the five-line bullet, word for word | design l. 92-104 (3.2) |
| `AGENTS.md` is not pinned; the hand edit holds until `xarch init` is run again | design l. 106-107; open question 9, design l. 542-543 |
| Each named part of `testing.md` is replaced by the design's text, word for word | design l. 109-174 (3.3) |
| In 5.2 and section 4's examples, "the state the fakes start with" becomes "the state the real stores start with and what the edges answer"; the 8.4 index entry is renamed "How an edge fake stays honest" | plan Task 2 Step 2, l. 162-175 |
| Every hit of `grep -n "Fake<Port>\|faked" AGENTS.md docs/project/testing.md` agrees with the new rule | plan Task 2 Step 3 |
| Commit message `docs: tests run real code and fake only the edges` | plan Task 2 Step 4 |
| The open questions are settled as the design assumed; they are not reopened | design l. 518-550 (11) |
| The profile `architecture/unlit/unlit.yaml` is edited only by Task 1 | plan Global Constraints |
| The repository is public: no private name, personal path or personal detail | card rules |
| Gates green: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` | `CLAUDE.md` "Gates"; plan Global Constraints |

"Word for word" means the same words in the same order, with the same Markdown marks (backticks, bold, callout
markers, table pipes). Line breaks follow the target file's style, not the design's quoting:

- `AGENTS.md` wraps bullets at about 120 columns with a two-space continuation indent (as its lines 39-40 do).
- `docs/project/testing.md` writes each paragraph, each table row and each callout line as one unwrapped line (as its
  sections 3.2, 5.2 and 6 do today). The design's quote prefix (`> `) is the quote of the design, not of the target:
  the design's `> > [!TIP]` is `> [!TIP]` in the target, and its plain `> ` paragraph lines are plain paragraphs.

## The edits

Line numbers are those of the base commit `558c9074`. Where the card, the plan or the design and the file disagree
about what exists, the file wins (card rules), and the deviation is named here and in the commit body.

### `AGENTS.md`

1. **Line 42** (`- A port the use case reads back is faked (...)`, under "How tests are written"): replaced by the
   bullet of design l. 100-104. No other line of `AGENTS.md` changes.

### `docs/project/testing.md`

2. **Index, line 23** `- [[#6. Fakes and mocks]]` becomes `- [[#6. Edges, fakes and mocks]]`. The plan names only the
   8.4 entry; without this one the link to the renamed section 6 breaks. Deviation from the plan's file list, named in
   the commit body.
3. **Index, line 29** `  - [[#8.4 How a fake stays honest]]` becomes `  - [[#8.4 How an edge fake stays honest]]`.
4. **Section 1, line 38**: the `integration` row of the tiers table becomes the row of design l. 113. The other rows
   do not change.
5. **Section 3.2, line 75**: the litmus line inside the existing `> [!TIP]` callout (line 74 stays) becomes the
   litmus of design l. 117-121, as one line starting `> **Litmus test.**`.
6. **Section 4**: no change. The card and the plan say its examples carry "the state the fakes start with"; they do
   not (no hit in lines 107-172). Named in the commit body.
7. **Section 5.2, line 194**: the `given` row of the columns table becomes the row of design l. 125.
8. **Section 5.2, line 203**: in the litmus, "the state the fakes start with" becomes "the state the real stores start
   with and what the edges answer" (plan Task 2 Step 2). The rest of the line does not change.
9. **Section 6, lines 240-279** (from `## 6. Fakes and mocks` to the line before `## 7. Data`): replaced by design
   l. 129-153: the heading `## 6. Edges, fakes and mocks`, the opening paragraph, the four-row table, the `[!TIP]`
   litmus, and the two closing paragraphs. The old `[!IMPORTANT]` box, the `FakeDocumentRepo` / `FakeContentReview` /
   `FakeClock` code block and the line "The fakes are shared by every integration test..." go with it. One blank line
   stays before `## 7. Data`.
10. **Section 7, line 288**: the `integration` row of the data table becomes the row of design l. 157.
11. **Section 8 intro, line 301**: "how a fake is kept honest against its port" becomes "how an edge fake stays
    honest", so the intro names the renamed 8.4. Not in the plan's list; it is the only other sentence that names 8.4
    by its old title. Named in the commit body.
12. **Section 8.1, lines 308 and 310**: the `controller(...)` row becomes the `wired(...)` and `controller(...)` row
    of design l. 161, in the same place; the `fakes` row becomes the `edge fakes, fake_edges, wired_app, SANDBOX` row
    of design l. 162, in the same place. The builders, `client` and `wait_until(...)` rows do not change.
13. **Section 8.4, lines 364-369** (heading, paragraph, `[!WARNING]` box): replaced by design l. 166-171, the heading
    `### 8.4 How an edge fake stays honest` and its one paragraph. The `[!WARNING]` box goes.
14. **Section 9, line 395**, the `stand-ins` bullet: the clause of design l. 173-174, "only the ports the profile lists
    as edges need a fake; a read port that is not an edge has none, and is never mocked", is inserted right after
    "every read port `<Port>` has a fake `Fake<Port>` in `tests/fakes/`", joined with "; ", so it qualifies the
    sentence it limits. The rest of the bullet does not change.

The docs name things later cards build (`tests/fakes/edges.py` with `wired_app`, `fake_edges`, `SANDBOX`;
`tests/modules/<module>/application/wired.py`; `tests/fakes/scripted_agent.py`;
`tests/architecture/test_fakes_are_edges.py`; `Edges` and `App.ports` in `bootstrap/`). That is intended: the design's
wording is copied as it stands, and no gate reads these names from the docs.

## Error paths

- `xarch check --strict` reports a docs or file mismatch for `AGENTS.md` or `docs/project/testing.md`: not expected
  (`AGENTS.md: agents.md` at `unlit.yaml:447` carries no `pinned`; `testing.md` is a docs page at `unlit.yaml:573`).
  If it does report one, the card stops and reports the finding; the profile is not edited here.
- A design quote cannot be placed word for word because the target part no longer exists at the base: the file wins;
  the edit is made at the part that carries the same role, and the deviation is named in the commit body.

## Proof

No automated test is added: the deliverable is prose, no meta-test reads these two files, and a test that pins prose
would be a new guard, which is not this card's work. The proof is a set of checks, each run by the implementer and
re-run by the reviewer.

| # | Check | Tier | Why this tier | Expected |
|---|---|---|---|---|
| P1 | `grep -n "Fake<Port>\|faked" AGENTS.md docs/project/testing.md` | manual review check (plan Task 2 Step 3) | prose agreement is a reading judgment | every hit names an edge port, or is qualified by the 9 `stand-ins` clause; no hit tells a reader to fake own code, disk or SQLite |
| P2 | `grep -n "state the fakes start with\|Fakes and mocks\|How a fake stays honest\|a fake is kept honest" AGENTS.md docs/project/testing.md` | manual review check | catches an edit left half done | no hit |
| P3 | `grep -n "^\[\[#\|^  - \[\[#\|^- \[\[#" docs/project/testing.md` against `grep -n "^##" docs/project/testing.md` | manual review check | the index is links to headings; a renamed heading must keep its link | every index entry names an existing heading; `6. Edges, fakes and mocks` and `8.4 How an edge fake stays honest` among them |
| P4 | each replaced part compared with its design lines (`git show f649c345:docs/superpowers/specs/2026-12-09-real-code-tests-design.md`) | manual review check | "word for word" | same words, same order, same Markdown marks |
| P5 | `git diff --stat 558c9074` | manual review check | scope | only `AGENTS.md` and `docs/project/testing.md` change (plus this spec and its plan) |
| P6 | `uv run pytest -q` | guard + all tiers (existing) | the three audit meta-tests in `tests/architecture/` and the suite stay green | pass |
| P7 | `uv run ruff check` | lint gate (existing) | gate | pass |
| P8 | `uv run xarch check --strict` | guard (existing) | proves the hand edit of the generated files does not trip the profile | no violation |

## Out of scope

- `architecture/unlit/testing.md` and the `files.AGENTS.md` template source: the profile folder's templates from which
  `xarch init` writes the two documents. They keep the old wording; the profile is RC.01's alone (plan Global
  Constraints), and the templates are the owner's to update later (design open question 9, l. 542-543). Until then a
  run of `xarch init` puts the old text back, and the edits of this card are made again by hand.
- The profile `architecture/unlit/unlit.yaml` (plan Task 1, done in RC.01).
- The worked code example and `[!NOTE]` under the 8.1 table of `docs/project/testing.md` (plan Task 78).
- Every other document: `docs/project/engine-test-map/`, the rest of `docs/project/`, `.claude/skills/audit/`,
  `CLAUDE.md` (plan Task 78).
- Any code or test: `bootstrap/` `Edges` and `App.ports` (plan Tasks 3-4), `tests/fakes/edges.py` and the sandbox,
  `ScriptedAgent`, `test_fakes_are_edges.py`, and every batch task.
- Milestone-wide (design section 10, l. 508-516): `tests/scenario/`, `tests/soak/`, `tests/acceptance/`, `tests/cli/`,
  adapter unit tests that stub another module's controller, `xarch` itself, any change of behaviour of `unlit`,
  `pytest-xdist`.

## Hand-off to the planner

One task, one commit (plan Task 2 is already one reviewable unit: two files, one rule). The plan follows the
writing-plans format; its steps are the edits 1-14 above in file order, then checks P1-P8, then the commit
`docs: tests run real code and fake only the edges`, whose body names the three deviations (edits 2, 6 and 11) and
carries the `Plan-Hash` trailer the run requires. No `Dropped:` list: no test id changes.
