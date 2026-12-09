# 06.3.6 docs: the checker loop

Card `db3ccefa-88f1-42d5-9005-8a4805a986e8`, subtask of story S3 (`49f241f5`). The plan names this part `06.3.4`
(`git show m06-spec:docs/superpowers/plans/2026-12-08-phase-06-checker-loop.md`, lines 288-297); the card and the plan
part are the same work.

Parent design: `git show m06-spec:docs/superpowers/specs/2026-12-08-phase-06-checker-loop-design.md`, cited below as
"M06 §n (line l)".

## 1. What this card delivers

Documentation only. Two files change, nothing else:

1. `README.md`: the `[check]` table in `## Repository profile`, and a new last section `### The checker loop` at the
   end of `## Runs`.
2. `docs/project/engine-deviations.md`: a new last section, `## A configured checker adds a check and fix loop`.

The text is written **from the code and its tests**, not from the M06 spec. Every example and every quoted message is
copied from a test that pins it (section 5 lists them). Where the code and M06 differ, the docs say what the code does
and the card's report names the difference (section 7).

Observable result: a reader of `README.md` can configure a checker, predict what a run does with it, and find the
findings when a run escalates; a reader of `engine-deviations.md` finds this milestone's one deviation in the file's
five-bullet form (M06 §9, line 337).

## 2. `README.md`, `## Repository profile` (README lines 8-29 today)

Must contain, after the existing `toml` example and before or after the `unlit profile` command block (placement is the
writer's choice, as long as it stays inside this section):

- A `toml` example of the `[check]` table. Use M06 §7.1 (line 257):
  ```toml
  [check]
  commands = ["my-checker --format findings"]
  max_fixes = 2
  protected = ["architecture/", "tests/architecture/"]
  ```
  It is shown as a separate example (or added to the existing one with a sentence saying it is optional). It must not
  suggest that this repository's `unlit.toml` has a `[check]` table (M06 §12 question 2, line 388).
- A table of the three keys, with what each accepts, its default and its meaning, the meaning text taken from
  `unlit/modules/profile/domain/settings.py:131-133`:

  | Key | Accepts | Default | Meaning |
  |---|---|---|---|
  | `check.commands` | a list of non-empty strings | `[]` | the checker commands; none means no checker |
  | `check.max_fixes` | an integer from 1 to 5 | `2` | how many times the fixer may run for one subtask |
  | `check.protected` | a list of non-empty relative paths with no `..` part | `[]` | what the fixer may not change |

- One sentence each that: an entry of `check.protected` is a file, or a whole folder, relative to the repository root;
  a trailing `/` changes nothing; there are no patterns (`workflow/application/logic/protected_paths.py`; M06 §6.1,
  line 220).
- That **`unlit.toml` itself is always protected**, listed or not (`protected_paths.py`, `PROFILE_FILE`).
- That the profile is the only way to set a checker: there is no `--check` flag; a new run takes the profile's
  checker, and `unlit resume` keeps the one the run recorded (M06 §7.1-7.2, lines 271, 279).
- That `max_fixes` and `protected` are validated even with no command, and only take effect when `commands` is not
  empty (what the code does: `profile/application/logic/read_profile.py:38-44`, `runs/adapters/profile_run_settings.py`).

## 3. `README.md`, `### The checker loop` (new last section of `## Runs`)

`## Runs` today ends with `### The shape a run accepts`, which runs to the end of the file; the new section goes after
it, at the end of the file. It must say, in this order or a reader-friendly one:

1. **What a checker is.** A command of `check.commands`, split like a `verify` command (no shell), run in the
   subtask's worktree with `UNLIT_RUN_ID` and `UNLIT_CARD_ID` set, with the same time limit as a `verify` command
   (3600 s, `workflow/adapters/subprocess_command_runner.py`). Several commands run in order, all of them even after
   one reports findings; the first broken one stops the step (`check_service.py`; M06 §3, line 89).
2. **The findings document.** One JSON object on stdout with a `findings` list; each entry an object with a non-blank
   `message`; optional `file` (relative to the folder the command ran in), `line` (an integer of 1 or more), `rule`,
   `fix`, `hint` (strings); `null` means absent; every other key is ignored (`application/logic/findings.py`; M06 §3,
   line 58). One real example, copied from `ONE_FINDING` in
   `tests/modules/workflow/application/services/test_check_service.py:25`:
   ```json
   {"findings": [{"message": "unused import", "file": "a.py", "line": 3, "rule": "F401"}]}
   ```
   and the clean document `{"findings": []}`.
3. **The table of what an exit code and an output mean**, its messages copied from `check_service.py` and pinned in
   `test_check_service.py::test_a_broken_checker_raises`:

   | Exit | Stdout | Meaning |
   |---|---|---|
   | 0 | a document with no finding | clean |
   | any | a document with at least one finding | findings, also on exit 0 |
   | not 0 | a document with no finding | broken: `<command> exited <code> but reported no finding` |
   | any | not a findings document | broken: `<command> printed no findings document (one JSON object with a "findings" list): <reason>` |
   | cannot start | | broken: `could not run <command>: <error>` |

   Plus: a command killed at its time limit is read by the same rows; a broken checker is never sent to the fixer, the
   phase escalates.
4. **Two rules for a checker's author.** It must print the document also when it finds nothing (a silent checker is
   broken, not clean); and it must write nothing into the tree that the repository does not ignore, because the fixer's
   commit gate reads `git status --porcelain --untracked-files=all` and any line there escalates the subtask (M06 §12
   question 15, line 399).
