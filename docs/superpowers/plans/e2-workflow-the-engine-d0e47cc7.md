# E2 workflow: the engine reads the note, end to end — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Before the `review` phase's gates run, the engine reads the note a card declares (`Output: note <path>`) in the card's worktree and binds it as `note_file`; the done comment of a note card names the note's absolute path.

**Architecture:** `AgentRunnerService` (workflow module) gains a keyword `files: Files` and one private `_gate_values` that wraps `gate_values` and, only for a phase named `review` of a card that declares a note and has a worktree, sets `note_file = {"path", "size"}` read through `Files`; both gate sites (`_judge` and `adopt`) call it. `WalkService.walk` puts `results["note"] = {"path": <absolute>}` on the summary of a note card. `compose_done` (runs module) adds one `note: <path>` line after `commits:` when `results["note"]["path"]` is a non-empty string. The three wiring sites of the runner constructor pass `files=ports.files`.

**Tech Stack:** Python 3.13, pytest (logic, service and use-case tiers, `pytest-xdist`), real git, `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/e2-workflow-the-engine-d0e47cc7.md` (copied in full in the section "The spec" below).

## The spec (copied verbatim from `docs/superpowers/specs/e2-workflow-the-engine-d0e47cc7.md`, headings one level down)

## E2: the engine reads the note, end to end (design spec)

Card `d0e47cc7`, plan task E2 of the live board plan (Milestone 1, Story E, the note card). Parent design:
`docs/superpowers/specs/2026-12-26-live-board-design.md` on the branch `docs/live-board-spec` (read with
`git show docs/live-board-spec:<path>`), section 5, lines 89-102. Parent plan:
`docs/superpowers/plans/2026-12-26-live-board.md` on the same branch, "Global constraints" lines 19-37, task E1 lines
237-250, task E2 lines 252-264.

### 1. Goal

E1 taught `review_gate` and `review_commits_gate` to accept a present note in place of commits, through the two
parameters `card_details` and `note_file`. Nothing supplies `note_file` yet, so today a note card with no commit is
blocked like any other card. After this card:

1. Before the `review` phase's gates run, the engine reads the declared note in the card's worktree and binds the
   result as `note_file` (design §5, lines 96-99; plan lines 258-259).
2. The done comment of a note card names the note's absolute path (design §5, lines 100-102; plan lines 256-257).

### 2. Inherited constraints

