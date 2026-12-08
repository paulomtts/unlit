# 05.1.3.4 docs: the card-shape rules, in the README — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Append a `## Runs` part with one section, `### The shape a run accepts`, to `README.md`, written from the code.

**Architecture:** Documentation only. One file changes (`README.md`); no code, test, help text or other document. The
quoted texts are copied from the strings the tests pin; the printed envelope was produced with the same `json.dumps`
call as `unlit/cli/terminal.py:59`.

**Tech Stack:** Markdown; the gates `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.

**Spec:** `docs/superpowers/specs/05-1-3-4-docs-the-card-9e182a72.md` (prepended below, verbatim).

---

## The spec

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

---

## Global Constraints

- Exactly one file changes: `README.md`; the new part is appended after its last line (today line 205, the end of `### For agents`). Nothing above it changes, not even line 6 ("Status: phase 02, ...") or the `### Output` exit-1 sentence.
- No change to `unlit/`, `tests/`, `tests/scenario/` (frozen), help text, `CLAUDE.md`, `AGENTS.md`, `docs/project/engine-deviations.md`, or any other document.
- Start no run; call no `unlit` board or engine command; install nothing; touch nothing outside the worktree.
- The three gates stay green: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- README style: prose wrapped near 120 columns; commands in a ```` ```bash ```` block with `#` comments aligned in one column; an error type written `(`ErrorType`)`; ids as `<id>`-style placeholders; the command written `unlit`.
- Commit message: `docs: the card-shape rules a run checks, in the README`.

## Review Focus

1. A reader told `unlit run --card`, a `--card` dry run, or `unlit resume` of a card run is checked, and trusting it — the section must say plainly these are **not** judged (Task 1, Step 3 check d).
2. An example envelope that is not what the terminal prints (an unescaped `—`, unsorted keys, spaces after `:`/`,`, or exit 1 instead of 3) — Task 1, Step 2 compares the README line byte for byte with `json.dumps(..., separators=(",", ":"), sort_keys=True)`.
3. A fix recipe that leaves a new problem: moving a deep card up to its story without chaining it, or canceling a middle subtask without re-chaining the next — the recipes must each say "then chain it" / "block the next one by the one before the canceled card" (Step 3 check e).
4. A claim that a cross-story blocker is refused, or that `add`/`block`/`update` refuse a misshapen board — the section says a cross-story blocker "does not count as a link" and that only a run checks (Step 3 check f).
5. A claim that a story run judges its sibling stories, or that a board run skips a misshapen milestone and runs the rest — the table says "that story only" and "the run is refused whole" (Step 3 check g).

This card has no test of its own (spec section 5); each Review Focus line is pinned by a check step in Task 1 instead.

---

### Task 1: The `## Runs` part of the README

**Files:**
- Modify: `README.md` (append after line 205)
- Test: none new; the proof is the three gates plus the comparison steps below.

**Interfaces:**
- Consumes: the pinned texts `CARD_SHAPE_MESSAGE` (`tests/scenario/replay_expected.py:145-154`), the problem builders `no_subtask`, `sits_under`, `unchained`, `refusal` (`tests/modules/runs/application/logic/test_assert_card_shape.py:27-47`), `EXIT_ERROR = 3` (`unlit/cli/terminal.py:45`), `engine_fail` (`unlit/cli/terminal.py:76-80`), the `--card` dry-run refusal text (`unlit/modules/runs/application/controller.py:292`).
- Produces: nothing code relies on.

- [ ] **Step 1: Append the section to `README.md`**

Append exactly the following after the last line of `README.md` (keep one blank line between `the usage guide: ...
comments and output.` and `## Runs`; the file ends with a single newline):

````markdown

## Runs

### The shape a run accepts

A **milestone** is a root card (a card with no parent), its **stories** are its children, and a story's **subtasks**
are the story's children. A milestone, story or board run drives subtasks only, story by story, one stack of branches
per story. Before it starts, a run checks that the board has that shape, and refuses it otherwise. The checks only
refuse: a board of the right shape plans exactly as it would without them.

The rules use these words: a card is **out of play** when it is `canceled` or `archived`, **finished** when it is
`done` or `merged`, and **open** otherwise. A **live** subtask is one that is not out of play. An out-of-play story is
never judged, and nothing under an out-of-play card is.

**The chain rule.** A story's live subtasks form one chain of `blocked_by` edges: taken in the order a run takes them,
every subtask after the first is blocked by the one just before it.

- An extra edge is fine: the third subtask may be blocked by the first and the second.
- Finished subtasks are part of the chain: a `done` first subtask must still block the second.
- Only a live sibling is a link. A blocker in another story or milestone, or a canceled or archived sibling, does not
  count as a link, so canceling the middle subtask of a chain leaves the next one unchained until it is blocked by the
  one before the canceled card.
