# 05.1.3.4 docs: the card-shape rules

Card `9e182a72`, the fourth and last subtask of story S3 ("The refusal", `2bedc329`) of milestone M05.1 ("card-shape
rules a run checks before it starts"), blocked by 05.1.3.3 (`2efb5384`). The parent design is
`docs/superpowers/specs/2026-12-07-m051-card-shape-rules-design.md`, cited below as "design l. N". Where this card and the
design disagree, the design wins (card); section 6 lists the points where they could be read apart and how this spec
settles them. None is a real disagreement.

This card adds one part to `README.md`, `## Runs`, with one section, `### The shape a run accepts`. It is written from
the code, not from the design (card; design l. 197-198): every sentence of it is something the code in this worktree
does, and every quoted text is one a test pins. It changes no code, no test, no help text and no other document.

## 1. Inherited constraints

| Constraint | Source |
|---|---|
| The README gets a `Runs` part saying what shape a run accepts, each refusal's text and how to put the board right | design l. 197-198; card |
| The README is written from the code, not the spec; where they differ the README says what the code does and the report names the difference | card |
| The two rules: the chain rule and the depth rule, and nothing else | design l. 11-16, 36-89 |
| Words: out of play = `canceled`/`archived`; finished = `done`/`merged`; open otherwise; live = not out of play | design l. 38-41 |
| The refusal: `CardShapeError`, one message holding every problem of the milestone | design l. 91-101 |
| Which runs judge, and which part of the board: milestone (fresh, resumed, dry run) every story; story (fresh, resumed, dry run) its own story; board (and its dry run) every open milestone, the first misshapen one is the refusal; `--card` is not judged | design l. 103-119 |
| The envelope `{"ok": false, "error": {"type": "CardShapeError", "message": ...}}`, exit 3; nothing is written | design l. 121-127 |
| A well-shaped board plans exactly as before; the rules only refuse | design l. 131 |
| Out of scope: `run --card` at the wrong depth; a cross-story blocker refused for itself; rules needing judgement; a check command; a check at `add`/`block` time | design l. 206-216 |
| No code changes, no help text changes, no other doc; no test of its own; the three gates stay green | card |
| The recordings and `tests/scenario/` are not touched | card; `CLAUDE.md` |
| The card starts no run, calls no board or engine command, installs nothing, touches nothing outside its worktree | card |

## 2. What changes

Exactly one file: `README.md`. A new part `## Runs` is appended after the last line of the file (today line 205, the
end of `### For agents`), holding exactly one section, `### The shape a run accepts`. Nothing above it changes, not even
the stale status line (section 7).

Style follows the rest of the README (read, not invented): prose wrapped near 120 columns; command examples in a
```` ```bash ```` block with `#` comments aligned in one column; an error type written as `(`ErrorType`)` after its text;
ids written as `<id>`-style placeholders; `unlit` for the command.

## 3. What the section must say

The section says each of the following, in this order. The facts below are the code's, with the file that does it;
the README itself does not cite source files.

### 3.1 The shape

- A **milestone** is a root card (a card with no parent). Its **stories** are its children. A story's **subtasks** are
  the story's children. A milestone, story or board run drives subtasks only, story by story, one stack of branches per story
  (`flatten_milestone`, `compute_levels`).
- The status words the rules use: a card is **out of play** when `canceled` or `archived`, **finished** when `done` or
  `merged`, **open** otherwise (`card_status`). A **live** subtask is one not out of play. An out-of-play story is
  never judged, and nothing under an out-of-play card is (`misplaced_cards.py:16-17,30-31`,
  `unchained_subtasks.py:22-24`).

### 3.2 The two rules

**The chain rule** (`unchained_subtasks.py`). A story's live subtasks form one chain of `blocked_by` edges: taken in
the order a run would take them, every subtask after the first is blocked by the one just before it. The README says:

- an extra edge is fine (the third blocked by the first and the second);
- finished subtasks are part of the chain (a `done` first subtask must still block the second);
- only a live sibling is a link: a blocker in another story or milestone, or a canceled or archived sibling, does not
  count, so canceling the middle subtask of a chain leaves the next one unchained until it is blocked by the one before
  the canceled card;
- the rule is checked only for a story that is open and has at least one open live subtask; a finished story, or one
  whose live subtasks are all finished, is not checked;
- a cycle among a story's subtasks is a different refusal, `CensusOrderError`, as before.

Problem text: `subtask "<title>" (<id>) of story "<story title>" (<story id>) is not blocked by "<title before>" (<id
before>), the subtask before it`.

**The depth rule** (`misplaced_cards.py`). Work sits exactly at milestone → story → subtask. Two problems:

- an open story with no live subtask: `story "<title>" (<id>) has no subtask` (a finished story with no subtask is
  not a problem);
- an open card anywhere below a live subtask: `card "<title>" (<id>) sits under subtask "<parent title>" (<parent
  id>)`, naming the card's own parent even when that parent is itself below a subtask. It is a problem whatever the
  status of the story and subtask above it. A finished card down there is not reported, but open cards under it are; a
  canceled or archived card hides everything under it.

Not judged: the milestone card's own status; a milestone with no story.

### 3.3 Which runs check them

The README lists, as a run reaches the check (`milestone_preflight_service.py:163-176`,
`story_census_service.py:36`, `board_preflight_service.py:94-95`, `dry_run_service.py:51`, and the `--detach` paths
that use the same preflights):

| Run | What is judged |
|---|---|
| `unlit run --milestone`, with or without `--dry-run` or `--detach` | every story of the milestone |
| `unlit run --story`, with or without `--dry-run` or `--detach` | that story only; its sibling stories are not judged |
| `unlit run --board`, with or without `--dry-run` or `--detach` | every open milestone, in the order the board would run them; the first misshapen one is the refusal, and the run is refused whole |
| `unlit resume` of a milestone or story run | as a fresh run of the same kind: a board reshaped while a run was stopped is refused until it is put right |
| `unlit run --card`, and `unlit resume` of a card run | **not judged** |

It says a refusal comes before anything is claimed, written or started: no run is recorded, no branch or worktree is
made, no harness starts. It says an earlier refusal (a cycle, a missing milestone or story) still wins. It may add that
`--card` with `--dry-run` is refused for its own reason (`controller.py:291-292`); it must not say a `--card` dry run
is checked.

### 3.4 The refusal as a person sees it

One real example, taken from the text the replay test pins, `CARD_SHAPE_MESSAGE` in `tests/scenario/replay_expected.py:145-154`
(a milestone "Contract milestone" with one story "Contract story" of four subtasks "First subtask" ... "Fourth
subtask" and no edge between them, 3 problems). Its masked ids `<uuid:1>`...`<uuid:6>` are written as readable
placeholders: `<milestone-id>`, `<story-id>`, `<first-id>`, `<second-id>`, `<third-id>`, `<fourth-id>` (`<uuid:1>`
milestone, `<uuid:2>` story, `<uuid:3>`...`<uuid:6>` the subtasks in order). Every other character of the message is
the pinned text.

The example is shown as `unlit run --milestone "Contract milestone" --branch-prefix m1 --dry-run` prints it on stdout
(`unlit/cli/terminal.py:58-82`): one line, compact JSON, keys sorted (`error` before `ok`, `message` before `type`),
`"` inside the message escaped as `\"`, and each `—` printed as the six characters `\u2014` (the JSON is written ASCII-only). The README
says the command exits 3, and that `--pretty` indents the same JSON (an engine refusal has no `Error (type): message`
text form). It notes that a run command's refusal exits 3, unlike a board command's 1.

The README also lists the three problem texts of 3.2 and the message's frame:

```
card shape: milestone "<title>" (<id>) has <n> problem(s) — <problem>; <problem> — a run drives the subtasks of a story, in the one order their blocked_by edges give; fix the board and run again
```

with: every problem of the milestone in one message, each story's depth problems before its chain problems, stories in
the board's order (`assert_card_shape.py`).

### 3.5 Putting the board right

A `bash` block and a few lines:

```bash
unlit block <subtask> --by <the one before it>   # chain a subtask to the one before it
unlit update <card> --parent <story>             # move a card to the right story
unlit run --milestone "<M>" --branch-prefix <p> --dry-run   # see the plan once the board is right
```

and, per problem:

- *not blocked by the subtask before it*: `unlit block` the subtask by the one before it; the order a run takes is the
  order the edges give. After canceling a subtask in the middle, block the next one by the one before the canceled
  card.
- *has no subtask*: add a subtask under the story (`unlit add --title ... --parent <story>`); or, when the "story" was
  really a subtask put under the milestone, move it under its story with `unlit update <card> --parent <story>` (and
  chain it there); or cancel it.
- *sits under subtask*: move the card up to its story with `unlit update <card> --parent <story>`, then chain it
  where it belongs; or cancel it.

Then `--dry-run` shows the plan (exit 0) or the next refusal. The board itself never refuses these shapes: `add`,
`block` and `update` accept them, and only a run checks (design l. 215).

## 4. Error paths

This card adds no behavior, so it has no error path of its own. The error paths it documents are those of 3.2-3.4, all
already in the code and pinned by the tests of cards 05.1.1.1-05.1.3.3.

## 5. Tests

None new (card: "This card has no test of its own"). No test reads `README.md` (exploration; `pyproject.toml:5` only
names it as the package readme). The proof is:

| Check | Tier | Why |
|---|---|---|
| `uv run pytest -q` green | all collected tiers | the README is the package readme; nothing else changes, so nothing may turn |
| `uv run ruff check` green | lint | no Python changes |
| `uv run xarch check --strict` green | architecture | no file under `unlit/` or `tests/` changes; the `no-comments` guard is not affected by README `#` lines |
| `git diff --stat abbe0e0` (the card's base; `main...HEAD` also holds the earlier cards' code) shows `README.md` and the spec/plan only | review | the card's "no other doc, no code" |
| each quoted text in the section is compared by eye with its pin: `CARD_SHAPE_MESSAGE` (`tests/scenario/replay_expected.py:145-154`), the problem builders of `tests/modules/runs/application/logic/test_assert_card_shape.py:27-47`, `tests/modules/runs/domain/test_errors.py:86-96` | review | the card asks the example to come from a pinning test |

The reviewer may check the printed form of 3.4 by running, in a scratch Python, `json.dumps({"ok": False, "error":
{"type": "CardShapeError", "message": <the message>}}, separators=(",", ":"), sort_keys=True)` (the same call as
`terminal.py:61`) and comparing it with the README line. That runs no `unlit` command and touches no board.

## 6. Points the design leaves open, settled

- **"each refusal's text" (design l. 197-198) vs. "one real example of the envelope" (card).** Both: one full envelope
  example (3.4) and the three problem forms with the frame.
- **"A resume is judged like a fresh run" (design l. 113-114).** The code judges a resume of a milestone or story run;
  a resume of a card run goes through `task_resume_service.py`, which does not call `assert_card_shape`. The README says
  "a resume of a milestone or story run", and states that a card run's resume is not checked. This is consistent with
  design l. 119 (`--card` is not judged); it is a narrowing of wording, not a difference of behavior.
- **The milestone dry run builds its preview before the check** (`dry_run_service.py`): not observable; the README
  does not mention it.
- **The `—` in the message.** The design writes it as `—`; on stdout it is `\u2014` (ASCII-only JSON). The README shows
  the printed form and says so; the frame of 3.4 is written with `—` as the decoded message reads.

No behavioral difference between code and design was found; the report says so, and names the points above.

## 7. Out of scope

- Any change to code, tests, help text (`RUN_EXAMPLES` and option help in `unlit/cli/commands/run.py`), `CLAUDE.md`,
  `AGENTS.md`, `docs/project/engine-deviations.md` (05.1.3.2's section stays as it is), or any other document.
- Any other README section. In particular `README.md:6` ("Status: phase 02, the board; the run engine is not built
  yet") and the `### Output` section's "exits ... 1 when it refuses" (board commands) are stale or board-only next to
  the new part; this card leaves them and the report names them as follow-ups.
- Documenting the rest of `unlit run` (flags, levels, stacks, verify, detach logs, status, pause, cancel): the part
  `## Runs` holds one section only.
- Everything the design's section 9 leaves out (design l. 206-216): `--card` at the wrong depth, cross-story blockers
  refused for themselves, rules needing judgement, `unlit check`, a check at `add`/`block` time. The README may say a
  cross-story blocker "does not count as a link"; it must not say it is refused.
- Starting a run, calling any `unlit` board or engine command, or editing anything outside the worktree.

## 8. For the planner

One task (design, card): write the section in `README.md`, then run the three gates and compare each quoted text with
its pin (section 5). It carries no test cycle of its own; its deliverable is the README diff plus three green gates.
Its commit message is of the form `docs: the card-shape rules a run checks, in the README`.

Review Focus candidates for the plan (the README is wrong in a way a reader acts on):

1. a reader told `--card` (or a card-run resume) is checked, and trusting it;
2. an example envelope that is not what the terminal prints (unescaped `—`, unsorted keys, exit 1 instead of 3);
3. a fix recipe that leaves a new problem (moving a deep card up to its story without chaining it; canceling a middle
   subtask without re-chaining the next);
4. a claim that a cross-story blocker is refused, or that `add`/`block` refuse a misshapen board;
5. a claim that a story run judges its sibling stories, or that a board run skips a misshapen milestone and runs the
   rest.