5. **What a run does at a subtask.** With a checker, `task` gains `check`, `fix`, `recheck` between `review` and
   `verify` (`declared_workflows_service.py`):
   - `check` clean: `fix` and `recheck` are skipped, `verify` runs.
   - `check` with findings: `fix` runs the `fixer` role with the findings, the checker commands, the protected list and
     the suite; then `recheck` runs the checkers again.
   - `recheck` clean: `verify` runs, so every fix is followed by the whole suite.
   - `recheck` with findings: back to `fix` with the new brief as feedback.
6. **The cap.** The fixer runs at most `check.max_fixes` times for one subtask; then the subtask escalates at
   `recheck`. With `max_fixes = 1` there is no second fix. A resume keeps the loop count (and keeps the run's recorded
   cap).
7. **The brief** (what a person and the fixer read), shape copied from `BRIEF` in `test_check_service.py:33` and its
   last line from `test_a_check_with_an_attempt_folder_writes_its_logs_and_findings`:
   ```
   3 finding(s) from the check:
   - a.py:3: unused import [F401]
   - b.py: too long
   - no docstring Fix: add one
   All of them: <attempt folder>/findings.json
   ```
   At most 20 rows, then `... and <n> more.`.
8. **The protected paths at the fixer.** `check` records a fingerprint of the protected paths before any fix. After
   each `fix` two gates run; either failure escalates the subtask at `fix` at once, nothing after it runs. The two
   details, copied from `tests/modules/workflow/application/test_walk_checked.py:37-43`:
   - `the fixer changed protected path(s): unlit.toml. Nothing it did is accepted; put those paths back as they were,
     then resume.`
   - `the fix is not committed, so the branch would not hold it: M a.py`
   A resume compares against the same first fingerprint.
9. **Where the findings are when a run escalates.** An escalation's detail is in the run's report, the `escalated`
   event and the card's outcome comment. When the cap is reached (escalated at `recheck`) that detail holds the brief.
   An escalation at `fix` carries its gate's message instead (item 8), not the findings: they are in the
   `findings.json` of the last `check` or `recheck` attempt folder. Every finding is in `findings.json` in the attempt folder,
   `<data dir>/runs/<run id>/<card id>/<phase>.<n>/findings.json` (`[]` when clean; not written for a broken checker).
   The pinned example: `phase 'recheck' gate 'no_findings_gate' failed: blocked=check, detail=1 finding(s) from the
   check:` ... `All of them: <run folder>/<card>/recheck.2/findings.json` (`test_walk_checked.py:37`;
   `tests/acceptance/test_checker_loop.py` pins `recheck.2/findings.json`).
10. **After Integrate** (milestone runs only; `runs/application/services/integration_service.py`): after the last tip
    is merged and before the final verification, the integrated branch is checked once with no attempt folder (so no
    `findings.json` and no `All of them` line for that first check, and no `UNLIT_RUN_ID`/`UNLIT_CARD_ID`):
    - clean: nothing is recorded; the final verification runs.
    - broken: the run escalates with `the check of the integrated branch could not run in <worktree>: <message>`.
    - findings: a subtask `check` under the story `integrate` walks `fix` then `recheck` (the same cap); its `recheck`
      writes `findings.json`. Done: the final verification runs. Not done: the run escalates with `the fixer did not
      clear the check of <branch>: phase '<phase>' ended <status> (<detail>). The branch and worktree are left as they
      are in <worktree>; a human must fix what the check reports there, then relaunch.` (text from
      `integration_service.py` / `runs/application/logic/milestone_integration.py`; the writer copies its exact quoting
      from the code). This repair walk is never resumed.
    - A story run or a card run has no Integrate and so no second check; the resolver's walks are not checked.
11. **No checker, no change.** A repository with no `check.commands` runs exactly as before: the fourteen phases of
    `task`, no new record, no new event (pinned by
    `tests/acceptance/test_checker_loop.py::test_a_repository_with_no_checker_runs_the_fourteen_phases`).

Style: the README's own voice (plain sentences, bullet lists, fenced examples, ~120-column wrap). The section adds no
command, flag, exit code or event kind, and claims none.

## 4. `docs/project/engine-deviations.md`, the new last section

Appended after `## A card a person has closed is neither run nor resumed` (the current last section). Written in the
file's style (read at least three existing sections first): five bullets, ~120-column wrap, the old tool named `am`.

