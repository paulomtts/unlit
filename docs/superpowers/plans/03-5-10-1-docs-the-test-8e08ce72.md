# 03.5.10.1 docs: the test map of milestone 5 and the phase's done-when list — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bring `docs/project/engine-test-map/README.md` up to the end of milestone 5: what milestone 5 brought over,
every finding that deferred to "Milestone 5" closed with what actually closed it, the milestone-5 "files mapped" table
recounted, and a new "Phase 03 done-when" section with evidence for each item.

**Architecture:** One document changes, `docs/project/engine-test-map/README.md`. No source, no test, no other
document. The two meta-tests that read the README (`tests/architecture/test_findings_name_their_closing.py`,
`tests/architecture/test_map_rows_name_real_tests.py`) are the automated proof; the check commands in each task are
the RED/GREEN cycle of a docs card.

**Tech Stack:** Markdown; `uv run pytest`, `uv run ruff check`, `uv run xarch check --strict`, `uv run xarch review`,
`gh`, `git`.

**Spec:** `docs/superpowers/specs/03-5-10-1-docs-the-test-8e08ce72.md`

## The spec (verbatim)

The spec this plan implements, `docs/superpowers/specs/03-5-10-1-docs-the-test-8e08ce72.md`, prepended as it
stands; its headings are demoted one level.

## 03.5.10.1 docs: the test map of milestone 5 and the phase's done-when list

