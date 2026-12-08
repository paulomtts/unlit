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
