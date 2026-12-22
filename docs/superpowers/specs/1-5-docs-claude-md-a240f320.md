# 1.5 docs: CLAUDE.md, testing.md, the audit and the roadmap say the scenario tier is gone — design spec

Card `a240f320`, story `76e7e625` ("1 The recordings and the stand-in move, the map follows, then the tier is
deleted"), milestone `058d0213` ("M11 The scenario tier goes"). Blocked by card `497f96f1` (1.4, the tier, its CI job
and its settings deleted and the stand-in moved; commits `074c27e8`, `c5930d8b`, `6efda24f`). Docs card: no code, no
new tests.

## Parent constraints

M11 has no separate design document. The milestone card's description is the parent spec, as in
`docs/superpowers/specs/1-4-tests-delete-tests-497f96f1.md:9-12` and
`docs/superpowers/specs/1-3-docs-the-other-test-4daf52a6.md:9-12`. It is cited by paragraph: P1 "Goal", P2 "Why this is
more than a deletion", P3 "Order", P4 "Decisions", P5 "Run order". Repository rules are cited by line of `CLAUDE.md`
as it stands before this card.

- `tests/scenario/` is deleted, as the owner decided on 12-09; the recordings stay as data because real tests still
  read them, and the stand-in agent stays because acceptance tests still start it (milestone P1).
- "1.5 the docs say so": this card is the last of the chain, after 1.4 deleted the tier (milestone P3; story
  description). Each card leaves all three gates green (`CLAUDE.md:9-20`).