Card `8e08ce72`. Story S10 "The map and the report" of milestone 5 (milestone design
`docs/superpowers/specs/2026-12-03-phase-03-milestone-5-runs-design.md`, §8 l. 196: "milestone 5's section of the map
README, the closed debts, the replay map checked, the phase's done-when list").

### 1. What this card delivers

One file changes: `docs/project/engine-test-map/README.md`. No source, no test, no other document (card text: "Do not
edit any other document"). The card is done when a reader of that README can see, without opening another file:

1. what milestone 5 brought over from `am`, and what stays not brought over;
2. that no README entry still defers to "Milestone 5" as a future milestone: each now names what closed it, or says
   plainly that nothing did and whose call it is;
3. that the milestone-5 "files mapped" table counts every milestone-5 map, with counts that match the map files;
4. for each of the five items of the phase design's §12 ("Done when", phase design l. 270-280), whether it is met,
   with the evidence (the command run and a summary of its output), or why not;
5. what `xarch review` over the four modules raised, and what was done about each doubt, or why it raised none.

The three gates stay green: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` (`CLAUDE.md`,
"Gates"). Two of the gate's meta-tests read this file and constrain its form (§5).

### 2. Inherited constraints

- Only `README.md` of the map folder is edited. The per-map files (`test_*.md`, `steps_seam_*.md`, `outside_proof.md`,
  `replay.md`) keep their own findings as they are, even where their text still ends `Milestone 5` (card text). The
  README states this once (§3.2).
- The map's verdict words, columns and closing forms are those of the README's own header (README l. 1-21) and of
  `tests/architecture/test_findings_name_their_closing.py` (§5).
- What milestone 5 brings over and what it does not: milestone design §2 (l. 29-52); phase design §5 (l. 95-101):
  `export`, `migrate` and the legacy import are not brought over.
- Where the code went: milestone design §3 (l. 54-91) and phase design §6 (l. 121-162); the README describes placement
  in the words the earlier "Milestone N brought over" lists use (module, port, adapter, service, `application/logic/`).
- The engine speaks as `unlit` (phase design §5 l. 110-118): names quoted from `am` stay `am`'s, everything said about
  `unlit` uses `unlit`'s names.
- Each milestone's PR carries its map (phase design §7 l. 182-195; §12 l. 276-277).
- Never loosen a gate, a guard or a test; nothing under `tests/scenario/` is touched (`CLAUDE.md`, "Rules for every
  card").
- No commits of the spec by this author; the engineer who executes the plan commits the README.

### 3. Observable behavior of the README after the card

#### 3.1 "Not yet brought over" (README l. 1338 onward)

- **Source files table.** The row `5, runs` is removed: every file in it is now brought over or explicitly not.
  `runs.py`'s `RunnerFactory` moves to the `not brought over` row with its reason and link
  ([test_runs.md](test_runs.md#findings) Finding 5), because milestone 5 did not carry it by design. The
  `not brought over` row otherwise stays as it is (`export.py`, `migrate.py`, `store/legacy.py` and the parts it already
  lists). If any other part of `bases.py`, `comments.py`, `integration.py`, `orchestrate.py`, the write side of `cli.py`,
  `models.py` or `prompt.py` was not carried (check each map's `Where each name went` / `Where each class went`
  section), it is named in the `not brought over` row with its reason and link, never silently dropped.
- **"Milestone 5 brought over:"** a new bullet list after the milestone-4 list and before `**Test files**`, in the same
  shape as the milestone-2/3/4 lists: one bullet per `am` source file (or file part), saying "in full" or "in full but
  ..." and where it went in `unlit` (module, `domain/`, `application/logic/`, service, port, adapter, controller use
  case, `cli/` command, `unlit/bootstrap/app.py`), with a link to the map file that proves it. Required bullets, at
  least: `bases.py` ([test_bases.md](test_bases.md), [test_base_branch.md](test_base_branch.md)); `integration.py`
  ([test_integration.md](test_integration.md)); `comments.py` ([test_comments.md](test_comments.md));
  `orchestrate.py` ([test_orchestrate.md](test_orchestrate.md)); `runs.py`, the part milestone 2 left, but
  `RunnerFactory` ([test_runs.md](test_runs.md)); the write side of `cli.py` (`run`, `resume`, `pause`, `cancel`,
  `reset`, the dry runs, the detached runs, `HANDLED`) ([test_cli.md](test_cli.md)); the rest of `models.py`; the rest
  of `prompt.py` (`RepoDocReader`); the `grafo` adapter; the use cases added to `workflow` and `runstore` (a pointer to
  the two existing "Milestone 5: use cases added to ..." sections, not a copy); the composition root's `workflow` and
  `runs` wiring and the four debts (a pointer to "Milestone 4: left for the composition root, milestone 5").
  Every class, port, adapter or service the list names exists under `unlit/` (check with `grep -rn "class <Name>"
  unlit/`); every file it names exists.
- **Stale milestone-4 lines** in the milestone-4 list are corrected in place where card `67fd98f3` changed them:
  "`git_lock` as the port `RepositoryLock`, which has no adapter yet" names its adapter now, and "`PhaseJournal` and
  `RecordedRuns` have no adapter yet" names theirs (`RunstoreJournal`, `RunstoreRecordedRuns`, and the
  `RepositoryLock` adapter of `tests/modules/workflow/adapters/test_harness_repository_lock.py`), each with "(card
  `67fd98f3`)".
- **Test files table.** The row `5` is removed and the row `2 and 5, split by command` becomes `2 and 5`: the read rows
  milestone 2 mapped and the write rows milestone 5 mapped, both in [test_cli.md](test_cli.md). The milestone-5 test
  files (`tests/test_bases.py`, `tests/test_base_branch.py`, `tests/test_comments.py`, `tests/test_integration.py`,
  `tests/test_orchestrate.py`, `tests/test_runs.py`) are named in the "Milestone 5 brought over" list instead, as
  milestone 3 named its test files. The `not brought over`, `none` and `2, helpers only` rows stay; the helper row's
  remark that "the test files of milestones 4 and 5 that use it bring their own reshaping" stays true or is corrected.
- **The section's lead paragraph** ("The owner is a milestone ... It can also be 'not brought over' ...") stays valid:
  after the card, the only owners left are `not brought over`, `none` and the helper/milestone-2 rows; one sentence
  says that after milestone 5 nothing of `am` is owned by a later milestone.

#### 3.2 Entries that name Milestone 5

`grep -n 'Milestone 5' docs/project/engine-test-map/README.md` lists about 58 lines at the start of the card. Each
entry (numbered or bulleted, in any `## Findings` / `## Milestone N: findings` section, including the milestone-wide
subsections, and the entry under "Milestone 4: findings" milestone-wide l. ~1241-1245) whose closing is the bare
`Milestone 5`, `Milestone 5 (...)`, `Milestone 5: ...`, `Milestone 5, when ...` or `Milestones 4 and 5` (any form
that is not `the maintainer's call`; 46 entries at the start of the card, beside 5 maintainer's calls) is rewritten so its closing names what
actually closed it. Rules, checked per entry against the repository, not assumed:

| What the repository shows | Closing to write |
|---|---|
| A milestone-5 card's test proves the behaviour (find it: the per-map `Where each ... went` and the milestone-5 maps; then `grep -rn "def <test>" tests/`) | `Closed by card \`<8-hex id>\`: <the test, as path::name>.` |
| Only a replay row proves it (a scenario `replayed` or `deviation` in [replay.md](replay.md)) | `Closed by card \`<replay card id>\`: the replay row \`<scenario>\` (<verdict>).` Replay card ids: `77cfa7d5`, `39a191fc`, `7cdbb736`, `3c8f5d48`, `5ca8f66f`, `4b324ec4`, `4bde458b` (the one that replayed that scenario, from replay.md). |
| The composition root wired it | `Closed by card \`67fd98f3\`: <the wiring in unlit/bootstrap/app.py and the test that builds it>.` |
| A deviation records and tests it | `Closed by <test> ... [engine-deviations.md](../engine-deviations.md#<anchor>).` |
| The two-halves shape (unit half + recording half joined by data) is all the proof there is, and the milestone design accepts it | `None, by design (<one-clause reason>).` |
| Nothing proves it and it is a gap | State the gap in the entry, then `Milestone 5, the maintainer's call.` The entry is also listed under "Phase 03 done-when" (§3.4) as open. |

- A card id is written only where that card's own commit or map says it brought the proving test or wiring (`git log
  --format='%h %s' -- <test file>` and the map's `Source:` line). Never guess an id.
- An entry already ending `Milestone 5, the maintainer's call` is left as it is unless a card has since settled it, in
  which case it gets that card's closing; it is not rewritten into a closing nobody made.
- The rewritten entry keeps its number, its first part (what the gap was) and its trailing link to the map file. Only
  its last sentence changes, plus at most one clause naming the proof.
- Lines that mention milestone 5 but are not findings entries (section leads such as README l. 303, 844, 980 that
  explain what "Milestone 5" means as a closing) are reworded in the past tense ("named the milestone whose code
  closed it; after milestone 5 each such entry names the card") so they stay true.
- One sentence under the new "Milestone 5 brought over" list (or at the head of §3.4) says that the per-map files keep
  their original `Milestone 5` closings and the README carries the closing that replaced each, because this card edits
  no other document.
- Afterwards, the only findings entries whose last sentence names milestone 5 end `Milestone 5, the maintainer's
  call`. A line `grep` cannot show this (closings wrap across lines), so check it entry by entry with the meta-test's
  own reader, and record the output in the plan:

  ```
  uv run python -c "
  import re,sys; sys.path.insert(0,'tests/architecture'); import test_findings_name_their_closing as t
  text=open('docs/project/engine-test-map/README.md').read()
  for s in t._sections(text):
      for n,e in t._entries(s):
          last=t._SENTENCE_END.split(e)[-1]
          if re.match(r'Milestones? [345 and]*5',last) and 'maintainer' not in last: print(n,last)
  "
  ```

  It prints nothing when the card is done.

#### 3.3 "Milestone 5: the files mapped" (README l. 1269)

- Rows are added for [test_bases.md](test_bases.md) (`tests/test_bases.py`, card `b97774ca`) and
  [test_integration.md](test_integration.md) (`tests/test_integration.py`, card `da5cbc72`). The cards column of each
  row keeps the ids it already has and adds any milestone-5 card the map's `Source:` line names (the milestone-2 cards
  on `test_cli.md`'s line stay out of its milestone-5 row).
- Every row's `Tests`, `Mapped`, `Left`, `Added` are recounted from the map file itself, counted as the section's
  lead says (`Tests` = `am` test functions; `Mapped` = rows of `## Tests` whose verdict is `moved`, `reshaped` or
  `carried`; `Left` = `left` rows; `Added` = `added` rows of `## Tests` plus rows of `## Added`). `Tests` equals
  `Mapped + Left` for every row; the `Tests` column matches the milestone design's counts (§1 l. 20-22: `test_bases`
  38, `test_base_branch` 8, `test_comments` 61, `test_integration` 13, `test_orchestrate` 376, `test_runs` 32). The
  `test_runs.md` row is known to be stale (24/8 against about 26/6 in the file); it is corrected.
- The `test_cli.md` row and its paragraph give the milestone-5 subset and, in one added sentence, the whole file's
  totals over milestones 2 and 5 (mapped, left, added), so the "415 of 417 left rows are write commands" remark of
  the milestone-2 section is answered without editing that section.
- A row is added for [replay.md](replay.md): scenario recordings 70, `replayed`, `deviation`, `left` counted from the
  file, card ids of the replay cards. Under the table, one sentence per `left` group gives the reason (linking
  replay.md's Findings) and says which run only their own checks and which (`board_down_comments`, if still so) run
  neither.

#### 3.4 "Phase 03 done-when" (new `##` section, last in the file)

A heading `## Phase 03 done-when`, a lead line naming the source (phase design §12, l. 270-280) and the commit checked
(`git rev-parse --short HEAD` when the section is written), then one subsection or bullet per §12 item, in §12's
order. Each gives **met**, **not met** or **met in part**, the evidence as the command(s) run and a one-line summary
of their output, and for anything not met, why and what would meet it. The heading is not a findings section, so the
closing meta-test does not read it; its entries still end in plain statements, not in open questions.

1. *All eleven commands exist and every recording replays with identical results.* Evidence: `uv run unlit --help`
   lists `run`, `status`, `runs`, `events`, `logs`, `watch`, `resume`, `pause`, `cancel`, `reset`, `backup`; replay.md
   counts (`replayed` / `deviation` / `left`). The milestone design (§1 l. 13-14) reads "identical" as "after the masks
   and the recorded deviations"; the `left` rows are not identical, so this item is **met in part**, naming the `left`
   scenarios by group and replay.md's reason for each. If the scenario tier is run (`timeout 3600 uv run pytest
   tests/scenario -q`, needs `brd` and `bwrap` on `PATH`), its pass/fail count is the evidence; if it is not run, the
   section says so and cites the replay cards' recorded results instead. Never claim a run that did not happen.
2. *The three gates pass on `main`, and CI passes.* Evidence: the three gates on this branch (counts and exit codes);
   `git merge-base --is-ancestor HEAD origin/main` (or `main`) and the latest CI run on `main` (`gh run list --branch
   main --limit 1`). Milestone 5 is not on `main` while this card runs, so the item is **not met** at this commit: the
   gates are green here, and the item is met when the milestone's PR is merged to `dev`, then `dev` to `main`, with CI
   green (milestone design §9 l. 199-204). If `gh` is unreachable, say so.
3. *Each milestone's PR carries its test map.* Evidence: the map files per milestone (the four "files mapped" tables)
   and the PR numbers of milestones 1-4 (`gh pr list --state merged --search "milestone" --limit 20` or `git log
   --merges --oneline main`); milestone 5's PR does not exist yet, so: **met for 1-4; met for 5 when its PR is
   opened**, since this branch carries the maps.
4. *The seam recordings that could be made replay in milestones 3 and 4.* Evidence: the seam replays in the gate
   (`tests/modules/harness/launcher_recording.py`, `tests/modules/workflow/steps_recording.py` and its users),
   `launcher_seam.md` and `steps_seam_*.md` counts (replayed / left with reasons), and `uv run pytest -q
   tests/modules/harness tests/modules/workflow -k replay` passing (386 tests collected at the start of the card; `-k
   recording` selects only 3 unrelated ones). **Met** if those pass.
5. *`xarch review` over the four modules was run and every doubt investigated.* See §3.5.

A final short list, "Open after milestone 5", gathers every entry of §3.2 that ended `Milestone 5, the maintainer's
call` because nothing proves it, plus the `left` replay groups, each one line with its link.

#### 3.5 `xarch review` (inside §3.4, item 5)

- The command: `uv run xarch review unlit/modules/runs unlit/modules/workflow unlit/modules/harness
  unlit/modules/runstore --format json` (add `--max-files` large enough for all files; the exploration counted 403).
  It sends masked source to the decision model only when its key is set in the environment; `--dry-run` and
  `--offline` send nothing.
- **When the key is set**: any file or eval still unanswered (exit 3) is named and the item is then at most **met in
  part**. Every doubtful placement and every
  flagged evaluation it reports gets one line in the README: the file, the part the review doubted, what the engineer
  found on reading the file against `uv run xarch where <path>` and the profile, and the outcome. The only outcomes a
  docs card can take are "read and found fine (`xarch review accept <file> --why ...` recorded it)" or "a real
  misplacement: <what>, left for a card the maintainer opens". `.xarch/accepted.json` is a tool record, not a
  document, so recording an acceptance there is within the card; moving code is not (no source edit), and the line
  says so. Nothing is deferred without having been read. `xarch review accept` records doubtful placements only; a
  flagged evaluation found fine gets its reason in the README line. The answers the run writes under
  `.xarch/cache/review/` are tracked by the repository ("which the project commits") and are committed with the card.
- **When the key is not set** (as found by the exploration: `TYPESAFE_API_KEY` unset; `--offline` exits 3 with 309
  files judged, 352 unanswered, 0 cached answers): the item is **not met**. The README records the command, its exit
  code and its counts, states that the review asked nothing and so raised no doubts (never "zero doubts"), and says
  what meets it: the maintainer runs the same command with the key, then a follow-up card investigates each doubt. The
  engineer does not search for a key, does not run `xarch review calibrate`, and does not edit
  `.xarch/calibration.json`.
- `--dry-run` output (how many files would be sent) may be cited as evidence that the command reaches all four
  modules.

### 4. Error paths

- A count in a map file does not add up (`Tests` ≠ `Mapped + Left`, or a row with an unknown verdict): the README
  gives the counted numbers and a sentence naming the mismatch; the map file is not edited (out of scope), and the
  mismatch goes into "Open after milestone 5".
- An entry's claimed proof does not exist (the test name is not found, the replay row is `left`): the entry is not
  given a card closing; it ends `Milestone 5, the maintainer's call.` with the gap stated.
- A gate fails after the edit (most likely a closing the meta-test refuses, or a test name in a non-`left` row that
  does not exist): the README is fixed, never the meta-test.
- A command the evidence needs cannot run (`gh` offline, no `brd`/`bwrap`, no key): the README says so for that item
  and the item is not claimed as met.

### 5. Tests that prove it

No new test: the card writes a document, and the repository's guards on that document already exist. Each proof
below names its tier and why.

| Proof | Tier | Why this tier |
|---|---|---|
| `tests/architecture/test_findings_name_their_closing.py::test_every_finding_names_what_closes_it` passes | architecture (meta), in `uv run pytest -q` | It reads every `## Findings` / `## Milestone N: findings` entry of the README and requires the last sentence to be a closing: `Closed by card \`<8 hex>\`[...]`, `Closed by ...](...engine-deviations.md...)`, `Milestone(s) 3/4/5[...]`, `Milestone N, the maintainer's call`, or `None, by design[...]`. "Closed by the replay" alone fails it, hence the replay card ids. |
| `tests/architecture/test_map_rows_name_real_tests.py` passes | architecture (meta), in `uv run pytest -q` | Every test path the new and changed rows name must exist. |
| `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` all green | the gates | `CLAUDE.md`: every card leaves all three green; a docs card can break the meta-tests only. |
| `git diff --name-only <base>..HEAD` lists only `docs/project/engine-test-map/README.md` (besides the spec and plan under `docs/superpowers/`, which the workflow commits; and, only if §3.5's key path ran, `.xarch/accepted.json` and `.xarch/cache/review/`) | manual check in the plan's final step | The card forbids editing any other document; a meta-test cannot see that. |
| `grep` counts of §3.2 before and after, recorded in the plan | manual check | Shows every `Milestone 5` closing was handled. |
| Every name the "Milestone 5 brought over" list cites is found by `grep -rn` under `unlit/` or `tests/` | manual check | The list must describe the code as it is; a misnamed class would mislead the maintainer. |

### 6. Out of scope

- Editing any per-map file, `replay.md`, `engine-deviations.md`, `CLAUDE.md` (its "the run commands do not exist" is
  stale, but it is another document), `AGENTS.md`, or a design or spec.
- Gathering the milestone-5 maps' findings into a new `## Milestone 5: findings` section of the README. Earlier
  milestones did this, but the card names three tasks and not this one; the "files mapped" table links each map's
  Findings. Flagged for the maintainer in the card's report.
- Running the `/audit` workflow, opening the pull request, merging to `dev` or `main` (milestone design §9; the
  shepherding session does these).
- Fixing a misplaced file `xarch review` finds, or any code or test change.
- Running `xarch review calibrate` or obtaining the decision model's key.

### 7. Notes for the planner

- One task is enough for the README edits if the planner prefers; a natural split is (a) §3.1 and §3.3, (b) §3.2,
  (c) §3.4-§3.5, each ending with `uv run pytest -q tests/architecture` green and a commit.
- §3.2 is the long part (about 50 entries across four findings sections). The plan lists each entry by README line and
  number with the closing it will get, decided by the table of §3.2, before the edit.
- Wrap README prose at 120 columns as the file does.
- The meta-test splits sentences on `. ` followed by a capital, backtick or `*`: put the proof clause before the
  closing or after a colon in it (`Closed by card \`x\`: \`tests/...::name\`.`), never as a sentence after it.

---

## Global Constraints

- Only `docs/project/engine-test-map/README.md` is edited ("Do not edit any other document"). The per-map files
  (`test_*.md`, `steps_seam_*.md`, `outside_proof.md`, `replay.md`) keep their own findings as they are.
- Nothing under `tests/scenario/` is touched; no gate, guard or test is loosened; the meta-tests are never edited.
- The three gates stay green: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Wrap README prose at 120 columns, as the file does.
- A findings entry's last sentence must be a closing the meta-test accepts: `Closed by card \`<8 hex>\`[...]`,
  `Closed by ...](...engine-deviations.md...)`, `Milestone(s) 3/4/5[...]`, `Milestone N, the maintainer's call`, or
  `None, by design[...]`. The meta-test splits sentences on `. ` (or `! `, `? `) followed by a capital, a backtick or
  `*`: put any proof after a colon inside the closing, never as a sentence after it; a clause added before the closing
  ends with `.` so the closing starts a new sentence.
- A card id is written only where that card's commit (its `Plan-Hash` trailer, matched to the `docs: add spec and plan`
  commit and the spec file named `...-<card id>.md`) or its map says it brought the proof. The ids used below were
  checked this way (Plan-Hash → card): `23953116` → `67fd98f3`, `4e4c1cc6` → `76c49443`, `8a39ebf8` → `87bdacd7`,
  `7a8bfaf4` → `8742a042`, `7fb2e8d5` → `77cfa7d5`, `a5fe812e` → `39a191fc`, `eedc061a` → `7cdbb736`, `5b93e7f4` →
  `3c8f5d48`, `125bb509` → `5ca8f66f`, `c149fdf4` → `4b324ec4`, `3d37b8bf` → `4bde458b`.
- Names quoted from `am` stay `am`'s; everything said about `unlit` uses `unlit`'s names.
- Never `git commit` the spec or this plan (the workflow does); the engineer commits the README at the end of each task.
- The engineer does not search for the decision model's key, does not run `xarch review calibrate`, and does not edit
  `.xarch/calibration.json`.

## Review Focus

1. **A closing wrapped across lines that the meta-test splits early.** A sentence inside a new closing that ends `. `
   before a capital or backtick (for example `... the walk. \`unlit\` ...`) turns the tail into a new "last
   sentence" and fails the gate. Every closing below is written as one sentence; Task 2 Step 4 runs the meta-test and
   the spec's reader script, which prints nothing when every entry is handled.
2. **A test name in the README that does not exist.** Every `path::name` written below was found with
   `grep -n "def <name>(" <path>` at plan time; Task 4 Step 2 re-checks every `tests/...::name` in the README.
3. **Counts that do not add up.** `Tests` = `Mapped + Left` for each row of the milestone-5 table; Task 1 Step 1's
   counter prints the counts from the map files, and Task 1 Step 4 re-runs it against the table.
4. **Claiming a check that did not run.** The scenario tier and `xarch review` with a key are evidence only when run;
   Task 3 records each command and its real output, and says "not run" otherwise.
5. **Another document edited by accident.** Task 4 Step 3 lists `git diff --name-only` against the branch base; only
   the README (plus the workflow's spec and plan) may appear.

---

## File Structure

- Modify: `docs/project/engine-test-map/README.md`
  - l. 299-306, 840-847, 976-984: the leads of the milestone-2, -3 and -4 findings sections (Task 2).
  - the 46 findings entries ending in a bare `Milestone 5` closing, plus `L455` (Task 2).
  - l. 1269-1286: "Milestone 5: the files mapped" (Task 1).
  - l. 1338-1473: "Not yet brought over" (Task 1).
  - a new last section `## Phase 03 done-when` (Task 3).

The line numbers below are those of the README at the start of the card (`HEAD` `5679764`). Tasks 1 and 2 shift lines;
find each entry by its text (its trailing link, for example `[test_census.md, Finding 1](test_census.md#findings)`),
not by its line number.

---

### Task 1: "Not yet brought over" and "Milestone 5: the files mapped"

**Files:**
- Modify: `docs/project/engine-test-map/README.md` (sections "Milestone 5: the files mapped" and "Not yet brought over")

**Interfaces:**
- Consumes: nothing.
- Produces: the anchor text "Milestone 5 brought over" and the sentence about the per-map files keeping their
  `Milestone 5` closings, which Task 2's leads refer to.

- [ ] **Step 1: Write the failing check**

Save nothing; run this from the repository root. It counts each milestone-5 map and checks the README's table and the
"Not yet brought over" section against the targets of this task.

```bash
uv run python - <<'EOF'
import re, collections
MAPS = "docs/project/engine-test-map/"
def count(name):
    sec = None; c = collections.Counter(); seen_header = set()
    for line in open(MAPS + name):
        if line.startswith("## "):
            sec = line[3:].strip(); continue
        if sec == "Added" and line.startswith("- "):
            c["added_section"] += 1; continue
        if not line.startswith("|") or line.startswith("|---"):
            continue
        cells = [x.strip() for x in line.strip().strip("|").split("|")]
        if sec == "Tests":
            if cells[1] != "verdict":
                c[cells[1]] += 1
        elif sec == "Added":
            if sec in seen_header:
                c["added_section"] += 1
            else:
                seen_header.add(sec)
    mapped = c["moved"] + c["reshaped"] + c["carried"]
    return mapped + c["left"], mapped, c["left"], c["added"] + c["added_section"]
for m in ["test_runs.md", "test_base_branch.md", "test_bases.md", "test_cli.md", "test_orchestrate.md",
          "test_comments.md", "test_integration.md"]:
    print(m, "Tests/Mapped/Left/Added =", count(m))
readme = open(MAPS + "README.md").read()
problems = []
if "| 5, `runs` |" in readme: problems.append("row '5, runs' still in Source files")
if "Milestone 5 brought over:" not in readme: problems.append("no 'Milestone 5 brought over:' list")
if "| [test_bases.md](test_bases.md) |" not in readme: problems.append("no test_bases.md row")
if "| [test_integration.md](test_integration.md) |" not in readme: problems.append("no test_integration.md row")
if "| [replay.md](replay.md) |" not in readme: problems.append("no replay.md row")
if "2 and 5, split by command" in readme: problems.append("test-files row '2 and 5, split by command' still there")
if "| 415 | 390 | 25 | 111 |" not in readme: problems.append("test_cli.md milestone-5 row not recounted")
if "which has no adapter yet" in readme: problems.append("stale milestone-4 line on RepositoryLock")
if "have no adapter yet" in readme: problems.append("stale milestone-4 line on PhaseJournal/RecordedRuns")
print("\n".join(problems) or "OK")
EOF
```

- [ ] **Step 2: Run it to verify it fails**

Expected output (the counts are the targets for Step 3):

```
test_runs.md Tests/Mapped/Left/Added = (32, 26, 6, 9)
test_base_branch.md Tests/Mapped/Left/Added = (8, 8, 0, 16)
test_bases.md Tests/Mapped/Left/Added = (38, 30, 8, 29)
test_cli.md Tests/Mapped/Left/Added = (648, 621, 27, 111)
test_orchestrate.md Tests/Mapped/Left/Added = (376, 371, 5, 222)
test_comments.md Tests/Mapped/Left/Added = (61, 61, 0, 19)
test_integration.md Tests/Mapped/Left/Added = (13, 12, 1, 12)
row '5, runs' still in Source files
no 'Milestone 5 brought over:' list
no test_bases.md row
no test_integration.md row
no replay.md row
test-files row '2 and 5, split by command' still there
test_cli.md milestone-5 row not recounted
stale milestone-4 line on RepositoryLock
stale milestone-4 line on PhaseJournal/RecordedRuns
```

The `test_cli.md` line counts the whole file. Its milestone-5 row is the whole file less milestone 2's part as it stood
at commit `4dda793` (231 mapped, 2 `left` rows of its own, no `## Added` rows): 390 mapped, 25 `left`, 111 added,
415 tests.

If a count differs from these, use the count the script prints, and recheck `Tests = Mapped + Left`; a mismatch is
written into the README as §4 of the spec says (counted numbers, one sentence naming the mismatch, the map file not
edited) and goes into "Open after milestone 5" in Task 3.

The replay counts: run

```bash
awk -F'|' 'NR>68 {gsub(/ /,"",$3); print $3}' docs/project/engine-test-map/replay.md | sort | uniq -c
```

Expected: `50 deviation`, `17 left`, `3 replayed` (70 rows; ignore the empty line).

- [ ] **Step 3: Edit the README**

**3a. "Milestone 5: the files mapped".** Replace the table and the paragraph under it (from the line
`| Map | \`am\` test file | Card | Tests | Mapped | Left | Added |` through the paragraph ending
`are counted once, under \`76c49443\`.`) with:

```markdown
| Map | `am` test file | Card | Tests | Mapped | Left | Added |
|---|---|---|---|---|---|---|
| [test_runs.md](test_runs.md) | `tests/test_runs.py` | `7cccc24d`, `ad21bc77`, `37e1719b`, `76c49443`, `67fd98f3` | 32 | 26 | 6 | 9 |
| [test_base_branch.md](test_base_branch.md) | `tests/test_base_branch.py` | `7cccc24d`, `76c49443` | 8 | 8 | 0 | 16 |
| [test_bases.md](test_bases.md) | `tests/test_bases.py` | `b97774ca` | 38 | 30 | 8 | 29 |
| [test_integration.md](test_integration.md) | `tests/test_integration.py` | `da5cbc72` | 13 | 12 | 1 | 12 |
| [test_cli.md](test_cli.md) | `tests/test_cli.py`, its milestone-5 rows | `7cccc24d`, `ad21bc77`, `0a562e16`, `bfe79a91`, `f809f3cb`, `2dbf639c`, `625b4209`, `37e1719b`, `6770729a`, `76c49443`, `67fd98f3` | 415 | 390 | 25 | 111 |
| [test_orchestrate.md](test_orchestrate.md) | `tests/test_orchestrate.py` | `74a873fc`, `8742a042`, `977475a8`, `2fe248df`, `736d7362`, `75120e02`, `87bdacd7`, `bfe79a91`, `625b4209`, `6770729a`, `76c49443`, `67fd98f3` | 376 | 371 | 5 | 222 |
| [test_comments.md](test_comments.md) | `tests/test_comments.py` | `96279f00`, `bf93cdf1` | 61 | 61 | 0 | 19 |
| [replay.md](replay.md) | — (the 70 scenario recordings of milestone 0) | `77cfa7d5`, `39a191fc`, `7cdbb736`, `3c8f5d48`, `5ca8f66f`, `4b324ec4`, `4bde458b` | — | 53 | 17 | 0 |

The `test_runs.md` row was 24 mapped and 8 left before this count; the map file holds 26 mapped and 6 left, and the
row now gives the file's numbers.

The `test_cli.md` row counts the `test_cli` rows milestone 2 left to milestone 5: the 415 write-command rows of the
417 `left` rows it ended with. It read 361 rows, 338 mapped, 23 `left` and 99 added before this count. Over milestones 2
and 5 together the file's 648 `am` tests are 621 mapped (231 by milestone 2's cards before milestone 5, 390 by
milestone 5's) and 27 `left` (the 25 above and 2 of milestone 2's own), with 111 `## Added` rows, all of milestone 5;
each `left` row gives its reason in the map.

The `replay.md` row counts scenarios, not tests, and is not summed: `Mapped` is its 3 `replayed` and 50 `deviation`
rows, `Left` its 17 `left` rows. The `left` rows give their reasons in [replay.md](replay.md#findings):

- `contract_resume`, `milestone_review_fail_relaunch`, `milestone_parked_continues` and
  `parallel_relaunch_after_escalation` (Findings 1 and 3): a relaunched or resumed card finds its own validated plan
  and skips to the plan check, the
  [plan check](../engine-deviations.md#the-plan-check-looks-in-the-worktree-the-plan-phase-writes-to) deviation, in
  ways no rewrite of the recording expresses; their own checks run against `unlit`.
- `contract_backup` (Finding 2): the backup's size follows the length of the replay's temporary folder; its own checks
  run against `unlit`.
- `parallel_one_lane`, `board_blocked_pair`, `board_stacks_on_blocker`, `board_three_chain`, `detached_board`,
  `detached_milestone`, `detached_milestone_pause_resume`, `multi_claimed_card_refused`,
  `multi_prefix_in_use_refused` and `multi_resume_takes_over` (Finding 4): the order of commits landing in the same
  second makes the masked form differ from replay to replay; their own checks run against `unlit`.
- `store_busy_exit_3` (Finding 6): how many `missed a heartbeat` lines it prints follows the heartbeat's timing; its own
  checks run against `unlit`.
- `board_down_comments` (Finding 5) runs neither its form nor its checks: `unlit` reaches its board in process, so the
  failing `brd` shim is never called. What it records is proved against `FakeBoardPort` by
  `tests/modules/runs/application/services/test_comment_outbox_service.py`.
```

**3b. "Not yet brought over", lead paragraph.** After the sentence ending `A file milestone 1 brought over in part is
listed under its owner with the part that is left.`, add:

```markdown
After milestone 5 no part of `am` is owned by a later milestone: what is not listed below as "not brought over" or
"none" is brought over, and the lists after the table say where it went.
```

**3c. Source files table.** Delete the row that starts `| 5, \`runs\` |`. In the `not brought over` row, before the
closing ` (design l. 100-101) |`, insert:

```markdown
, `runs.py`'s `RunnerFactory` (l. 187; the phase runner is built inside `workflow`, [test_runs.md](test_runs.md#findings) Finding 5), `models.py`'s `max_limit_wait_default` and `_default_max_limit_wait` (the context variable and its getter: a new run's limit wait is `new_run_settings`'s, [test_models.md](test_models.md#findings) Finding 1)
```

so the row ends `... read_verbatim\`), \`runs.py\`'s \`RunnerFactory\` (...), \`models.py\`'s ... Finding 1) (design
l. 100-101) |`.

**3d. Stale milestone-4 lines.** In the "Milestone 4 brought over" list:

- Replace `` and `git_lock` as
  the port `RepositoryLock`, which has no adapter yet ([test_worktree.md](test_worktree.md), Finding 3). `` with:

```markdown
and `git_lock` as
  the port `RepositoryLock`, whose adapter `HarnessRepositoryLock` over `harness`'s `HoldProjectLock` came with the
  composition root (card `67fd98f3`; [test_worktree.md](test_worktree.md), Finding 3).
```

- Replace `` `PhaseJournal` and `RecordedRuns` have no adapter yet
  ([test_dispatch.md](test_dispatch.md), Findings 6 and 7). `` with:

```markdown
`PhaseJournal`'s adapter is `RunstoreJournal` and `RecordedRuns`'
  is `RunstoreRecordedRuns`, both added with the composition root (card `67fd98f3`;
  [test_dispatch.md](test_dispatch.md), Findings 6 and 7).
```

Keep the lines wrapped at 120 columns.

**3e. "Milestone 5 brought over".** After the last bullet of the "Milestone 4 brought over" list (the one starting
`` - `harness`'s use cases `HoldProjectLock` ``) and before `**Test files**`, insert:

```markdown
Milestone 5 brought over, into `runs` unless named:

- `bases.py` in full, with its tests `tests/test_bases.py` and `tests/test_base_branch.py`
  ([test_bases.md](test_bases.md), [test_base_branch.md](test_base_branch.md)): the rules in `application/logic/`
  (`merged_base.py`, `milestone_bases.py`, `stack_geometry.py`, `story_tips.py`, `bases_payload.py`), the merged bases
  as `BasesService`, the base branch as `BaseBranchService`, git through the port `WorkflowSteps` and the adapter
  `WorkflowControllerSteps` in `unlit/bootstrap/`.
- `integration.py` in full, with its tests `tests/test_integration.py` ([test_integration.md](test_integration.md)):
  `integration_branch` and `merge_order` in `application/logic/integration_order.py`, the integration as
  `IntegrationService`, the `integrate` walk through the port `SubtaskWalker` and the adapter `WorkflowSubtaskWalker`
  in `unlit/bootstrap/`.
- `comments.py` in full, with its tests `tests/test_comments.py` ([test_comments.md](test_comments.md)): the composers
  in `application/logic/comments.py` and `application/logic/card_outcome_comment.py`, the outbox as
  `CommentOutboxService` over the port `OutboxRecords` and the adapter `RunstoreOutboxRecords` in `unlit/bootstrap/`,
  the run's comments as `RunCommentService`, the board through the port `RunsBoard` and the adapter
  `BoardModuleRunsBoard` in `unlit/bootstrap/`.
- `orchestrate.py` in full, with its tests `tests/test_orchestrate.py` ([test_orchestrate.md](test_orchestrate.md)):
  one service per run kind (`CardRunService`, `StoryRunService`, `MilestoneRunService`, `BoardRunService`), their
  preflights (`CardPreflightService`, `StoryPreflightService`, `MilestonePreflightService`, `BoardPreflightService`),
  the milestone engine as `MilestoneEngineService`, `LaneService`, `BaseOnlyLaneService`, `SuperviseService`,
  `SubtaskDriveService`, `StoryRecorderService`, `PlanRecordService`, `StoryCensusService`, `RepositoryUpkeepService`
  and `MilestoneResumeService`, the pure rules in `application/logic/`, the run records through the port `RunRecords`
  and the adapter `RunstoreRunRecords` in `unlit/bootstrap/`, and the lanes' graph through the port `GraphRunner` and
  the `grafo` adapter `GrafoGraphRunner` (`grafo` is allowed only in `runs/adapters/`).
- `runs.py`, the part milestone 2 left, in full but `RunnerFactory`, with its tests `tests/test_runs.py`
  ([test_runs.md](test_runs.md)): the run id, the worktree path, the harness override, the gate context, the resume
  selection, the continuable checkpoint and the dry-run plan in `application/logic/`, `BaseBranchError`,
  `NotResumableError` and `CheckpointMismatchError` in `domain/errors.py`, `DryRunPlan` in `domain/dry_run.py`.
- The write side of `cli.py` ([test_cli.md](test_cli.md)): `run`, `resume`, `pause`, `cancel` and `reset` as
  `unlit/cli/commands/run.py`, `resume.py`, `pause.py`, `cancel.py` and `reset.py` over the use cases `Run`, `Resume`,
  `Pause`, `Cancel` and `Reset` of `RunsController`; the card run and its preflight as `CardRunService` and
  `CardPreflightService`; the dry runs as `DryRunService`; the detached runs as `DetachRunService`,
  `DetachBoardService` and `HandOffService` over the port `RunDetacher` and the adapter `HarnessRunDetacher` in
  `unlit/bootstrap/`; the flags and settings as `RunFlagsService` and `RunSettingsService` over the port `RunSettings`
  and the adapter `ProfileRunSettings`, the isolation probe as the port `IsolationProbe` and the adapter
  `HarnessIsolationProbe` in `unlit/bootstrap/`; `pause` and `cancel` as `ControlService`, `reset` as `ResetService`,
  `resume` as `ResumeService` and `TaskResumeService`; `HANDLED` as the result variants of `RunsController`, which the
  commands render as the frozen envelope.
- The rest of `models.py`: `DEFAULT_MAX_LIMIT_WAIT_HOURS` in `domain/settings.py`, read by
  `application/logic/new_run_settings.py` ([test_models.md](test_models.md)); the context variable and its getter are
  not brought over.
- The rest of `prompt.py`: reading the repository documents a phase declares, as `workflow`'s port `RepoDocReader` and
  adapter `LocalRepoDocReader`, which the composition root hands to `WalkService` ([test_prompt.md](test_prompt.md)).
- The use cases added to `workflow` and `runstore` for `runs`: see "Milestone 5: use cases added to workflow" and
  "Milestone 5: use cases added to runstore" above.
- The composition root: `_workflow` and `_runs` in `unlit/bootstrap/app.py` build the workflow and runs controllers
  and register the five write commands (card `67fd98f3`), which paid the four debts of "Milestone 4: left for the
  composition root, milestone 5" above.

The per-map files keep the `Milestone 5` closings their cards wrote; this README carries the closing that replaced
each, in the findings sections above.
```

**3f. Test files table.** Delete the row that starts `| 5 | \`tests/test_bases.py\``. Replace the row that starts
`| 2 and 5, split by command |` with:

```markdown
| 2 and 5 | `tests/test_cli.py`: the read commands and `backup`, mapped by milestone 2, and the write commands, mapped by milestone 5, both in [test_cli.md](test_cli.md) (milestone 0 already maps its command-contract subset, in `tests/scenario/TEST_MAP.md`) |
```

The `2, helpers only` row's remark "the test files of milestones 4 and 5 that use it bring their own reshaping" stays
as it is.

- [ ] **Step 4: Run the check and the meta-tests to verify they pass**

Run the Step 1 script again. Expected: the same seven count lines, then `OK`.

Run: `uv run pytest -q tests/architecture`
Expected: all pass (`test_findings_name_their_closing.py`, `test_map_rows_name_real_tests.py` included).

Check that every name the new list cites exists:

```bash
for n in BasesService BaseBranchService WorkflowControllerSteps IntegrationService WorkflowSubtaskWalker \
  CommentOutboxService RunstoreOutboxRecords RunCommentService BoardModuleRunsBoard CardRunService StoryRunService \
  MilestoneRunService BoardRunService CardPreflightService StoryPreflightService MilestonePreflightService \
  BoardPreflightService MilestoneEngineService LaneService BaseOnlyLaneService SuperviseService SubtaskDriveService \
  StoryRecorderService PlanRecordService StoryCensusService RepositoryUpkeepService MilestoneResumeService \
  RunstoreRunRecords GrafoGraphRunner DryRunService DetachRunService DetachBoardService HandOffService \
  HarnessRunDetacher RunFlagsService RunSettingsService ProfileRunSettings HarnessIsolationProbe ControlService \
  ResetService ResumeService TaskResumeService RunsController LocalRepoDocReader HarnessRepositoryLock \
  RunstoreJournal RunstoreRecordedRuns WorkflowSteps SubtaskWalker OutboxRecords RunsBoard RunRecords GraphRunner \
  RunDetacher RunSettings IsolationProbe RepoDocReader BaseBranchError NotResumableError CheckpointMismatchError \
  DryRunPlan; do grep -rqn "^class $n\b" unlit/ || echo "MISSING $n"; done
for f in merged_base milestone_bases stack_geometry story_tips bases_payload integration_order comments \
  card_outcome_comment new_run_settings; do test -f unlit/modules/runs/application/logic/$f.py || echo "MISSING $f"; done
for f in run resume pause cancel reset; do test -f unlit/cli/commands/$f.py || echo "MISSING cli $f"; done
grep -n 'DEFAULT_MAX_LIMIT_WAIT_HOURS = ' unlit/modules/runs/domain/settings.py
```

Expected: no `MISSING` line; the last command prints `12:DEFAULT_MAX_LIMIT_WAIT_HOURS = 0.0`.

- [ ] **Step 5: Commit**

```bash
git add docs/project/engine-test-map/README.md
git commit -m "docs(test-map): what milestone 5 brought over, and its files mapped recounted with the replay map"
```

---

### Task 2: Every entry that named Milestone 5 names what closed it

**Files:**
- Modify: `docs/project/engine-test-map/README.md` (the findings sections and their leads)

**Interfaces:**
- Consumes: Task 1's sentence "The per-map files keep the `Milestone 5` closings their cards wrote; ..." (the leads
  below rely on it).
- Produces: the list of entries that end `Milestone 5, the maintainer's call`, which Task 3's "Open after milestone 5"
  repeats (the nine listed in Step 3's last table).

- [ ] **Step 1: Write the failing check**

The spec's reader, which uses the meta-test's own sentence splitter:

```bash
uv run python -c "
import re,sys; sys.path.insert(0,'tests/architecture'); import test_findings_name_their_closing as t
text=open('docs/project/engine-test-map/README.md').read()
for s in t._sections(text):
    for n,e in t._entries(s):
        last=t._SENTENCE_END.split(e)[-1]
        if re.match(r'Milestones? [345 and]*5',last) and 'maintainer' not in last: print(n,last)
"
```

And the count of `Milestone 5` lines: `grep -c 'Milestone 5' docs/project/engine-test-map/README.md`.

- [ ] **Step 2: Run it to verify it fails**

Expected: the reader prints 46 lines, one per entry of Step 3's tables whose old last sentence is not already the
maintainer's call (Task 1 touches no findings entry), each `<line> Milestone 5...`; the entry of README l. 871 prints
under its first line. Record the `grep -c` number (it was 58 at the card's start, before Task 1's edits; record what
it prints now).

- [ ] **Step 3: Rewrite each entry's last sentence**

For each entry below, find it by its trailing link (or, where it has none, by the quoted text), and replace only its
last sentence (the old closing) with the new text, adding the clause before it where one is given. Keep the entry's
number, its first part and its trailing link. Rewrap at 120 columns with the entry's indentation (three spaces after
`N. `, four after `NN. `, two after `- `). Each new closing is one sentence: do not add `. ` inside it.

**Milestone 1: Findings**

| README l. (start) | Entry (trailing link) | Old last sentence | Clause added before the closing | New last sentence |
|---|---|---|---|---|
| 72 | [test_census.md, Finding 1] | `Milestone 5.` | — | ``Closed by card `76c49443`: `tests/cli/commands/test_run.py::test_a_refusal_is_its_envelope_at_exit_3_with_no_argv_warning` (rows `story-not-found`, `story-blocked`, `milestone-not-found`, `siblings-unordered`) renders each as its `ok: false` envelope, over `tests/modules/runs/application/test_run.py::test_run`'s mapping of each error to its result (card `87bdacd7`).`` |
| 78 | [test_dag.md, Finding 1] | `Milestone 5.` | — | ``Closed by card `76c49443`: `tests/cli/commands/test_run.py::test_a_refusal_is_its_envelope_at_exit_3_with_no_argv_warning` row `blocker-cycle`, over `tests/modules/runs/application/test_run.py::test_run` row `milestones that block each other` (card `87bdacd7`).`` |
| 83 | [test_models.md, Finding 1] | `Milestone 5.` | — | ``Closed by card `76c49443`: `tests/modules/runs/application/test_run.py::test_the_limit_wait_reaches_the_recorded_run` and `tests/cli/commands/test_run.py::test_the_flags_reach_settle_as_typed` row `max-limit-wait`.`` |
| 185 | [test_prompt.md, Finding 1] | `Milestone 5: the code that builds a real walk's context fills it.` | — | ``Closed by card `67fd98f3`: `tests/acceptance/test_composition.py::test_a_walk_reads_the_repositorys_documents_through_the_reader`.`` |
| 218 | [test_declared.md, Finding 2] | ``Milestone 5: the wiring of `bootstrap/` that hands the service `PackagedRoleFiles`, and the `run` command's acceptance tests.`` | — | ``Closed by card `7cdbb736`: the replay row `integrate_conflict_resolved` (deviation) loads the eight shipped roles of `task()` and `integrate()` through the `PackagedRoleFiles` that `_workflow` in `unlit/bootstrap/app.py` builds.`` |

**Milestone 2: findings**

| README l. | Entry | Old last sentence | Clause added before the closing | New last sentence |
|---|---|---|---|---|
| 310 | [test_paths.md, Finding 1] (no link on the line; the entry is item 1 of `**test_paths.md**`) | `Milestone 5.` | ``Milestone 5 proves the board log's root link by link (`LocalRepoFolders.locate`, `Settle`, `DetachBoardService`), and no test runs a board log from a symlinked `--repo-dir`.`` | `Milestone 5, the maintainer's call.` |
| 361 | [test_db.md, Finding 11] | `Milestone 5.` | — | ``Closed by card `67fd98f3`: `_runstore` in `unlit/bootstrap/app.py` builds `DbRunHolds`, which opens each `DbRunStore` with a `BusyRetry`, and `tests/acceptance/test_composition.py::test_a_lost_lease_crosses_the_records_adapter_untouched` holds a run through it.`` |
| 455 | [test_outbox.md, Finding 1] | `Milestone 5, the maintainer's call.` | — | ``Closed by card `67fd98f3`: `OutboxRecords` is `RunstoreOutboxRecords` in `unlit/bootstrap/`, over `runstore`'s outbox use cases and `DbOutbox`, and `tests/acceptance/test_composition.py::test_a_queued_comment_is_pending_with_the_fields_it_was_queued_with` queues one through the real wiring.`` |
| 474 | [test_writer.md, Finding 1] | `Milestone 5.` | — | ``Closed by card `67fd98f3`: `DbRunStore` is reached through the ports `RunHolds` and `RunJournal`, implemented by `DbRunHolds` and built in `_runstore` (`tests/modules/runstore/adapters/test_db_run_holds.py::test_a_hold_opens_the_journal_of_its_run`).`` |
| 501 | [test_writer.md, Finding 13] | `Milestone 5.` | — | ``Closed by card `67fd98f3`: `_runstore` in `unlit/bootstrap/app.py` builds the leases, the projects and `BusyRetry` and hands them to `DbRunHolds`, which opens each `DbRunStore` with them (`tests/acceptance/test_composition.py::test_a_lost_lease_crosses_the_records_adapter_untouched`).`` |
| 560 | [test_control.md, Finding 1] | `Milestone 5.` | — | ``Closed by card `67fd98f3`: `runs` reaches `LiveControl` through `RunRecords.controlled`, over `runstore`'s `ApplyControls` and `DbRunHolds` (`tests/modules/runstore/adapters/test_db_run_holds.py::test_controlled_applies_a_pending_request_and_answers_the_work`).`` |
| 732 | [outside_proof.md, Finding 1] | `Milestone 5.` | — | ``Closed by card `3c8f5d48`: the replay row `resume_killed_milestone` (deviation).`` |
| 749 | [test_db.md, Finding 12] | `Milestone 5, when a writer runs beside readers.` | ``Writers now run beside readers, and no test opens a reader between the sidecar check and a writer's first write.`` | `Milestone 5, the maintainer's call.` |
| 766 | [test_cli.md, Finding 30] | `Milestone 5, the maintainer's call.` | — | unchanged (no card settled it: `_REFUSED` in `unlit/modules/runstore/application/controller.py` still catches `ValueError`) |
| 792 | milestone-wide entry 1 (`The wiring builds the read side only. ...`, no link) | `Milestone 5.` | ``Only `JournalFile`, which no code reads, stays unbuilt.`` | ``Closed by card `67fd98f3`: `_runstore` in `unlit/bootstrap/app.py` builds `DbRunHolds` and `DbRunReads` over `DbRunRows`, `DbCheckpoints`, `DbOutbox`, `BusyRetry`, `LiveControl` and the journal, and the write commands reach them through the real wiring (`tests/acceptance/test_engine_commands.py`, `tests/scenario/test_bootstrap_card_run.py::test_a_card_run_drives_the_subtask_to_done_through_the_real_wiring`).`` |

For l. 792, also change the preceding sentence `..., and reach the running app with the write commands, in
milestone 5.` to `..., and reached the running app with the write commands in milestone 5.`

**Milestone 3: findings**

| README l. | Entry | Old last sentence | Clause | New last sentence |
|---|---|---|---|---|
| 851 | [test_argv_guard.md, Finding 1] | `Milestone 5.` | — | ``Closed by card `76c49443`: `tests/acceptance/test_app.py::test_a_failed_reexec_leaves_the_argv_warning_on_the_app` (`main` runs the guard before any command) and `tests/cli/commands/test_run.py::test_the_flags_reach_settle_as_typed` row `verify-from-env`.`` |
| 871 | [test_locks.md, Finding 4] (the second link of the entry) | `Milestone 5.` (after `... nor does the outbox flush.`) | — | ``Closed by card `67fd98f3`: `tests/acceptance/test_composition.py::test_a_worktree_step_holds_the_repositorys_git_lock_across_processes` for the git lock, and `_runs` gives the flush `BoardModuleRunsBoard`, whose `write_lock` is the board's cross-process lock (`tests/acceptance/test_workflow_board.py::test_the_write_lock_is_the_projects_cross_process_board_lock`), though no test of its own names `BoardModuleRunsBoard`.`` |

For l. 871, also change `the git lock does not, since no adapter implements \`RepositoryLock\`, nor does the outbox
flush.` to `the git lock did not, since no adapter implemented \`RepositoryLock\`, nor did the outbox flush.`

**Milestone 4: findings**

| README l. | Entry | Old last sentence | Clause | New last sentence |
|---|---|---|---|---|
| 988 | [test_worktree.md, Finding 1] | `Milestone 5.` | ``The other states of `ensure` stay proved in two halves.`` | ``Closed by card `67fd98f3`: `tests/acceptance/test_composition.py::test_a_worktree_step_holds_the_repositorys_git_lock_across_processes` runs `ensure` through the real composition on a real repository.`` |
| 993 | [test_worktree.md, Finding 3] | `Milestone 5.` | — | ``Closed by card `67fd98f3`: `_workflow` in `unlit/bootstrap/app.py` builds `HarnessRepositoryLock` over `harness`'s `HoldProjectLock` (`tests/modules/workflow/adapters/test_harness_repository_lock.py`, `tests/acceptance/test_composition.py::test_a_worktree_step_holds_the_repositorys_git_lock_across_processes`).`` |
| 998 | [test_worktree.md, Finding 5] | `Milestone 5.` | ``The re-check finding a worktree another writer added is still proved only over fakes.`` | ``Closed by card `67fd98f3`: `tests/acceptance/test_composition.py::test_a_worktree_step_holds_the_repositorys_git_lock_across_processes` shows on real git that a second process cannot take the lock while the step adds its worktree.`` |
| 1003 | [test_stale_base.md, Finding 1] | `Milestone 5.` | ``No replay or composition test gives its repository an `origin`, so on real git `fast_forward_base` only ever takes its early return for a missing origin branch.`` | `Milestone 5, the maintainer's call.` |
| 1006 | [test_stale_base.md, Finding 2] | `Milestone 5.` | — | ``Closed by card `67fd98f3`: `_workflow` in `unlit/bootstrap/app.py` gives `WorktreeService` and `StaleBaseService` one `HarnessRepositoryLock` (`tests/modules/workflow/adapters/test_harness_repository_lock.py`, `tests/acceptance/test_composition.py::test_a_worktree_step_holds_the_repositorys_git_lock_across_processes`).`` |
| 1015 | [test_plan_check.md, Finding 1] | `Milestone 5 (the whole-run replay exercises it on disk).` | — | ``Closed by card `77cfa7d5`: the replay row `one_card_run` (deviation) runs `plan_check` on disk.`` |
| 1023 | [test_docs_commit.md, Finding 1] | `Milestone 5.` | ``No recording has a stale branch or a later commit to backfill, so `retire_stale_branch` and a non-empty backfill stay proved in two halves.`` | ``Closed by card `77cfa7d5`: the replay row `one_card_run` (deviation) runs `docs_commit` on real git.`` |
| 1026 | [test_docs_commit.md, Finding 2] | `Milestone 5, the maintainer's call.` | — | unchanged |
| 1032 | [test_integrate_step.md, Finding 1] | `Milestone 5.` | — | ``Closed by card `7cdbb736`: the replay rows `integrate_clean` and `integrate_conflict_resolved` (deviation) run `IntegrateService` and `MergeGateService` on real git.`` |
| 1035 | [test_integrate_step.md, Finding 2] | `Milestone 5, the maintainer's call.` | — | unchanged |
| 1037 | [test_integrate_step.md, Finding 3] | `Milestone 5, the maintainer's call.` | — | unchanged |
| 1052 | [test_verify.md, Finding 5] | `Milestone 5.` | — | ``Closed by card `77cfa7d5`: the replay row `one_card_run` (deviation) runs `VerifyService` over the real `SubprocessCommandRunner`.`` |
| 1066 | [test_board.md, Finding 2] | `Milestone 5 (milestone-wide finding 1 below).` | `` `WorkflowController.set_card_status` (card `8742a042`) is now that use case. `` | ``Closed by card `77cfa7d5`: the replay row `one_card_run` (deviation) rolls the subtask's `done` up to its story and milestone on the real board.`` |
| 1074 | [test_board.md, Finding 5] | `Milestone 5.` | — | ``None, by design (`am`'s zero wait was only a test's monkeypatch, and the composition root wires the default wait as `am` does).`` |
| 1091 | [test_dispatch.md, Finding 2] | `Milestone 5.` | — | ``Closed by card `67fd98f3`: `_runs` in `unlit/bootstrap/app.py` gives `WorkflowSubtaskWalker` the run folder `StoreLayout.run_path` names, the one `OpenRunFolder` answers, and the replay row `one_card_run` (deviation, card `77cfa7d5`) finds every attempt's files there.`` |
| 1099 | [test_dispatch.md, Finding 6] | `Milestone 5.` | — | ``Closed by card `67fd98f3`: `RunstoreRecordedRuns`, built once in `_workflow` (`tests/modules/workflow/adapters/test_runstore_recorded_runs.py::test_a_recorded_run_is_its_subtasks_phases_and_attempts`).`` |
| 1101 | [test_dispatch.md, Finding 7] | `Milestone 5.` | — | ``Closed by card `67fd98f3`: `RunstoreJournal` records attempts (`tests/modules/workflow/adapters/test_runstore_journal.py::test_record_attempt_sends_the_attempt_as_json`), and `_workflow` hands it to the agent and step runners.`` |
| 1123 | [test_context.md, Finding 1] | ``Milestone 5: a replay that compares stored checkpoint state expects `unlit` module paths.`` | — | ``None, by design (no recording holds a stored checkpoint's text, so no replay compares one, and `unlit` decodes only the checkpoints it wrote).`` |
| 1134 | [test_checkpoint.md, Finding 1] | `Milestone 5.` | — | ``Closed by card `67fd98f3`: `_workflow` builds `CheckpointService` over `RunstoreJournal` and the `SystemClock` of `build_app`, and `tests/scenario/test_bootstrap_card_run.py::test_a_card_run_drives_the_subtask_to_done_through_the_real_wiring` walks a card through it.`` |
| 1137 | [test_checkpoint.md, Finding 2] | `Milestone 5.` | — | ``Closed by card `3c8f5d48`: `tests/acceptance/test_composition.py::test_a_run_checkpoint_saved_under_a_hold_is_read_back_with_nothing_held` saves checkpoints into a real `runs.db` and reads them back.`` |
| 1153 | [test_walk.md, Finding 3] | `Milestone 5 (the \`runs\` caller passes its record).` | — | ``Closed by card `67fd98f3`: `WorkflowSubtaskWalker` passes `runs`' `SubtaskRun` as the walk's subtask, and `tests/scenario/test_bootstrap_card_run.py::test_a_card_run_drives_the_subtask_to_done_through_the_real_wiring` walks one to done.`` |
| 1155 | [test_walk.md, Finding 4] | `Milestone 5.` | — | ``Closed by card `67fd98f3`: `tests/scenario/test_bootstrap_card_run.py::test_a_card_run_drives_the_subtask_to_done_through_the_real_wiring` reads back, through `unlit events` and `unlit status`, what the walk recorded into `runs.db`.`` |
| 1160 | [test_engine.md, Finding 1] | `Milestone 5.` | — | ``Closed by card `67fd98f3`: `_workflow` builds `WalkService` over `RunstoreJournal`, `SystemClock`, `HarnessLauncher` and `GitCli` (`tests/acceptance/test_composition.py::test_a_walk_reads_the_repositorys_documents_through_the_reader`).`` |
| 1165 | [test_engine.md, Finding 3] (entry 56, no link on its line) | `Milestone 5.` | — | ``Closed by card `67fd98f3`: `build_app` makes one `SystemClock` and `_workflow` gives it to the walk (`tests/acceptance/test_composition.py::test_a_walk_reads_the_repositorys_documents_through_the_reader`).`` |
| 1170 | [test_cancellation.md, Finding 1] | `Milestone 5.` | `` `unlit cancel` stops a run at a phase boundary (`tests/scenario/test_bootstrap_card_run.py::test_a_cancelled_run_launches_nothing_after_the_cancel`), and no test kills a running turn through a cancelled bridge call in the real composition. `` | `Milestone 5, the maintainer's call.` |
| 1195 | [steps_seam_verify.md, Finding 2] | `Milestone 5.` | — | ``Closed by card `77cfa7d5`: the replay row `one_card_run` (deviation), whose `verify` phase runs the suite through the real `SubprocessCommandRunner`.`` |
| 1200 | [steps_seam_docs_commit.md, Finding 1] | `Milestone 5.` | — | ``Closed by card `77cfa7d5`: the replay row `one_card_run` (deviation), whose `docs_commit` phase commits on a real repository.`` |
| 1205 | [steps_seam_integrate.md, Finding 1] | `Milestone 5.` | — | ``Closed by card `7cdbb736`: the replay rows `integrate_clean`, `integrate_conflict_resolved` and `integrate_red_suite` (deviation) merge on a real repository.`` |
| 1210 | [steps_seam_worktree.md, Finding 1] | `Milestone 5.` | `The 21 cases are still not replayed one by one.` | ``Closed by card `67fd98f3`: `tests/acceptance/test_composition.py::test_a_worktree_step_holds_the_repositorys_git_lock_across_processes` runs `ensure` over the real `GitCli`, and every replay row's `worktree` phase does too.`` |
| 1212 | [steps_seam_worktree.md, Finding 2] | `Milestone 5.` | — | ``Closed by card `67fd98f3`: `tests/acceptance/test_composition.py::test_a_worktree_step_holds_the_repositorys_git_lock_across_processes` holds the real git lock across processes.`` |
| 1217 | [steps_seam_plan_check.md, Finding 1] | `Milestone 5 (the whole-run replay runs the step on disk).` | — | ``Closed by card `77cfa7d5`: the replay row `one_card_run` (deviation), whose `plan_check` phase runs on disk.`` |
| 1228 | [steps_seam_stale_base.md, Finding 1] | `Milestone 5.` | ``No replayed scenario has an `origin`, so `fast_forward_base` on real git runs in no test.`` | `Milestone 5, the maintainer's call.` |
| 1233 | [test_locks.md, Finding 4] (the entry under "the finding milestone 4 added to an earlier map") | `Milestone 5.` | — | ``Closed by card `67fd98f3`: `tests/acceptance/test_composition.py::test_a_worktree_step_holds_the_repositorys_git_lock_across_processes` for the git lock, and `_runs` gives the flush `BoardModuleRunsBoard`, whose `write_lock` is the board's cross-process lock (`tests/acceptance/test_workflow_board.py::test_the_write_lock_is_the_projects_cross_process_board_lock`), though no test of its own names `BoardModuleRunsBoard`.`` |
| 1241 | milestone-wide finding 1 (`The workflow controller's use cases, ...`, no link) | ``Milestone 5: `runs` is the first caller, and its cards shape the use case.`` | — | ``Closed by card `8742a042`: `WorkflowController.set_card_status`, which `runs` reaches through `WorkflowSteps` (`tests/modules/workflow/application/test_set_card_status.py::test_set_card_status`).`` |

For l. 1233, also change `the git lock does not, since no adapter implements \`RepositoryLock\`, nor does the outbox
flush.` to `the git lock did not, since no adapter implemented \`RepositoryLock\`, nor did the outbox flush.`

The entries that end `Milestone 5, the maintainer's call` after this step (Task 3 lists them):

| README l. at start | Entry |
|---|---|
| 310 | [test_paths.md, Finding 1](test_paths.md#findings) |
| 749 | [test_db.md, Finding 12](test_db.md#findings) |
| 766 | [test_cli.md, Finding 30](test_cli.md#findings) |
| 1003 | [test_stale_base.md, Finding 1](test_stale_base.md#findings) |
| 1026 | [test_docs_commit.md, Finding 2](test_docs_commit.md#findings) |
| 1035 | [test_integrate_step.md, Finding 2](test_integrate_step.md#findings) |
| 1037 | [test_integrate_step.md, Finding 3](test_integrate_step.md#findings) |
| 1170 | [test_cancellation.md, Finding 1](test_cancellation.md#findings) |
| 1228 | [steps_seam_stale_base.md, Finding 1](steps_seam_stale_base.md#findings) |

**The three leads.** Replace, in "Milestone 2: findings" (l. 303-304), `"Milestone 3", "Milestone 4" or "Milestone 5"
names the later milestone whose code proves or removes it;` with:

```markdown
"Milestone 3", "Milestone 4" or "Milestone 5" named the later milestone whose code would prove or remove it; after
milestone 5 each such entry names the card that did, or ends "Milestone 5, the maintainer's call" with the gap stated;
```

In "Milestone 3: findings" (l. 844-845), replace `"Milestone 4", "Milestone 5" or "Milestones 4 and 5" names the later
milestone whose code proves or removes it;` with:

```markdown
"Milestone 4", "Milestone 5" or "Milestones 4 and 5" named the later milestone whose code would prove or remove it;
after milestone 5 each such entry names the card that did, or ends "Milestone 5, the maintainer's call" with the gap
stated;
```

In "Milestone 4: findings" (l. 980-983), replace `"Milestone 5" names the later milestone whose code proves or removes
it;` with:

```markdown
"Milestone 5" named the later milestone whose code would prove or remove it, and after milestone 5 each such entry
names the card that did, or ends "Milestone 5, the maintainer's call" with the gap stated;
```

and replace `"Milestone 5, the maintainer's call" marks such a choice left to milestone 5's cards;` with:

```markdown
"Milestone 5, the maintainer's call" marks such a choice, or a gap no card of milestone 5 closed, left to the
maintainer;
```

Rewrap each lead paragraph at 120 columns.

- [ ] **Step 4: Run the checks to verify they pass**

Run the Step 1 reader. Expected: it prints nothing.

Run: `uv run pytest -q tests/architecture/test_findings_name_their_closing.py tests/architecture/test_map_rows_name_real_tests.py`
Expected: all pass.

Run: `grep -c 'Milestone 5' docs/project/engine-test-map/README.md` and record the number beside Step 2's; then run
`grep -n "Milestone 5" docs/project/engine-test-map/README.md | grep -v "maintainer's call"` and read each line it
prints: each must be a heading, a lead, a sentence about the past or text inside a closing that names a card, never an
entry's closing.

Check that every test the new closings name exists:

```bash
grep -o 'tests/[a-z_/]*\.py::[a-z_0-9]*' docs/project/engine-test-map/README.md | sort -u | while read t; do
  f=${t%%::*}; n=${t##*::}; grep -q "def $n(" "$f" 2>/dev/null || echo "MISSING $t"; done
```

Expected: no output.

- [ ] **Step 5: Commit**

```bash
git add docs/project/engine-test-map/README.md
git commit -m "docs(test-map): every finding that named milestone 5 names the card that closed it, or the maintainer's call"
```

---

### Task 3: The "Phase 03 done-when" section and `xarch review`

**Files:**
- Modify: `docs/project/engine-test-map/README.md` (a new last section)

**Interfaces:**
- Consumes: Task 1's replay counts (3 replayed, 50 deviation, 17 left) and Task 2's nine maintainer's calls.
- Produces: nothing later tasks use.

- [ ] **Step 1: Write the failing check**

```bash
grep -n '^## Phase 03 done-when' docs/project/engine-test-map/README.md || echo "no done-when section"
```

- [ ] **Step 2: Run it to verify it fails**

Expected: `no done-when section`.

- [ ] **Step 3: Gather the evidence**

Run each command and keep its output; the values in brackets are what each printed at plan time (`HEAD` `5679764`).
Where a command prints something else, write what it printed, not the plan-time value.

```bash
git rev-parse --short HEAD
COLUMNS=200 uv run unlit --help | grep -oE '^│ +(run|status|runs|events|logs|watch|resume|pause|cancel|reset|backup) ' | awk '{print $2}' | sort | tr '\n' ' '
for c in run status runs events logs watch resume pause cancel reset backup; do uv run unlit $c --help >/dev/null 2>&1; echo -n "$c:$? "; done; echo
timeout 1800 uv run pytest -q 2>&1 | tail -1          # [12776 passed]
uv run ruff check; echo "exit $?"                      # [All checks passed! exit 0]
uv run xarch check --strict >/dev/null 2>&1; echo "exit $?"   # [exit 0]
git fetch origin main --quiet; git merge-base --is-ancestor HEAD origin/main; echo "on main: $?"   # [1, not on main]
timeout 30 gh run list --branch main --limit 1        # [completed success, #27 dev to main, 2026-12-03]
for p in 14 16 25 32; do echo "$p $(timeout 30 gh pr view $p --json title,files -q '.title + " | " + ([.files[].path | select(contains("engine-test-map/"))] | length | tostring)')"; done
                                                      # [14: milestone 1, 19 map files; 16: milestone 2, 20; 25: milestone 3, 12; 32: milestone 4, 41]
timeout 600 uv run pytest -q tests/modules/harness tests/modules/workflow -k replay 2>&1 | tail -1   # [386 passed, 3196 deselected]
echo "key: ${TYPESAFE_API_KEY:+set}"                  # [empty: not set]
uv run xarch review unlit/modules/runs unlit/modules/workflow unlit/modules/harness unlit/modules/runstore --max-files 1000 --dry-run 2>&1 | grep -E 'file\(s\) found|Nothing was sent'
                                                      # [Nothing was sent (--dry-run). / 403 file(s) found (paths), 309 to be judged, 94 left out; 352 request(s) ... 0 in the cache already.]
uv run xarch review unlit/modules/runs unlit/modules/workflow unlit/modules/harness unlit/modules/runstore --max-files 1000 --offline --format json > "${TMPDIR:-/tmp}/xarch-review.json"; echo "exit $?"
uv run python -c "import json,os;d=json.load(open(os.environ.get('TMPDIR','/tmp')+'/xarch-review.json'));print(d['selection'],d['sent'],len(d['unanswered']),d['placement'])"
                                                      # [exit 3; found 403, judged 309, left out 94; 0 calls, 0 answers, 0 cached; 352 unanswered]
```

The `unlit --help` line lists the eleven commands; the loop prints `:0` for each. The scenario tier
(`timeout 3600 uv run pytest tests/scenario -q`) needs `brd` and `bwrap` on `PATH` (both were found at plan time). Run
it if the environment allows a run of up to an hour, and record its last line; if it is not run, item 1 below says so
and cites the replay cards instead.

If `TYPESAFE_API_KEY` is set when this step runs, follow §3.5 of the spec ("When the key is set") instead of the
"not set" text of item 5 below: run the review without `--offline`, read each doubtful file against
`uv run xarch where <path>`, record each in the README as the spec says, record accepted files with
`uv run xarch review accept <file> --why "..."`, and commit `.xarch/accepted.json` and `.xarch/cache/review/` with the
README.

- [ ] **Step 4: Write the section**

Append at the end of the README (after the paragraph ending `(\`tests/scenario/TEST_MAP.md\`).`), filling in the
measured values where they differ from these:

```markdown
## Phase 03 done-when

The five items of the phase design's section 12 ("Done when", `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md`
l. 270-280), each checked at commit `<HEAD>` of the branch of card `8e08ce72`, which differs from `5679764` only in
documents, with the
command run and what it printed.

1. **All eleven commands exist and every recording replays with identical results: met in part.** `uv run unlit
   --help` lists `run`, `status`, `runs`, `events`, `logs`, `watch`, `resume`, `pause`, `cancel`, `reset` and
   `backup`, and `uv run unlit <command> --help` exits 0 for each. The milestone design (§1) reads "identical" as
   "after the masks and the recorded deviations": of the 70 scenario recordings, [replay.md](replay.md) has 3
   `replayed` and 50 `deviation` rows, which match, and 17 `left` rows, which do not. The `left` groups and their
   reasons are listed under "Milestone 5: the files mapped" above: 16 run their own checks against `unlit` but not
   their form, and `board_down_comments` runs neither. The scenario tier was not run for this section; these
   counts are the rows [replay.md](replay.md) records for cards `77cfa7d5`, `39a191fc`, `7cdbb736`, `3c8f5d48`,
   `5ca8f66f`, `4b324ec4` and `4bde458b`, not a run made here. What meets it in full: a decision by the maintainer on each `left` group (Open after milestone 5,
   below).
2. **The three gates pass on `main`, and CI passes: not met at this commit.** On this branch `uv run pytest -q`
   printed `12776 passed`, `uv run ruff check` `All checks passed!`, and `uv run xarch check --strict` exited 0.
   `git merge-base --is-ancestor HEAD origin/main` exits 1: milestone 5 is not on `main`, whose latest CI run
   (`gh run list --branch main --limit 1`) is the merge of milestones 3 and 4 (#27), green. The item is met when the
   milestone's pull request is merged to `dev`, then `dev` to `main`, with CI green (milestone design §9).
3. **Each milestone's pull request carries its test map: met for milestones 1 to 4; met for milestone 5 when its pull
   request is opened.** The pull requests of milestones 1 (#14), 2 (#16), 3 (#25) and 4 (#32) changed 19, 20, 12 and
   41 files of this folder (`gh pr view <n> --json files`), each milestone's maps counted in its "files mapped" table
   above. Milestone 5's maps are on this branch, counted under "Milestone 5: the files mapped"; its pull request does
   not exist yet.
4. **The seam recordings that could be made replay in milestones 3 and 4: met.** `uv run pytest -q tests/modules/harness
   tests/modules/workflow -k replay` printed `386 passed`. [launcher_seam.md](launcher_seam.md) replays 68 cases and
   leaves 4, those under the real `bwrap` and `unshare`; the seven `steps_seam_*.md` maps replay 271 of the steps
   recording's 371 cases and leave 100, each with its reason in its map (milestone 4's table above).
5. **`xarch review` over the four modules has been run and every doubt investigated: not met.** `uv run xarch review
   unlit/modules/runs unlit/modules/workflow unlit/modules/harness unlit/modules/runstore --max-files 1000 --offline
   --format json` exited 3: 403 files found, 309 to be judged, 94 left out, 352 requests unanswered, 0 answers in the
   cache. The decision model's key (`TYPESAFE_API_KEY`) is not set, so the review sent nothing, asked nothing and
   raised no doubts; that is not the same as finding none. `--dry-run` shows that the command reaches all 403 files of
   the four modules. What meets it: the maintainer runs the same command with the key set, then a card reads each
   doubtful placement and each flagged evaluation against `uv run xarch where <path>` and the profile, and records each
   outcome here.

**Open after milestone 5**

- [test_paths.md, Finding 1](test_paths.md#findings): no test runs a board log from a symlinked `--repo-dir`.
- [test_db.md, Finding 12](test_db.md#findings): the reader's sidecar check races a writer's first write.
- [test_cli.md, Finding 30](test_cli.md#findings): `RunstoreController._REFUSED` still catches every `ValueError`.
- [test_stale_base.md, Finding 1](test_stale_base.md#findings) and
  [steps_seam_stale_base.md, Finding 1](steps_seam_stale_base.md#findings): no test fast-forwards a base on real git.
- [test_docs_commit.md, Finding 2](test_docs_commit.md#findings): a commit whose raw object is not UTF-8.
- [test_integrate_step.md, Finding 2](test_integrate_step.md#findings): staged and unstaged modifications read alike.
- [test_integrate_step.md, Finding 3](test_integrate_step.md#findings): an unreadable touched file in the merge gate.
- [test_cancellation.md, Finding 1](test_cancellation.md#findings): no test kills a running turn through a cancelled
  bridge call in the real composition.
- The 17 `left` replay rows ([replay.md](replay.md#findings), Findings 1 to 6), each the maintainer's call.
- Item 2 above: milestone 5 on `main` with CI green.
- Item 5 above: `xarch review` with the decision model's key, and each doubt read.
```

Replace `<HEAD>` with the value of `git rev-parse --short HEAD` printed in Step 3 (it includes Tasks 1 and 2's commits,
so it is not `5679764`). If the scenario tier
was run, replace the sentence `The scenario tier was not run for this section; ...` with
`` `timeout 3600 uv run pytest tests/scenario -q` printed `<its last line>`. `` (the real line) and keep the rest.
If any Step 3 value differs from the text above (a count, an exit code, the CI state, a PR's file count), write the
measured value; if `gh` cannot reach GitHub, items 2 and 3 say so and are not claimed as met. If Task 1 Step 2 found a
count mismatch in a map file, add it to "Open after milestone 5" as one bullet with the map's link.

- [ ] **Step 5: Run the checks to verify they pass**

Run: `grep -n '^## Phase 03 done-when' docs/project/engine-test-map/README.md`
Expected: one line.

Run: `uv run pytest -q tests/architecture`
Expected: all pass (the section is not a findings section, so the closing meta-test does not read it).

- [ ] **Step 6: Commit**

```bash
git add docs/project/engine-test-map/README.md
git commit -m "docs(test-map): the phase 03 done-when list, with the evidence for each item and what stays open"
```

(If the key path of Step 3 ran, also `git add .xarch/accepted.json .xarch/cache/review/`.)

---

### Task 4: Final verification

**Files:**
- None changed (verification only).

**Interfaces:**
- Consumes: Tasks 1-3.
- Produces: nothing.

- [ ] **Step 1: The three gates**

```bash
timeout 1800 uv run pytest -q 2>&1 | tail -1
uv run ruff check
uv run xarch check --strict 2>&1 | tail -1; echo "exit ${PIPESTATUS[0]}"
```

Expected: `... passed` with no failure, `All checks passed!`, exit 0.

- [ ] **Step 2: Every test path the README names exists**

```bash
grep -o 'tests/[a-z_/]*\.py::[a-z_0-9]*' docs/project/engine-test-map/README.md | sort -u | while read t; do
  f=${t%%::*}; n=${t##*::}; grep -q "def $n(" "$f" 2>/dev/null || echo "MISSING $t"; done
grep -o 'tests/[a-z_/]*\.py' docs/project/engine-test-map/README.md | sort -u | while read f; do
  test -f "$f" || echo "MISSING FILE $f"; done
```

Expected: no output, except paths the README names as `am`'s test files (for example `tests/test_bases.py`,
`tests/test_cli.py`); check each such line is an `am` path (it exists under `/home/mtts/Code/agent-manager-pin/`).

- [ ] **Step 3: Only the README changed**

```bash
git diff --name-only 5679764..HEAD
```

`5679764` is the commit the card started from. Expected:
`docs/project/engine-test-map/README.md`, plus the spec and plan under `docs/superpowers/` committed by the workflow,
and `.xarch/accepted.json` / `.xarch/cache/review/` only if Task 3's key path ran. Nothing else.

- [ ] **Step 4: The findings reader once more**

Run Task 2 Step 1's reader. Expected: no output.

No commit in this task.

---

## Self-review

- **Spec coverage.** §3.1 (source table, brought-over list, stale lines, test files table, lead sentence): Task 1
  Steps 3b-3f. §3.2 (every Milestone 5 closing, the leads, the per-map sentence, the reader check): Task 2, and Task 1
  3e for the per-map sentence. §3.3 (bases and integration rows, recount, test_runs fix, test_cli whole-file totals,
  replay row and the left groups): Task 1 3a. §3.4 and §3.5 (five items, evidence, open list, `xarch review` with and
  without a key): Task 3. §4 error paths: Task 1 Step 2 (count mismatch), Task 3 Step 4 (command cannot run, `gh`
  offline), Task 2 (claimed proof missing → maintainer's call: entries 310, 749, 1003, 1170, 1228). §5 proofs: Task 2
  Step 4, Task 4. §6 out of scope: no task edits another document, opens a PR, runs `/audit` or calibrates.
- **Decisions on the weaker closings.** l. 1170 is the maintainer's call, not the replay row
  `timeout_killed_and_resumed`, since a harness timeout, not a cancelled bridge call, kills that turn. l. 871 and
  l. 1233 close by card `67fd98f3` and state in the closing that no test of its own names `BoardModuleRunsBoard`.
  l. 1026 stays the maintainer's call although `CommandRuns` now decodes with `surrogateescape`
  (`tests/git/modules/workflow/adapters/test_git_cli.py::test_a_commit_in_another_encoding_comes_back_as_the_bytes_it_was`):
  no card says it settled the finding, so the card's report flags it for the maintainer instead.
- **Placeholder scan.** The only measured values are those of Task 3 Step 3, each given with the plan-time value and
  the command that produces it.
- **Type consistency.** Card ids and test names are the same in Tasks 2 and 3; the nine maintainer's calls of Task 2
  are the nine bullets (eight lines, the two stale-base entries on one) of Task 3's open list.
<!-- task-pipeline: validated -->