- The rule is checked only for a story that is open and has at least one open live subtask: a finished story, or one
  whose live subtasks are all finished, is not checked.
- A cycle among a story's subtasks is refused for itself, as before (`CensusOrderError`).

The problem reads `subtask "<title>" (<id>) of story "<story title>" (<story id>) is not blocked by "<title before>"
(<id before>), the subtask before it`.

**The depth rule.** Work sits exactly at milestone → story → subtask. It has two problems:

- An open story with no live subtask: `story "<title>" (<id>) has no subtask`. A finished story with no subtask is
  not a problem.
- An open card anywhere below a live subtask: `card "<title>" (<id>) sits under subtask "<parent title>" (<parent
  id>)`, naming the card's own parent, even when that parent is itself below a subtask. It is a problem whatever the
  status of the story and the subtask above it. A finished card down there is not reported, but the open cards under
  it are; a canceled or archived card hides everything under it.

The milestone card's own status is not judged, and a milestone with no story is not a problem of these rules.

**Which runs check them.**

| Run | What is judged |
|---|---|
| `unlit run --milestone`, a dry run and a `--detach` run included | every story of the milestone |
| `unlit run --story`, a dry run and a `--detach` run included | that story only; its sibling stories are not judged |
| `unlit run --board`, a dry run and a `--detach` run included | every open milestone, in the order the board would run them; the first misshapen one is the refusal, and the run is refused whole |
| `unlit resume` of a milestone or story run | as a fresh run of the same kind: a board reshaped while the run was stopped is refused until it is put right |
| `unlit run --card`, and `unlit resume` of a card run | not judged |

A `--card` dry run is refused for its own reason (`a dry run previews a milestone, a story or the board and does not
apply to a card`). A refusal comes before anything is claimed, written or started: no run is recorded, no branch or
worktree is made, no harness starts. An earlier refusal (a cycle, a missing milestone or story) still wins.

**The refusal.** One message holds every problem of the milestone: story by story in the board's order, each story's
depth problems before its chain problems:

```
card shape: milestone "<title>" (<id>) has <n> problem(s) — <problem>; <problem> — a run drives the subtasks of a story, in the one order their blocked_by edges give; fix the board and run again
```

A milestone "Contract milestone" whose one story, "Contract story", holds four subtasks with no edge between them:

```bash
unlit run --milestone "Contract milestone" --branch-prefix m1 --dry-run
```

prints one line on stdout and exits 3:

```
{"error":{"message":"card shape: milestone \"Contract milestone\" (<milestone-id>) has 3 problem(s) \u2014 subtask \"Second subtask\" (<second-id>) of story \"Contract story\" (<story-id>) is not blocked by \"First subtask\" (<first-id>), the subtask before it; subtask \"Third subtask\" (<third-id>) of story \"Contract story\" (<story-id>) is not blocked by \"Second subtask\" (<second-id>), the subtask before it; subtask \"Fourth subtask\" (<fourth-id>) of story \"Contract story\" (<story-id>) is not blocked by \"Third subtask\" (<third-id>), the subtask before it \u2014 a run drives the subtasks of a story, in the one order their blocked_by edges give; fix the board and run again","type":"CardShapeError"},"ok":false}
```

A run command prints compact JSON with sorted keys, written ASCII-only, so each `—` of the message reads `\u2014`.
`--pretty` indents the same JSON; a run's refusal has no `Error (type): message` text form. A run command exits 3 when
it refuses, where a board command exits 1.

**Putting the board right.**

```bash
unlit block <subtask-id> --by <before-id>                           # chain a subtask to the one before it
unlit update <card-id> --parent <story-id>                          # move a card to the right story
unlit add --title T --parent <story-id>                             # give a story a subtask
unlit run --milestone "<M>" --branch-prefix <p> --dry-run           # see the plan once the board is right
```

- *is not blocked by ..., the subtask before it*: `unlit block` the subtask by the one before it; the order a run takes
  is the order the edges give. After canceling a subtask in the middle of a chain, block the next one by the one before
  the canceled card.
- *has no subtask*: add a subtask under the story; or, when the "story" is really a subtask put under the milestone,
  move it under its story with `unlit update <card-id> --parent <story-id>` and chain it there; or cancel it.
- *sits under subtask*: move the card up to its story with `unlit update <card-id> --parent <story-id>`, then chain it
  where it belongs; or cancel it.

Then `--dry-run` shows the plan (exit 0) or the next refusal. The board itself never refuses these shapes: `add`,
`block` and `update` accept them, and only a run checks.
````

(The leading blank line inside the fence above is the separator from line 205; do not add a second one.)

- [ ] **Step 2: Compare the printed envelope byte for byte**

