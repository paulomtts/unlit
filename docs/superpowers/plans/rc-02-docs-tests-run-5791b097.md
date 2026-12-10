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

---

# RC.02 docs: tests run real code and fake only the edges — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `AGENTS.md` and `docs/project/testing.md` state the design's rule word for word: a test runs `unlit`'s real
code, wired by `bootstrap/`, and fakes only the edges; disk and SQLite are real, in the sandbox folder.

**Architecture:** Text only. One throwaway Python script, kept outside the repository in `/tmp/rc02/`, makes the 14
edits of the spec above (edits 1-14, section 4 unchanged), each as an exact replacement that must match once, so a
missed or doubled match stops it before it writes. Then the checks P1-P8 and one commit.

**Tech Stack:** Markdown, `python3` (standard library only), `grep`, `git`, the gates `uv run pytest -q`,
`uv run ruff check`, `uv run xarch check --strict`.

**Spec:** `docs/superpowers/specs/rc-02-docs-tests-run-5791b097.md` (prepended above). Parent design:
`git show f649c345:docs/superpowers/specs/2026-12-09-real-code-tests-design.md`, lines 92-174.

## Global Constraints

- Only `AGENTS.md` and `docs/project/testing.md` change (plus the spec and this plan, committed by the workflow).
- No code, test, profile (`architecture/unlit/unlit.yaml`) or other document changes. `architecture/unlit/testing.md`
  and the `files.AGENTS.md` template are not edited.
- "Word for word": same words, same order, same Markdown marks. `AGENTS.md` bullets wrap at about 120 columns with a
  two-space continuation indent; `docs/project/testing.md` writes each paragraph, table row and callout line as one
  unwrapped line; the design's `> ` quote prefix is not copied (its `> > [!TIP]` is `> [!TIP]`).
- The worked code example and `[!NOTE]` under the 8.1 table stay as they are (plan Task 78).
- The repository is public: no private name, personal path or personal detail in the files or the commit.
- Gates green: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Commit message subject `docs: tests run real code and fake only the edges`; the body names the deviations of edits
  2, 6 and 11 and carries the `Plan-Hash` trailer. No `Dropped:` list.
- Never loosen the profile, a guard, a gate or an existing test. Do not edit `tests/architecture/test_rules.py`.

## Review Focus

1. A renamed heading whose index link no longer resolves (`[[#6. ...]]`, `[[#8.4 ...]]`): every index entry must name
   an existing heading. Pinned by Step 6 (check P3).
2. A half-done edit that leaves the old wording beside the new ("the state the fakes start with", "Fakes and mocks",
   "a fake is kept honest"): pinned by Step 5 (check P2), which must print nothing.
3. A replaced section that swallows or glues its neighbour (no blank line before `## 7. Data` or `## 9. Guards`, or the
   `### 8.3` `[!IMPORTANT]` box lost): pinned by Step 6 (the `sed` views of the section boundaries).
4. A design sentence copied with a changed word, a dropped backtick or a re-wrapped `testing.md` line: pinned by Step 7
   (check P4, the side-by-side reading against the design lines).
5. `xarch check --strict` reading the hand-edited `AGENTS.md` as a changed generated file: pinned by Step 8 (check
   P8); if it reports one, stop and report, do not edit the profile.

---

### Task 1: The rule, in `AGENTS.md` and `docs/project/testing.md`

**Files:**
- Modify: `AGENTS.md:42` (the third bullet under "How tests are written")
- Modify: `docs/project/testing.md:23,29` (index), `:38` (1), `:75` (3.2), `:194,203` (5.2), `:240-279` (6), `:288`
  (7), `:301` (8 intro), `:308,310` (8.1), `:364-369` (8.4), `:395` (9)
- Create (outside the repository, not committed): `/tmp/rc02/apply.py`
- Test: no test file. The proof is checks P1-P8 of the spec (Steps 5-8).

**Interfaces:**
- Consumes: nothing from an earlier task. The base is `558c9074` (RC.01).
- Produces: the docs name `wired_app`, `fake_edges`, `SANDBOX` (`tests/fakes/edges.py`), `wired(...)`
  (`tests/modules/<module>/application/wired.py`), `scripted_agent.py`, `tests/architecture/test_fakes_are_edges.py`
  and `Edges` in `bootstrap/`. Later cards build them; nothing reads them from the docs.

- [ ] **Step 1: Baseline: gates green, keep the Plan-Hash**