- The recordings were moved, not edited (milestone P4). The docs now say the rule of `CLAUDE.md:34` ("its recordings
  stay as `am` made them. Never edit them") about `tests/recordings/`; the rule itself is kept, not loosened
  (`CLAUDE.md:38`).
- The parity axis is not deleted: the owner decides that (card). This card only says what of it stays and what is
  gone.
- `tests/scenario/TEST_MAP.md` and `tests/scenario/NOT_RECORDED.md` were deleted with the folder by 1.4
  (`docs/superpowers/specs/1-4-tests-delete-tests-497f96f1.md:34-38`, "every tracked file"). They now live only in git
  history.
- The engine test map was handled by 1.2 and 1.3; `docs/superpowers/` is history (card).
- Roadmap: edit only the JSON block (`docs/roadmap.html:3-9`, the AGENTS comment); never renumber an id; text fields
  accept backticks and nothing else. Do not republish the page (card).
- A card changes at most about 300 lines (`CLAUDE.md:24-27`). Expected here: about 60 lines changed.
- STEP LIMIT RULE (card): no step runs the whole suite or a whole test folder other than `tests/architecture`. The
  run's own verify step runs the full gate.

## Facts the docs must state

Every rewritten sentence states these, and only these, about the tier (checked on this branch):

- The scenario tier, `tests/scenario/`, replayed the recordings of the pinned `am` engine. Milestone M11 deleted it,
  with its CI job `scenario` and its pytest and `xarch` settings, on 2026-12-22.
- The `am` recordings stay as data in `tests/recordings/` (71 entries: the run recordings and `seams/`, which holds
  `launcher.json` and `steps.json`). They stay as `am` made them and are never edited. They are read by the runstore
  tests (`tests/modules/runstore/recordings.py`, `tests/modules/runstore/adapters/test_recording_loads.py`), the seam
  tests (`tests/modules/harness/launcher_recording.py`, `tests/modules/workflow/steps_recording.py`,
  `tests/modules/workflow/verify_recording.py`) and the git tests
  (`tests/git/modules/workflow/adapters/test_git_cli_replay.py`). A doc names "the runstore, seam and git tests"; it
  need not list the files.
- The stand-in agent, `fake_claude.py`, and its tests live in `tests/acceptance/`.
- `uv run pytest -q -n 4` does not collect `tests/soak/` (`pyproject.toml`, `norecursedirs = ["soak"]`). There is no
  scenario CI job.
- The wall-clock guard (`tests/architecture/test_no_wall_clock.py`) scans every test file; it has no exemption.
- The guard named `scenario-coverage` (in `uv run xarch check --strict`) is about `Result` variants and table rows, not
  the tier. It keeps its name and every mention of it stays.

## What must be true after this card

1. **`CLAUDE.md`.**
   - Gates (lines 17-19): the bullet reads that `uv run pytest -q -n 4` runs the suite on four `pytest-xdist` workers
     and does not collect `tests/soak/`. The sentence about the `scenario` CI job is gone.
   - Rules (line 34): the bullet reads, in substance: the `am` recordings in `tests/recordings/` stay as `am` made them;
     never edit them. They are data read by the runstore, seam and git tests; the scenario tier that replayed them was
     deleted by milestone M11, and the stand-in agent lives in `tests/acceptance/`.
   - The audit (lines 45-46): after the list of axes, one sentence: the parity axis keeps the engine test map and the
     deviations list; the replay of the recordings (the scenario tier) was deleted by milestone M11.
   - Line 53: "no test asserts on the wall clock; only `wait_until` in `tests/modules/runstore/wait.py` waits on a
     deadline." (the "outside `tests/scenario/`" exemption is gone).
   - Line 57: "A fixed finding becomes a new test, so it stays closed." ("or scenario" is gone).
   - Nothing else in the file changes.

2. **`docs/project/testing.md`.**
   - Index line 15 and heading line 96 become `3.6 scenario (deleted)`; no other section is renumbered (other docs cite
     section numbers, e.g. `docs/project/board-contract.md:7` cites roadmap 3.7, and a renumbering would silently
     move them).
   - Section 3.6's litmus block is replaced by a short paragraph (not a TIP block) stating the facts above: what the
     tier was, that M11 deleted it on 2026-12-22, where the recordings are and who reads them, and that the stand-in
     lives in `tests/acceptance/` beside the acceptance tests that start it.
   - The tier table (line 42), the files table (line 188) and the data table (line 273) lose their `scenario` row.
   - Running (lines 57-58): the first bullet ends "it does not collect `tests/soak/`"; the scenario bullet is gone.
   - Section 3.4 litmus (line 89): the sentence "If an agent runs as well, it is a scenario test." is removed; section
     3.7 litmus (line 104): "it is a git, scenario or acceptance test" becomes "it is a git or acceptance test". Both
     mirror the profile edits of 1.4 (`architecture/unlit/unlit.yaml`; 1.4 spec item 7).
   - Line 194 ("the list of scenarios") and line 382 (`scenario-coverage`) use the word in its other senses and are
     not touched.

3. **`docs/project/parity-run.md`.** Row 4 of the criteria table (line 27) stays as the record of 12-07. One line is
   added right after the table: the scenario tier of criterion 4 was deleted by milestone M11 on 2026-12-22; the result
   above stands as the record of the run.

4. **`docs/project/artifacts/guards/no-wall-clock.md`.** Line 7 reads "An `assert` in `tests/` that reads the wall
   clock ..." (the parenthesis "(not `tests/scenario/`)" is gone). Nothing else changes.

5. **`docs/project/engine-deviations.md`.** Every section is history (each is dated by its **Commit.**) and is not
   edited, including its **Milestone 5.** bullet and its `tests/scenario/` paths. Only the intro (lines 3-6) changes:
   - "The recordings of milestone 0 stay as `am` made them; milestone 5's replay of them must expect each difference
     below." is now false. It becomes: the recordings of milestone 0 stay as `am` made them, in `tests/recordings/`;
     milestone 5's replay of them expected each difference below.
   - One added sentence: that replay, the scenario tier, left with milestone M11 on 2026-12-22, so each section's
     **Milestone 5.** bullet and `tests/scenario/` paths are history, and a section written from now on has the first
     four bullets (**`am`.**, **`unlit`.**, **Differs from.**, **Commit.**).
   - The sentence "A deviation that changes a recorded value also changes the `unlit` test that pinned the old value
     ..." stays.

6. **`.claude/skills/audit/dimensions/parity/CHECKLIST.md`.** The axis, its three checks, their ids and their
   `applies-to` stay.
   - Frontmatter `standards` (line 5) drops the two deleted files: `[docs/project/engine-test-map/README.md,
     docs/project/engine-deviations.md]`. The frontmatter stays valid YAML.
   - Line 24: the recordings live in `tests/recordings/` and are never edited (the rest of the sentence stays). Then a
     short paragraph: what stays (the engine test map, the deviations list, the docs and the roadmap); what is gone
     (the replay of the recordings, the scenario tier, deleted by milestone M11); and that `TEST_MAP.md` and
     `NOT_RECORDED.md` are read from git history:
     `git show "$(git log --diff-filter=D -1 --format=%h -- tests/scenario/TEST_MAP.md)~1:tests/scenario/TEST_MAP.md"`
     (the same with `NOT_RECORDED.md`). The command names no commit hash, so it survives a squash merge.
   - PA1 (d) (line 49) and Look for (line 53): they name the two files as "the deleted `tests/scenario/TEST_MAP.md`
     (and `NOT_RECORDED.md`), read from git history as above".
   - PA2 (lines 71-72): "Milestone 5's replay of the recordings then fails on a difference no one wrote down." becomes:
     a reader then cannot tell a deliberate difference from a regression.
   - PA2 Look for (line 80): a section written after M11 is missing one of its four bullets (**`am`.**, **`unlit`.**,
     **Differs from.**, **Commit.**); the **Milestone 5.** bullet of older sections is history and its absence in a
     new section is not a finding.
   - PA2 Confirm by (line 83): "a recording in `tests/recordings/`".
   - PA2 Severity (lines 86-87): "high when the difference shows in an output a recording holds, since the recording is
     the only record of what `am` printed; medium otherwise."
   - Line 128: "- the replay of the recordings itself: gone with the scenario tier, deleted by milestone M11."
   - Other mentions of milestone 5 that describe the past (examples, map findings) stay.

7. **`.claude/skills/audit/dimensions/parity/examples.md`.** Line 29: "what milestone 5's replay must expect" becomes
   "what milestone 5's replay had to expect (the replay left with M11)". Nothing else changes.

8. **`.claude/skills/audit/dimensions/test-quality/CHECKLIST.md`.**
   - Line 25 becomes: the recordings in `tests/recordings/` are `am`'s and are never edited, so a finding against a
     recording is reported, not fixed; a finding against a test that reads one is fixed in the test. The scenario tier
     (`tests/scenario/`) was deleted by milestone M11.
   - Line 156: the Not-a-finding list ends "...or its own `infra/` client; `tests/soak/`." (`tests/scenario/` is gone;
     the `claude` stand-ins of `tests/acceptance/` are already listed on line 154).
   - Lines 39 and 168 name the `scenario-coverage` guard and are not touched (the card's "lines near 39, 168" is
     resolved here: they do not say the folder is frozen).

9. **`.claude/skills/audit/SKILL.md` and `.claude/workflows/audit.js`** (not named by the card, found by its grep;
   they repeat the frozen-folder rule to every audit agent, so leaving them would tell agents a falsehood):
   - `SKILL.md:105` becomes: a finding against a recording in `tests/recordings/` is reported, never fixed: the
     recordings stay as `am` made them.
   - `SKILL.md:97`: "a fixed finding becomes a test, so it stays closed" ("or a scenario" is gone).
   - `audit.js:253`: the string becomes `'- A finding against a recording in tests/recordings/ is reported, never
     fixed.\n' +`. Only the text inside the quotes changes; the line stays one string literal joined by `+`, and the
     file stays valid JavaScript (`node --check .claude/workflows/audit.js` passes if `node` is installed).

10. **`docs/roadmap.html`** (JSON block only):
    - `stopped.resume`: the first clause ("First, the scenario tier is deleted (milestone `M09 Real-code tests` is
      done, see above; it uses `xarch` 0.4.1 with a `fakes.only` list of edges): `tests/scenario/` replays `am` for
      parity, and `am` is retired.") is removed; "Second, milestone `M08 Run ergonomics`" becomes "First, milestone
      `M08 Run ergonomics`"; the rest of the field stays word for word.
    - `stopped.note`: one sentence is added before its last sentence ("Phases 08 and 09 still wait for the owner's
      work."): milestone `M11 The scenario tier goes` is done on 2026-12-22: `tests/scenario/` and its CI job are
      deleted; the `am` recordings stay as data in `tests/recordings/`, read by the runstore, seam and git tests; the
      stand-in agent lives in `tests/acceptance/`.
    - `stopped.date` and `updated` become `"2026-12-22"`; `draft` becomes `60`.
    - `stand.lead`: the clause "; the `scenario` job runs only for pull requests into `main` or when started by hand
      (pull requests 54 and 55)" is removed, so the sentence reads "CI runs once per pull request (and on pushes to
      `main`)."
    - History stays: `phases[2]` (its `done_when` and the `source` of items 0, 5 and 6), `phases[6].items[0].source`
      and `decisions[0].answer` describe the past and are not touched.
    - No other key changes; no id is renumbered; the block parses as JSON; the page is not republished.

11. **The grep is clean.** `grep -rn 'tests/scenario' CLAUDE.md docs .claude .github` prints only:
    - `docs/superpowers/**` (history);
    - `docs/project/engine-test-map/**` (cards 1.2 and 1.3);
    - the historic sections of `docs/project/engine-deviations.md` and its new intro sentence;
    - `docs/roadmap.html` history (`phases[2].items[0].source`);
    - the explaining sentences this card writes (`CLAUDE.md` rules bullet, `testing.md` 3.6, the parity checklist's
      git-history command and its PA1 mentions, the test-quality checklist line 25).

    And `grep -rn 'scenario' CLAUDE.md .claude/skills/audit .claude/workflows` prints no line that says the tier
    exists, runs, or is frozen.

12. **The gates stay green.** `uv run pytest -q tests/architecture` (the audit meta-tests read only
    `docs/project/engine-test-map/`, which this card does not edit), `uv run ruff check`, `uv run xarch check --strict`.

## Error paths

- **A rewritten sentence would need a fact not listed above** (a count, a date, a reader): check it on the branch
  first (`ls`, `git log`, `grep`); if it cannot be checked, leave the fact out rather than guess.
- **The roadmap JSON no longer parses** after an edit: the page renders blank. Check with
  `uv run python -c "import json,re; s=open('docs/roadmap.html').read(); json.loads(re.search(r'id=\"roadmap-data\">(.*?)</script>', s, re.S).group(1))"`;
  it must exit 0. Text inside a JSON string uses no unescaped `"`.
- **The parity checklist frontmatter no longer parses**: the audit workflow's Select phase reads it. Check with
  `uv run python -c "import yaml; t=open('.claude/skills/audit/dimensions/parity/CHECKLIST.md').read(); yaml.safe_load(t.split('---')[1])"`
  if PyYAML is importable; else compare the edited line's shape with line 5 before the edit.
- **An edit seems to need a code or test change** (for example a test that reads `CLAUDE.md`): none does
  (`tests/acceptance/test_composition.py:518` writes its own `CLAUDE.md` into `tmp_path`). If one turns up, stop and
  report; this card changes no code.
- **A sentence of a historic section looks false**: leave it; history is not rewritten (card). Only the intro of
  `engine-deviations.md` changes.

## Tests that prove it

| Check | Tier | Why |
| --- | --- | --- |
| `uv run pytest -q tests/architecture` | guard | The audit meta-tests (`CLAUDE.md:48-54`) and the wall-clock guard; they must stay green. They read none of the edited files, so this proves the card broke nothing. |
| `uv run ruff check` | gate | Unchanged Python; stays green. |
| `uv run xarch check --strict` | gate | Unchanged profile and code; stays green. |
| roadmap JSON parse (error paths) | check | Proves item 10 keeps the page valid. |
| parity frontmatter parse (error paths) | check | Proves item 6 keeps the audit's Select phase working. |
| `node --check .claude/workflows/audit.js` (if `node` exists) | check | Proves item 9 keeps the workflow script valid. |
| the greps of item 11 | check | Prove no doc still says the tier exists. |

No new test is added: this is a docs card (card), and no test reads these files.

## Order for the planner

One task is enough; split in two only if a reviewer would judge them apart:

1. `CLAUDE.md`, `docs/project/testing.md`, `parity-run.md`, `artifacts/guards/no-wall-clock.md`,
   `engine-deviations.md` intro, `docs/roadmap.html` (items 1-5, 10), then the JSON parse.
2. `.claude/skills/audit/` (parity checklist and examples, test-quality checklist, `SKILL.md`) and
   `.claude/workflows/audit.js` (items 6-9), then the YAML parse and `node --check`.

Then the greps of item 11 and the three checks of item 12.

## Out of scope

- `docs/superpowers/**` and `docs/project/engine-test-map/**` (history; cards 1.2 and 1.3).
- The historic sections of `docs/project/engine-deviations.md`, row 4 of `parity-run.md`, and the historic roadmap
  entries listed in item 10.
- Deleting or renaming the parity axis, or any check id: the owner decides that.
- The `scenario-coverage` guard and every mention of it.
- Any code, test, profile or CI change (card 1.4 did them).
- Republishing the roadmap artifact (owner only, on request).
- The pinned `am` checkout (read only).
