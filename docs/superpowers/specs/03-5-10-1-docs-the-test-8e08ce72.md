# 03.5.10.1 docs: the test map of milestone 5 and the phase's done-when list

Card `8e08ce72`. Story S10 "The map and the report" of milestone 5 (milestone design
`docs/superpowers/specs/2026-12-03-phase-03-milestone-5-runs-design.md`, §8 l. 196: "milestone 5's section of the map
README, the closed debts, the replay map checked, the phase's done-when list").

## 1. What this card delivers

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

## 2. Inherited constraints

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

## 3. Observable behavior of the README after the card

### 3.1 "Not yet brought over" (README l. 1338 onward)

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

### 3.2 Entries that name Milestone 5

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

### 3.3 "Milestone 5: the files mapped" (README l. 1269)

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

### 3.4 "Phase 03 done-when" (new `##` section, last in the file)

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

### 3.5 `xarch review` (inside §3.4, item 5)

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

## 4. Error paths

- A count in a map file does not add up (`Tests` ≠ `Mapped + Left`, or a row with an unknown verdict): the README
  gives the counted numbers and a sentence naming the mismatch; the map file is not edited (out of scope), and the
  mismatch goes into "Open after milestone 5".
- An entry's claimed proof does not exist (the test name is not found, the replay row is `left`): the entry is not
  given a card closing; it ends `Milestone 5, the maintainer's call.` with the gap stated.
- A gate fails after the edit (most likely a closing the meta-test refuses, or a test name in a non-`left` row that
  does not exist): the README is fixed, never the meta-test.
- A command the evidence needs cannot run (`gh` offline, no `brd`/`bwrap`, no key): the README says so for that item
  and the item is not claimed as met.

## 5. Tests that prove it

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

## 6. Out of scope

- Editing any per-map file, `replay.md`, `engine-deviations.md`, `CLAUDE.md` (its "the run commands do not exist" is
  stale, but it is another document), `AGENTS.md`, or a design or spec.
- Gathering the milestone-5 maps' findings into a new `## Milestone 5: findings` section of the README. Earlier
  milestones did this, but the card names three tasks and not this one; the "files mapped" table links each map's
  Findings. Flagged for the maintainer in the card's report.
- Running the `/audit` workflow, opening the pull request, merging to `dev` or `main` (milestone design §9; the
  shepherding session does these).
- Fixing a misplaced file `xarch review` finds, or any code or test change.
- Running `xarch review calibrate` or obtaining the decision model's key.

## 7. Notes for the planner

- One task is enough for the README edits if the planner prefers; a natural split is (a) §3.1 and §3.3, (b) §3.2,
  (c) §3.4-§3.5, each ending with `uv run pytest -q tests/architecture` green and a commit.
- §3.2 is the long part (about 50 entries across four findings sections). The plan lists each entry by README line and
  number with the closing it will get, decided by the table of §3.2, before the edit.
- Wrap README prose at 120 columns as the file does.
- The meta-test splits sentences on `. ` followed by a capital, backtick or `*`: put the proof clause before the
  closing or after a colon in it (`Closed by card \`x\`: \`tests/...::name\`.`), never as a sentence after it.
