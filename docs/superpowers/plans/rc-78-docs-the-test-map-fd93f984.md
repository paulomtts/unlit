# RC.78 The test map and the audit name real-code tests: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Every living document (`docs/project/`, the test map, the audit's test-quality dimension, `CLAUDE.md`,
`AGENTS.md`) agrees with the rule "tests run real code and fake only the edges": no sentence names a removed fake, a
port test, or the old "a read port is faked" rule as the present state.

**Architecture:** Documentation only. No file under `unlit/` or `tests/` changes. Each sentence that names a removed
fake (`FakeFiles`, `FakeBoardPort`, `FakeRepositoryLock`, `FakeRecordedRuns`, `FakeScratch`, `FakeDocumentRepo`,
`FakeContentReview`, `FakeCardRepo`) is rewritten to name what the test runs now (the real files, board, lock or
scratch of a wired program). The audit check TQ4 changes from "a fake unlike its adapter" to "a test that fakes
anything but an edge". The three mechanical meta-tests in `tests/architecture/` keep the test map honest.

**Tech Stack:** Markdown; `grep`; `uv run pytest`, `uv run ruff check`, `uv run xarch check --strict`.

**Spec:** the card (`fd93f984`, below) and, for the rule's wording, the milestone spec
`git show f649c345:docs/superpowers/specs/2026-12-09-real-code-tests-design.md` (sections 3, 4 and 6). This flow has
no spec file of its own; the card is prepended here as the spec.

---

## The card (the spec of this plan)

> **RC.78 docs: the test map and the audit name real-code tests.** Deliverable: docs, the test map and the audit's
> test-quality dimension agree with the new rule. Spec: 6, 3. Plan: Story H, Task 78.
>
> **Files:** Modify: `docs/project/engine-test-map/*.md`, `docs/project/*.md`,
> `.claude/skills/audit/dimensions/test-quality/`, `CLAUDE.md` (only where they name a removed fake, a port test, or
> the old rule)
>
> - Step 1: `grep -rn "Fake[A-Z][A-Za-z]*" docs .claude/skills CLAUDE.md AGENTS.md | grep -v superpowers`. For each hit
>   that names a removed fake: rewrite the sentence to name what the test runs now. History pages (reviews, dated
>   audits) are left as they are.
> - Step 2: `grep -rn "application/ports/test_" docs`. Expected after the edit: nothing.
> - Step 3: In the audit's test-quality dimension, the check for a drifting fake becomes the check of the new rule: a
>   test that fakes anything but an edge is a finding.
> - Step 4: `uv run pytest -q tests/architecture`, gates, then
>   `git commit -m "docs: the test map and the audit name real-code tests"`.
>
> Out of scope: history pages (reviews, dated audits); any code or test.

## Where the code wins over the card (say so in the commit body)

1. **Step 2's grep.** `grep -rn "application/ports/test_" docs` still hits, but only in `docs/superpowers/plans/` and
   `docs/superpowers/specs/`: the plans and specs of earlier cards, which are history and stay as they are (Step 1
   excludes `superpowers` for the same reason). Outside `docs/superpowers/` it already prints nothing. The check this
   plan runs is `grep -rn "application/ports/test_" docs | grep -v superpowers`, expected empty.
2. **`CLAUDE.md` and `AGENTS.md` need no edit.** `AGENTS.md` already carries the new rule (lines 42-46, from plan Task
   2); neither file names a fake or a port test. Step 1's grep proves it.
3. **`docs/project/testing.md` section 6 already carries the new rule** (plan Task 2). Two places in it still state the
   old rule and are edited here: the fire-only bullet of section 5.2 and the helper example of section 8.1.