| Constraint | Source |
|---|---|
| The declaration is one description line, exactly `Output: note <path>`, relative and inside the worktree; `note_path(card_details)` (E1) is the only parser. | design §5 line 95; plan lines 241-242 |
| The note is read "before the `review` gates run", "in the card's worktree". | design §5 lines 96-97 |
| `note_file` is `{"path", "size"}`, read through `Files`, `size` `None` when it is not a file; a link that leaves the worktree counts as missing. No other card pays a read. | plan lines 258-259 |
| A missing or empty note blocks at `implement`; a dirty tree blocks; a card with commits is judged as any card. (E1 gate logic, unchanged here.) | design §5 lines 97-99; plan lines 243-246 |
| The note stays in the worktree; a run never removes it; an ignored file survives every git step. The done comment names the absolute path. | design §5 lines 100-102 |
| Keeping the note on the board is out of scope (open question 4: "In the worktree for now"). | design §9 line 180; card "Out of scope" |
| No `#` comments in `unlit/` or `tests/`; docstrings state the contract only. | plan line 28 |
| Tests run real code wired by `bootstrap/`; only edges are faked; no wall-clock wait. A use case's test is one Given/When/Then table with an `id` per row. | plan lines 29-31; card "Repo rules" |
| A task that changes a constructor also changes the wired test rigs that build it. | plan lines 32-34 (applies here to `AgentRunnerService`) |
| Run `uv run xarch where <path>` before creating a file; never loosen the profile, a guard, a gate or an existing test. | plan lines 25-27 |
| Temporary files only through `tmp_path` or `tempfile`; `tests/recordings/` never edited. | plan line 35 |
| At most about 300 lines of code and tests and about ten files (this card about 250). | plan line 23; plan line 257 |
| Gates green at the end: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`. | plan line 21 |

### 3. Where the work goes (from explore)

- The `review` phase is an **agent** phase (`bundled_workflows.py:76-81`, gates `review_blockers`, `review`,
  `plan_hash`; `GATE_FALLBACKS` swaps `review` for `review_commits` in a flow with no `docs_commit`). Its gate values are
  built in `unlit/modules/workflow/application/services/agent_runner.py`, at two sites: `_judge` (after a launched
  attempt) and `adopt` (a reused recorded attempt). Both call `gate_values(context, phase.name, result)`.
  `gate_evaluation.py` only runs gates and does not change.
- `card_details` is already in the context (`subtask_context`, a reserved key), so it binds today. `note_file` is the
  missing value.
- `AgentRunnerService` holds no `Files` today. It gains a keyword `files: Files` (the port
  `unlit/modules/workflow/application/ports/files.py`, wired as `ports.files`; `WalkService` already takes it).
- The `Files` port **does not change**: `real_path`, `is_file` and `read_bytes` are enough to answer the size. (The
  card allows a port change only if a size read is missing; `len(read_bytes(...))` behind `is_file` is that read. D2's
  `remove` stays.)
- `unlit/modules/runs` imports nothing from `unlit.modules.workflow`, so the done comment cannot parse the card. The
  absolute note path reaches `compose_done` through the walk's `results`, put there by `WalkService` (workflow module),
  which can call `note_path`.

### 4. Behavior

#### 4.1 `note_file` for the `review` gates (`AgentRunnerService`)

When the runner evaluates the gates of an agent phase, in `run` (each `ok` attempt) and in `adopt`:

- **Read condition.** The phase's name is exactly `review`, `note_path(context.get("card_details"))` is a string, and
  `context.get("worktree")` is not `None`. In every other case the gate table is exactly what it is today: no
  `note_file` key is added and `Files` is not called. This is "no other card pays a read".
- **Value.** With `W = Path(context["worktree"])` and `P` the declared path, the gate table is `gate_values(...)` with
  `note_file` set (over any `note_file` the context already holds) to:
  - `path`: `str(W / P)`, the worktree joined with the declared path as written. The worktree path in the context is
    absolute (the runs module places worktrees with `worktree_for`), so this is the note's absolute path.
  - `size`:
    - `None` when `files.real_path(W / P)` is not inside `files.real_path(W)` (a symbolic link, of the note or of a
      folder on its way, that leads out of the worktree counts as missing);
    - `None` when `files.is_file(W / P)` is `False` (missing, a folder);
    - `None` when `files.read_bytes(W / P)` raises any `OSError` (for example a permission refusal);
    - else the byte length of the file, an `int` (`0` for an empty file).
- **Freshness.** The note is read again at every gate evaluation of `review` (each attempt, and adoption). A note
  written or removed between two attempts is judged as it is at that attempt.
- **Never raises** on account of the note: every file-system failure becomes `size: None`, which E1's gates then block
  at `implement` (`the card declares a note at <P>, but it is missing or empty`).
- What the gates decide from `note_file` is E1's contract and does not change here: present note (size > 0), zero
  commits, clean tree → warn `note card: no commit, note at <P>`; missing or empty → blocked `implement`; dirty tree →
  blocked `tests`; commits → judged by trailers.

Docstrings of `run` and `adopt` (or the class docstring) gain one contract sentence each describing the `note_file`
binding above.

#### 4.2 The note's path in the walk's results (`WalkService`)

After the engine walk returns, when `note_path(cmd.card)` is a string and the subtask's `worktree_path` is not `None`,
the summary's `results` gains the entry `"note": {"path": str(Path(worktree_path) / P)}`, the same absolute path as
§4.1. It is set whatever the summary's status, so it holds on a resumed walk that did not run `review` again. An
existing `results["note"]` (a declared phase named `note`) is kept and not overwritten. A plain card gets no `note`
entry. No file is read for this entry. The `walk` docstring gains one sentence stating this.

#### 4.3 The done comment (`compose_done`)

`unlit/modules/runs/application/logic/comments.py`, `compose_done`:

- When `results.get("note")` has a `path` (by key or attribute, as `_field` reads) that is a non-empty `str`, one line
  `note: <path>` is added directly after the `commits:` line (after `branch:` when there is no `commits:` line), with
  every `[[` broken as `_unlink` does (the path comes from person-written card text).
- With no such entry the comment is byte for byte what it is today. Every existing golden body in `test_comments.py`,
  `test_card_outcome_comment.py` and `test_card_run_service.py` stays as it is.
- The `_render` cap and the advice lines do not change. The advice reader already skips the `note` entry (its keys are
  not exactly `ok` and `feedback`).
- The docstring's list of present-only lines gains "the note path".

#### 4.4 Error paths summary

| Input | Observable result |
|---|---|
| Note card, note present and not empty, zero commits, clean tree | run ends `done`; the run's warnings carry the gate's `note card: no commit, note at <P>`; the done comment has `note: <W>/<P>` |
| Note card, note missing | run ends `escalated` at `review`, detail naming gate `review` and `the card declares a note at <P>, but it is missing or empty` |
| Note card, note empty (0 bytes) | as missing |
| Note card, `<P>` is a folder | as missing |
| Note card, `<P>` is a link (or under a linked folder) that leads out of the worktree, even to a real non-empty file | as missing |
| Note card, `<P>` is a link to a non-empty file inside the worktree | as present |
| Note card, the note cannot be read (`OSError`) | as missing; nothing raises |
| Note card with commits | judged as any card (E1); the done comment still has the `note:` line |
| Plain card, zero commits | escalated at `review` with today's `branch <b> has no commits on top of <base> — implementation produced nothing to ship.` |
| Any phase other than `review`, any card | gate table unchanged; no read |

### 5. Out of scope

- Keeping the note on the board, or copying it anywhere (design open question 4, line 180; card "Out of scope").
- Any other card's gate values, and any phase's gate values other than `review` (card "Out of scope").
- The gate logic itself, `note_path`, and the warn/block texts: task E1 (plan lines 237-250), already on this branch.
- The escalation and cancel comments: unchanged; only the done comment names the note.
- `docs/project/engine-deviations.md` and the engine test map: task F1 (plan lines 266-279).
- A size read on the `Files` port and its adapter (not needed, §3).
- Every board-loop and stale-document task (Stories A and D) and Milestone 2.
- Release, tag, version bump, reinstall, push (design §7 line 115; card rules).

### 6. Tests

Run only: `uv run pytest -q tests/modules/workflow/application/services/test_agent_runner.py
tests/modules/runs/application/logic/test_comments.py tests/modules/runs/application/services/test_card_run_service.py`,
plus `uv run ruff check` and `uv run xarch check --strict` (card STEP LIMIT RULE).

#### 6.1 `tests/modules/runs/application/services/test_card_run_service.py` (use-case tier)

Why this tier: these are the card's end-to-end contracts ("the engine reads the note, end to end"): the real board, the
real walk, real git worktrees and the real comment outbox, wired by `bootstrap/` through `a_board`; only the agent
(`ScriptedAgent` plays) is faked. They prove that `note_file` reaches the bundled `review` gate, that the warning lands
in the run's payload, and that the done comment is posted with the note line.

Setup the planner needs:
- The subtask's description is set to a text with the line `Output: note notes/e2.md` through the real board (as
  `test_lane_service.py` does with `unlit(w, "update", <id>, "--description", ...)`, or the board port directly).
- The note is written by an `implement` play `Acts(effect=..., then=Passes())` whose effect writes, in
  `worktree_of(w)`, a `.gitignore` holding `notes/` and the file `notes/e2.md` with non-empty text; the `implement`
  play then commits what is not ignored.
- The `review` play is `Answers({"commit_count": 0, "tagged_count": 0, "porcelain": ""})`, so the gate sees zero
  commits and a clean tree whatever the real branch holds.

Tests (the five names come from the card; the first three may be rows of one Given/When/Then table, each with an `id`,
if the planner keeps the card's names as the row ids; otherwise four separate tests):

1. `test_a_note_card_with_its_note_and_no_commit_ends_done_with_a_warning`: the payload `status` is `done`, its
   `warnings` hold the gate warning naming `note card: no commit, note at notes/e2.md` (the exact text as
   `GateEvaluationService` words a gate warning), and the three rows are `done`.
2. `test_a_note_card_without_its_note_escalates_at_review`: same card and review play, the `implement` play writes no
   note; the payload is `escalated`, `failed_phase` `review`, the detail names `the card declares a note at
   notes/e2.md, but it is missing or empty` and the block at `implement`.
3. `test_a_plain_card_with_no_commit_still_escalates_at_review`: no description line, the same review play; escalated
   at `review` with today's no-commits detail. Pins that no other card changes.
4. `test_the_done_comment_of_a_note_card_names_the_note`: the posted done comment of test 1's run equals the expected
   body line for line, with `commits: 0` and `note: <worktree_of(w)>/notes/e2.md` after it. Proves §4.2 and §4.3
   together through the real lane.
5. `test_an_ignored_note_is_still_in_the_worktree_after_the_card_is_done`: after test 1's run, the file
   `worktree_of(w) / "notes/e2.md"` exists with the text the effect wrote, and real `git status --porcelain --ignored`
   in the worktree reports it ignored (`!! notes/`). Proves design §5 lines 100-101.

#### 6.2 `tests/modules/workflow/application/services/test_agent_runner.py` (service tier)

Why this tier: the read rules of §4.1 (link out, folder, empty, plain card, other phase, adoption) need many file-system
shapes; building each through a full card run would be slow and would hide which rule failed. `a_wired_rig` runs the
real `AgentRunnerService` with real `Files` (`ports.files`) over files under the rig's paths; only the agent is faked.

- `a_wired_rig` passes `files=ports.files` to the constructor (carry: the constructor changed).
- One table test, for example `test_the_review_gates_get_the_note_read_in_the_worktree`, with a `review` agent phase
  (built like `spec_phase`, `name="review"`, `role="reviewer"`) whose one gate is a test-local function
  `def sees(note_file: object = "unbound") -> dict[str, str]` returning `{"warn": f"note_file={note_file!r}"}`, and a
  context of `CONTEXT_AT` plus `card_details` with or without the declaration. Observable: the runner's `warnings`.
  Rows (`id`s):
  - `present`: `{"path": "<WT>/notes/e2.md", "size": <bytes>}`;
  - `empty`: size `0`;
  - `missing`: size `None`;
  - `a_folder`: size `None`;
  - `link_inside`: link to a non-empty file in the worktree, size its length;
  - `link_out_of_the_worktree`: link to a non-empty file outside `WT`, size `None`;
  - `under_a_linked_folder_out`: `notes` a link to a folder outside `WT`, size `None`;
  - `plain_card`: no declaration, the gate sees `'unbound'` (no `note_file` key);
  - `not_the_review_phase`: a note card on a phase named `explore`, `'unbound'`.
- One adoption row or test: `adopt` of a recorded `review` attempt of a note card binds the same `note_file` (uses the
  existing `Source`/`_recorded` helpers).
- If the rig needs its phase plays keyed by `review`, the planner extends `a_wired_rig` with a phase name argument
  without changing its default.

#### 6.3 `tests/modules/runs/application/logic/test_comments.py` (logic tier)

Why this tier: `compose_done` is pure; its line order, the `[[` breaking and the absent case are cheapest and clearest
as golden bodies.

- New table test, for example `test_a_done_comment_names_the_note_after_the_commits` (`id`s): `with_commits` (the line
  after `commits: 3`), `without_a_commits_line` (after `branch:`), `breaks_links` (a path holding `[[`), `no_note`
  (unchanged body), `blank_path` (no line), `path_not_a_string` (no line).

#### 6.4 Carried tests (changed contract, updated, not loosened)

- `tests/modules/workflow/application/wired.py`: the one `AgentRunnerService(...)` build (the `agent_runner` closure, near line 266) passes
  `files=ports.files`.
- `tests/modules/workflow/application/services/test_agent_runner.py`: `a_wired_rig` passes `files=ports.files`.
- `unlit/bootstrap/app.py`: the one `AgentRunnerService(...)` build (the `agent_runner` closure, near line 717) passes `files=ports.files`
  (production wiring, not a test).
- No existing assertion changes: every existing card is plain, so no gate table, results or done comment changes.

### 7. Files and size

| File | Change | ~lines |
|---|---|---|
| `unlit/modules/workflow/application/services/agent_runner.py` | `files` keyword; `note_file` for `review` in `_judge` and `adopt`; docstring | 40 |
| `unlit/modules/workflow/application/services/walk_service.py` | `results["note"]` for a note card; docstring | 12 |
| `unlit/bootstrap/app.py` | pass `files` to the build | 1 |
| `unlit/modules/runs/application/logic/comments.py` | the `note:` line; docstring | 8 |
| `tests/modules/workflow/application/wired.py` | pass `files` | 2 |
| `tests/modules/workflow/application/services/test_agent_runner.py` | rig carry, table, adoption | 75 |
| `tests/modules/runs/application/logic/test_comments.py` | table | 30 |
| `tests/modules/runs/application/services/test_card_run_service.py` | five tests and helpers | 90 |

About 260 lines, 4 non-test files. No new file is created. `walk_service.py` and `app.py` are not in the card's file
list: `walk_service.py` is where the card's text can reach the runs module's results (§3), and `app.py` builds the
constructor that changed.

### 8. Review focus for the planner

1. A link that leads out of the worktree through a folder on the way, not only through the last part: compare real
   paths of the whole note path against the real worktree.
2. A worktree path that is itself reached through a link: compare `real_path` to `real_path`, never a real path to a
   written one, or every note in a linked worktree reads as outside.
3. An unreadable note (`PermissionError`) must not end the phase `failed` with an exception; it is `size: None`.
4. A user `extra_context` holding `note_file` must not stand in for the read on a note card (the read wins) and changes
   nothing for a plain card (E1's gate ignores `note_file` without a declaration).
5. A resumed walk that skips `review` still names the note in the done comment (§4.2 sets it after any walk).

---

## Global Constraints

- Gates green at the end of every task: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict` (while iterating, run only the files each task names, under `timeout`).
- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` stay); docstrings state the contract only.
- Tests run real code wired by `bootstrap/`; only edges are faked; no wall-clock wait. A use case's test is one Given/When/Then table with an `id` per row.
- A task that changes a constructor also changes the wired test rigs that build it (here `AgentRunnerService`: `unlit/bootstrap/app.py`, `tests/modules/workflow/application/wired.py`, `a_wired_rig` in `tests/modules/workflow/application/services/test_agent_runner.py`).
- Run `uv run xarch where <path>` before creating a file (this plan creates none); never loosen the profile, a guard, a gate or an existing test.
- Temporary files only through `tmp_path` or `tempfile` (the sandbox of `tests/fakes/edges.py` is `tempfile`-made); `tests/recordings/` is never edited.
- At most about 300 lines of code and tests and about ten non-test files; this plan changes about 290 lines and 4 non-test files.
- `note_path(card_details)` (E1, `unlit/modules/workflow/application/logic/note_card.py`) is the only parser of the declaration; the gate logic of E1 (`review_gate`, `review_commits_gate`) does not change.
- The `Files` port (`unlit/modules/workflow/application/ports/files.py`) does not change.
- Every commit message ends with the trailer `Plan-Hash: <plan_hash>`, the value your brief's `## plan_hash` section gives (hand commits on a card branch need it).
- No release, tag, version bump, reinstall or push.

## Review Focus

1. A symbolic link that leaves the worktree through a folder on the way (`notes -> /elsewhere`), not only through the note itself, must read as missing (`size: None`). Pinned by row `under_a_linked_folder_out` in Task 2.
2. A worktree path that is itself reached through a link must not make every note read as outside: real path is compared to real path. Pinned by row `a_linked_worktree` in Task 2.
3. An unreadable note (`PermissionError` from `read_bytes`) must not end the phase `failed` with an exception; it is `size: None`. Pinned by `test_an_unreadable_note_reads_as_missing_and_nothing_raises` in Task 2.
4. A `note_file` already in the context (a user's `extra_context`) must not stand in for the read on a note card. Pinned by row `the_read_wins_over_the_context` in Task 2.
5. A resumed walk still names the note in the summary's results, so the done comment still has the `note:` line. Pinned by row `a resumed walk names the note too` in Task 3.

## File structure

| File | Responsibility | Task |
|---|---|---|
| `unlit/modules/runs/application/logic/comments.py` | `compose_done` adds the `note:` line | 1 |
| `tests/modules/runs/application/logic/test_comments.py` | golden table for the `note:` line | 1 |
| `unlit/modules/workflow/application/services/agent_runner.py` | `files` keyword; `note_file` for the `review` gates in `run` and `adopt` | 2 |
| `unlit/bootstrap/app.py` | passes `files=ports.files` to the runner | 2 |
| `tests/modules/workflow/application/wired.py` | passes `files=ports.files` to the runner | 2 |
| `tests/modules/workflow/application/services/test_agent_runner.py` | rig carry; read-rule table; adoption test | 2 |
| `unlit/modules/workflow/application/services/walk_service.py` | `results["note"]` on a note card's summary | 3 |
| `tests/modules/workflow/application/services/test_walk_service.py` | table: note card, plain card, resumed note card | 3 |
| `tests/modules/runs/application/services/test_card_run_service.py` | the end-to-end contracts (five tests of spec §6.1) | 4 |

---

### Task 1: the done comment names the note

**Files:**
- Modify: `unlit/modules/runs/application/logic/comments.py` (`compose_done`, lines 192-236)
- Test: `tests/modules/runs/application/logic/test_comments.py` (append at the end of the file)

**Interfaces:**
- Consumes: nothing from other tasks.
- Produces: `compose_done(*, run_id, card_id, results, branch, resumed_at)` (signature unchanged) reads `results.get("note")` and, when its `path` (by key or attribute, through `_field`) is a non-empty `str`, adds the line `note: <path>` with every `[[` broken. Task 3 puts `results["note"] = {"path": str}`; Task 4 checks the posted body.

- [ ] **Step 1: Write the failing test**

Append to `tests/modules/runs/application/logic/test_comments.py` (the helpers `done`, `done_results`, `golden_done_lines` and the dataclass `AResult`, which has a `path` field, already exist in this file):

```python
NOTE_AT = "/sandbox/repo/.claude/worktrees/m12/task-x-476f1040/notes/e2.md"


def with_line(lines: list[str], index: int, line: str) -> list[str]:
    return [*lines[:index], line, *lines[index:]]


def without_a_review() -> dict:
    return {name: value for name, value in done_results().items() if name != "review"}


NO_REVIEW_LINES = [
    "unlit · done · run r1",
    "branch: m12/task-x-476f1040",
    "Plan-Hash: abcd1234",
    "spec: docs/superpowers/specs/s.md",
    "plan: docs/superpowers/plans/p.md",
    "verified: `uv run pytest`",
    "unlit-key: r1/card-476f1040/done",
]


@pytest.mark.parametrize("results, lines", [
    pytest.param({**done_results(), "note": {"path": NOTE_AT}}, with_line(golden_done_lines(), 3, f"note: {NOTE_AT}"),
                 id="with_commits"),
    pytest.param({**without_a_review(), "note": {"path": NOTE_AT}}, with_line(NO_REVIEW_LINES, 2, f"note: {NOTE_AT}"),
                 id="without_a_commits_line"),
    pytest.param({**done_results(), "note": {"path": "/wt/[[abc]]/e2.md"}},
                 with_line(golden_done_lines(), 3, "note: /wt/[ [abc]]/e2.md"), id="breaks_links"),
    pytest.param({**done_results(), "note": AResult(path=NOTE_AT)}, with_line(golden_done_lines(), 3, f"note: {NOTE_AT}"),
                 id="read_by_attribute"),
    pytest.param(done_results(), golden_done_lines(), id="no_note"),
    pytest.param({**done_results(), "note": {"path": ""}}, golden_done_lines(), id="blank_path"),
    pytest.param({**done_results(), "note": {"path": 7}}, golden_done_lines(), id="path_not_a_string"),
])
def test_a_done_comment_names_the_note_after_the_commits(results, lines):
    assert done(results=results).body == "\n".join(lines)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/logic/test_comments.py -k names_the_note`
Expected: FAIL in rows `with_commits`, `without_a_commits_line`, `breaks_links`, `read_by_attribute` (the body has no `note:` line); the other three rows PASS.

- [ ] **Step 3: Write minimal implementation**

In `unlit/modules/runs/application/logic/comments.py`, `compose_done`, replace:

```python
    commits = _field(review, "commit_count")
    if commits is not None:
        lines.append(f"commits: {commits}")
    plan_hash = _field(results.get("implement"), "plan_hash") or _field(results.get("docs_commit"), "plan_hash")
```

with:

```python
    commits = _field(review, "commit_count")
    if commits is not None:
        lines.append(f"commits: {commits}")
    note = _field(results.get("note"), "path")
    if isinstance(note, str) and note:
        lines.append(f"note: {_unlink(note)}")
    plan_hash = _field(results.get("implement"), "plan_hash") or _field(results.get("docs_commit"), "plan_hash")
```

and in its docstring replace:

```
    Each line is present only when its source is: the branch always; the resume point, the review's commit count,
    the Plan-Hash (`implement`'s, else `docs_commit`'s), the spec path, the plan path (`plan`'s, else
```

with:

```
    Each line is present only when its source is: the branch always; the resume point, the review's commit count,
    the note path (the `path` of `results["note"]`, when a non-empty string, with every `[[` broken), the Plan-Hash
    (`implement`'s, else `docs_commit`'s), the spec path, the plan path (`plan`'s, else
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/logic/test_comments.py tests/modules/runs/application/logic/test_card_outcome_comment.py`
Expected: PASS (every existing golden body unchanged).

- [ ] **Step 5: Lint and architecture**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/application/logic/comments.py tests/modules/runs/application/logic/test_comments.py
git commit -m "feat(runs): the done comment names the note of a note card

Plan-Hash: <plan_hash>"
```

---

### Task 2: the `review` gates get `note_file`, read in the worktree

**Files:**
- Modify: `unlit/modules/workflow/application/services/agent_runner.py` (imports; class docstring; `__init__`; `adopt` line with `gate_values`; `_judge`; three new private methods)
- Modify: `unlit/bootstrap/app.py:717-721` (the `agent_runner` closure)
- Modify: `tests/modules/workflow/application/wired.py:266-270` (the `agent_runner` closure)
- Test: `tests/modules/workflow/application/services/test_agent_runner.py` (imports; `a_wired_rig` near line 320; append at the end of the file)

**Interfaces:**
- Consumes: `note_path(card_details: object) -> str | None` (E1, `unlit/modules/workflow/application/logic/note_card.py`); the `Files` port methods `real_path(path: Path) -> Path`, `is_file(path: Path) -> bool`, `read_bytes(path: Path) -> bytes`.
- Produces: `AgentRunnerService.__init__(..., slots: SlotWaitService, files: Files, cancelled: Callable[[], bool] | None = None)` — `files` is a required keyword. The gate table of a phase named `review` holds `note_file: {"path": str, "size": int | None}` (keys in that order) when the card declares a note and the context's `worktree` is not `None`.

- [ ] **Step 1: Carry the constructor in the test rig (it will fail to build until Step 4)**

In `tests/modules/workflow/application/services/test_agent_runner.py`, `a_wired_rig`, replace:

```python
                               notices=ports.journal if notices is None else notices,
                               slots=SlotWaitService(ports.slots, ports.journal, w.fakes.sleeper))
```

with:

```python
                               notices=ports.journal if notices is None else notices,
                               slots=SlotWaitService(ports.slots, ports.journal, w.fakes.sleeper),
                               files=ports.files if reads is None else reads(ports.files))
```

and, in the same function's signature, replace:

```python
                notices: Notices | None = None, governed: str | None = None) -> WiredRig:
```

with:

```python
                notices: Notices | None = None, governed: str | None = None,
                reads: Callable[[Any], Any] | None = None) -> WiredRig:
```

(`reads` wraps the real `Files` port for one test; `Callable` and `Any` are already imported.)

In `tests/modules/workflow/application/wired.py`, replace:

```python
            clock=fakes.clock, settings=settings, sleeper=fakes.sleeper, stop=stop, recorded=ports.recorded,
            notices=ports.journal, slots=slot_wait,
        )
```

with:

```python
            clock=fakes.clock, settings=settings, sleeper=fakes.sleeper, stop=stop, recorded=ports.recorded,
            notices=ports.journal, slots=slot_wait, files=ports.files,
        )
```

- [ ] **Step 2: Write the failing tests**

In `tests/modules/workflow/application/services/test_agent_runner.py`, add `from unittest.mock import Mock` directly after `from typing import Any`, and change `from tests.fakes.edges import DATA, wired_app` to `from tests.fakes.edges import DATA, SANDBOX, wired_app`. Then append at the end of the file:

```python
NOTE = "notes/e2.md"
NOTE_AT = WT / NOTE
NOTE_TEXT = "findings\n"
OUTSIDE = SANDBOX / "outside"
LINKED_WT = SANDBOX / "linked-worktree"
DECLARED = {**CONTEXT_AT, "card_details": {"description": f"Output: note {NOTE}"}}
PRESENT = {"path": str(NOTE_AT), "size": len(NOTE_TEXT)}
ABSENT = {"path": str(NOTE_AT), "size": None}


def sees(note_file: object = "unbound") -> dict[str, str]:
    return {"warn": f"note_file={note_file!r}"}


def review_phase() -> AgentPhase:
    return explore(sees, name="review", role="reviewer", result=None, retry=None)


def saw(value: object, phase: str = "review") -> str:
    return f"phase {phase!r} gate 'sees' warned: note_file={value!r}"


def write(path: Path, text: str = NOTE_TEXT) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def a_note() -> None:
    write(NOTE_AT)


def an_empty_note() -> None:
    write(NOTE_AT, "")


def no_note() -> None:
    WT.mkdir(parents=True)


def a_folder_at_the_note() -> None:
    NOTE_AT.mkdir(parents=True)


def a_link_inside() -> None:
    write(WT / "real.md")
    NOTE_AT.parent.mkdir(parents=True)
    NOTE_AT.symlink_to(WT / "real.md")


def a_link_out() -> None:
    write(OUTSIDE / "e2.md")
    NOTE_AT.parent.mkdir(parents=True)
    NOTE_AT.symlink_to(OUTSIDE / "e2.md")


def a_linked_folder_out() -> None:
    write(OUTSIDE / "e2.md")
    WT.mkdir(parents=True)
    (WT / "notes").symlink_to(OUTSIDE)


def a_linked_worktree() -> None:
    write(NOTE_AT)
    LINKED_WT.symlink_to(WT)


@pytest.mark.parametrize("arrange, phase, context, then", [
    pytest.param(a_note, review_phase(), DECLARED, saw(PRESENT), id="present"),
    pytest.param(an_empty_note, review_phase(), DECLARED, saw({"path": str(NOTE_AT), "size": 0}), id="empty"),
    pytest.param(no_note, review_phase(), DECLARED, saw(ABSENT), id="missing"),
    pytest.param(a_folder_at_the_note, review_phase(), DECLARED, saw(ABSENT), id="a_folder"),
    pytest.param(a_link_inside, review_phase(), DECLARED, saw(PRESENT), id="link_inside"),
    pytest.param(a_link_out, review_phase(), DECLARED, saw(ABSENT), id="link_out_of_the_worktree"),
    pytest.param(a_linked_folder_out, review_phase(), DECLARED, saw(ABSENT), id="under_a_linked_folder_out"),
    pytest.param(a_linked_worktree, review_phase(), {**DECLARED, "worktree": LINKED_WT},
                 saw({"path": str(LINKED_WT / NOTE), "size": len(NOTE_TEXT)}), id="a_linked_worktree"),
    pytest.param(no_note, review_phase(), {**DECLARED, "note_file": {"path": "elsewhere", "size": 99}}, saw(ABSENT),
                 id="the_read_wins_over_the_context"),
    pytest.param(a_note, review_phase(), CONTEXT_AT, saw("unbound"), id="plain_card"),
    pytest.param(a_note, explore(sees, result=None, retry=None), DECLARED, saw("unbound", "explore"),
                 id="not_the_review_phase"),
])
def test_the_review_gates_get_the_note_read_in_the_worktree(stack, arrange, phase, context, then):
    rig = a_wired_rig(stack, (EXITS_0,))
    arrange()

    rig.agent.run(phase, context, RENDERED)

    assert rig.agent.warnings == [then]


def test_an_unreadable_note_reads_as_missing_and_nothing_raises(stack):
    def refusing(real: Any) -> Mock:
        return Mock(wraps=real, **{"read_bytes.side_effect": PermissionError(13, "Permission denied")})

    rig = a_wired_rig(stack, (EXITS_0,), reads=refusing)
    a_note()

    rig.agent.run(review_phase(), DECLARED, RENDERED)

    assert rig.agent.warnings == [saw(ABSENT)]


def test_adopting_a_recorded_review_reads_the_note_again(stack):
    rig = a_wired_rig(stack, source=Source(phase="review"))
    a_note()

    adopted = rig.agent.adopt(review_phase(), DECLARED, source_run=SOURCE_RUN, floor=0)

    assert (adopted, rig.agent.warnings) == (Adopted(None, 1, SOURCE_RUN), [saw(PRESENT), reused(1, "review")])
```

Notes for the engineer: the unreadable note is a test of its own, with the real `Files` wrapped in a `Mock` whose `read_bytes` raises `PermissionError`, because a `chmod 0` file is still readable by root and `xarch check --strict` fails on any skipped test (and `AGENTS.md` forbids skipping one): never mark a row `skipif`. The rig keys its plays by `explore`, and `RENDERED` heads every brief `# phase: explore`, so the scripted agent plays `EXITS_0` for the `review` phase too (an `ok` attempt with no result, as `spec_phase()` rows already do). `explore(...)` overrides its own `name`, `role`, `result` and `retry` from its keywords. `Source`, `SOURCE_RUN`, `reused` and `Adopted` already exist in this file. `wired()` makes `REPO` but not `WT`; each arrange makes what it needs. The sandbox is emptied before every test by the autouse fixture in `tests/modules/workflow/application/conftest.py`, so `OUTSIDE` and `LINKED_WT` start absent.

- [ ] **Step 3: Run tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/services/test_agent_runner.py`
Expected: FAIL — every test errors with `TypeError: AgentRunnerService.__init__() got an unexpected keyword argument 'files'`.

- [ ] **Step 4: Write the implementation**

In `unlit/modules/workflow/application/services/agent_runner.py`:

Add two imports, in sorted place:

```python
from unlit.modules.workflow.application.logic.note_card import note_path
```

(after the `near_limit` import) and

```python
from unlit.modules.workflow.application.ports.files import Files
```

(after the `agent_launcher` port import).

After the imports, one blank line below them and two above `class AgentRunnerService` (ruff's isort and formatter ask for exactly that), add:

```python
NOTE_PHASE = "review"
"""The phase whose gates are bound with `note_file` for a card that declares a note."""
```

Replace the class docstring:

```python
    """Runs one agent phase of a card to a terminal outcome.

    `warnings` starts empty and collects, across calls, every gate warning, every one-shot redispatch, every
    usage-limit wait, every attempt that ran near its limit and every reused or declined recorded attempt.
    """
```

with:

```python
    """Runs one agent phase of a card to a terminal outcome.

    `warnings` starts empty and collects, across calls, every gate warning, every one-shot redispatch, every
    usage-limit wait, every attempt that ran near its limit and every reused or declined recorded attempt.

    The gates of the phase named `NOTE_PHASE`, at each evaluation in `run` and in `adopt`, are bound with `note_file`
    set, over any `note_file` the context holds, when `note_path(context["card_details"])` declares a note and
    `context["worktree"]` is not `None`: `{"path": str(<worktree> / <declared path>), "size": <size>}`, the note read
    again through `files` at that evaluation. `<size>` is the file's length in bytes, or `None` when the real place of
    the note path is not inside the real place of the worktree, when no regular file is there, or when reading it
    raises an `OSError`; nothing about the note raises. Any other phase or card is bound from the context and the
    result alone, and `files` is not called.
    """
```

In `__init__`, replace:

```python
        slots: SlotWaitService,
        cancelled: Callable[[], bool] | None = None,
    ) -> None:
```

with:

```python
        slots: SlotWaitService,
        files: Files,
        cancelled: Callable[[], bool] | None = None,
    ) -> None:
```

and replace:

```python
        self._slots = slots
        self._cancelled = cancelled
```

with:

```python
        self._slots = slots
        self._files = files
        self._cancelled = cancelled
```

In `adopt`, replace:

```python
        gates = self._gates.evaluate(phase, gate_values(context, phase.name, verdict.result), self.warnings)
        if gates.kind == "fail" and gates.detail is not None:
            return self._decline(phase.name, attempt.n, source_run, gates.detail["message"])
```

with:

```python
        gates = self._gates.evaluate(phase, self._gate_values(context, phase.name, verdict.result), self.warnings)
        if gates.kind == "fail" and gates.detail is not None:
            return self._decline(phase.name, attempt.n, source_run, gates.detail["message"])
```

In `_judge`, replace:

```python
        gates = self._gates.evaluate(phase, gate_values(context, phase.name, verdict.result), self.warnings)
        if gates.kind == "fail" and gates.detail is not None:
            return Verdict("gate_failed", detail=gates.detail["message"], result=verdict.result)
```

with:

```python
        gates = self._gates.evaluate(phase, self._gate_values(context, phase.name, verdict.result), self.warnings)
        if gates.kind == "fail" and gates.detail is not None:
            return Verdict("gate_failed", detail=gates.detail["message"], result=verdict.result)
```

Add these three methods directly after `_judge`:

```python
    def _gate_values(self, context: Mapping[str, Any], phase_name: str, result: Any) -> dict[str, Any]:
        values = gate_values(context, phase_name, result)
        declared = note_path(context.get("card_details")) if phase_name == NOTE_PHASE else None
        worktree = context.get("worktree")
        if declared is not None and worktree is not None:
            values["note_file"] = self._note_file(Path(worktree), declared)
        return values

    def _note_file(self, worktree: Path, declared: str) -> dict[str, Any]:
        path = worktree / declared
        return {"path": str(path), "size": self._note_size(worktree, path)}

    def _note_size(self, worktree: Path, path: Path) -> int | None:
        try:
            if not self._files.real_path(path).is_relative_to(self._files.real_path(worktree)):
                return None
            if not self._files.is_file(path):
                return None
            return len(self._files.read_bytes(path))
        except OSError:
            return None
```

In `unlit/bootstrap/app.py`, the `agent_runner` closure, replace:

```python
            settings=settings, sleeper=sleeper, stop=stop, recorded=ports.recorded, notices=ports.journal,
            slots=slot_wait, cancelled=ThreadBridge.cancelled,
        )
