# M05.2: the rest of the card rules, and a command that checks a board

Status: written by two design sessions (Fable) on 2026-12-07 for 2026-12-08, against `main` at `54a7499` (M05.1 landed
through pull request 43); the second session checked the first one's draft against the code and finished it. Nobody
could answer questions while it was written: each open question has the conservative answer this spec is built on, and
section 10 lists them all. The owner has since answered question 1: reject it. Every claim about today's code was read in the code; the ones marked *tried* were also run
(a throwaway prototype of section 3 in `CardPreflightService`, then removed).

It covers the rest of roadmap phase 05: what item 5.1 left (section 9 of
`2026-12-07-m051-card-shape-rules-design.md`) and item 5.2. That spec's sections 3 to 6 still hold and are not
repeated: the words *out of play*, *finished*, *open* and *live*, the chain rule, the depth rule, `assert_card_shape`
and where a run calls it.

## 1. What it delivers

Two things, both small:

- **`unlit run --card` refuses a card that is not a subtask.** A story, or a card below a subtask, is refused before
  anything is claimed or written. Today any card with a parent is driven as a task.
- **`unlit check` says whether a board has the shape a run accepts, and plans nothing.** It needs no branch prefix, no
  base branch and no git, judges one milestone or every open one, and answers what the run's own refusal would say.

With these, every kind of run refuses a board the depth rule forbids, and the `setup-milestone` skill has one command to
call in place of reading the tree by eye (item 5.2, section 8). Nothing else of the left list is built (section 2).

## 2. What is built and what is left