4. **Lines kept on purpose**, which name a fake that is `am`'s own, a test-local helper of today's code, or a past
   event: `test_comments.md` (`am`'s in-file `FakeBoard`), `test_fake_board.md` (`am`'s `FakeBoard`),
   `test_control.md` (`FakeAgent`, a class in `tests/modules/runstore/adapters/test_live_control.py` today),
   `test_docs_commit.md` (`am`'s `FakeCard`), `test_integration.md` (`am`'s `FakeResolver`, `FakeFactory`,
   `_FakeAdapter`), `test_launcher.md` (`am`'s `_FakeProcess`), `test_locks.md` (says `FakeProjectLocks` "was removed by
   milestone M09"), `test_orchestrate.md` Finding 9 (what card `b97774ca` created at the time).

## Global Constraints

- Gates, all green at the end of the card on its own: `uv run pytest -q`, `uv run ruff check`,
  `uv run xarch check --strict`.
- No file under `unlit/` or `tests/` is edited; `tests/scenario/` and `tests/soak/` are not edited.
- History pages are left as they are: `docs/project/architecture-review-2026-12-08.md`,
  `docs/project/phase-03-review.md`, `docs/superpowers/**`, and any dated audit.
- Every Findings entry of `docs/project/engine-test-map/` still ends with what closes it
  (`tests/architecture/test_findings_name_their_closing.py`): `Closed by card \`<8 hex>\``, `Milestone 3|4|5`,
  `Milestone <n>, the maintainer's call`, `None, by design`, or `Closed by ...](...engine-deviations.md)`.
- Every map row whose verdict is not `left` names tests that exist (`tests/architecture/test_map_rows_name_real_tests.py`);
  no row's `unlit` test column is edited by this card.
- The profile `architecture/unlit/unlit.yaml` and `tests/architecture/test_rules.py` are not edited. No guard, gate or
  test is loosened.
- The edges are the ten of spec section 4.1 (`FakeClock`, `FakeIdSource`, `FakeSleeper`, `FakePolls`, `FakeGitPort`,
  `FakeCommandRunner`, `FakeProcessLauncher`, `FakeProbeRunner`, `FakeDetacher`, `FakeProcesses`) plus
  `Mock(spec=Reexec)`; the bundle is `FakeEdges`. A sentence that names one of these stays.
- The repository is public: no private project name, personal path or personal detail in the new text.
- The card starts no run, never calls `unlit run` or `unlit resume`, and pushes nothing.

## Review Focus

1. **A rewritten Findings entry that no longer ends in its closing.** Expected: every entry still ends with the same
   closing phrase it had (or `None, by design.` where this plan says so). Owned by Task 1, Step 6
   (`test_findings_name_their_closing.py`).
2. **New text that names a test, helper or class that does not exist** (`Scratched`, `SCRATCH`,
   `HarnessRepositoryLock`, `wired`, `BoardModuleBoard`, `test_fakes_are_edges.py`, `fake_git.py`). Expected: each
   resolves to a real file or symbol. Owned by Task 1, Step 5 (the name check).
3. **A per-file finding and its README summary disagreeing after the edit** (`test_worktree.md` 1/3/4,
   `test_board.md` 6, `test_rollup.md` 1, `test_plan_check.md` 1/2, `steps_seam_worktree.md` 2,
   `steps_seam_plan_check.md` 1, `test_dispatch.md` 6). Expected: the README entry says the same present state. Owned
   by Task 1, Step 3 (README edits are listed beside each per-file edit).
4. **A history page or an `am` name rewritten by mistake.** Expected: only the files listed in Task 1 change, and the
   remainder of the fake grep is exactly the list of "Lines kept on purpose". Owned by Task 1, Step 4.
5. **The audit no longer selecting TQ4 or pointing at a missing example.** Expected: the id `TQ4` stays, the
   frontmatter stays valid YAML, and the `**Example:**` line names a heading that exists in `examples.md`. Owned by
   Task 1, Step 5 (the YAML and heading check).

---

### Task 1: The documents agree

**Files:**
- Modify: `docs/project/engine-test-map/README.md` (findings 1, 9, 10, 21, 27, 35, 67, 68 and two paragraphs of
  "Not yet brought over")
- Modify: `docs/project/engine-test-map/test_worktree.md` (Findings 1, 3, 4)
- Modify: `docs/project/engine-test-map/test_integrate_step.md` (Finding 1)
- Modify: `docs/project/engine-test-map/test_board.md` (Finding 6)
- Modify: `docs/project/engine-test-map/test_fake_board.md` (intro, Finding 2)
- Modify: `docs/project/engine-test-map/test_rollup.md` (Finding 1)
- Modify: `docs/project/engine-test-map/test_integration.md` (one row of "Where each name went")
- Modify: `docs/project/engine-test-map/steps_seam_integrate.md` (intro paragraph)
- Modify: `docs/project/engine-test-map/steps_seam_docs_commit.md` (intro paragraph, one row note)
- Modify: `docs/project/board-contract.md` (section 1, section 3 one bullet, section 6)
- Modify: `docs/project/architecture.md` (lines 60, 108, 561)
- Modify: `docs/project/testing.md` (section 5.2 one bullet, section 8.1 example and its note)
- Modify: `.claude/skills/audit/dimensions/test-quality/CHECKLIST.md` (frontmatter, intro, TQ4, closing list)
- Modify: `.claude/skills/audit/dimensions/test-quality/examples.md` (section TQ4)
- Test: `tests/architecture/` (existing meta-tests, not edited)

**Interfaces:**
- Consumes: nothing from other tasks. The names the new text cites, all existing today:
  `tests/fakes/edges.py` (`SANDBOX`, `fake_edges`, `wired_app`), `tests/fakes/fake_git.py` (`FakeGitPort`),
  `tests/modules/workflow/application/wired.py` (`wired`, `no_wait_lock`), `tests/modules/runs/application/wired.py`,
  `tests/modules/workflow/application/services/docs_commit_answers.py` (`Scratched`, `SCRATCH`),
  `unlit/bootstrap/app.py` (`HarnessRepositoryLock`), `tests/acceptance/test_workflow_board.py`,
  `tests/architecture/test_fakes_are_edges.py`, `docs/project/artifacts/guards/fakes-are-edges.md`,
  `tests/git/modules/workflow/adapters/test_git_cli.py`.
- Produces: the audit check `TQ4` named `fake-not-an-edge`, and the `examples.md` heading `## TQ4 fake-not-an-edge`.

Every edit below is an exact replacement: find the **old** text (it occurs once in its file) and replace it with the
**new** text, with the Edit tool. Keep the file's line wrapping as shown (the test map wraps at 120 columns;
`board-contract.md` and `testing.md` put one paragraph on one line).

- [ ] **Step 1: Run the failing check (RED)**

Run:

```bash
grep -rnoE "_?Fake[A-Z][A-Za-z]*" docs .claude/skills CLAUDE.md AGENTS.md | grep -v superpowers \
  | grep -vE ":_?Fake(Clock|IdSource|Sleeper|Polls|GitPort|CommandRunner|ProcessLauncher|ProbeRunner|Detacher|Processes|Edges)$" \
  | sort -u
```