```

with:

```python
            settings=settings, sleeper=sleeper, stop=stop, recorded=ports.recorded, notices=ports.journal,
            slots=slot_wait, files=ports.files, cancelled=ThreadBridge.cancelled,
        )
```

(`ports` there is the workflow ports object whose `files` the `WalkService` build a few lines below already passes.)

- [ ] **Step 5: Run tests to verify they pass**

Run: `timeout 600 uv run pytest -q -n 4 tests/modules/workflow/application/services/test_agent_runner.py tests/modules/workflow/application/services/test_walk_service.py`
Expected: PASS, nothing skipped.

- [ ] **Step 6: Lint and architecture**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/workflow/application/services/agent_runner.py unlit/bootstrap/app.py \
  tests/modules/workflow/application/wired.py tests/modules/workflow/application/services/test_agent_runner.py
git commit -m "feat(workflow): the review gates get the declared note, read in the worktree

Plan-Hash: <plan_hash>"
```

---

### Task 3: the walk's results name the note

**Files:**
- Modify: `unlit/modules/workflow/application/services/walk_service.py` (imports; `walk` docstring and its last lines; one new static method)
- Test: `tests/modules/workflow/application/services/test_walk_service.py` (imports; append at the end of the file)

**Interfaces:**
- Consumes: `note_path(card_details: object) -> str | None` (E1); `WalkSubtask.card: Card | None` and `WalkSubtask.subtask.worktree_path: Path | None`.
- Produces: after `walk`, `summary.results["note"] == {"path": str(Path(worktree_path) / <declared path>)}` for a note card with a worktree, whatever the summary's status; an existing `results["note"]` is kept. Task 1's `compose_done` reads it; Task 4 checks it end to end.

