# E2: the engine reads the note, end to end (design spec)

Card `d0e47cc7`, plan task E2 of the live board plan (Milestone 1, Story E, the note card). Parent design:
`docs/superpowers/specs/2026-12-26-live-board-design.md` on the branch `docs/live-board-spec` (read with
`git show docs/live-board-spec:<path>`), section 5, lines 89-102. Parent plan:
`docs/superpowers/plans/2026-12-26-live-board.md` on the same branch, "Global constraints" lines 19-37, task E1 lines
237-250, task E2 lines 252-264.

## 1. Goal

E1 taught `review_gate` and `review_commits_gate` to accept a present note in place of commits, through the two
parameters `card_details` and `note_file`. Nothing supplies `note_file` yet, so today a note card with no commit is
blocked like any other card. After this card:

1. Before the `review` phase's gates run, the engine reads the declared note in the card's worktree and binds the
   result as `note_file` (design §5, lines 96-99; plan lines 258-259).
2. The done comment of a note card names the note's absolute path (design §5, lines 100-102; plan lines 256-257).

## 2. Inherited constraints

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

## 3. Where the work goes (from explore)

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

## 4. Behavior

### 4.1 `note_file` for the `review` gates (`AgentRunnerService`)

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

### 4.2 The note's path in the walk's results (`WalkService`)

After the engine walk returns, when `note_path(cmd.card)` is a string and the subtask's `worktree_path` is not `None`,
the summary's `results` gains the entry `"note": {"path": str(Path(worktree_path) / P)}`, the same absolute path as
§4.1. It is set whatever the summary's status, so it holds on a resumed walk that did not run `review` again. An
existing `results["note"]` (a declared phase named `note`) is kept and not overwritten. A plain card gets no `note`
entry. No file is read for this entry. The `walk` docstring gains one sentence stating this.

### 4.3 The done comment (`compose_done`)

`unlit/modules/runs/application/logic/comments.py`, `compose_done`:

- When `results.get("note")` has a `path` (by key or attribute, as `_field` reads) that is a non-empty `str`, one line
  `note: <path>` is added directly after the `commits:` line (after `branch:` when there is no `commits:` line), with
  every `[[` broken as `_unlink` does (the path comes from person-written card text).
- With no such entry the comment is byte for byte what it is today. Every existing golden body in `test_comments.py`,
  `test_card_outcome_comment.py` and `test_card_run_service.py` stays as it is.
- The `_render` cap and the advice lines do not change. The advice reader already skips the `note` entry (its keys are
  not exactly `ok` and `feedback`).
- The docstring's list of present-only lines gains "the note path".

### 4.4 Error paths summary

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

## 5. Out of scope

- Keeping the note on the board, or copying it anywhere (design open question 4, line 180; card "Out of scope").
- Any other card's gate values, and any phase's gate values other than `review` (card "Out of scope").
- The gate logic itself, `note_path`, and the warn/block texts: task E1 (plan lines 237-250), already on this branch.
- The escalation and cancel comments: unchanged; only the done comment names the note.
- `docs/project/engine-deviations.md` and the engine test map: task F1 (plan lines 266-279).
- A size read on the `Files` port and its adapter (not needed, §3).
- Every board-loop and stale-document task (Stories A and D) and Milestone 2.
- Release, tag, version bump, reinstall, push (design §7 line 115; card rules).

## 6. Tests

Run only: `uv run pytest -q tests/modules/workflow/application/services/test_agent_runner.py
tests/modules/runs/application/logic/test_comments.py tests/modules/runs/application/services/test_card_run_service.py`,
plus `uv run ruff check` and `uv run xarch check --strict` (card STEP LIMIT RULE).

### 6.1 `tests/modules/runs/application/services/test_card_run_service.py` (use-case tier)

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

### 6.2 `tests/modules/workflow/application/services/test_agent_runner.py` (service tier)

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

### 6.3 `tests/modules/runs/application/logic/test_comments.py` (logic tier)

Why this tier: `compose_done` is pure; its line order, the `[[` breaking and the absent case are cheapest and clearest
as golden bodies.

- New table test, for example `test_a_done_comment_names_the_note_after_the_commits` (`id`s): `with_commits` (the line
  after `commits: 3`), `without_a_commits_line` (after `branch:`), `breaks_links` (a path holding `[[`), `no_note`
  (unchanged body), `blank_path` (no line), `path_not_a_string` (no line).

### 6.4 Carried tests (changed contract, updated, not loosened)

- `tests/modules/workflow/application/wired.py`: the one `AgentRunnerService(...)` build (the `agent_runner` closure, near line 266) passes
  `files=ports.files`.
- `tests/modules/workflow/application/services/test_agent_runner.py`: `a_wired_rig` passes `files=ports.files`.
- `unlit/bootstrap/app.py`: the one `AgentRunnerService(...)` build (the `agent_runner` closure, near line 717) passes `files=ports.files`
  (production wiring, not a test).
- No existing assertion changes: every existing card is plain, so no gate table, results or done comment changes.

## 7. Files and size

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

## 8. Review focus for the planner

1. A link that leads out of the worktree through a folder on the way, not only through the last part: compare real
   paths of the whole note path against the real worktree.
2. A worktree path that is itself reached through a link: compare `real_path` to `real_path`, never a real path to a
   written one, or every note in a linked worktree reads as outside.
3. An unreadable note (`PermissionError`) must not end the phase `failed` with an exception; it is `size: None`.
4. A user `extra_context` holding `note_file` must not stand in for the read on a note card (the read wins) and changes
   nothing for a plain card (E1's gate ignores `note_file` without a declaration).
5. A resumed walk that skips `review` still names the note in the done comment (§4.2 sets it after any walk).