| Left by M05.1 (its section 9) | Here | Why |
|---|---|---|
| `run --card` on a card at the wrong depth | **Built** (section 3) | Mechanical, one answer, two reads of the board. *Tried*: it turns two tests of the gate and no recording |
| A command that checks a board without planning a run | **Built** (section 4) | Item 5.2 needs it: the dry run does the same check but asks for a branch prefix and an existing base branch, and a board dry run stops at the first misshapen milestone |
| `setup-milestone` calling it (item 5.2) | **Described, not a card** (section 8) | The skill is in another repository |
| A subtask's blocker outside its story, refused for itself | Left | It needs a decision nobody could give: a blocker may be an issue, a card of another milestone or project, an id the board no longer holds, or a finished card, and the tree a rule reads shows none of these. Today's answer stands: not a link, otherwise ignored |
| Short ids unique within a milestone | Left | Mechanical, but the board mints `uuid4` ids, so the case does not occur in practice; the skill keeps its by-eye note |
| An empty `blocked_by` between stories that should depend; card size | Left for good | Judgement: only the author of the breakdown knows. The skill keeps them (item 5.2's "keeps the judgement") |
| A reorder after branches exist; a changed branch prefix | Left | They need the run store and git, not the board; a different check |
| The check at `unlit add` or `unlit block` time | Left | The board stays free; only a run, or `check`, refuses |
| Any change to the envelope, the events, the store, the role files, `unlit.toml` | None | Not needed |

## 3. The card run's refusal

### 3.1 The rule

`run --card` drives a subtask: a card whose parent is a story, a story being a child of a root card. Read from the card
upward, with the board's `show`:

- the card has no parent: `ParentlessCardError`, as today;
- the card's parent has no parent: the card is a **story** (a child of a root card). Refused;
- the card's parent's parent has a parent: the card sits **below a subtask**, at any depth. Refused;
- otherwise the card is a subtask and the run goes on as today.

No status is read: not the card's, not a card's above it. Whether the card has children is not read either. The story's
chain is not judged (a card run derives no order and no stack, as M05.1 said).

A card under a root card is refused whether or not it has children, so a two-level board (a root card holding task
cards) no longer runs with `--card`. This is the depth rule as M05.1 approved it ("work sits exactly at milestone →
story → subtask") and is open question 1.

### 3.2 The refusal

The error is the existing `CardShapeError` (no new name). Its docstring is widened to say it is also the refusal of a
card run asked for a card that is not a subtask. The two texts, each on one line:

```
card shape: card "<title>" (<id>) is a story of milestone "<parent title>" (<parent id>), not a subtask — `run --card` drives a subtask of a story; run it with `unlit run --story`, or give the card a story for a parent
card shape: card "<title>" (<id>) sits under subtask "<parent title>" (<parent id>) — `run --card` drives a subtask of a story; move the card under a story and run again
```

In the second text `<parent ...>` is the card's own parent and the word stays `subtask` at any depth, as in the depth
rule's text.

### 3.3 Where it fires

`CardPreflightService.preflight`, the one place a fresh card run and its `--detach` form both pass. The order, an
earlier refusal winning, each leaving nothing written and the clock unread:

1. `ValueError` for a relative root (the board not asked);
2. `BoardError` for a card the board does not show;
3. `ParentlessCardError` (the parent not read), then `ClosedCardError` for a merged or canceled card (the parent not
   read; on `dev` since pull request 48, kept as it is);
4. `BoardError` for a parent the board does not show;
5. **`CardShapeError`, the story text** (the parent's parent not read);
6. **`BoardError` for a parent's parent the board does not show**;
7. **`CardShapeError`, the below-a-subtask text**;
8. `ClaimedError`.

An accepted card run reads the board three times (`show` of the card, its parent, its parent's parent) where it read it
twice. Nothing else of the answer changes.

- Through the controller the refusal is `RunRefused` with kind `CardShapeError` (a `ValueError` already becomes one):
  the envelope `{"ok": false, "error": {"type": "CardShapeError", "message": ...}}`, exit 3. No new result variant.
- `unlit resume` of a card run is **not** judged: it reads no card preflight, and it continues work already recorded
  (open question 2).
- `run --card --dry-run` stays refused for its own reason, before the board is read.

### 3.4 The deviation

`am` drives any card that has a parent. One new section at the end of `docs/project/engine-deviations.md`, "A card run
refuses a card that is not a subtask", in that file's style.

**What it differs from.** No `am` test pins a story-level card run: `test_a_card_under_a_root_card_is_run_with_that_root_as_its_story`
is in the `Added` table of `docs/project/engine-test-map/test_cli.md`, a test `unlit` added. No recording has a card
run of a card that is not a subtask. Counted over the 71 recordings: 112 recorded commands carry `--card`, in 33
recordings. 73 name a card whose recorded parent's parent is a root card. 2 (`contract_runs`, `contract_status`) name
the subtask of the second repository's board, which is a milestone, a story and a subtask (`SECOND_BOARD` in
`tests/scenario/contract_setup.py`). The other 37 never reach the new refusal: 32 usage errors (exit 2), 2 unknown
cards (`BoardError`), 2 parentless cards (`ParentlessCardError`) and 1 unlocatable repository (`RepoDirError`). So no
recording differs and the replay needs no new expectation.

*Tried*: with the rule wired as in 3.3, `uv run pytest -q` fails two tests of 13,051, both in
`tests/modules/runs/application/services/test_card_preflight_service.py`:

- `test_a_card_run_returns_the_run_it_would_record_and_writes_nothing` pins the board calls as `["show", "show"]`; they
  become three. Only that part of its assertion changes.
- `test_a_card_under_a_root_card_is_run_with_that_root_as_its_story` pins the behaviour this section reverses. It is
  replaced by the refusal's test, and its row of the `Added` table names the new test.

*Tried*: against the same prototype, the replay of `one_card_run`, `multi_claimed_card_refused`,
`board_claim_refused` and `contract_status` passes unchanged (7 tests, under a minute). The whole replay was not run
(it takes longer than the session had): card 05.2.1.1 runs the replay of these recordings itself and stops if one
differs, and the `scenario` CI job runs them all.

## 4. The check command

### 4.1 The command

```
unlit check [MILESTONE] [--repo-dir PATH] [--pretty]
```

- `MILESTONE`: a milestone card id or title substring, resolved as `run --milestone` resolves it (`find_milestone`).
  Omitted: every open milestone of the board.
- `--repo-dir`: the repository and board to check (default `.`), located as every engine command locates it.
- `--pretty`: indent the JSON envelope.
- Help line: `Check that the board has the shape a run accepts, and plan nothing.`

It is an engine command: the engine's envelope (compact JSON, sorted keys), exit 0 for a board that passes, exit 3 for
a refusal.

### 4.2 What it judges

For each judged milestone, exactly what `run --milestone <it> --dry-run` judges about the board's shape, in the same
order and with the same texts:

1. `CensusOrderError`: a cycle among the stories, or among one story's subtasks (`flatten_milestone`);
2. `DependencyCycleError`: a cycle among the stories' blockers (`assert_no_blocker_cycles`);
3. `CardShapeError`: the chain rule and the depth rule over every story (`assert_card_shape`).

Which milestones:

- **One named milestone** is judged whatever its own status, as a milestone run judges it.
- **No name**: the open milestones (`milestone_is_open`), in the order `board_levels` gives. A cycle among the
  milestones' blockers is `DependencyCycleError`, raised by `board_levels`, before any milestone is judged.

A cycle (1 or 2) is raised at once: no order exists, so nothing further is judged. Shape problems (3) are collected
across every judged milestone, so one call names every problem of the board.

It does not judge what only planning a run decides: a branch prefix, a base branch, a milestone with two blockers to
stack on (`MilestoneBlockersError`), a claim, a story's open blocker. It reads the board once (`roots`, whose nodes
carry their whole subtrees) and locates the repository; it reads no clock, no git and no run, takes no claim and no
lease, and writes nothing.

### 4.3 What it answers

A board that passes, exit 0:

```json
{"data":{"milestones":[{"milestone_id":"<id>","title":"<title>"}]},"ok":true}
```

`milestones` holds each judged milestone in judged order; `[]` when no milestone is open.

A refusal, exit 3, `{"ok": false, "error": {"type": ..., "message": ...}}`:

| Type | When | Message |
|---|---|---|
| the store's kind | `--repo-dir` cannot be located | the store's, as for `reset` |
| `BoardError` | the board cannot be read | the board's |
| `MilestoneNotFoundError` | `MILESTONE` names no root card, or several | `find_milestone`'s |
| `DependencyCycleError`, `CensusOrderError` | a cycle | as the dry run's |
| `CardShapeError` | at least one judged milestone is misshapen | one milestone: exactly `assert_card_shape`'s text, so the same line the dry run prints. Several: each misshapen milestone's text, in judged order, joined by a newline |

The envelope, the exit codes and `CardShapeError` are the existing ones. A person or an agent reads one thing: exit 0,
or the message that names every card to fix (open question 3).

### 4.4 Where the code goes

Placement is the profile's (`uv run xarch where <path>` before any file is made); the names below are the plan's, and a
card that finds the profile puts one elsewhere says so and follows the profile.

| Piece | Where |
|---|---|
| `ShapeCheckService(records: RunRecords, board: RunsBoard)`, `check(repo_dir: Path, milestone: str \| None) -> dict[str, object]` | `unlit/modules/runs/application/services/shape_check_service.py` |
| `CheckShape(repo_dir, milestone=None)` | `unlit/modules/runs/contract/commands.py` |
| `ShapeChecked(data)`, `CheckRefused(kind, message)`, `CheckResult` | `unlit/modules/runs/contract/results.py` |
| `RunsController.check(cmd: CheckShape) -> CheckResult`, the service given as the keyword `check` | `unlit/modules/runs/application/controller.py`, wired in `unlit/bootstrap/app.py` |
| the command | `unlit/cli/commands/check.py`, registered in `unlit/bootstrap/app.py` right after `reset` |

The controller turns `RecordsRefusedError` into `CheckRefused(error.kind, error.message)`, `BoardError` into
`CheckRefused("BoardError", str(error))` and a `ValueError` (the four refusals of 4.3 are all one) into
`CheckRefused(type(error).__name__, str(error))`; anything else propagates. The service raises; it does not build an
envelope.

### 4.5 What the new command changes elsewhere

- **The root help.** `unlit --help` lists one more command, on one row: `check` is shorter than the longest name
  (`projects`) and its help line fits the row, so no other row of the panel moves. The gate's tests do not pin the list
  whole (`tests/acceptance/test_composition.py` asks only that five engine commands are in it); the replay does
  (`tests/scenario/replay_help.py`, `HELP_TEXTS[('--help',)]`, the expectation `help-text`). The section "Help and usage
  text is `unlit`'s own" of the deviations already says a change to any help fails the replay until the pin and that
  section are updated: the card that adds the command updates both. No recording is edited.
- **`run --help` does not change**: its `--card` option already reads "The subtask card id to drive".
- **Not a deviation of behaviour**: `am` has no such command, and nothing it has changes.

## 5. Contracts that hold

- **The envelope and the exit codes.** Both additions answer through the existing envelope with exits 0 and 3. One new
  command and its two result variants; no new error type, no new exit code, no change to `run`'s results.
- **Nothing is written by a refusal or by `check`.** No run row, claim, lease, event, comment, branch, worktree or file
  under the data folder; the ten event kinds and the `gseq` order are untouched.
- **Every other refusal keeps its text and its place**, the card run's included (3.3).
- **A subtask's card run goes on exactly as before**, one board read more.
- **The store, the events, the role files and `unlit.toml` are not touched.**
- **The recordings stay as they are**, and no replay expectation is added. One support file of the replay changes
  (4.5).

## 6. Tests by tier

| Tier | Where | What |
|---|---|---|
| integration | `tests/modules/runs/application/services/test_card_preflight_service.py` | the two refusals with their texts pinned; their place among the others (3.3: the parentless refusal wins, the story refusal reads no third card, a third card the board does not show is a `BoardError`, a claim loses); nothing written and the clock unread; an accepted run reads the board three times |
| integration | `tests/modules/runs/application/test_run.py`, `tests/modules/runs/application/services/test_detach_run_service.py` | one row each: a card run of a story and of a card below a subtask answer `RunRefused` with kind `CardShapeError`, nothing recorded, nothing launched; the same rows in `test_a_refusal_is_the_same_with_or_without_detach`, and a row of `test_a_card_preflight_refusal_opens_and_detaches_nothing` |
| unit | `tests/modules/runs/domain/test_errors.py` | only if the error's own test needs a row for the widened contract |
| integration | `tests/modules/runs/application/services/test_shape_check_service.py` | every row of 4.2 and 4.3: one named milestone, passing and misshapen (the text equal to `assert_card_shape`'s); a named finished milestone still judged; no name judges the open milestones in level order and skips a finished one; two misshapen milestones in one refusal, joined by a newline; each cycle raised at once and before any shape problem; `MilestoneNotFoundError`; an unlocatable repository; a board that is down; one board read, no clock, no git, no write |
| integration | `tests/modules/runs/application/test_check.py` | the use case's table, one row per variant: `ShapeChecked`, and `CheckRefused` for the store's refusal, `BoardError` and each `ValueError` kind; another exception propagates |
| unit | `tests/cli/commands/test_check.py` (the command registered in the `client` fixture of `tests/cli/conftest.py`) | the command renders the controller's answer (exit 0 and 3, compact and `--pretty`), sends `CheckShape` with and without `MILESTONE` and `--repo-dir`, and its help names its argument and options |
| acceptance | `tests/acceptance/test_engine_commands.py` | through `bootstrap/` on a real board: `run --card` of a story is refused with `CardShapeError` and creates nothing |
| acceptance | `tests/acceptance/test_check.py` (new), `tests/acceptance/test_composition.py` | through `bootstrap/` on a real board: `check` of an unchained milestone prints the same envelope as its milestone dry run, exits 3 and creates nothing; the same board chained passes; `check` with no name names every misshapen open milestone, and passes over a board with no open milestone; the root help lists `check` |
| scenario | `tests/scenario/` (its own CI job) | the replay of `contract_am` with the new root help pinned; the replay of the card-run recordings unchanged |

No git test, no soak test, no rendering test beyond the command's own. A refusal's test is written before its code.

## 7. The cut

Three stories, five cards. Stories 1 and 2 need nothing from each other and share no line: story 1 touches the card
preflight, its tests, one test-map row and a new section at the end of the deviations; story 2 adds new files (its
acceptance tests in a file of their own), the controller, the wiring and one line in the middle of the deviations.
Story 3 documents both, so its base is the merge of their tips.

```
M05.2 card rules
  S1 The card run's refusal                           (no blocker)
    05.2.1.1 runs: a card run refuses a card that is not a subtask
  S2 The check command                                (no blocker)
    05.2.2.1 runs: the shape check service
    05.2.2.2 runs: the check use case                 (blocked by 05.2.2.1)
    05.2.2.3 cli: the check command                   (blocked by 05.2.2.2)
  S3 The docs                                         (blocked by S1 and S2)
    05.2.3.1 docs: the card run's refusal and the check command
```

- `05.2.1.1` makes the deviation and writes its section; it also runs the replay of the card-run recordings, which the
  three gates do not collect.
- `05.2.2.2` adds the controller's keyword and passes the service in `bootstrap/app.py` and in the tests' one
  controller helper in the same card, so the tree is green with it alone; no command reaches it yet.
- `05.2.2.3` is the card that changes the root help, so the replay's help pin and the deviations' help section are its
  own; it runs the replay of `contract_am`.
- `05.2.3.1` reads the code, not this spec: the `Runs` part of `README.md`.

The cards are made by `docs/superpowers/plans/m052-cards.sh` (`unlit add`, `unlit block`), written in the shape of
`m051-cards.sh` and **not run** by the session that wrote it (it was checked with `bash -n` and against a stand-in command that only logs: nine `add`, four `block`, no real board touched). The
branch prefix is `m052`. The milestone obeys the rules it builds, and the tool that runs it now checks them: every
story's subtasks are one chain, every card is at its level, so its dry run is not refused for its shape.

## 8. Item 5.2: `setup-milestone` calls the check (follow-up, another repository)

Not a card of this milestone. The skill is `plugins/leave-me-alone/skills/setup-milestone/SKILL.md` in the public
repository `leave-me-alone`; its `unlit` version is on the branch `unlit-switch`. It is changed by hand, in that
repository, once this milestone is on `main` and the installed `unlit` has `check`. What changes:

- **Step 6, Verify**, gets a first, mechanical half: `unlit check <milestone id>`. Exit 0 means every story's subtasks
  are one chain, every card is at its level and nothing cycles; a refusal names each card to fix, and the step is
  repeated until it passes. The second half stays as it is, because the tool cannot do it: compare `unlit tree
  <milestone id>` with the DAG written down in step 5, stop when more than one story has no blocker, and confirm each
  story with two blockers needs code from both.
- **Step 7, Dry run**, stays, now only for what needs a prefix: each subtask's `base`. Its sentence about
  `CardShapeError` points to step 6.
- **"Order is stack order"** and the gotcha "Subtasks not chained" say that `unlit check` names each unchained subtask,
  and that a run refuses the same board.
- **One new gotcha**: `unlit run --card` drives a subtask only; a story or a card below a subtask is refused
  (`CardShapeError`).
- **What the skill keeps, unchanged**, the judgement the tool does not have: sizing, what `blocked_by` means, an empty
  `blocked_by` between stories, a blocker a story does not need, the short ids' uniqueness, no reorder once branches
  exist, a constant branch prefix, a docs card written from the code.

Read on that branch at the time of writing: the skill already says a run and its dry run refuse an unchained or
misplaced card with `CardShapeError` (its step 7 and its gotcha table), so the change is the command and nothing about
the rules. The `brd`/`am` version of the skill on that repository's main branch is not touched. The roadmap (`docs/roadmap.html`,
items 5.1 and 5.2) is updated by the session that shepherds this milestone, not by a card.

## 9. Out of scope

- Everything the table of section 2 marks *left*.
- A resumed card run judged by the depth rule (open question 2).
- A `--story` or `--card` form of `check`, a structured list of problems in its answer, a warning that is not a
  refusal.
- Any change to `run`'s help text, to the board's commands, or to `unlit prompt` and the usage guide.
- The plugin change of section 8 and the roadmap edit.

## 10. Open questions, and the answer assumed

| # | Question | Assumed | To change it |
|---|---|---|---|
| 1 | Does `run --card` refuse every card under a root card, also one with no children on a two-level board? | **Answered by the owner on 2026-12-08: yes, reject it.** The depth rule as M05.1 approved it: a root's child is a story | Drop the story text and step 5 of 3.3 from card 05.2.1.1; the below-a-subtask refusal stands alone |
| 2 | Is a resumed card run judged? | No: it continues recorded work and reads no card preflight | A later card in `TaskResumeService` |
| 3 | Does `check` answer a misshapen board as a refusal (exit 3), or as `ok: true` with a list of problems? | A refusal with the run's own type and text: nothing new for a caller to learn, and the envelope is untouched | Change 4.3 and card 05.2.2.1's answer |
| 4 | With no name, does `check` report the first misshapen milestone (as a board run) or all of them? | All, one line each: seeing everything is what the command is for | One line of the service |
| 5 | Is the command named `check`, with the milestone an optional argument? | Yes | Rename in card 05.2.2.3 |
| 6 | Does the card run's refusal reuse `CardShapeError`, or get a type of its own? | Reuse: one name for "the board has the wrong shape" | A new error and result in card 05.2.1.1 |
| 7 | Is a subtask's blocker outside its story refused for itself? | Not built (section 2) | A rule in `assert_card_shape`, once what counts as outside is decided |
| 8 | Is short-id uniqueness within a milestone checked by the tool? | Not built; the skill keeps the note | A rule in `assert_card_shape` |
| 9 | May the card that adds the command edit `tests/scenario/replay_help.py`? | Yes: it is the replay's support code, not a recording; M05.1 edited such files the same way and the deviations' help section asks for it | Otherwise the scenario job fails until a person updates the pin |
| 10 | Does `check` also raise the cycle refusals, or the shape rules only? | Both, so a board that passes `check` is not then refused by a dry run for its shape | Drop steps 1 and 2 of 4.2 |