- [ ] **Step 1: Write the failing test**

In `tests/modules/workflow/application/services/test_walk_service.py`, add `WT` to the import from `tests.modules.workflow.application.wired` (it becomes `from tests.modules.workflow.application.wired import REPO, WT, Wired, running, walk_service`) and `CARD` is already imported from `tests.modules.workflow.application.task_walk`. Append at the end of the file:

```python
NOTE = "notes/e2.md"
NOTE_CARD = CARD.model_copy(update={"description": f"The findings go to a note.\nOutput: note {NOTE}"})


def a_fresh_walk(card: Any) -> tuple[Wired, dict[str, Any]]:
    return tasking(), {"card": card}


def a_walk_resumed_after_a_crash(card: Any) -> tuple[Wired, dict[str, Any]]:
    w = tasking(plays={"plan": [Acts(crash), Passes()]})
    headed(w)
    with pytest.raises(Crash):
        walk(w, card=card)
    return w, {"card": card, "resume_from": saved(w)}


@pytest.mark.parametrize("arrange, card, note", [
    pytest.param(a_fresh_walk, NOTE_CARD, {"path": str(WT / NOTE)}, id="a note card's walk names its note"),
    pytest.param(a_fresh_walk, CARD, None, id="a plain card's walk names no note"),
    pytest.param(a_walk_resumed_after_a_crash, NOTE_CARD, {"path": str(WT / NOTE)}, id="a resumed walk names the note too"),
])
def test_the_summary_names_the_declared_note(arrange, card, note):
    w, changes = arrange(card)

    summary = walked(w, **changes)

    assert summary.results.get("note") == note
```