```
## A configured checker adds a check and fix loop

- **`am`.** <a step cannot send its failure back to an earlier phase, and there is no checker: no check, no fixer>
- **`unlit`.** <a repository whose unlit.toml names check.commands gets check, fix, recheck between review and verify,
  capped by check.max_fixes, with the protected paths and the commit gate escalating at fix; after Integrate the
  integrated branch is checked and repaired before the final verification>
- **Differs from.** No recording: a run with no checker is unchanged and no recorded run has one. The pins are
  <the tests of section 5>.
- **Commit.** `13bbb79` (a step loops back), `3f8025f` (the checked task), `f80cbc7` (the check after Integrate).
- **Milestone 5.** The replay need expect nothing.
```

The angle-bracket parts are filled in plain sentences; the bullet labels, the "No recording" sentence, the commits and
the last bullet are as shown. `tests/scenario/test_replay_runs.py` needs no expectation for a section with nothing to
expect (M06 §9, line 335).

## 5. The tests the docs take their text from and name

Each is an existing test; this card adds none and edits none.

| Test | Tier | What the docs take from it |
|---|---|---|
| `tests/modules/workflow/application/logic/test_findings.py` | unit | the document's rules, the brief's row shapes, the cap of 20 |
| `tests/modules/workflow/application/services/test_check_service.py` (`ONE_FINDING`, `BRIEF`, `test_a_broken_checker_raises`, `test_a_check_with_an_attempt_folder_writes_its_logs_and_findings`, `test_a_clean_check_with_an_attempt_folder_writes_an_empty_findings_list`, `test_a_broken_checker_keeps_its_log_section_and_writes_no_findings`) | integration | the example, the exit/output table, `findings.json` |
| `tests/modules/workflow/application/services/test_checked_declared.py` | integration | the three phases and their order |
| `tests/modules/workflow/application/test_walk_checked.py` (lines 37-43 and its tests) | integration | the three escalation details, the cap, the resume |
| `tests/modules/runs/application/services/test_integration_service.py` (`test_without_a_checker_integrate_makes_the_calls_it_made`, `test_a_clean_check_records_nothing_and_verifies`, `test_findings_walk_the_repair_then_verify`, `test_a_broken_checker_escalates`, `test_a_repair_that_does_not_finish_escalates_naming_no_story`) | integration | after Integrate |
| `tests/acceptance/test_checker_loop.py` (all five tests) | acceptance | the end-to-end behavior, `recheck.2/findings.json`, no checker = fourteen phases |

The deviation's **Differs from** bullet names at least `tests/acceptance/test_checker_loop.py`,
`tests/modules/workflow/application/test_walk_checked.py` and
`test_integration_service.py::test_without_a_checker_integrate_makes_the_calls_it_made`, each with its full path.

## 6. How the card is verified

This card has no test of its own: it changes no behavior, and a docs test would pin prose (none is asked for by the
card or by M06 §10, line 340). It is proven by:

- **The three gates stay green**: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`. The unit,
  integration, acceptance and architecture tiers run under the first; the architecture meta-tests read
  `docs/project/` and must stay green with the new section.
- **`git diff --stat` names exactly `README.md` and `docs/project/engine-deviations.md`** (plus this spec and its plan,
  which the workflow commits).
- **Every quoted message and example in the new text matches** the string in the test or source file this spec names
  for it. Compare against the string's value, not the file's lines: these files split long strings over several lines
  and hold `{...}` or `\n` where the docs show a value or a new line, so a plain `grep -F` of a whole message misses.
- **Every test path named in the deviation exists** (`test -f`, and `grep -n "def <name>"` for a named test).

## 7. Differences to name in the report

- M06 §5.5 (line 207) describes a `CheckSettings` record; the code has none (commit `e61c3039`): `WalkSubtask` takes
  the checker's values directly. The docs do not name either.
- M06 §7.1 (line 268) says `max_fixes` and `protected` are read only when `commands` is not empty; the code validates
  them always and ignores their values when `commands` is empty. The README says what the code does.
- The plan calls this part `06.3.4`; the card is `06.3.6`.
- `README.md` line 6 still says "the run engine is not built yet". Stale, outside this card; reported, not fixed.

## 8. Out of scope

- Any code, test, help text or recording change; any other doc; `docs/roadmap.html` (M06 §13, line 409).
- A `[check]` table in this repository's `unlit.toml` (M06 §12 question 2), any change to `xarch`, and any text that
  presents `xarch` as a checker today (M06 §12 question 1).
- A `--check` flag, a report mode, a warning-only checker, severities, patterns in `check.protected`, a profile time
  limit for `fix` (M06 §13, line 403): the docs may say these do not exist, never describe them as coming.
- The acceptance tests of 06.3.4/06.3.5 (sibling cards, done) and the roadmap update and `/audit` that the shepherding
  session does after the milestone.

---

# 06.3.6 docs: the checker loop Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Document the configured checker (the `[check]` profile table, the check/fix/recheck loop, the check after
Integrate) in `README.md`, and record it as a deviation in `docs/project/engine-deviations.md`.

**Architecture:** Documentation only. Two files change: `README.md` (a `[check]` example and key table inside
`## Repository profile`; a new last section `### The checker loop` at the end of the file) and
`docs/project/engine-deviations.md` (a new last section). Every quoted message is copied from the code and checked
against the real functions by a throwaway script (never committed).