```bash
mkdir -p /tmp/rc02
git status --short
uv run ruff check
uv run xarch check --strict 2>&1 | grep -E "^OK|violation"
timeout 900 uv run pytest -q > /tmp/rc02/pytest-before.txt 2>&1; tail -1 /tmp/rc02/pytest-before.txt
git log -1 --format='%(trailers:key=Plan-Hash)'
```

Expected: `git status` shows nothing for `AGENTS.md` or `docs/project/testing.md`; ruff prints `All checks passed!`;
xarch prints `OK: no violations`; pytest ends `N passed` (note `N`); the last line prints `Plan-Hash: <hex>`. Keep
`<hex>` for Step 10. If it prints nothing, run `git log --format='%h %s %(trailers:key=Plan-Hash)' -5` and take the
newest `Plan-Hash` on this branch (the commit of this spec and plan).

- [ ] **Step 2: RED: the old wording is there**

```bash
grep -n "state the fakes start with\|Fakes and mocks\|How a fake stays honest\|a fake is kept honest" AGENTS.md docs/project/testing.md
grep -n "A port the use case reads back is faked" AGENTS.md
```

Expected: the first command prints eight hits, all in `docs/project/testing.md`, at lines 23, 29, 194, 203, 240,
288, 301 and 364; the second prints line 42 of `AGENTS.md`. These are what the edits remove; Step 5 must show none of them.

- [ ] **Step 3: Write the edit script**

The script reads and writes the two files from the repository root. `replace_once` stops with a message when its old
text does not occur exactly once; `replace_between` replaces everything from a start line up to (not including) an
end line, and stops when either line is not unique. Nothing is written for a file unless every edit of it matched.
Each new text is the design's, copied as the Global Constraints say.