(`tasking`, `headed`, `walk`, `saved`, `Crash`, `crash`, `Acts`, `Passes`, `walked` and `Any` are already imported or defined in this file. `WT` is `SUBTASK.worktree_path`. No note file exists in these walks; the entry is the declared path and reads no file.)

- [ ] **Step 2: Run test to verify it fails**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/services/test_walk_service.py -k names_the_declared_note`
Expected: FAIL in the two note-card rows (`None != {'path': '.../notes/e2.md'}`); the plain-card row PASSES.

- [ ] **Step 3: Write minimal implementation**

In `unlit/modules/workflow/application/services/walk_service.py`, add `from pathlib import Path` after `from functools import partial`, and add

```python
from unlit.modules.workflow.application.logic.note_card import note_path
```

after the `limit_wait` import.

In `walk`, replace:

```python
        summary.resumed_at = resumed_at
        return summary
```

with:

```python
        summary.resumed_at = resumed_at
        note = self._note(cmd)
        if note is not None:
            summary.results.setdefault("note", note)
        return summary
```

Add this static method directly after `_unverified`:

```python
    @staticmethod
    def _note(cmd: WalkSubtask) -> dict[str, str] | None:
        declared = note_path(cmd.card)
        worktree = cmd.subtask.worktree_path
        if declared is None or worktree is None:
            return None
        return {"path": str(Path(worktree) / declared)}