**Tech Stack:** Markdown; `uv run python` for the throwaway value check; the three gates.

**Spec:** `docs/superpowers/specs/06-3-6-docs-the-checker-db3ccefa.md` (prepended above).

## Global Constraints

- Two files change, nothing else: `README.md` and `docs/project/engine-deviations.md` (plus the spec and this plan,
  which the workflow commits). No code, test, help text or recording change.
- The text is written from the code and its tests, not from the M06 spec; every quoted message and example matches the
  string in the test or source file the spec names for it.
- Never suggest this repository's `unlit.toml` has a `[check]` table; never present `xarch` as a checker.
- Never describe a `--check` flag, a report mode, a warning-only checker, severities, patterns in `check.protected`, or
  a profile time limit for `fix` as existing or coming; the docs may only say they do not exist.
- The README section adds no command, flag, exit code or event kind, and claims none.
- README voice: plain sentences, bullet lists, fenced examples, ~120-column wrap. Every exact message the throwaway
  check reads sits on one line of its own inside a fenced ```` ```text ```` block, never wrapped.
- Deviation section: five bullets labeled `**`am`.**`, `**`unlit`.**`, `**Differs from.**`, `**Commit.**`,
  `**Milestone 5.**`, ~120-column wrap; commits `13bbb79`, `3f8025f`, `f80cbc7`; last bullet
  `The replay need expect nothing.`
- Do not fix `README.md` line 6 ("the run engine is not built yet"): out of scope, reported only.
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green.
- Never run `pkill -f`, `pkill` by name, `killall`; wrap long commands in `timeout`.

## Review Focus

1. **A quoted message that drifts from the code** (a word, a quote mark, `exited` vs `exits`): a person greps logs for
   it and finds nothing. Pinned by the throwaway value check in Task 2 Step 1, built from the real functions and
   source strings, run before and after the edit.
2. **A message wrapped across two lines in the README**: copy-paste and grep both fail. Pinned by the same check (it
   searches the README text line by line for each message, so a wrapped message fails it).
3. **The deviation's named tests do not exist** (a typo in a path or test name): a reader follows a dead pin. Pinned by
   Task 3 Step 1's `test -f` and `grep -n "def <name>"` loop, run after the edit.
4. **A reader takes the `[check]` example for this repository's own profile**: they expect `xarch` findings to be fixed.
   Pinned by Task 1 Step 1's check that `README.md`'s `[check]` example is introduced as an example for "a repository",
   and that `xarch` does not appear in the new text (Task 2 Step 1, item `no xarch`).
5. **A change outside the two files** (an accidental whitespace edit to a test or the profile): pinned by the
   `git diff --stat` check in Task 3 Step 4.

---

## File Structure

| File | Change | Responsibility |
|---|---|---|
| `README.md` | Modify lines 8-29 (`## Repository profile`) | the `[check]` example, its key table, the rules for `check.protected`, the no-flag rule |
| `README.md` | Append after line 304 (end of `### The shape a run accepts`) | `### The checker loop` |
| `docs/project/engine-deviations.md` | Append after the last line (end of `## A card a person has closed is neither run nor resumed`) | `## A configured checker adds a check and fix loop` |

No test file is created or changed. The checks in this plan are throwaway commands run in the shell; they are not
committed (spec §6: a docs test would pin prose).

---

### Task 1: `README.md`, the `[check]` table in `## Repository profile`

**Files:**
- Modify: `README.md:28-29` (after the `profile` command block and its two sentences, still inside
  `## Repository profile`, before `## Board` at line 31)

**Interfaces:**
- Consumes: nothing.
- Produces: the README sentence "The checker loop is described under [The checker loop](#the-checker-loop)", which
  links the anchor Task 2 creates (`### The checker loop` → `#the-checker-loop`).

- [ ] **Step 1: Write the failing check**

Run this from the worktree root (it is the "test"; it is not saved to a file):

```bash
uv run python - <<'EOF'
import re, sys
text = open("README.md", encoding="utf-8").read()
section = text.split("## Repository profile", 1)[1].split("\n## Board", 1)[0]
problems = []
if "[check]" not in section:
    problems.append("no [check] example in ## Repository profile")
for line in ("commands = [\"my-checker --format findings\"]", "max_fixes = 2",
             "protected = [\"architecture/\", \"tests/architecture/\"]"):
    if line not in section:
        problems.append(f"example line missing: {line}")
for row in ("| `check.commands` | a list of non-empty strings | `[]` | the checker commands; none means no checker |",
            "| `check.max_fixes` | an integer from 1 to 5 | `2` | how many times the fixer may run for one subtask |",
            "| `check.protected` | a list of non-empty relative paths with no `..` part | `[]` | what the fixer may not change |"):
    if row not in section:
        problems.append(f"table row missing: {row}")
for phrase in ("`unlit.toml` itself is always protected", "no `--check` flag", "`unlit resume` keeps",
               "a trailing `/` changes nothing", "no patterns", "for a repository"):
    if phrase not in section:
        problems.append(f"phrase missing: {phrase}")
if "xarch check" in section.split("[check]", 1)[-1]:
    problems.append("the [check] example mentions xarch")
print("\n".join(problems) or "OK")
sys.exit(1 if problems else 0)
EOF
```