Expected now: 35 lines, among them `board-contract.md:110:FakeBoard`, `architecture.md:561:FakeDocumentRepo`,
`testing.md:301:FakeDocumentRepo`, `steps_seam_integrate.md:8:FakeFiles`, `steps_seam_docs_commit.md:42:FakeScratch`,
`test_board.md:33:FakeBoardPort`, `test_worktree.md:18:FakeRepositoryLock`, `README.md:1141:FakeBoardPort`,
`README.md:1188:FakeRecordedRuns`, `examples.md:68:FakeCardRepo`. This is the failing state.

Also run `grep -rn "application/ports/test_" docs | grep -v superpowers`. Expected: nothing (already true; see "Where
the code wins", item 1).

- [ ] **Step 2: Rewrite the per-module test-map pages**

`docs/project/engine-test-map/test_worktree.md`, Finding 1. Old:

```
   commands in the right order for every state, over `FakeGitPort` and `FakeFiles`. Milestone 5.
```

New:

```
   commands in the right order for every state, over `FakeGitPort` and the real files of a wired program. Milestone 5.
```

`test_worktree.md`, Finding 3. Old:

```
3. **The repository lock is a port with a fake, and no adapter.** `ensure` holds `RepositoryLock` around its
   re-check and its `worktree add`, and the `fast_forward` parameter and the `base_fast_forwarded` key are here. The
   `harness` use case that holds a project lock across a block is `HoldProjectLock` (card `5c5fda84`), but no adapter
   implements `RepositoryLock` over it (only `FakeRepositoryLock` does), and nothing outside the tests builds the
   workflow controller: `unlit/bootstrap/app.py` builds only `BoardModuleBoard`. Milestone 5.
```

New:

```
3. **The repository lock is a port.** `ensure` holds `RepositoryLock` around its re-check and its `worktree add`, and
   the `fast_forward` parameter and the `base_fast_forwarded` key are here. `HarnessRepositoryLock` in
   `unlit/bootstrap/app.py` implements it over the `harness` use case `HoldProjectLock` (card `5c5fda84`); `HR` proves
   the adapter, and `S` runs it in a wired program. Milestone 5.
```

`test_worktree.md`, Finding 4. Old:

```
   `Files.is_folder`; `FakeFiles` has no symlinks, so a symlinked spelling is proved on real disk only (`D`). None, by
   design.
```

New:

```
   `Files.is_folder`; a symlinked spelling is proved on real disk by `D`, whose cases make the symlinks. None, by
   design.
```

`docs/project/engine-test-map/test_integrate_step.md`, Finding 1. Old:

```
   right commands, with the right arguments, in the right order, and read each answer right, for every state, over
   `FakeGitPort` and `FakeFiles`. Every `G` row also proves the base `main` did not move. Milestone 5.
```

New:

```
   right commands, with the right arguments, in the right order, and read each answer right, for every state, over
   `FakeGitPort` and the real files of a wired program. Every `G` row also proves the base `main` did not move.
   Milestone 5.
```

`docs/project/engine-test-map/test_board.md`, Finding 6. Old:

```
6. The fake follows the board's release rule (`FakeBoardPort.resolved`, mirroring `derived_status.py`, which the profile
   keeps `tests/fakes/` from importing): a blocker releases on `done`, `merged`, `canceled` or `archived`, or when it
   has children and all are released, and a blocker id the board does not hold holds the card back. Every case but the
   last runs on the real board (`A`), which refuses to seed an unknown blocker. None, by design.
```

New:

```
6. The board's release rule (`derived_status.py`) is proved on the real board (`A`): a blocker releases on `done`,
   `merged`, `canceled` or `archived`, or when it has children and all are released. The real board refuses to seed a
   blocker id it does not hold, so that case, which only a fake could reach, was dropped as fake-only. None, by design.
```

`docs/project/engine-test-map/test_fake_board.md`, intro. Old:

```
`am`'s `FakeBoard` sat under the real `board.py` in place of the `brd` command: it answered an argv with a
`CompletedProcess` holding `brd`'s JSON envelope. `FakeBoardPort` (`tests/fakes/fake_board_port.py`) stands in for
`BoardPort` itself and answers the records `Card`, `CardNode` and `BoardComment`: it has no argv, no envelope and no
payload keys, and the tests of those are `left`.
```

New:

```
`am`'s `FakeBoard` sat under the real `board.py` in place of the `brd` command: it answered an argv with a
`CompletedProcess` holding `brd`'s JSON envelope. No fake stands in for `BoardPort`: its cases run on the real board,
through `BoardModuleBoard` in a wired program (`A`), which answers the records `Card`, `CardNode` and `BoardComment`.
It has no argv, no envelope and no payload keys, and the tests of those are `left`.
```

`test_fake_board.md`, Finding 2. Old:

```
   `blocked_by` ascending by id. The fake now does both; the board's own rule is pinned by
```

New:

```
   `blocked_by` ascending by id. The fake is gone, and the board's own rule is pinned by
```

`docs/project/engine-test-map/test_rollup.md`, Finding 1. Old:

```
   rollup runs over `FakeBoardPort`, whose lock is one in-process `RLock`. The wired board's `write_lock` is the
```

New:

```
   rollup ran over a fake board, whose lock was one in-process `RLock`. The wired board's `write_lock` is the
```

`docs/project/engine-test-map/test_integration.md`, the row of `am`'s test helpers. Old:

```
| the test file's `Repo`, `FakeResolver`, `FakeFactory`, `_FakeAdapter`, `_RecordingStore`, `_stub_walk`, `_cli_imports` | not brought over | the fakes of `tests/fakes/` stand for them |
```

New:

```
| the test file's `Repo`, `FakeResolver`, `FakeFactory`, `_FakeAdapter`, `_RecordingStore`, `_stub_walk`, `_cli_imports` | not brought over | the real code of a wired program (`tests/modules/runs/application/wired.py`) over the edge fakes of `tests/fakes/` stands for them |
```

`docs/project/engine-test-map/steps_seam_integrate.md`, intro paragraph. Old:

```
Each replay runs on the case folder `/case`: `<case>` is that folder, a `$path` argument is a `Path`, and a called case
runs only its one recorded call (the index of `git_calls`), with git's answers and the files and folders `FakeFiles`
holds scripted by hand in `SCRIPTS`. A raised call is asserted by its class name and its whole message.
```

New:

```
Each replay runs on the case folder `case` under the sandbox, over the real files and repository lock of a wired
program: `<case>` is that folder, a `$path` argument is a `Path`, and a called case runs only its one recorded call (the
index of `git_calls`), with git's answers and the files and folders written into the sandbox scripted by hand in
`SCRIPTS`. A raised call is asserted by its class name and its whole message.
```

`docs/project/engine-test-map/steps_seam_docs_commit.md`, intro paragraph. Old:

```
Each replay holds the case folder `/case` in a fresh `FakeFiles`: `<case>` is that folder, a `repo` step makes its
folder, a `write` step writes its text, and a `card_details` `$object` is a `types.SimpleNamespace`. A raised call is
asserted by its class name and its whole message.
```

New:

```
Each replay holds the case folder `case` under the sandbox, over the real files and scratch of a wired program:
`<case>` is that folder, a `repo` step makes its folder, a `write` step writes its text, and a `card_details`
`$object` is a `types.SimpleNamespace`. A raised call is asserted by its class name and its whole message.
```

`steps_seam_docs_commit.md`, the note of row `the_step_runs_no_forbidden_git_verb_unstamped_drafts`. Old:

```
| the scratch path is `FakeScratch`'s ([engine-deviations.md](../engine-deviations.md)) |
```

New:

```
| the scratch path is `SCRATCH`, which `Scratched` (`tests/modules/workflow/application/services/docs_commit_answers.py`) hands to git in place of the real scratch file's ([engine-deviations.md](../engine-deviations.md)) |
```

- [ ] **Step 3: Rewrite the README summaries to match**

All in `docs/project/engine-test-map/README.md`.

Finding 1 (summary of `test_worktree.md` Finding 1). Old:

```
   repository, the services tier that `WorktreeService` issues the right commands in the right order over `FakeGitPort`
   and `FakeFiles`. The other states of `ensure` stay proved in two halves. Closed by card `67fd98f3`:
```

New:

```
   repository, the services tier that `WorktreeService` issues the right commands in the right order over `FakeGitPort`
   and the real files of a wired program. The other states of `ensure` stay proved in two halves. Closed by card
   `67fd98f3`:
```

Finding 9 (summary of `test_plan_check.md` Finding 1). Old:

```
9. The step on a real file system is proved in two halves: `DiskFiles` on real files, `PlanCheckService` and the
   recording's replay over `FakeFiles`, whose error texts are pinned equal to the real ones. Closed by card `77cfa7d5`:
```

New:

```
9. The step on a real file system was proved in two halves: `DiskFiles` on real files, `PlanCheckService` and the
   recording's replay over a fake of `Files`. Both now run over the real files of a wired program in the sandbox.
   Closed by card `77cfa7d5`:
```

Finding 10 (summary of `test_plan_check.md` Finding 2). Old:

```
10. `am`'s `list=` and `read=` callables are the `Files` port; the tests that injected `read=` put the error in
    `FakeFiles.refused`. None, by design. [test_plan_check.md, Finding 2](test_plan_check.md#findings)
```

New:

```
10. `am`'s `list=` and `read=` callables are the `Files` port; the tests that injected `read=` give the plan mode
    `000`, so the real read refuses it. None, by design. [test_plan_check.md, Finding 2](test_plan_check.md#findings)
```

Finding 21 (summary of `test_rollup.md` Finding 1). Old:

```
21. The rollup runs over `FakeBoardPort`, whose lock is one in-process `RLock`; the wired board's cross-process write
    lock is proved over the real board module by the lock tests of `tests/acceptance/test_workflow_board.py`. Closed
    by card `3f7d3404`. [test_rollup.md, Finding 1](test_rollup.md#findings)
```

New:

```
21. The rollup ran over a fake board whose lock was one in-process `RLock`; it now runs over the real board of a wired
    program, and the wired board's cross-process write lock is proved over the real board module by the lock tests of
    `tests/acceptance/test_workflow_board.py`. Closed by card `3f7d3404`. [test_rollup.md, Finding
    1](test_rollup.md#findings)
```

Finding 27 (summary of `test_board.md` Finding 6, edited in Step 2). Old:

```
27. The fake's release rule is narrower than the board's (it releases a blocker only on `done` and ignores a blocker
    id it does not hold); no shared case depends on the difference. Milestone 4, the maintainer's call.
```

New:

```
27. The board's release rule is proved on the real board alone; the one case only a fake could reach (a blocker id
    the board does not hold) was dropped, as the real board refuses to seed it. None, by design.
```

Finding 35 (summary of `test_dispatch.md` Finding 6). Old:

```
35. `adopt` reads another run through the `RecordedRuns` port, which no adapter implements: only `FakeRecordedRuns`
    does. Closed by card `67fd98f3`: `RunstoreRecordedRuns`, built once in `_workflow`
```

New:

```
35. `adopt` reads another run through the `RecordedRuns` port, which no adapter implemented: only a fake did.
    Closed by card `67fd98f3`: `RunstoreRecordedRuns`, built once in `_workflow`
```

Finding 67 (summary of `steps_seam_worktree.md` Finding 2). Old:

```
67. Of the 8 lock cases, 2 are replayed over `FakeRepositoryLock`; the 6 others observe real threads and the real lock
    and are proved in halves. Closed by card `67fd98f3`:
```

New:

```
67. Of the 8 lock cases, 2 are replayed over the real repository lock; the 6 others observe real threads and the real
    lock and are proved in halves. Closed by card `67fd98f3`:
```

Finding 68 (summary of `steps_seam_plan_check.md` Finding 1). Old:

```
68. The cases are replayed over `FakeFiles`, not on real files. Closed by card `77cfa7d5`: the replay row `one_card_run`
```

New:

```
68. The cases were replayed over a fake of `Files`; they run on real files in the sandbox since card `f2bbad6f`.
    Closed by card `77cfa7d5`: the replay row `one_card_run`
```

"Not yet brought over", the `board.py` bullet. Old:

```
  the records in `domain/board.py`, `BoardError` and `BoardLockError` in `domain/errors.py`; `tests/conftest.py`'s
  fake board as `FakeBoardPort`.
```

New:

```
  the records in `domain/board.py`, `BoardError` and `BoardLockError` in `domain/errors.py`; `tests/conftest.py`'s
  fake board by none: its cases run on the real board (`tests/acceptance/test_workflow_board.py`).
```

The paragraph after the "none" row. Old:

```
README sets them aside as a judgement call (milestone-wide finding 3). `tests/conftest.py` also holds `am`'s fake
board, and that half is `FakeBoardPort` ([test_fake_board.md](test_fake_board.md)).
```

New:

```
README sets them aside as a judgement call (milestone-wide finding 3). `tests/conftest.py` also holds `am`'s fake
board, and that half runs on the real board ([test_fake_board.md](test_fake_board.md)).
```

- [ ] **Step 4: Rewrite `board-contract.md`, `architecture.md` and `testing.md`**

`docs/project/board-contract.md`, section 1, the two lines. Old:

```
This page says exactly what the engine asks of the board today: those six operations and that lock. Phase 02 ports the board. Phase 03 builds the engine against an in-memory fake of the interface.
The interface and the fake are roadmap item 3.7; this page is their source.
```

New:

```
This page says exactly what the engine asks of the board today: those six operations and that lock. Phase 02 ports the board. Phase 03 builds the engine against the interface, and its tests run the real board behind it (section 6).
The interface is roadmap item 3.7; this page is its source.
```

`board-contract.md`, section 3, the `set_status` bullet. Old:

```
which it derives. The fake refuses the same values (section 6).
```

New:

```
which it derives.
```

`board-contract.md`, section 6: replace everything from the heading `## 6. What the fake must do` to the end of the file
(the heading, the three lines under it and the ten bullets, the last being "- It must offer the write lock of section
5: ...") with exactly:

```
## 6. The board in the engine's tests

No fake stands in for the board: the engine's tests run the real board, through `BoardModuleBoard` over the board module's controller and `harness`'s project lock, on a database in the test's sandbox folder, wired by `bootstrap/` ([testing.md](testing.md), section 6).
`tests/acceptance/test_workflow_board.py` proves sections 2 to 5 on it ([engine-test-map/test_board.md](engine-test-map/test_board.md), [engine-test-map/test_fake_board.md](engine-test-map/test_fake_board.md)).
```

`docs/project/architecture.md`, line 60 (the `tests/` line of the tree). Old:

```
fakes/ holds in-memory implementations of ports
```

New:

```
fakes/ holds the fakes of the edge ports (testing.md, section 6)
```

`architecture.md`, line 108. Old:

```
Test fakes in `tests/fakes/` implement ports in memory and are not adapters either.
```

New:

```
Test fakes in `tests/fakes/` stand in for the edge ports only, scripted by the test, and are not adapters either.
```

`architecture.md`, line 561. Old:

```
| test fake | `tests/fakes/` | `Fake` and the port's name | `FakeDocumentRepo` |
```

New:

```
| test fake | `tests/fakes/` | `Fake` and the edge port's name (testing.md, section 6) | `FakeClock` |
```

`docs/project/testing.md`, section 5.2, the first bullet under "Two cases are typical". Old:

```
- A fire-only port (section 6) has nothing to put in `given` and nothing to read back: the test asserts the call on a `Mock(spec=<Port>)`.
```

New:

```
- A fire-only edge port (section 6, `Reexec`) has nothing to put in `given` and nothing to read back: the test asserts the call on a `Mock(spec=<Port>)`. A fire-only port of `unlit`'s own code runs for real, and the test asserts what a real read gives back.
```

`testing.md`, section 8.1, the helper example. Old:

```
# tests/modules/documents/application/helpers.py
def controller(repo: Iterable[Document] = (), review: Allowed | Denied = Allowed(), now: datetime = NOW) -> DocumentController:
    # each argument is a fake's start state
    service = DocumentService(FakeDocumentRepo(repo), FakeContentReview(review), FakeClock(now))
    return DocumentController(service)
```

New:

```
# tests/modules/documents/application/wired.py
@dataclass(frozen=True)
class Wired:
    documents: DocumentController
    app: App

def wired(repo: Iterable[Document] = (), review: Allowed | Denied = Allowed(), now: datetime = NOW) -> Wired:
    # the real app as bootstrap/ wires it; the clock is the one edge this module reads
    app = wired_app(fake_edges(clock=FakeClock(now)))
    # each argument is a start state, written through the real stores and controllers in the sandbox
    for document in repo:
        app.ports.documents.repo.add(document)
    app.moderation.set_review(review)
    return Wired(app.documents, app)

def controller(repo: Iterable[Document] = (), review: Allowed | Denied = Allowed(), now: datetime = NOW) -> DocumentController:
    return wired(repo, review, now).documents
```

`testing.md`, the note under that example. Old:

```
> `controller` is a plain function, not a fixture, so the test calls it directly. A test of one port passes its `given` as the first argument, `controller(given)`, and a test of several passes `controller(**given)`, so both forms of section 5.2 read the same. It follows the service of architecture.md, section 8.4: `DocumentService(repo, review, clock)`.
```

New:

```
> `controller` is a plain function, not a fixture, so the test calls it directly. A test of one store passes its `given` as the first argument, `controller(given)`, and a test of several passes `controller(**given)`, so both forms of section 5.2 read the same. `bootstrap/` builds the service of architecture.md, section 8.4, `DocumentService(repo, review, clock)`, over the real `DbDocumentRepo` and `ModerationContentReview` and the fake clock; `wired(...)` returns the app too, so a test can read the real stores after the call.
```

- [ ] **Step 5: Rewrite the audit's test-quality dimension**

`.claude/skills/audit/dimensions/test-quality/CHECKLIST.md`, frontmatter `description`. Old:

```
description: Audit that every test in `tests/` can fail for a reason — the failure class where no production change would break a test, a test leans on the wall clock, repeats another test's proof or proves its subject at the wrong tier, or runs on a fake that behaves unlike the adapter it stands in for.
```

New:

```
description: Audit that every test in `tests/` can fail for a reason — the failure class where no production change would break a test, a test leans on the wall clock, repeats another test's proof or proves its subject at the wrong tier, or fakes anything but an edge.
```

Frontmatter `principle`. Old:

```
principle: Every test names the production change that would make it fail, proves it once at the cheapest tier that can, never waits on or measures time, and runs on stand-ins that answer as the real thing does.
```

New:

```
principle: Every test names the production change that would make it fail, proves it once at the cheapest tier that can, never waits on or measures time, and runs real code, faking only the edges.
```

Frontmatter, the TQ4 entry of `checks`. Old:

```
  - {id: TQ4, name: fake-unlike-adapter, detection: judgment, scopes: [diff, unit], applies-to: 'tests/**'}
```

New:

```
  - {id: TQ4, name: fake-not-an-edge, detection: judgment, scopes: [diff, unit], applies-to: 'tests/**', guard: 'tests/architecture/test_fakes_are_edges.py: every Fake class in tests/fakes/ is an edge, and an integration test mocks by spec only Reexec'}
```

The principle paragraph under `# test-quality`. Old:

```
**Principle:** every test names the production change that would make it fail, proves it once at the cheapest tier
that can, never waits on or measures time, and runs on stand-ins that answer as the real thing does.
```

New:

```
**Principle:** every test names the production change that would make it fail, proves it once at the cheapest tier
that can, never waits on or measures time, and runs real code, faking only the edges.
```

The end of "Why it matters". Old:

```
engine's state stays true; parity asks whether `unlit` does what `am` did. This axis asks whether each test proves
something, once, at the right tier, on stand-ins that tell the truth.
```

New:

```
engine's state stays true; parity asks whether `unlit` does what `am` did. This axis asks whether each test proves
something, once, at the right tier, over real code.
```

"How to read a finding here". Old:

```
change made and undone, a fake compared with its adapter), never by impression. A suspicion that a test or a map row
```

New:

```
change made and undone, a stand-in traced to the port it fills), never by impression. A suspicion that a test or a map row
```

Section TQ4: replace everything from the heading `### TQ4 fake-unlike-adapter` up to (not including) the heading
`## What this axis leaves to others` with exactly:

```
### TQ4 fake-not-an-edge

A test that fakes anything but an edge. Tests run real code: the real controller, its services and the real adapter
behind every port, other modules included, as `bootstrap/` wires them. Only an edge is faked: the `claude` CLI and every
other child process, `git`, the clock and sleeping, random ids (`docs/project/testing.md`, section 6). Disk and SQLite
are real, in the test's sandbox folder. A stand-in for `unlit`'s own code, for disk or for SQLite proves the stand-in,
not the code, and drifts from the real adapter unnoticed.

**Detection:** judgment

**Guarded:** `tests/architecture/test_fakes_are_edges.py` (in `uv run pytest -q`) holds that every `Fake` class in
`tests/fakes/` is one of the ten edge fakes or the bundle `FakeEdges`, and that an integration test in
`tests/modules/*/application/` mocks by `spec=` only `Reexec` (`docs/project/artifacts/guards/fakes-are-edges.md`).
`stand-ins` (in `uv run xarch check --strict`) holds that each edge port that is read has its fake, and that no read
port is mocked. Left to you: every stand-in those two do not see.

**Look for:** a class written in a test file or a helper outside `tests/fakes/` that fills a port of `unlit`'s own code,
of disk or of SQLite, or subclasses a service or a controller to change what it answers; a `monkeypatch.setattr` on
`unlit`'s own code; a `Mock()` or `MagicMock()` without a spec, or a `Mock(spec=...)` outside
`tests/modules/*/application/`, standing for own code; a service built by hand over stand-ins where the module's
`wired(...)` builds the real one; an edge fake that grew a rule of `unlit`'s own (a rule copied from the code, not an
answer the test scripts).

**Confirm by:** naming the stand-in, the port or the code it replaces, and that port's production adapter; then
showing, by reading the adapter, that it does more than reach the outside world (it runs `unlit`'s own code, or reads
or writes disk or SQLite). The litmus is `docs/project/testing.md`, section 6.

**Fix:** run the real code: build the test's state with the module's `wired(...)` helper over the edge fakes
(`tests/fakes/edges.py`), and assert the `Result` or what a real read gives back. A failure of the outside world is
injected at the edge: a fake edge scripted to fail; else a real condition in the sandbox; else, in the adapter's unit
test, a stub of its `infra/` client. A case that only the stand-in could produce is dropped by name (`Dropped:` in the
commit body, `fake-only`), never kept alive by a new fake.

**Severity:** high when the stand-in answers differently from the real code on a path a test takes; medium otherwise.

**Not a finding:** the edge fakes and `Mock(spec=Reexec)`; the `claude` stand-ins of `tests/acceptance/`; the
controller a `tests/cli/` test injects (the rendering tier's stand-in); a unit test of an adapter that stubs another
module's controller or its own `infra/` client; `tests/scenario/` and `tests/soak/`.

**Example:** `examples.md`, section TQ4 fake-not-an-edge.

```

"What this axis leaves to others": after the line

```
- placement, imports, which tiers may import fakes, the stand-ins rule, `#` comments, skipped or expected-to-fail tests,
  and the pure parts' `uses.never` list: `uv run xarch check --strict`;
```

insert

```
- a `Fake` class in `tests/fakes/` that is not an edge, and a `Mock(spec=...)` in `tests/modules/*/application/` of any
  port but `Reexec`: `tests/architecture/test_fakes_are_edges.py`;
```

and replace the last line of the file. Old:

```
TQ2 has a guard (card AUD.1.3); TQ1, TQ3 and TQ4 have none.
```

New:

```
TQ2 (card AUD.1.3) and TQ4 (`tests/architecture/test_fakes_are_edges.py`) each have a guard for part of the check; TQ1
and TQ3 have none.
```

`.claude/skills/audit/dimensions/test-quality/examples.md`: replace everything from the heading
`## TQ4 fake-unlike-adapter` to the end of the file with exactly:

```
## TQ4 fake-not-an-edge

Positive: the board runs for real. A fake of the board's port held its own copy of the board's rules and drifted
from them: it stored a status the board refuses and answered `blocked_by` out of order
(`docs/project/engine-test-map/test_fake_board.md`, Finding 2). Its cases now run on the real board through
`BoardModuleBoard` (`tests/acceptance/test_workflow_board.py`), and the one case only the fake could reach, a blocker
id the board does not hold, was dropped as `fake-only` (`docs/project/engine-test-map/test_board.md`, Finding 6).
Copy this: run the real adapter, and drop by name what only a stand-in could show.

Positive: a failure injected as a real condition. `am`'s plan-check tests injected a `read=` callable that raised;
`unlit`'s give the plan file mode `000`, so the real read in the sandbox refuses it
(`docs/project/engine-test-map/test_plan_check.md`, Finding 2). Copy this: when no edge fake can fail the call, make
the sandbox refuse it.

Positive: an edge fake that is scripted, not modelled. `FakeGitPort` (`tests/fakes/fake_git.py`) answers each argv
with what the test scripted and records the argv it was asked; it holds no rule of `unlit`'s, so it has nothing to
drift from. What real `git` does with the same argv is proved on real repositories by the git tier
(`tests/git/modules/workflow/adapters/test_git_cli.py`).

Not a finding: the rendering tier's injected controller. A `tests/cli/` test proves only what the terminal shows for a
`Result`, and builds the entry point around the controller it is given (`docs/project/testing.md`, section 1, the
`rendering` row); that controller is the rendering tier's stand-in, not a fake of a port.
```

Then run the name and format checks:

```bash
for p in tests/fakes/edges.py tests/fakes/fake_git.py tests/modules/workflow/application/wired.py \
  tests/modules/runs/application/wired.py tests/modules/workflow/application/services/docs_commit_answers.py \
  tests/acceptance/test_workflow_board.py tests/architecture/test_fakes_are_edges.py \
  docs/project/artifacts/guards/fakes-are-edges.md tests/git/modules/workflow/adapters/test_git_cli.py; do
  test -f "$p" || echo "MISSING $p"; done
grep -q "class HarnessRepositoryLock" unlit/bootstrap/app.py || echo "MISSING HarnessRepositoryLock"
grep -q "class BoardModuleBoard" -r unlit || echo "MISSING BoardModuleBoard"
grep -q "^class Scratched" tests/modules/workflow/application/services/docs_commit_answers.py || echo "MISSING Scratched"
grep -q '^SCRATCH = ' tests/modules/workflow/application/services/docs_commit_answers.py || echo "MISSING SCRATCH"
uv run python -c "import yaml,pathlib;t=pathlib.Path('.claude/skills/audit/dimensions/test-quality/CHECKLIST.md').read_text().split('---')[1];c=yaml.safe_load(t)['checks'];print([x['id']+' '+x['name'] for x in c])"
grep -n "^## TQ4 fake-not-an-edge$" .claude/skills/audit/dimensions/test-quality/examples.md
```

Expected: no `MISSING` line; the Python line prints
`['TQ1 no-failure-story', 'TQ2 wall-clock-budget', 'TQ3 duplicate-or-wrong-tier', 'TQ4 fake-not-an-edge']`; the last
grep prints one line. If `yaml` is not importable in the project environment, use
`uv run --with pyyaml python -c ...` with the same code.

- [ ] **Step 6: Run the check again (GREEN) and the meta-tests**

Run the grep of Step 1 again. Expected: exactly these ten matches, in any order (line numbers may move by the lines
the edits added or removed in the same file):

```
docs/project/engine-test-map/test_comments.md:53:FakeBoard
docs/project/engine-test-map/test_control.md:74:FakeAgent
docs/project/engine-test-map/test_docs_commit.md:36:FakeCard
docs/project/engine-test-map/test_fake_board.md:5:FakeBoard
docs/project/engine-test-map/test_integration.md:62:_FakeAdapter
docs/project/engine-test-map/test_integration.md:62:FakeFactory
docs/project/engine-test-map/test_integration.md:62:FakeResolver
docs/project/engine-test-map/test_launcher.md:39:_FakeProcess
docs/project/engine-test-map/test_locks.md:9:FakeProjectLocks
docs/project/engine-test-map/test_orchestrate.md:106:FakeWorkflowSteps
```

These are the "Lines kept on purpose" above. Any other line is a sentence still to rewrite.

Then:

```bash
grep -rn "application/ports/test_" docs | grep -v superpowers
grep -rnE "Fake[A-Z]|port test|reads back is faked" CLAUDE.md AGENTS.md
timeout 600 uv run pytest -q tests/architecture
```

Expected: the two greps print nothing; the pytest run passes (it holds `test_map_rows_name_real_tests.py`,
`test_findings_name_their_closing.py`, `test_no_wall_clock.py` and `test_fakes_are_edges.py`). If
`test_findings_name_their_closing.py` fails, the entry it names lost its closing phrase: restore the closing exactly as
this plan's new text shows it.

- [ ] **Step 7: Run the gates**

```bash
timeout 600 uv run pytest -q tests/architecture
uv run ruff check
uv run xarch check --strict
```

Do not run the whole suite here: the verify step after the review runs it. Expected: all three green. No file under `unlit/` or `tests/` changed (`git status --short` lists only files under
`docs/project/` and `.claude/skills/audit/dimensions/test-quality/`).

- [ ] **Step 8: Commit**

The card branch's commits carry the `Plan-Hash` trailer of this plan's docs commit; read it with
`git log -1 --format=%B -- docs/superpowers/plans/rc-78-docs-the-test-map-fd93f984.md | grep '^Plan-Hash:'`.

```bash
git add docs/project .claude/skills/audit/dimensions/test-quality
git commit -F - <<'EOF'
docs: the test map and the audit name real-code tests

The test map, board-contract.md, architecture.md and testing.md name what each test runs now (the real files, board,
lock and scratch of a wired program) where they named a removed fake; the README summaries follow their pages. The
audit's TQ4 becomes fake-not-an-edge: a test that fakes anything but an edge is a finding.

Where the code wins over the card: `grep -rn "application/ports/test_" docs` still hits docs/superpowers/ (plans and
specs of earlier cards, history, left as they are); outside it the grep is empty. CLAUDE.md and AGENTS.md needed no
edit. Kept: `am`'s own fake names, the test-local FakeAgent, and the past events in test_locks.md and
test_orchestrate.md.

Plan-Hash: <the value read above>
Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
EOF
```

---

## Self-review against the card

- Card Step 1 (rewrite each sentence naming a removed fake): Task 1, Steps 2 to 4; proved by the grep of Steps 1 and 6.
- Card Step 2 (`application/ports/test_` in docs): Task 1, Steps 1 and 6, with the `superpowers` history excluded
  ("Where the code wins", item 1).
- Card Step 3 (TQ4 becomes the check of the new rule): Task 1, Step 5.
- Card Step 4 (architecture tests, gates, commit): Task 1, Steps 6 to 8.
- `CLAUDE.md`: checked in Step 6, no edit needed ("Where the code wins", item 2).
- The old rule in `testing.md` (sections 5.2 and 8.1) and `architecture.md` (lines 60, 108, 561): Step 4.
- Placeholder scan: every edit gives its exact old and new text; the one value left to read at run time is the
  `Plan-Hash` trailer, with the command that reads it.
- Names: `TQ4 fake-not-an-edge` is the same in the frontmatter, the section heading, the `**Example:**` line and the
  `examples.md` heading.