```

In the `walk` docstring, replace its last sentence:

```
        has no `verify` phase, one `NO_VERIFICATION` warning naming the subtask's branch. The engine's `EngineError` and
        `JournalBusy` propagate.
        """
```

with:

```
        has no `verify` phase, one `NO_VERIFICATION` warning naming the subtask's branch. When `cmd.card` declares a note
        (`note_path`) and the subtask has a worktree, the summary's `results` holds `"note": {"path": str(<worktree> /
        <declared path>)}`, whatever its status, unless it already holds a `"note"` entry; no file is read for it. The
        engine's `EngineError` and `JournalBusy` propagate.
        """
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/services/test_walk_service.py`
Expected: PASS.

- [ ] **Step 5: Lint and architecture**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/workflow/application/services/walk_service.py \
  tests/modules/workflow/application/services/test_walk_service.py
git commit -m "feat(workflow): the walk's results name the note a card declares

Plan-Hash: <plan_hash>"
```

---

### Task 4: the engine reads the note, end to end

**Files:**
- Test: `tests/modules/runs/application/services/test_card_run_service.py` (imports; append at the end of the file)

**Interfaces:**
- Consumes: Task 1 (`note:` line), Task 2 (`note_file` for the bundled `review` gate `review_gate`), Task 3 (`results["note"]`); the existing helpers of this file: `a_board`, `run_card`, `rows`, `payload`, `done_comment`, `worktree_of`, `branch_of`, `SUBTASK`; `git` from `tests.modules.runs.application.wired`.
- Produces: nothing for other tasks.