- [ ] **Step 2: Run it to verify it fails**

Expected: exit 1, the first line `no [check] example in ## Repository profile`, followed by every example line, table
row and phrase as missing.

Also confirm the meaning texts still match the code before copying them:

```bash
grep -n '"check\.' unlit/modules/profile/domain/settings.py
```

Expected: three lines whose meanings are `the checker commands; none means no checker`,
`how many times the fixer may run for one subtask`, `what the fixer may not change`, `Whole(1, 5)` and `default=2` on
`check.max_fixes`.

- [ ] **Step 3: Write the text**

In `README.md`, the section currently ends:

```markdown
The `profile` commands print JSON (`--pretty` indents it) and exit 1 on failure.
A flag beats the profile, and the profile beats the built-in default.

## Board
```

Insert between `A flag beats the profile, and the profile beats the built-in default.` and the blank line before
`## Board`, so the section ends with this exact text (keep the existing two lines as they are):

````markdown
The `profile` commands print JSON (`--pretty` indents it) and exit 1 on failure.
A flag beats the profile, and the profile beats the built-in default.

### A checker

The `[check]` table is optional. This is an example for a repository whose checker is a command `my-checker` that
prints findings; it is not this repository's profile:

```toml
[check]
commands = ["my-checker --format findings"]
max_fixes = 2
protected = ["architecture/", "tests/architecture/"]
```

| Key | Accepts | Default | Meaning |
|---|---|---|---|
| `check.commands` | a list of non-empty strings | `[]` | the checker commands; none means no checker |
| `check.max_fixes` | an integer from 1 to 5 | `2` | how many times the fixer may run for one subtask |
| `check.protected` | a list of non-empty relative paths with no `..` part | `[]` | what the fixer may not change |

- An entry of `check.protected` is a file, or a whole folder, relative to the repository root. In an entry,
  a trailing `/` changes nothing, and there are no patterns: `architecture/` and `architecture` protect the same folder
  and everything in it.
- `unlit.toml` itself is always protected, listed or not.
- `check.max_fixes` and `check.protected` are validated even when `check.commands` is empty or missing, and take
  effect only when `check.commands` names at least one command.
- The profile is the only way to set a checker: there is no `--check` flag. A new run takes the checker of the
  profile, and `unlit resume` keeps the one the run recorded.