```bash
cat > /tmp/rc02/apply.py <<'PYEOF'
from pathlib import Path

AGENTS = Path("AGENTS.md")
TESTING = Path("docs/project/testing.md")


def replace_once(text: str, old: str, new: str, label: str) -> str:
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected 1 match, found {count}")
    return text.replace(old, new)


def replace_between(text: str, start: str, end: str, new: str, label: str) -> str:
    if text.count(start) != 1 or text.count(end) != 1:
        raise SystemExit(f"{label}: start or end marker not unique")
    head, rest = text.split(start)
    _, tail = rest.split(end)
    return head + new + end + tail


agents = AGENTS.read_text()
agents = replace_once(
    agents,
    "- A port the use case reads back is faked (`Fake<Port>` in the fakes folder); a fire-only port is a mock with a spec.\n",
    "- A test runs real code: the real controller, its services and the real adapter behind every port, other modules\n"
    "  included, wired by `bootstrap/` (`wired_app` in `tests/fakes/edges.py`). Only an edge is faked: the `claude` CLI and\n"
    "  every other child process, `git`, the clock and sleeping, random ids (`Fake<Port>` in the fakes folder, one per edge\n"
    "  port; a fire-only edge port is a mock with a spec). Disk and SQLite are real, in the test's sandbox folder. A fake\n"
    "  never stands in for `unlit`'s own code.\n",
    "edit 1",
)
AGENTS.write_text(agents)

t = TESTING.read_text()
t = replace_once(t, "- [[#6. Fakes and mocks]]\n", "- [[#6. Edges, fakes and mocks]]\n", "edit 2")
t = replace_once(t, "  - [[#8.4 How a fake stays honest]]\n", "  - [[#8.4 How an edge fake stays honest]]\n", "edit 3")
t = replace_once(
    t,
    "| integration | `application/controller.py`, with the services behind it | one `Result` variant per path, driven through the controller | real controllers only; their ports are `tests/fakes/`, or `Mock(spec=<Port>)` for fire-only ports |\n",
    "| integration | `application/controller.py`, with the services behind it | one `Result` variant per path, driven through the controller | the real controller over the real adapters, other modules included, as `bootstrap/` wires them; fakes only for the edges (section 6); files and SQLite in the sandbox folder; real `git` only in a repository in the sandbox |\n",
    "edit 4",
)
t = replace_once(
    t,
    "> **Litmus test.** Does it drive one use case through its real controller, from the state in `given` with the command in `when`, and assert the `Result` in `then`? If yes, it is an integration test. If it asserts what a fake holds instead of the `Result`, check first that the `Result` would not already say it. If it asserts how a row is stored or read back, it is a unit test of the adapter. If it mocks a repo to assert it was called, fake the repo and assert the `Result`.\n",
    "> **Litmus test.** Does it drive one use case through its real controller, wired as the program wires it, from the state in `given` with the command in `when`, and assert the `Result` in `then`? If yes, it is an integration test. If it asserts what a fake of `unlit`'s own code holds, it proves the fake: assert the `Result`, or what a real read gives back. If it asserts how a row is stored or read back, it is a unit test of the adapter. If it needs a fake that is not an edge, the fake is the bug.\n",
    "edit 5",
)
t = replace_once(
    t,
    "| `given` | the state the fakes start with: the documents a repo holds, the answer a review gives |\n",
    "| `given` | the state the real stores start with (the cards a board holds, the runs a store recorded, the files of a repository) and what the edges answer (the agent's results, a command's exit code, the time) |\n",
    "edit 7",
)
t = replace_once(
    t,
    "> **Litmus test.** Can the case be written as the state the fakes start with, a command,",
    "> **Litmus test.** Can the case be written as the state the real stores start with and what the edges answer, a command,",
    "edit 8",
)
t = replace_between(
    t,
    "## 6. Fakes and mocks\n",
    "## 7. Data\n",
    "## 6. Edges, fakes and mocks\n"
    "\n"
    "A test runs real code. A port is filled by its production adapter, built by `bootstrap/`, unless the port is an **edge**: one whose production adapter does nothing but reach the outside world.\n"
    "\n"
    "| The port reaches | Stand-in | Examples |\n"
    "|---|---|---|\n"
    "| the outside world, and answers, or passes time (an edge the code under test depends on) | a fake in `tests/fakes/`, named `Fake<Port>`, one per port, scripted by the test | `ProcessLauncher`, `ProbeRunner`, `Detacher`, `CommandRunner`, `GitPort`, `Polls`, `Processes`, `Clock`, `IdSource`, `Sleeper` (its fake moves the fake clock) |\n"
    "| the outside world, only fired, with nothing to read back | `Mock(spec=<Port>)`, asserting the call and its payload | `Reexec` |\n"
    "| disk or SQLite | the production adapter, over files and databases in the sandbox folder | `DiskFiles`, `DbCardRepo`, `DbStatusReader` |\n"
    "| `unlit`'s own code (another module's controller, a service, the graph runner) | the production adapter over the real thing | `WorkflowSubtaskWalker`, `RunstoreRunRecords`, `BoardModuleBoard` |\n"
    "\n"
    "> [!TIP]\n"
    "> **Litmus test.** Does the production adapter of this port do anything but call the outside world (start a process, run `git`, read the clock, sleep, draw a random id)? If it does, the port is `unlit`'s own code: run it. If it does not, it is an edge: fake it. Disk and SQLite are the outside world too, but they are fast in the sandbox, so they are real.\n"
    "\n"
    "An edge fake is scripted, not modelled: it answers what the test gives it and records what it was asked. It holds none of `unlit`'s rules, so it has nothing to drift from. `tests/fakes/` holds the edge fakes, the scripted agent the process launcher plays (`scripted_agent.py`), and `edges.py`, which hands them to `bootstrap/`; it holds nothing else, and `tests/architecture/test_fakes_are_edges.py` fails on any other fake.\n"
    "\n"
    "A failure of the outside world is injected at the edge: a fake edge scripted to fail; else a real condition in the sandbox (a missing file, a held lock); else, in the adapter's unit test, a stub of its `infra/` client.\n"
    "\n",
    "edit 9",
)
t = replace_once(
    t,
    "| integration | the `given` column: the state the fakes start with; a builder per aggregate for the common shape, never a shared dataset |\n",
    "| integration | the `given` column: what the real stores hold, written through the real controllers or ports by the module's `wired(...)` helper, and what the edges answer; a builder per aggregate for the common shape, never a shared dataset |\n",
    "edit 10",
)
t = replace_once(
    t,
    "what a `conftest.py` may hold and how a fake is kept honest against its port.\n",
    "what a `conftest.py` may hold and how an edge fake stays honest.\n",
    "edit 11",
)
t = replace_once(
    t,
    "| `controller(...)` | `tests/modules/<module>/application/helpers.py` | assembles the real controller and service around fakes, each built from the starting state it is given: a row's `given`, or its keyword arguments; a port the test does not name starts empty |\n",
    "| `wired(...)` and `controller(...)` | `tests/modules/<module>/application/wired.py` | `wired(**given)` builds the real app over fake edges (`wired_app`), writes the starting state of `given` through the real controllers and ports, and returns the controller with what a test reads after the call; `controller(**given)` is its controller alone |\n",
    "edit 12a",
)
t = replace_once(
    t,
    "| fakes | `tests/fakes/` | one per port (section 6) |\n",
    "| edge fakes, `fake_edges`, `wired_app`, `SANDBOX` | `tests/fakes/` | one fake per edge port (section 6), and the bundle that hands them to `bootstrap/` |\n",
    "edit 12b",
)
t = replace_between(
    t,
    "### 8.4 How a fake stays honest\n",
    "## 9. Guards\n",
    "### 8.4 How an edge fake stays honest\n"
    "\n"
    "An edge fake is checked three ways. `xarch check` requires it to exist for every edge port that is read. The type checker checks its shape: `Edges` in `bootstrap/` types each field with its port. And it is scripted, not modelled: the answer comes from the test, so the fake has no behaviour of its own to drift. What the real edge does with the same call is the subject of the adapter's own test (the `git` tier for `GitCli`, the unit tier for the others).\n"
    "\n",
    "edit 13",
)
t = replace_once(
    t,
    "every read port `<Port>` has a fake `Fake<Port>` in `tests/fakes/`; and every mock",
    "every read port `<Port>` has a fake `Fake<Port>` in `tests/fakes/`; only the ports the profile lists as edges need a fake; a read port that is not an edge has none, and is never mocked; and every mock",
    "edit 14",
)
TESTING.write_text(t)
print("applied 14 edits")
PYEOF
```