This task adds no production code: these are the card's use-case contracts over the real board, real walk, real git worktree and real comment outbox; only the agent is scripted. Before Task 2 the first test would have escalated (no `note_file` was bound); before Task 1 and Task 3 the fourth would have had no `note:` line.

- [ ] **Step 1: Write the tests**

In `tests/modules/runs/application/services/test_card_run_service.py`, add `import contextlib` before `import os`, add `from typer.testing import CliRunner` directly after `import pytest`, in the same third-party group, and change `from tests.fakes.scripted_agent import Answers, Play, ScriptedAgent` to `from tests.fakes.scripted_agent import Acts, Answers, Play, ScriptedAgent`. Append at the end of the file:

```python
NOTE = "notes/e2.md"
NOTE_TEXT = "The findings of this card.\n"
NOTE_CARD = f"The findings go to a note, not to code.\nOutput: note {NOTE}\n"
ZERO_COMMITS = Answers({"commit_count": 0, "tagged_count": 0, "porcelain": ""})
NOTE_WARNING = f"phase 'review' gate 'review_gate' warned: note card: no commit, note at {NOTE}"
NOTE_MISSING = (
    "phase 'review' gate 'review_gate' failed: blocked=implement,"
    f" detail=the card declares a note at {NOTE}, but it is missing or empty"
)


def no_commits(w: Wired) -> str:
    return (
        "phase 'review' gate 'review_gate' failed: blocked=implement,"
        f" detail=branch {branch_of(w)} has no commits on top of main — implementation produced nothing to ship."
    )


def described(w: Wired, text: str) -> None:
    """The subtask's description set to `text` through the real command line, as a person sets it."""
    with contextlib.chdir(w.repository):
        result = CliRunner().invoke(w.app.cli, ["update", w.ids[SUBTASK], "--description", text], obj=w.app)
    assert result.exit_code == 0, result.output


def wrote_the_note(w: Wired) -> None:
    """In the card's worktree: `notes/` ignored by `.gitignore`, and the note written there."""
    worktree = worktree_of(w)
    with (worktree / ".gitignore").open("a", encoding="utf-8") as ignore:
        ignore.write("notes/\n")
    (worktree / "notes").mkdir()
    (worktree / NOTE).write_text(NOTE_TEXT, encoding="utf-8")


def a_note_card(*, declared: bool = True, writes: bool = True) -> Wired:
    """The board of `a_board`; with `declared` the subtask declares `NOTE`; with `writes` its `implement` writes the
    ignored note before committing; its `review` answers zero commits and a clean tree."""
    w = a_board()
    if declared:
        described(w, NOTE_CARD)
    if writes:
        w.agent.plays["implement"] = [Acts(lambda: wrote_the_note(w))]
    w.agent.plays["review"] = [ZERO_COMMITS]
    return w


def note_done_comment(w: Wired) -> str:
    lines = done_comment(w).split("\n")
    lines[lines.index("commits: 2")] = f"commits: 0\nnote: {worktree_of(w) / NOTE}"
    return "\n".join(lines)


def ends_done_with_the_note_warning(w: Wired) -> tuple[dict[str, Any], tuple[str, ...]]:
    return payload(w, "done", warnings=[NOTE_WARNING]), ("done", "done", "done")


def ends_escalated_without_the_note(w: Wired) -> tuple[dict[str, Any], tuple[str, ...]]:
    return payload(w, "escalated", failed_phase="review", detail=NOTE_MISSING), ("escalated", "escalated", "escalated")


def ends_escalated_with_no_commits(w: Wired) -> tuple[dict[str, Any], tuple[str, ...]]:
    return payload(w, "escalated", failed_phase="review", detail=no_commits(w)), ("escalated", "escalated", "escalated")


@pytest.mark.parametrize("declared, writes, expect", [
    pytest.param(True, True, ends_done_with_the_note_warning,
                 id="a_note_card_with_its_note_and_no_commit_ends_done_with_a_warning"),
    pytest.param(True, False, ends_escalated_without_the_note, id="a_note_card_without_its_note_escalates_at_review"),
    pytest.param(False, False, ends_escalated_with_no_commits, id="a_plain_card_with_no_commit_still_escalates_at_review"),
])
def test_a_card_run_judges_the_declared_note(declared, writes, expect):
    w = a_note_card(declared=declared, writes=writes)

    answer = run_card(w)

    expected_payload, expected_rows = expect(w)
    assert (list(answer.items()), rows(w)) == (list(expected_payload.items()), expected_rows)


def test_the_done_comment_of_a_note_card_names_the_note():
    w = a_note_card()

    run_card(w)

    assert w.posts()[SUBTASK] == [note_done_comment(w)]


def test_an_ignored_note_is_still_in_the_worktree_after_the_card_is_done():
    w = a_note_card()

    run_card(w)

    worktree = worktree_of(w)
    assert (
        (worktree / NOTE).read_text(encoding="utf-8"),
        "!! notes/" in git(worktree, "status", "--porcelain", "--ignored").splitlines(),
    ) == (NOTE_TEXT, True)
```