Run (a scratch check; it runs no `unlit` command and writes nothing):

```bash
python3 -I - README.md <<'PY'
import json, sys
text = open(sys.argv[1], encoding="utf-8").read()
line = next(l for l in text.splitlines() if l.startswith('{"error":{"message":"card shape'))
pinned = (
    'card shape: milestone "Contract milestone" (<uuid:1>) has 3 problem(s) — '
    'subtask "Second subtask" (<uuid:4>) of story "Contract story" (<uuid:2>) is not blocked by "First subtask" (<uuid:3>), '
    "the subtask before it; "
    'subtask "Third subtask" (<uuid:5>) of story "Contract story" (<uuid:2>) is not blocked by "Second subtask" (<uuid:4>), '
    "the subtask before it; "
    'subtask "Fourth subtask" (<uuid:6>) of story "Contract story" (<uuid:2>) is not blocked by "Third subtask" (<uuid:5>), '
    "the subtask before it — "
    "a run drives the subtasks of a story, in the one order their blocked_by edges give; fix the board and run again"
)
names = ["milestone-id", "story-id", "first-id", "second-id", "third-id", "fourth-id"]
for n, name in enumerate(names, 1):
    pinned = pinned.replace(f"<uuid:{n}>", f"<{name}>")
expected = json.dumps({"ok": False, "error": {"type": "CardShapeError", "message": pinned}}, separators=(",", ":"), sort_keys=True)
print("MATCH" if line == expected else f"DIFF\n{line}\n{expected}")
PY
```

Expected: `MATCH`. The `pinned` string is `CARD_SHAPE_MESSAGE` copied from `tests/scenario/replay_expected.py:145-154`;
confirm by eye it is still identical there (`sed -n 145,154p tests/scenario/replay_expected.py`). On `DIFF`, fix the
README line (not the script) and rerun.

- [ ] **Step 3: Compare every other quoted text with its pin, and the Review Focus lines**

Also confirm that the README sentence beginning "A run command prints compact JSON" ends with the six characters `\u2014` (backslash, u, 2, 0, 1, 4) in its last code span, not a decoded dash.

Run: `sed -n 27,47p tests/modules/runs/application/logic/test_assert_card_shape.py; sed -n 86,96p tests/modules/runs/domain/test_errors.py; sed -n 290,292p unlit/modules/runs/application/controller.py; sed -n 45,48p unlit/cli/terminal.py`

Check, by eye, against the section written in Step 1:

a. `has no subtask` text = `no_subtask`'s f-string; `sits under subtask` text = `sits_under`'s; `is not blocked by` text = `unchained`'s (one line in the code; the README wraps only in prose, never inside a code span's meaning).
b. The frame in the plain ```` ``` ```` block = `refusal`'s f-string, `—` written as `—`.
c. `EXIT_ERROR = 3` (the README says exit 3), `EXIT_ESCALATED = 1` is not the refusal code.
d. The `--card` dry-run quote = `controller.py:292` exactly; the table row says `--card` and a card run's resume are "not judged" (Review Focus 1).
e. The *sits under subtask* and *has no subtask* recipes say "chain it"; the *not blocked by* recipe says to block the next by the one before the canceled card (Review Focus 3).
f. The section says a cross-story blocker "does not count as a link", nowhere that it is refused, and that `add`, `block` and `update` accept these shapes (Review Focus 4).
g. The `--story` row says "that story only; its sibling stories are not judged"; the `--board` row says "the run is refused whole" (Review Focus 5).

Expected: all seven hold. Fix the README on any mismatch.

- [ ] **Step 4: Run the three gates**

Run: `timeout 900 uv run pytest -q`
Expected: all pass (same count as before the change; nothing reads `README.md` but `pyproject.toml`'s `readme`).

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: passes with no violation.

- [ ] **Step 5: Confirm the diff holds only the README (and the spec/plan)**

Run: `git diff --stat abbe0e0 -- . ':!docs/superpowers'; git status --short`
Expected: only `README.md` changed (insertions only, no deletion); `git status` lists `README.md` and, if not yet
committed by the workflow, the spec and plan under `docs/superpowers/`.

Run: `git diff abbe0e0 -- README.md | grep '^-' | grep -v '^---'`
Expected: no output (no existing line removed or changed).

- [ ] **Step 6: Commit**

```bash
git add README.md
git commit -m "docs: the card-shape rules a run checks, in the README"
```

In the card's report, name: no behavioral difference between code and design was found; the narrowing of "a resume"
to "a resume of a milestone or story run" (spec 6); the `—` printed as `\u2014` (spec 6); and the follow-ups left
untouched, `README.md:6`'s stale status line and `### Output`'s board-only "exits ... 1 when it refuses" (spec 7).
<!-- task-pipeline: validated -->