Edit map, for the reviewer (labels in the script): edit 1 `AGENTS.md:42`; edit 2 index `:23`; edit 3 index `:29`;
edit 4 section 1 `:38`; edit 5 section 3.2 `:75`; edit 6 is no change (section 4 has no "state the fakes start
with"); edit 7 section 5.2 `:194`; edit 8 section 5.2 `:203`; edit 9 section 6 `:240-279`; edit 10 section 7 `:288`;
edit 11 section 8 intro `:301`; edits 12a/12b section 8.1 `:308`, `:310`; edit 13 section 8.4 `:364-369`; edit 14
section 9 `:395`.

- [ ] **Step 4: Run the script**

```bash
python3 /tmp/rc02/apply.py
git diff --stat
```

Expected: `applied 14 edits`, then

```
 AGENTS.md               |  6 +++-
 docs/project/testing.md | 74 ++++++++++++++++---------------------------------
 2 files changed, 29 insertions(+), 51 deletions(-)
```

If the script stops with `edit N: expected 1 match, found 0`, the file differs from the base `558c9074`: run
`git diff 558c9074 -- AGENTS.md docs/project/testing.md`, find the part that carries the same role, adjust only that
edit's old text, and name the deviation in the commit body (spec, "Error paths"). Do not change any new text.

- [ ] **Step 5: GREEN: checks P1 and P2**

```bash
grep -n "Fake<Port>\|faked" AGENTS.md docs/project/testing.md
echo "--- P2"
grep -n "state the fakes start with\|Fakes and mocks\|How a fake stays honest\|a fake is kept honest" AGENTS.md docs/project/testing.md
```

Expected for P1, exactly four hits, each naming an edge or qualified by the `stand-ins` clause:

```
AGENTS.md:43:  included, wired by `bootstrap/` (`wired_app` in `tests/fakes/edges.py`). Only an edge is faked: the `claude` CLI and
AGENTS.md:44:  every other child process, `git`, the clock and sleeping, random ids (`Fake<Port>` in the fakes folder, one per edge
docs/project/testing.md:246:| the outside world, and answers, or passes time (an edge the code under test depends on) | a fake in `tests/fakes/`, named `Fake<Port>`, one per port, scripted by the test | ...
docs/project/testing.md:369:- `stand-ins`: ... every read port `<Port>` has a fake `Fake<Port>` in `tests/fakes/`; only the ports the profile lists as edges need a fake; a read port that is not an edge has none, and is never mocked; ...
```

Expected for P2: nothing after `--- P2`.

- [ ] **Step 6: Checks P3 and the section boundaries**

```bash
grep -n "^- \[\[#\|^  - \[\[#" docs/project/testing.md | sed 's/.*\[\[#\(.*\)\]\]/\1/' > /tmp/rc02/index.txt
grep "^##" docs/project/testing.md | sed 's/^#* //' > /tmp/rc02/headings.txt
grep -vxFf /tmp/rc02/headings.txt /tmp/rc02/index.txt; echo "unresolved index entries above (expect none)"
grep -n "^## 6\.\|^### 8\.4" docs/project/testing.md
sed -n '252,259p;336,346p' docs/project/testing.md
```

Expected: no line before `unresolved index entries above (expect none)`; the headings are
`240:## 6. Edges, fakes and mocks` and `341:### 8.4 How an edge fake stays honest`; the `sed` view shows the
"A failure of the outside world..." paragraph, one blank line, `## 7. Data`; then the `> [!IMPORTANT]` box of 8.3, one
blank line, `### 8.4 How an edge fake stays honest`, one blank line, its one paragraph, one blank line, `## 9. Guards`.

- [ ] **Step 7: Check P4 (word for word) and P5 (scope)**

Print the design lines and read each replaced part beside them:

```bash
git show f649c345:docs/superpowers/specs/2026-12-09-real-code-tests-design.md | sed -n '100,104p;113p;117,121p;125p;129,153p;157p;161,162p;166,171p;173,174p'
git diff -U0 -- AGENTS.md docs/project/testing.md
git diff --stat 558c9074
```

Expected: every `+` line of the diff is the design's text with the `> ` prefix gone and, in `testing.md`, its wrapped
lines joined with one space; no word, backtick, `**` or `|` differs. Two `+` lines are not design quotes and are
expected: the 5.2 litmus (edit 8: only "the state the fakes start with" became "the state the real stores start with
and what the edges answer") and the section 8 intro (edit 11: "how a fake is kept honest against its port" became "how
an edge fake stays honest"); plus the two index lines. `git diff --stat 558c9074` lists only `AGENTS.md`,
`docs/project/testing.md`, the spec and the plan.

- [ ] **Step 8: Gates (P6-P8)**

```bash
uv run ruff check
uv run xarch check --strict 2>&1 | grep -E "^OK|violation"
timeout 900 uv run pytest -q 2>&1 | tail -1
```

Expected: `All checks passed!`; `OK: no violations`; `N passed`, the same `N` as Step 1. If `xarch check` reports a
docs or file mismatch for either file, stop and report it; do not edit the profile.

- [ ] **Step 9: Remove the throwaway script**

```bash
rm -r /tmp/rc02
git status --short
```

Expected: only ` M AGENTS.md` and ` M docs/project/testing.md` (the spec and plan are already committed by the
workflow; if they show as untracked, leave them alone and do not add them).

- [ ] **Step 10: Commit**

Replace `<hex>` with the value kept in Step 1. If Step 4 needed an adjusted old text, add one line per deviation to the
body before the trailers.

```bash
git add AGENTS.md docs/project/testing.md
git commit -F - <<'MSGEOF'
docs: tests run real code and fake only the edges

AGENTS.md and docs/project/testing.md state the rule of the real-code
tests design (sections 3.2 and 3.3) word for word: a test runs real
code wired by bootstrap/, and fakes only the edges; disk and SQLite are
real, in the sandbox folder.

testing.md: sections 1, 3.2, 5.2, 6, 7, 8.1, 8.4 and 9 take the
design's text; the 8.4 index entry is renamed.

Deviations from the plan, the file wins:
- the index entry of section 6 is renamed too, so its link follows the
  renamed heading;
- section 4 is unchanged: its examples do not say "the state the fakes
  start with";
- the section 8 intro names 8.4 by its new title, "how an edge fake
  stays honest".

The worked example under the 8.1 table is left for plan Task 78.

Plan-Hash: <hex>
Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
MSGEOF
git log -1 --format='%h %s %(trailers:key=Plan-Hash)'
```

Expected: the commit is created; the last line prints its short hash, the subject and `Plan-Hash: <hex>`.

---

## Self-review against the spec

- Edits 1-14: edit 1 is the script's `edit 1`; edits 2-5 and 7-14 are its labels of the same numbers (12 as 12a and
  12b); edit 6 is "no change", stated in the edit map and the commit body.
- P1-P8: P1 and P2 in Step 5, P3 in Step 6, P4 and P5 in Step 7, P6-P8 in Step 8.
- Deviations of edits 2, 6 and 11 are named in the commit body; no `Dropped:` list.
- Out of scope: the 8.1 worked example and `[!NOTE]`, the profile and its templates, every other document and all code
  are untouched; Step 7's `git diff --stat 558c9074` shows it.
- The script was dry-run against the base `558c9074` while writing this plan: it printed `applied 14 edits`, the
  diffstat of Step 4, the P1 hits of Step 5, no P2 hit, every index entry resolved, `xarch check --strict` gave
  `OK: no violations` and `tests/architecture` passed; the files were then restored.
<!-- task-pipeline: validated -->