Notes for the engineer:
- `w.agent.plays` is the scripted agent's own mutable dict, so plays set after `a_board()` take effect; the `implement` effect runs inside the launch, after the `worktree` step made the real worktree. `Acts` plays `Passes()` after its effect, which commits everything not ignored (`IMPLEMENTATION.md` and `.gitignore`), so the tree is clean and `done_comment(w)`'s `Plan-Hash` (the branch tip's trailer) is still the right one.
- The review's `Answers` fixes `commit_count`, `tagged_count` and `porcelain`; its `plan_hash` is still the real one, so the `plan_hash` gate stays silent and the only warning is `NOTE_WARNING`.
- The gate is named in messages by its function name, `review_gate` (as `REVIEW_DETAIL` in this file names `review_blockers_gate`), and a failed verdict renders its keys sorted: `blocked=implement, detail=...`.

- [ ] **Step 2: Run the tests**

Run: `timeout 600 uv run pytest -q -n 4 tests/modules/runs/application/services/test_card_run_service.py`
Expected: PASS, every existing test included (their cards declare no note, so no payload, gate table or done comment changed).

If the first row fails with `escalated` and `NOTE_MISSING`, `note_file` is not reaching the gate: check that Task 2's `_gate_values` is used by `_judge`, and that the walk's `card_details` holds the description (`described` ran before `run_card`).

- [ ] **Step 3: Full gates**

Run: `timeout 1200 uv run pytest -q -n 4 && uv run ruff check && uv run xarch check --strict`
Expected: all three green.

- [ ] **Step 4: Commit**

```bash
git add tests/modules/runs/application/services/test_card_run_service.py
git commit -m "test(runs): a note card's run reads its note, warns, and names it in the done comment

Plan-Hash: <plan_hash>"
```

---

## Self-review

**Spec coverage.**
- §4.1 read condition (phase `review`, declared note, worktree not `None`; otherwise table unchanged, no read) — Task 2, rows `plain_card`, `not_the_review_phase`; implementation `_gate_values`.
- §4.1 value: `path` = worktree joined with the declared path — rows `present`, `a_linked_worktree`; `size` `None` for a link out (last part or folder on the way), not a file, `OSError`; byte length otherwise, `0` when empty — rows `link_out_of_the_worktree`, `under_a_linked_folder_out`, `a_folder`, `missing`, `present`, `empty`, `link_inside`.
- §4.1 the read wins over a context `note_file` — row `the_read_wins_over_the_context`.
- §4.1 freshness and adoption — `test_adopting_a_recorded_review_reads_the_note_again` (the note is read at adoption time, after the recorded attempt); each attempt calls `_judge`, which calls `_gate_values`.
- §4.1 never raises — `_note_size` catches every `OSError`; `test_an_unreadable_note_reads_as_missing_and_nothing_raises`.
- §4.1 docstring — the class docstring paragraph of Task 2 (the spec allows the class docstring).
- §4.2 `results["note"]` whatever the status, kept when present, none for a plain card, no read — Task 3 (`setdefault`, three rows, one of them resumed).
- §4.3 `note:` line after `commits:`, after `branch:` without it, `[[` broken, absent case byte for byte, blank and non-string skipped, attribute read, docstring — Task 1.
- §4.4 error table — Task 4 rows (done with warning, missing escalates, plain escalates with today's detail), Task 2 rows (empty, folder, links) and the unreadable-note test, Task 4 test 4 (note line), test 5 (note survives, ignored). "Note card with commits judged as any card" is E1's gate logic, unchanged and tested by E1.
- §6.1 five tests — Task 4 (the first three as one table whose ids are the card's names, then tests 4 and 5).
- §6.2 table, adoption, rig carry — Task 2 (the rig did not need a phase-name argument: `RENDERED` heads the brief `# phase: explore`).
- §6.3 table — Task 1 (plus a `read_by_attribute` row).
- §6.4 carries — Task 2 Steps 1 and 4 (`wired.py`, `a_wired_rig`, `app.py`).
- §8 review focus 1-5 — the Review Focus section; each has its pinning row.
- Added beyond §6: `tests/modules/workflow/application/services/test_walk_service.py` (Task 3), the cheapest place to pin §4.2 and review focus 5 directly; about 25 lines, inside the 300-line budget.

**Placeholder scan.** No "TBD"/"TODO"/"similar to". `<plan_hash>` in the commit steps is the value from the engineer's brief, stated in Global Constraints.

**Type consistency.** `note_path(card_details: object) -> str | None` (E1) is used by Task 2 and Task 3; `files: Files` keyword in Task 2's constructor matches the three build sites; `note_file` keys `path` then `size` match `saw(PRESENT)` reprs; `results["note"]` is `{"path": str}` in Task 3 and read by `_field(..., "path")` in Task 1; `NOTE = "notes/e2.md"` is the same in Tasks 2-4.

**Review Focus.** Five lines, each pinned by a named row in the task that owns the code.
<!-- task-pipeline: validated -->