What a run does with a checker is under [The checker loop](#the-checker-loop).
````

Note: `### A checker` is a subsection of `## Repository profile`; the `## Board` heading that follows is unchanged.

- [ ] **Step 4: Run the check to verify it passes**

Run the Step 1 command again.
Expected: `OK`, exit 0.

Then check the wrap: no new line is longer than 120 columns except the table rows.

```bash
awk 'NR>=8 && NR<=60 && length($0)>120 && $0 !~ /^\|/ {print NR": "length($0)}' README.md
```

Expected: no output.

- [ ] **Step 5: Commit**

```bash
git add README.md
git commit -m "docs: the [check] table of the repository profile"
```

(On a card branch the commit needs the `Plan-Hash` trailer the workflow gives; if the commit hook refuses for its
lack, add the trailer the run prints and commit again.)

---

### Task 2: `README.md`, `### The checker loop`

**Files:**
- Modify: `README.md` — append at the end of the file, after the last line of `### The shape a run accepts`
  (`block` and `update` accept them, and only a run checks.`)

**Interfaces:**
- Consumes: the link `[The checker loop](#the-checker-loop)` from Task 1, which this heading resolves.
- Produces: the heading `### The checker loop` (anchor `#the-checker-loop`), the last section of `README.md`.

- [ ] **Step 1: Write the failing check**

Run from the worktree root (not saved). It builds each message from the real functions where one exists, and copies
the rest from the source (`check_service.py`), then looks for each as a whole line of the section, leading spaces ignored:

```bash
uv run python - <<'EOF'
import sys
from pathlib import Path
from unlit.modules.workflow.application.logic.findings import findings_brief, FINDINGS_SHOWN
from unlit.modules.runs.application.logic.milestone_integration import check_broken_detail, check_repair_detail
from unlit.modules.runs.domain.steps import WalkEnd

text = Path("README.md").read_text(encoding="utf-8")
section = text.split("### The checker loop", 1)[1] if "### The checker loop" in text else ""
lines = [line.strip() for line in section.splitlines()]
rows = [
    {"message": "unused import", "file": "a.py", "line": 3, "rule": "F401", "fix": None},
    {"message": "too long", "file": "b.py", "line": None, "rule": None, "fix": None},
    {"message": "no docstring", "file": None, "line": None, "rule": None, "fix": "add one"},
]
brief = findings_brief(rows, "<attempt folder>").splitlines()
more = findings_brief([{"message": "m"}] * (FINDINGS_SHOWN + 4)).splitlines()[-1].replace("4", "<n>")
expected_lines = [
    *brief,
    '{"findings": [{"message": "unused import", "file": "a.py", "line": 3, "rule": "F401"}]}',
    '{"findings": []}',
    "<command> exited <code> but reported no finding",
    '<command> printed no findings document (one JSON object with a "findings" list): <reason>',
    "could not run <command>: <error>",
    "the fixer changed protected path(s): unlit.toml. Nothing it did is accepted; put those paths back as they were, then resume.",
    "the fix is not committed, so the branch would not hold it: M a.py",
    "phase 'recheck' gate 'no_findings_gate' failed: blocked=check, detail=1 finding(s) from the check:",
    "All of them: <run folder>/<card>/recheck.2/findings.json",
    check_broken_detail(Path("<worktree>"), "<message>"),
    check_repair_detail("<branch>", Path("<worktree>"), WalkEnd("<status>", "<phase>", "<detail>")),
    "<data dir>/runs/<run id>/<card id>/<phase>.<n>/findings.json",
    more,
]
problems = [f"no line: {line}" for line in expected_lines if line not in lines]
for fragment in ("UNLIT_RUN_ID", "UNLIT_CARD_ID", "3600", "git status --porcelain --untracked-files=all",
                 "`check`, `fix` and `recheck`", "`review` and `verify`", "fourteen phases", "check.max_fixes",
                 "`integrate`", "never resumed", "findings.json"):
    if fragment not in section:
        problems.append(f"no fragment: {fragment}")
for banned in ("xarch", "--check", "severit", "warning-only"):
    if banned in section and not (banned == "--check" and "no `--check` flag" in section):
        problems.append(f"banned: {banned}")
print("\n".join(problems) or "OK")
sys.exit(1 if problems else 0)
EOF
```

- [ ] **Step 2: Run it to verify it fails**

Expected: exit 1, every expected line reported `no line: ...` (the section does not exist yet). If a line built from
a real function reads differently from the text in Step 3 below (for example the `... and <n> more.` line), the code
wins: copy the function's output into Step 3's text, and say so in the report.

- [ ] **Step 3: Write the section**

Append to the end of `README.md` (one blank line after the current last line), exactly:

````markdown

### The checker loop

A repository whose `unlit.toml` names `check.commands` (see [A checker](#a-checker)) has each subtask checked, and its
findings fixed, before the suite verifies it. A repository with no `check.commands` runs exactly as before: the
fourteen phases of `task`, no new record and no new event.

**What a checker is.** A command of `check.commands`, split into words like a `verify` command (no shell), run in the
subtask's worktree with `UNLIT_RUN_ID` and `UNLIT_CARD_ID` set, under the same time limit as a `verify` command
(3600 seconds). Several commands run in order, all of them even after one reports findings; the first broken one stops
the step.

**The findings document.** A checker prints one JSON object on stdout with a `findings` list. Each entry is an object
with a non-blank `message`, and optionally `file` (relative to the folder the command ran in), `line` (an integer of 1
or more), `rule`, `fix` and `hint` (strings). `null` means absent; every other key is ignored. One finding:

```text
{"findings": [{"message": "unused import", "file": "a.py", "line": 3, "rule": "F401"}]}
```

and a clean check:

```text
{"findings": []}
```

What an exit code and an output mean:

| Exit | Stdout | Meaning |
|---|---|---|
| 0 | a document with no finding | clean |
| any | a document with at least one finding | findings, also on exit 0 |
| not 0 | a document with no finding | broken |
| any | not a findings document | broken |
| cannot start | | broken |

A broken checker is reported with one of these messages:

```text
<command> exited <code> but reported no finding
<command> printed no findings document (one JSON object with a "findings" list): <reason>
could not run <command>: <error>
```

A command killed at its time limit is read by the same rows. A broken checker is never sent to the fixer: the phase
escalates.

Two rules for a checker's author:

- Print the document also when there is nothing to report. A checker that prints nothing is broken, not clean.
- Write nothing into the tree that the repository does not ignore. The fixer's commit gate reads
  `git status --porcelain --untracked-files=all`, and any line there escalates the subtask.

**What a run does at a subtask.** With a checker, `task` gains `check`, `fix` and `recheck`
between `review` and `verify`:

- `check` clean: `fix` and `recheck` are skipped, and `verify` runs.
- `check` with findings: `fix` runs the `fixer` role with the findings, the checker commands, the protected paths and
  the suite; then `recheck` runs the checkers again.
- `recheck` clean: `verify` runs, so every fix is followed by the whole suite.
- `recheck` with findings: back to `fix`, with the new findings as feedback.

The fixer runs at most `check.max_fixes` times for one subtask; then the subtask escalates at `recheck`. With
`max_fixes = 1` there is no second fix. A resume keeps the loop count and the cap the run recorded.

**The brief.** The findings reach the fixer, and a person, as a brief:

```text
3 finding(s) from the check:
- a.py:3: unused import [F401]
- b.py: too long
- no docstring Fix: add one
All of them: <attempt folder>/findings.json
```

It shows at most 20 findings, then a line:

```text
... and <n> more.
```

**The protected paths.** `check` records a fingerprint of the protected paths before any fix. After each `fix` two
gates run; either failure escalates the subtask at `fix` at once, and nothing after it runs:

```text
the fixer changed protected path(s): unlit.toml. Nothing it did is accepted; put those paths back as they were, then resume.
the fix is not committed, so the branch would not hold it: M a.py
```

A resume compares against the same first fingerprint.

**Where the findings are when a run escalates.** An escalation's detail is in the run's report, in the `escalated`
event and in the card's outcome comment. When the cap is reached (escalated at `recheck`) the detail holds the brief:

```text
phase 'recheck' gate 'no_findings_gate' failed: blocked=check, detail=1 finding(s) from the check:
- <message>
All of them: <run folder>/<card>/recheck.2/findings.json
```

An escalation at `fix` carries its gate's message instead, not the findings; they are in the `findings.json` of the
last `check` or `recheck` attempt folder. Every `check` and `recheck` attempt writes all its findings to
`findings.json` in its attempt folder (`[]` when clean; nothing for a broken checker):

```text
<data dir>/runs/<run id>/<card id>/<phase>.<n>/findings.json
```

**After Integrate.** A milestone run, after merging the last story tip and before the final verification, checks the
integrated branch once. That first check has no attempt folder (so no `findings.json` and no `All of them` line) and
no `UNLIT_RUN_ID` or `UNLIT_CARD_ID`.

- Clean: nothing is recorded, and the final verification runs.
- Broken: the run escalates with

  ```text
  the check of the integrated branch could not run in <worktree>: <message>
  ```

- Findings: a subtask `check` under the story `integrate` walks `fix`, then `recheck`, under the same cap; its
  `recheck` writes `findings.json`. When it ends done, the final verification runs. Otherwise the run escalates with

  ```text
  the fixer did not clear the check of <branch>: phase '<phase>' ended <status> (<detail>). The branch and worktree are left as they are in <worktree>; a human must fix what the check reports there, then relaunch.
  ```

  This repair walk is never resumed.

A story run or a card run has no Integrate, so no second check; the walks of the `integrate` resolver are not checked.
````

Two checks on the text you pasted:

- The `check_repair_detail` line must be exactly what Step 1 builds; `phase '<phase>'` is quoted with single quotes
  because the code writes the phase with `!r`.
- The `<message>` line in the cap example is the brief's row for a finding with only a message.

- [ ] **Step 4: Run the check to verify it passes**

Run the Step 1 command again.
Expected: `OK`, exit 0.

Then the wrap: only fenced message lines and table rows may pass 120 columns.

```bash
awk '/^### The checker loop/{on=1} on && length($0)>120 && $0 !~ /^\|/ && $0 !~ /^ *(the |phase |<command>|could not|\{)/ {print NR": "length($0)}' README.md
```

Expected: no output.

And the README's only claims about flags are negative:

```bash
grep -n -- "--check" README.md
```

Expected: one line, `The profile is the only way to set a checker: there is no `--check` flag. ...`.

- [ ] **Step 5: Run the gates**

```bash
timeout 1800 uv run pytest -q
uv run ruff check
uv run xarch check --strict
```

Expected: all three pass (this task changes only `README.md`; any failure is unrelated to it and must be reported
with its output, not worked around).

- [ ] **Step 6: Commit**

```bash
git add README.md
git commit -m "docs: the checker loop, from the check to the repair after Integrate"
```

---

### Task 3: `docs/project/engine-deviations.md`, the checker deviation

**Files:**
- Modify: `docs/project/engine-deviations.md` — append after the last line (the `**Milestone 5.**` bullet of
  `## A card a person has closed is neither run nor resumed`).

**Interfaces:**
- Consumes: nothing from Tasks 1-2.
- Produces: the heading `## A configured checker adds a check and fix loop` (anchor
  `a-configured-checker-adds-a-check-and-fix-loop`), the file's last section. No replay expectation names it.

- [ ] **Step 1: Write the failing check**

Run from the worktree root (not saved):

```bash
uv run python - <<'EOF'
import re, subprocess, sys
from pathlib import Path
text = Path("docs/project/engine-deviations.md").read_text(encoding="utf-8")
head = "## A configured checker adds a check and fix loop"
problems = []
if head not in text:
    problems.append("no section"); print(problems[0]); sys.exit(1)
section = text.split(head, 1)[1]
if "\n## " in section:
    problems.append("the section is not the last one")
labels = re.findall(r"^- \*\*(.+?)\*\*", section, re.M)
if labels != ["`am`.", "`unlit`.", "Differs from.", "Commit.", "Milestone 5."]:
    problems.append(f"bullets: {labels}")
for fragment in ("No recording", "`13bbb79`", "`3f8025f`", "`f80cbc7`", "The replay need expect nothing."):
    if fragment not in section:
        problems.append(f"no fragment: {fragment}")
for commit in ("13bbb79", "3f8025f", "f80cbc7"):
    if subprocess.run(["git", "cat-file", "-e", commit + "^{commit}"]).returncode:
        problems.append(f"no commit {commit}")
pins = re.findall(r"`(tests/[^`:]+\.py)(?:::(\w+))?`", section)
named = {path for path, _ in pins}
for need in ("tests/acceptance/test_checker_loop.py", "tests/modules/workflow/application/test_walk_checked.py",
             "tests/modules/runs/application/services/test_integration_service.py"):
    if need not in named:
        problems.append(f"not named: {need}")
if ("tests/modules/runs/application/services/test_integration_service.py",
        "test_without_a_checker_integrate_makes_the_calls_it_made") not in pins:
    problems.append("not named: test_without_a_checker_integrate_makes_the_calls_it_made")
for path, name in pins:
    if not Path(path).is_file():
        problems.append(f"missing file: {path}")
    elif name and f"def {name}(" not in Path(path).read_text(encoding="utf-8"):
        problems.append(f"missing test: {path}::{name}")
if any(len(line) > 120 and "`tests/" not in line for line in section.splitlines()):
    problems.append("a line over 120 columns")
print("\n".join(problems) or "OK")
sys.exit(1 if problems else 0)
EOF
```

- [ ] **Step 2: Run it to verify it fails**

Expected: `no section`, exit 1.

- [ ] **Step 3: Write the section**

Append to the end of `docs/project/engine-deviations.md` (one blank line after the current last line), exactly:

```markdown

## A configured checker adds a check and fix loop

- **`am`.** A step's failure cannot be sent back to an earlier phase, and there is no checker: a run has no check and no
  fixer, and the first failing gate escalates.
- **`unlit`.** A repository whose `unlit.toml` names `check.commands` gets `check`, `fix` and `recheck` between `review`
  and `verify`. The fixer runs at most `check.max_fixes` times for one subtask, then the subtask escalates at `recheck`;
  a changed protected path or an uncommitted fix escalates at `fix`. After Integrate, a milestone run checks the
  integrated branch and walks its findings through the fixer before the final verification.
- **Differs from.** No recording: a run with no checker is unchanged and no recorded run has one. The pins are
  `tests/acceptance/test_checker_loop.py`, `tests/modules/workflow/application/test_walk_checked.py`,
  `tests/modules/workflow/application/services/test_check_service.py`,
  `tests/modules/workflow/application/services/test_checked_declared.py` and
  `tests/modules/runs/application/services/test_integration_service.py::test_without_a_checker_integrate_makes_the_calls_it_made`.
- **Commit.** `13bbb79` (a step loops back), `3f8025f` (the checked task), `f80cbc7` (the check after Integrate).
- **Milestone 5.** The replay need expect nothing.
```

- [ ] **Step 4: Run the check to verify it passes, and the scope**

Run the Step 1 command again.
Expected: `OK`, exit 0.

Then the scope of the card against `bb868b66`, the commit the card's worktree started from:

```bash
git diff --stat bb868b66 -- . ':!docs/superpowers'
```

Expected: exactly two files, `README.md` and `docs/project/engine-deviations.md`.

- [ ] **Step 5: Run the gates**

```bash
timeout 1800 uv run pytest -q
uv run ruff check
uv run xarch check --strict
```

Expected: all three pass. `tests/architecture/` reads `docs/project/`; the new section is not under a Findings
heading, so `test_findings_name_their_closing.py` is unaffected. `tests/scenario/test_replay_runs.py` (its own CI job)
needs no expectation for a section with nothing to expect.

- [ ] **Step 6: Commit**

```bash
git add docs/project/engine-deviations.md
git commit -m "docs: a configured checker adds a check and fix loop, as a deviation from am"
```

- [ ] **Step 7: Report the differences**

The card's report names, without changing anything for them (spec §7):

- M06 §5.5 describes a `CheckSettings` record; the code has none (commit `e61c3039`): `WalkSubtask` takes the
  checker's values directly. The docs name neither.
- M06 §7.1 says `max_fixes` and `protected` are read only when `commands` is not empty; the code validates them always
  and ignores their values when `commands` is empty. The README says what the code does.
- The plan calls this part `06.3.4`; the card is `06.3.6`.
- `README.md` line 6 still says "the run engine is not built yet": stale, outside this card, not fixed.
- Any line Task 2 Step 2 found built differently by the code than the spec quoted.
<!-- task-pipeline: validated -->
