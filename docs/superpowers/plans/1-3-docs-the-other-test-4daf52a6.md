# 1.3 docs: the other test-map rows that name scenario tests become left — design spec

Card `4daf52a6`, story `76e7e625` ("1 The recordings and the stand-in move, the map follows, then the tier is
deleted"), milestone `058d0213` ("M11 The scenario tier goes"). Blocked by card `997c71a1` (1.2, the rows of
`replay.md`, commits `e995e7d5` and `8f473cb0`). Docs card: no code, no new tests.

## Parent constraints

M11 has no separate design document. The milestone card's description is the parent spec, as in
`docs/superpowers/specs/1-1-tests-the-92574380.md:6-8` and `docs/superpowers/specs/1-2-docs-the-rows-of-997c71a1.md:9-11`.
It is cited by paragraph: P1 "Goal", P2 "Why this is more than a deletion", P3 "Order", P4 "Decisions", P5 "Run
order". Repository rules are cited by line of `CLAUDE.md`.

- `tests/scenario/` is deleted, as the owner decided on 12-09. The recordings stay as data (milestone P1).
- "122 rows of docs/project/engine-test-map/ name scenario tests, and the meta-test
  `tests/architecture/test_map_rows_name_real_tests.py` fails a row that is not left and names a test that does not
  exist" (milestone P2). Card 1.2 handled `replay.md`. This card handles every other map file.
- "1.2 and 1.3 the test-map rows that name scenario tests become left". Each card leaves all three gates green
  (milestone P3; story description; `CLAUDE.md:9-20`).
- The rule already exists. Card 1.2 wrote it at `docs/project/engine-test-map/replay.md:14-20`. This card reuses that
  wording and does not invent a second rule (card, "Read first").
- Never loosen a guard, a gate or an existing test (`CLAUDE.md:38`). `tests/scenario/` is frozen (`CLAUDE.md:34`).
- The audit's meta-tests run under the gates and must stay green (`CLAUDE.md:50-55`).
- A card changes at most about 300 lines (`CLAUDE.md:24-27`). This card edits about 110 places across 22 files. Most
  edits are one or two wrapped lines, so the diff is about 250 changed lines.
- STEP LIMIT RULE (card): no step runs the whole suite or a whole test folder. The run's own verify step runs the
  full gate.

## The rule (from `replay.md:14-20`), applied here

The 1.2 paragraph says: "a row whose only named `unlit` test lives under `tests/scenario/` is `left`: its note says
that the replay that proved it left with the scenario tier and that the recording stays in `tests/recordings`, names
the verdict the row had, and keeps its deviation links. A row that also named a test outside `tests/scenario/` would
keep its verdict and drop the scenario name."

The other maps name two kinds of scenario test:

- a **replay**: `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[<scenario>]` or
  `::test_a_scenario_whose_form_is_left_still_passes_its_checks[<scenario>]`. Its recording `<scenario>.json` stays
  in `tests/recordings`.
- a **scenario test** of the built app: `test_bootstrap_card_run.py`, `test_bootstrap_milestone_run.py`,
  `test_bootstrap_resolver_paths.py`, `test_bootstrap_stale_base.py`, `test_bootstrap_stale_base_review.py`,
  `test_interrupted_run.py`. These have no recording.

The fixed phrases below are the 1.2 note text. The only change is that "replay" becomes "scenario test" when no
recording exists. The plan copies the phrases verbatim:

- **R** (a replay): `the replay of `<scenario>` that proved it left with the scenario tier (milestone M11, owner
  decision 12-09); the recording stays in `tests/recordings``
- **S** (a scenario test): `the scenario test that proved it left with the scenario tier (milestone M11, owner decision
  12-09)`

Every reference is handled as follows.

### T. A table row (a line starting `|` in a table whose header has `unlit test`)

- **T1. The `unlit` test cell names only scenario tests.** The verdict becomes `left`. The cell becomes empty
  (`| left |  |`, as in `replay.md`). The note becomes `<R or S>; it was `<old verdict>`: <old note>`. Any clause of the
  old note that says the scenario or replay proves the row ("the replay compares them", "run end to end by …") is
  dropped. Its deviation links and `(Finding N)` pointers are kept byte for byte. No other verdict is used.
- **T2. The cell names scenario tests and at least one other test.** The verdict stays. The scenario names and the
  `, ` before each are removed from the cell. In the note, a clause that says the scenario or replay proves the row is
  dropped. Nothing replaces it, because the remaining tests carry the row.
- **T3. A row that is already `left`** (only `steps_seam_stale_base.md:31-34`): the scenario name is removed from the
  cell. The verdict and the note stay.

### P. Prose: a Findings entry, a README milestone finding, or a paragraph

The rule is applied per claim, not per sentence. A claim is what the reference is said to prove.

- **P1. The same claim also names a test outside `tests/scenario/`.** The scenario reference and its connector
  (`, and`, `and`, `,`, the parentheses) are dropped. The rest of the sentence stays grammatical.
- **P2. The scenario test was the only proof of the claim.** The reference is replaced by R or S, in past tense, with
  the claim kept. Example (`test_runs.md:44-48`): "… run through the real wiring by
  `tests/scenario/test_bootstrap_card_run.py::test_a_card_run_drives_the_subtask_to_done_through_the_real_wiring`."
  becomes "… run through the real wiring by the scenario test that proved it, which left with the scenario tier
  (milestone M11, owner decision 12-09)." The plan may reflow the phrase grammatically like this. It may not drop the
  date-free fact "left with the scenario tier (milestone M11, owner decision 12-09)" or, for a replay, "the recording
  stays in `tests/recordings`".
- **P3. The closing statement keeps its kind.** `test_findings_name_their_closing.py` reads the entry's last sentence
  (`tests/architecture/test_findings_name_their_closing.py:16-22,55-57`). These rules apply to it:
  - `Closed by card `<id>`: <scenario reference> …` stays `Closed by card `<id>`` and continues with the P2 text in the
    same sentence (after `:` or `;`). The card's code change still stands. Only its proof left.
  - `Closed by … [..](../engine-deviations.md#…)` keeps the link as the sentence's end.
  - `None, by design (<reason>)`: if the reason states the scenario proof ("the paths are driven end to end", "the
    comparison replays the run from its events" where the scenario tests drove that comparison), the reason becomes
    `(the end-to-end proof left with the scenario tier, milestone M11, owner decision 12-09)`. Any other reason stays.
  - No closing becomes a sentence the regex rejects, and no new sentence follows the closing.
- **P4. A README milestone finding that mirrors a map's finding** (it ends `[<map>.md, Finding N](<map>.md#findings)`)
  gets the same words as the map's own entry after this card.

### N. No path to a deleted test stays

After the card, no map file outside `replay.md` holds `tests/scenario/<file>.py`, with or without `::`. A bare
function name of a bootstrap scenario test is not kept either. The scenario name of a replay (for example
`one_card_run`) may stay, because it names the recording, which stays.

## What must be true after this card

### 1. Every `tests/scenario/…py` reference outside `replay.md` is gone

Today `grep -rn 'tests/scenario/[a-z_]*[.]py::' docs/project/engine-test-map | grep -v replay.md` finds 69 lines.
Three more lines name a scenario test file without `::`. The inventory below lists all 72 lines and their rule. The
implementer re-runs the grep first. If it finds a line this list does not have, the implementer applies the same rule
to it and says so in the commit body.

| File | Lines | Where | Rule |
|---|---|---|---|
| `steps_seam_stale_base.md` | 31, 32, 33, 34 | table, already `left` | T3 |
| `steps_seam_stale_base.md` | 11 (bare `test_bootstrap_stale_base.py`) | Finding 1 | P2 (S); the closing "None, by design (the recording stays as `am` made it)" stays |
| `test_bases.md` | 16 | Finding 1, in the closing | P2 (S), P3 card closing |
| `test_bases.md` | 24, 26, 29, 31 | Finding 2, the "End to end" sentences | P2 (R for 24, S for the rest); the closing about a sha stays |
| `test_bases.md` | 36, 38, 40, 42 | Finding 3 | P2 (S); P3: "(the paths are driven end to end)" is replaced |
| `test_base_branch.md` | 25 | Finding 3, in the closing; also the clause "a card run with no `--base-branch` derives one through the real wiring" | P2 (S), P3 card closing |
| `test_cancellation.md` | 12 | Finding 1 | P2 (S); the deviation-link closing stays |
| `test_cancellation.md` | 31 | table, `reshaped`, also names `WR::` and `H::` | T2 |
| `test_cli_read_only.md` | 37 | table, `reshaped`, also names an acceptance test | T2 |
| `test_comments.md` | 18 | Finding 1 (`test_card_run_service.py::test_a_card_run_ends` also proves it) | P1 |
| `test_comments.md` | 28 | Finding 4, in the closing ("posts a run's comments through both") | P2 (S), P3 card closing; the `F::` clause stays |
| `test_dispatch.md` | 143 | table, `reshaped`, also names `L::` | T2; the note's "the recording holds each dispatch's timeout … through the real wiring" is dropped |
| `test_dispatch.md` | 228 | table, `reshaped`, also names a services test | T2 |
| `test_engine.md` | 112 | table, `reshaped`, names only a replay | **T1 (R)**; "whose aware UTC stamps the replay compares" is dropped, "(Finding 3)" stays |
| `test_integration.md` | 16 | Finding 1, in the closing | P2 (S), P3 card closing |
| `test_integration.md` | 24, 26, 28 | Finding 2, "End to end, …" | P2 (R, R, S); P3: "(the paths are driven end to end)" is replaced |
| `test_integration.md` | 33, 34, 37, 39 | Finding 3 | P2 (S, R, S, S); P3: "(the comparison replays the run from its events)" is replaced |
| `test_runs.md` | 48 | Finding 5, in the closing | P2 (S), P3 card closing |
| `test_stale_base.md` | 11 | Finding 1 ("and its four neighbours") | P2 (S, plural: "the scenario tests that proved it, which left …"); the closing stays |
| `test_stale_base.md` | 26 (bare `test_bootstrap_stale_base_review.py`) | Finding 4, in the deviation closing | P2 (S); the link stays the sentence's end |
| `test_cli.md` | 110, 121, 132 | Findings 32, 33, 35: "run through the real wiring by …" | P2 (S) |
| `test_cli.md` | 156 | Finding 40: the acceptance tests stay; "a recorded and applied request" was proved only by the scenario | P1 for the list, P2 (S) for that claim |
| `test_cli.md` | 168 | Finding 41, the "recorded-request case" | P2 (S) |
| `test_cli.md` | 197, 206, 225 | "the replay's", "compared with the recording by", for `contract_reset` and `resume_killed_milestone` | P2 (R) |
| `test_cli.md` | 274 | Finding 61, in the closing | P2 (S), P3 card closing |
| `test_cli.md` | 306 | Finding 68: the acceptance tests stay | P1 |
| `test_cli.md` | 318 | "The busy store is driven end to end by the replay (…[store_busy_exit_3])" | P2 (R) |
| `test_cli.md` | 580 | table, `reshaped` by `KR::`; the note says the walk is "run end to end by" a scenario test | T2 (the cell has no scenario name; only the note clause changes, by P2 (S) in the note) |
| `test_cli.md` | 600, 1104 | table, `reshaped`, also name `KR::` | T2 |
| `test_cli.md` | 602, 1152 | table, `reshaped`, name only a replay | **T1 (R)** |
| `test_orchestrate.md` | 93, 95, 97 | Finding 7: "through the real wiring a resume reads … a milestone run refreshes git … a relaunch sets …" | P2 (R, S, S) |
| `test_orchestrate.md` | 131 | Finding 12, "resumes a recorded checkpoint through the walker" | P2 (R) |
| `test_orchestrate.md` | 148, 209, 233 | Findings 16, 31, 35 ("reads … through it in", "resolves … in", "run through the real wiring by") | P2 (S); 209 and 233 sit in card closings (P3) |
| `test_orchestrate.md` | 241 | Finding 37, closing `Closed by card `4bde458b`: <replay>.` | P2 (R), P3 card closing |
| `test_orchestrate.md` | 274, 275 | Finding 43 | P2 (S, then R in the parenthesis) |
| `test_orchestrate.md` | 302, 304 | Finding 48, closing `Closed by card `4b324ec4`: …` | P2 (R for both), P3 card closing |
| `test_orchestrate.md` | 446 | table, `reshaped`, names only a scenario test | **T1 (S)**; "its lanes drive every subtask" (the scenario's claim) is dropped, "(Finding 43)" stays |
| `test_orchestrate.md` | 448 | table, `reshaped`, names only scenario tests | **T1 (S)**, note keeps its non-scenario text and Finding pointer |
| `README.md` | 842 | milestone finding 1: an acceptance file stays | P1 |
| `README.md` | 1068 | finding 6, mirrors `test_stale_base.md` Finding 1 | P2, P4 |
| `README.md` | 1235, 1258, 1262 | findings 45, 52, 53, in card closings | P2 (S), P3, P4 |
| `README.md` | 1285 | finding 57, mirrors `test_cancellation.md` Finding 1 | P2 (S), P4 |
| `README.md` | 1359 (bare `test_bootstrap_stale_base.py`) | finding 70, mirrors `steps_seam_stale_base.md` Finding 1 | P2 (S), P4 |
| `README.md` | 1394 | milestone-wide bullet: "the behaviour is pinned by the runners' own tests, and <scenario> runs a cancel …" | P1 |

The five T1 rows are the only verdict changes. No alias of any map stands for a scenario file: every `_ALIAS` match
(`` `X` is `tests/...py` ``) names a file outside `tests/scenario/`. So no `Abbreviations:` line changes. The
implementer confirms this with the grep in "Checks".

### 2. The README prose that names a replay row as the proof follows the same rule

The card asks for "the prose that calls the scenario tier the proof of the map" in `README.md`. Card 1.2 already
rewrote `README.md:1430-1433` and `:1717-1718`. The remaining places name a replay row of `replay.md` as what closes a
finding. All of them say "the replay row(s) `<scenario>` (deviation…)". Each gets rule P (R, with P3 for the closing,
P4 where it mirrors a map):

- `README.md:229`, `:764`, `:1086`, `:1096`, `:1111`, `:1139`, `:1156`, `:1184`, `:1313`, `:1319`, `:1325-1326`,
  `:1334`, `:1344`
- `test_board.md:25` (Finding 2), the map entry that `README.md:1156` mirrors

The R phrase names the scenario once: "the replay of `one_card_run` that proved it left with the scenario tier
(milestone M11, owner decision 12-09); the recording stays in `tests/recordings`". It replaces "the replay row
`one_card_run` (deviation)". Where a closing names two rows (`:1111`, `:1325`), the phrase names both: "the replays
of `integrate_clean` and `integrate_conflict_resolved` that proved it left …". After the edit,
`grep -rn 'replay rows\? `' docs/project/engine-test-map` finds nothing.

### 3. The recording paths that card 1.1 moved are corrected

Card 1.1 (`c24dd3fb`) moved `tests/scenario/recordings/` to `tests/recordings/`. Card 1.5 does not touch the engine test
map ("excluding docs/superpowers and the engine test map, which 1.2 and 1.3 did", card 1.5). So this card replaces
`tests/scenario/recordings/` with `tests/recordings/` in:

- the `Source:` line (line 3) of `launcher_seam.md`, `outside_proof.md`, `steps_seam_docs_commit.md`,
  `steps_seam_integrate.md`, `steps_seam_plan_check.md`, `steps_seam_rollup.md`, `steps_seam_stale_base.md`,
  `steps_seam_verify.md`, `steps_seam_worktree.md`
- `README.md:1006`

Nothing else on these lines changes. `replay.md:3` is not touched (see Out of scope).

### 4. The README counts stay true

The counting rule is at `README.md:28-32`: `Mapped` counts rows whose verdict is not `left`, and a `left` row that
names an `unlit` test counts as `Left`. Only the five T1 rows change verdict. Each `am` test has one row in its map,
so each moves one count from `Mapped` to `Left`.

- **Milestone 4 table**: `README.md:991` `test_engine.md`: `| 91 | 91 | 0 | 10 |` becomes `| 91 | 90 | 1 | 10 |`.
  `README.md:997` Total: `| 807 | 758 | 49 | 244 |` becomes `| 807 | 757 | 50 | 244 |`. `README.md:1017` "Each of the
  49 `left` rows" becomes "Each of the 50 `left` rows". The rest of that sentence stays true, because the new row
  gives its reason in its map. The paragraph after it (`README.md:1018` on) lists the `left` rows by map; it gets one
  clause for `test_engine.md`'s one row (the default clock, whose replay left with the scenario tier). One sentence is added after the table: the `test_engine.md` row was 91 mapped and 0
  left until 2026-12-22, when `test_the_default_clock_stamps_an_aware_utc_time` became `left` with the scenario tier
  (milestone M11, [replay.md](replay.md)'s rule).
- **Milestone 5 table**: `README.md:1417` `test_cli.md`: `| 415 | 392 | 23 | 88 |` becomes `| 415 | 390 | 25 | 88 |`.
  `README.md:1419` `test_orchestrate.md`: `| 376 | 371 | 5 | 179 |` becomes `| 376 | 369 | 7 | 179 |`.
  `README.md:1426-1427`: "623 mapped (231 by milestone 2's cards, 392 by milestone 5's) and 25 `left` (the 23 above
  and 2 of milestone 2's own)" becomes "621 mapped (231 by milestone 2's cards, 390 by milestone 5's) and 27 `left`
  (the 25 above and 2 of milestone 2's own)". One sentence, beside the `test_runs.md` sentence at `:1422-1423`, says
  that four rows, two of `test_cli.md` and two of `test_orchestrate.md`, became `left` on 2026-12-22 with the scenario
  tier (milestone M11, [replay.md](replay.md)'s rule).
- **Not changed**: the milestone 2 table's `test_cli.md` row (`README.md:288`, "the file as milestone 2 left it"). The
  two T1 rows of `test_cli.md` are milestone-5 rows, because both test `run`'s write path (`:2147`, `:18104`). The
  implementer confirms this: the milestone 2 table's 231 mapped rows are counted in `README.md:1426`, and the two
  rows must be among the 392, not among the 231. If either row is a milestone-2 row, its count moves in the milestone
  2 table and in the `:1426-1427` sentence instead, and the commit body says so. Also not changed: the `test_bases`,
  `test_integration`, `test_comments`, `test_cancellation`, `test_dispatch`, `test_cli_read_only`, `test_runs`,
  `test_base_branch` and `test_stale_base` counts (no verdict changes there), the `steps_seam_stale_base.md` count
  (its rows were `left` already), and the `replay.md` row (1.2 set it).

### 5. The findings whose only proof left are listed for the owner

Rules P2 and P3 keep every closing valid. But these findings now rest on proof that leaves with the tier (card 1.4).
The commit body lists them, so that the owner can reopen any of them: `test_bases.md` 1-3, `test_integration.md` 1-3,
`test_base_branch.md` 3, `test_cancellation.md` 1, `test_comments.md` 4, `test_runs.md` 5, `test_stale_base.md` 1 and
4, `steps_seam_stale_base.md` 1, `test_cli.md` 32, 33, 35, 40, 41, 45, 46, 50, 61 and the busy-store claim at `:318`,
`test_orchestrate.md` 7, 12, 16, 31, 35, 37, 43 and 48, `test_board.md` 2, and
their README mirrors. The implementer checks this list against the edit: an entry where P2 was applied belongs on it.
This spec does not decide to reopen them. The owner decided to remove the tier (milestone P1).

## Error paths

- **A closing the meta-test rejects.** If a P3 edit leaves a last sentence that `_CLOSING` does not fullmatch (for
  example "Closed by card `67fd98f3` is …", or a sentence added after the closing),
  `test_every_finding_names_what_closes_it` fails at that line. The fix is to the wording, never to the test.
- **A T1 row left non-`left`.** If a row keeps `reshaped` with an empty or scenario-only cell,
  `test_every_map_row_names_a_test_that_exists` does not fail today, because the scenario tests still exist. It would
  fail after card 1.4. The check `grep -rn 'tests/scenario/[a-z_]*[.]py::'` catches it now.
- **A T2 row left with a trailing `, `** or an empty cell: the cell must still name at least one existing test, and the
  meta-test resolves each one. The `KR::`, `L::`, `WR::` and `H::` aliases are defined in their maps' `Abbreviations:`
  lines and are not touched.
- **A lost link.** The count of `](../engine-deviations.md#` in each changed file is the same before and after.
- **A table broken by an edit**: a row with a different number of `|` cells than its header. The meta-test zips cells
  to the header with `strict=False` (`test_map_rows_name_real_tests.py:97`), so a missing cell shifts the verdict out
  of place without an error. The plan's check counts the `|` of every changed table line.
- **`tests/scenario/test_test_map.py` fails.** It reads `tests/scenario/TEST_MAP.md` through `map_checks.py`, not this
  folder, so it must pass before and after. If it fails, the implementer names the row it pins and stops. The file is
  frozen (card step 4).
- **A scenario test that reads a map changed here.** Only `tests/scenario/test_replay_runs.py` reads
  `docs/project/engine-test-map`, and only `replay.md` (1.2 spec, "Error paths"), which this card does not change.
  `tests/modules/runstore/recordings.py:74` names `outside_proof.md` in a docstring only. The `Source:` line change
  there does not affect it.

## Tests that prove it

No new tests (docs card, `CLAUDE.md` "Docs card: no code, no new tests" per the card). The existing checks, each with
its tier:

| Check | Tier | Why this tier |
|---|---|---|
| `uv run pytest -q tests/architecture/test_map_rows_name_real_tests.py tests/architecture/test_findings_name_their_closing.py` | architecture, in the gates | the meta-tests that keep the map honest: every non-left row names real tests, and every finding ends in its closing |
| `uv run ruff check`, `uv run xarch check --strict` | gates | every card leaves them green (`CLAUDE.md:9-20`). The full `uv run pytest -q -n 4` is run by the run's verify step, not by any step of this card (STEP LIMIT RULE) |
| `uv run pytest -q tests/scenario/test_test_map.py` | scenario, outside the gates | card step 4: must pass, it reads no file this card changes |
| the shell checks below | manual check in the plan | prove sections 1 to 4 |

Shell checks after the edit (run from the repository root):

- `grep -rn 'tests/scenario/[a-z_]*[.]py::' docs/project/engine-test-map` → no output (the 1.2 paragraph names only
  `tests/scenario/`, without a file)
- `grep -rn 'tests/scenario/[a-z_]*\.py' docs/project/engine-test-map | grep -v '^docs/project/engine-test-map/replay.md'`
  → only the helper citations that are out of scope: `test_comments.md` (`masking.py`) and `test_cli.md`
  (`feed_contract.py`)
- `grep -rn 'tests/scenario/recordings' docs/project/engine-test-map` → only `replay.md:3`
- `grep -rn 'replay rows\? `' docs/project/engine-test-map` → no output
- `grep -rn 'test_bootstrap_\|test_interrupted_run\|test_ctrl_c_kills' docs/project/engine-test-map` → no output
- `grep -c '^| `[^|]*` | left |' docs/project/engine-test-map/test_engine.md` → `1`; the same for `test_cli.md` →
  `27`; for `test_orchestrate.md` → `7` (today 0, 25, 5)
- `grep -o 'the scenario tier (milestone M11, owner decision 12-09)' -r docs/project/engine-test-map | wc -l` → more
  than before the edit by the number of R and S phrases written
- `grep -rhoE '`[A-Z]{1,2}` (is )?`tests/scenario' docs/project/engine-test-map` → no output (no alias for a scenario
  file)
- for each changed file: `grep -o '](../engine-deviations.md#' <file> | wc -l` → the same as before

## Out of scope

- **`replay.md`**: done by card 1.2. Its opening paragraph (`replay.md:3-12`, which names `tests/scenario/recordings/`,
  `replay_subject.py`, `replay_expected.py` and `uv run pytest tests/scenario`) was left to card 1.5 by the 1.2 spec.
  But card 1.5's file list excludes the engine test map, so neither card now owns it. This is flagged in the result,
  not done here.
- **Citations of scenario helper files and documents that are not tests**: `test_comments.md:23`
  (`tests/scenario/masking.py`), `test_cli.md:74` (`tests/scenario/feed_contract.py:41`), `test_cli.md:321`
  (`tests/scenario/NOT_RECORDED.md`), `README.md:1696` and `:1706` (`tests/scenario/TEST_MAP.md`). They cite a
  source, not a proof. They become stale when card 1.4 deletes the folder. Flagged with the item above.
- **Notes that name a replay as proof without a test path or the words "replay row"**, for example `test_cli.md:581`
  (a `left` row, "end to end it is the replay's, `one_card_run`") and the README entries that say "the replay of
  `am`" (milestone M09's retirement of the print test, not this tier). Not in the card's grep and not "replay row"
  prose.
- **Card 1.4**: deleting `tests/scenario/`, its CI job, its settings and the wall-clock exemption, and moving the
  stand-in agent.
- **Card 1.5**: `CLAUDE.md`, `docs/project/testing.md`, the audit and the roadmap.
- `docs/project/engine-deviations.md`: unchanged. No anchor is removed or renamed.
- Reopening any finding listed in section 5: the owner's call.
- Any file under `tests/`, `unlit/` or `.github/`.

---

# 1.3 The other test-map rows that name scenario tests become left Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** No map of `docs/project/engine-test-map/` other than `replay.md` names a file of `tests/scenario/` as proof
any more: five table rows become `left`, the other rows and findings drop the scenario name or say that its proof left
with the scenario tier, the moved recording paths are corrected, and the README counts follow.

**Architecture:** Docs only, three tasks: (1) the table rows and `Source:` lines of the map files, (2) the Findings
prose of the map files, (3) `README.md` (its findings prose, its `Source`-like line, its counts). Every edit is an
exact Replace/With pair given below; apply each with the Edit tool (or an equivalent exact string replacement). No file
under `tests/`, `unlit/` or `.github/` changes.

**Tech Stack:** Markdown, `grep`, `sed`, `awk`, `tr`, pytest (only to run the two architecture meta-tests).

**Spec:** `docs/superpowers/specs/1-3-docs-the-other-test-4daf52a6.md` (the text above this plan).

## Global Constraints

- `tests/scenario/` is frozen: never edit, skip or mark a file under it (`CLAUDE.md:34`). `replay.md` is not touched.
- Never loosen the profile, a guard, a gate or an existing test (`CLAUDE.md:38`).
- STEP LIMIT RULE: no step runs the whole suite or a whole test folder. The run's own verify step runs the full gate.
- Verdicts: only `left` is introduced, and only on the five T1 rows (`test_engine.md:112`, `test_cli.md:602`,
  `test_cli.md:1152`, `test_orchestrate.md:446`, `test_orchestrate.md:448`).
- New `left` rows use an empty test cell with one space: `| left |  |`.
- Fixed phrase R (a replay), the facts that must survive any reflow: `left with the scenario tier (milestone M11, owner
  decision 12-09)` and `the recording stays in `tests/recordings`` (plural `the recordings stay in
  `tests/recordings`` where a sentence names several replays).
- Fixed phrase S (a scenario test without a recording): `the scenario test that proved it left with the scenario tier
  (milestone M11, owner decision 12-09)`, reflowed only grammatically, always keeping `the scenario tier (milestone
  M11, owner decision 12-09)`.
- Every `](../engine-deviations.md#` link is kept byte for byte; the count per file is the same before and after.
- Every Findings entry still ends with a closing that `tests/architecture/test_findings_name_their_closing.py` accepts;
  no sentence is added after a closing.
- Prose wraps at about 120 columns (tables are exempt). The Replace/With blocks below are already wrapped.
- Temporary files: none. Every check is a one-line shell command.
- Never use `pkill`/`killall`. Stop a stuck command with `timeout`.

### Clarifications of the spec, decided here

- **Joined-text counts.** The spec's count of `the scenario tier (milestone M11, owner decision 12-09)` is taken over
  each file's text with newlines joined (`tr -s ' \n' ' '`), because wrapped prose may break the phrase over two lines.
  Before this card the joined count over the folder is **53** (all in `replay.md`). This plan writes 6 phrases in
  Task 1, 35 in Task 2 and 18 in Task 3, so the count is **59** after Task 1, **94** after Task 2 and **112** after
  Task 3. The `None, by design (the end-to-end proof left with the scenario tier, milestone M11, owner decision
  12-09)` closings use a comma, not parentheses, and are not counted.
- **Several scenario references in one claim are joined.** Where one finding names several scenario tests for a list
  of claims (`test_bases.md` Findings 2 and 3, `test_integration.md` Findings 2 and 3, `test_orchestrate.md` Finding
  7), the plan writes one plural sentence ("the scenario tests that proved them, which left with the scenario tier
  (milestone M11, owner decision 12-09)") instead of repeating phrase S once per test. Every claim is kept.
- **`test_dispatch.md:228`** (rule T2): besides the scenario name, its note's clause "which waits out a limit the
  recording's run allowed" says what the replay proves, so it is dropped by T2's note rule. The spec's table did not
  spell this out.
- **`README.md` finding 65** names three replay rows (`integrate_clean`, `integrate_conflict_resolved`,
  `integrate_red_suite`), not two as the spec's section 2 says; the phrase names all three.
- **`README.md` finding 66** (`:1334`, "every replay row's `worktree` phase does too") is P1: the same claim is proved
  by the acceptance test before it, so the clause is dropped.
- **`test_orchestrate.md:448`** names a scenario test and the replay `integrate_conflict_resolved`; the spec assigns
  it S, and the plan follows the spec.
- **Mirrors (P4).** `README.md` findings 6, 23, 57 and 70 get the same changed words as `test_stale_base.md` Finding
  1, `test_board.md` Finding 2, `test_cancellation.md` Finding 1 and `steps_seam_stale_base.md` Finding 1.

## Review Focus

1. **A closing the meta-test rejects after a reflow** (a `Closed by card` sentence split by a new `. ` followed by a
   capital, or a sentence after the closing): a reader expects every finding to keep its closing. Every task runs
   `tests/architecture/test_findings_name_their_closing.py` after its edits.
2. **A table row whose cells shift** (a lost or extra `|`): `test_map_rows_name_real_tests.py` zips with
   `strict=False`, so a shifted verdict passes silently. Task 1 Step 4 prints the `|` count of every changed row and
   expects 5.
3. **A T2 row left with a trailing `, ` or an empty cell**: the reader expects the remaining tests to carry the row.
   Task 1 Step 4 greps for a cell ending `` `, `` and for `| reshaped |  |`.
4. **A lost deviation link**: Task 1 Step 1 records the per-file link counts and every task's last check compares them.
5. **README counts that disagree with the maps**: Task 3 Step 1 greps the old numbers (RED) and Step 5 counts the
   `left` rows of the three changed maps again and compares them with the README.

---

### Task 1: The table rows and the `Source:` lines of the map files

**Files:**
- Modify: `docs/project/engine-test-map/steps_seam_stale_base.md:3,31-34`
- Modify: `docs/project/engine-test-map/test_cancellation.md:31`
- Modify: `docs/project/engine-test-map/test_cli_read_only.md:37`
- Modify: `docs/project/engine-test-map/test_dispatch.md:143,228`
- Modify: `docs/project/engine-test-map/test_engine.md:112`
- Modify: `docs/project/engine-test-map/test_cli.md:580,600,602,1104,1152`
- Modify: `docs/project/engine-test-map/test_orchestrate.md:446,448`
- Modify: line 3 of `launcher_seam.md`, `outside_proof.md`, `steps_seam_docs_commit.md`, `steps_seam_integrate.md`,
  `steps_seam_plan_check.md`, `steps_seam_rollup.md`, `steps_seam_verify.md`, `steps_seam_worktree.md` (all in
  `docs/project/engine-test-map/`)
- Test: `tests/architecture/test_map_rows_name_real_tests.py`, `tests/architecture/test_findings_name_their_closing.py`
  (existing, unchanged)

**Interfaces:**
- Consumes: nothing.
- Produces: the five T1 rows `left` (Task 3 counts them: `test_engine.md` 1 `left` row, `test_cli.md` 27,
  `test_orchestrate.md` 7).

All paths below are relative to the repository root; run every command from it.

- [ ] **Step 1: Record the baselines and see the checks fail (RED)**

Run:

```bash
grep -rn 'tests/scenario/[a-z_]*[.]py' docs/project/engine-test-map | grep -v '^docs/project/engine-test-map/replay.md' | wc -l
for f in docs/project/engine-test-map/*.md; do echo "$(basename $f) $(grep -o '](../engine-deviations.md#' $f | wc -l)"; done 
grep -c '^| `[^|]*` | left |' docs/project/engine-test-map/test_engine.md docs/project/engine-test-map/test_cli.md docs/project/engine-test-map/test_orchestrate.md
grep -rn 'tests/scenario/recordings' docs/project/engine-test-map | cut -d: -f1,2
```

Expected: first line `74` (72 lines the spec lists plus `test_comments.md:23` and `test_cli.md:74`, the out-of-scope
helper citations; if the number differs, list the lines with the same grep without `wc -l`, apply the spec's rule to
any line the spec does not list, and say so in the commit body). Write down the link counts printed by the second
command; the ones that matter are `README.md 11`, `launcher_seam.md 1`, `test_bases.md 1`, `test_cancellation.md 1`,
`test_cli.md 15`, `test_comments.md 1`, `test_integration.md 1`, `test_orchestrate.md 3`, `test_runs.md 1`,
`test_stale_base.md 1`, and 0 for every other changed file. Third command: `test_engine.md:0`, `test_cli.md:25`,
`test_orchestrate.md:5`. Fourth: 11 lines, line 3 of nine map files, `replay.md:3` and `README.md:1006`.

- [ ] **Step 2: Edit the table rows**

Each Replace text is one whole table line; each With text is its whole new line.

**T3, `steps_seam_stale_base.md:31-34`** (rows already `left`; only the scenario name leaves the cell). Run:

```bash
sed -i -E 's/, `tests\/scenario\/test_bootstrap_stale_base\.py::[a-z_]+`//' docs/project/engine-test-map/steps_seam_stale_base.md
grep -c 'tests/scenario/test_bootstrap_stale_base.py::' docs/project/engine-test-map/steps_seam_stale_base.md
```

Expected: `0`. (Line 11 names the file without `::` and is Task 2's.) Line 31 then reads, for example:

```text
| `a_stale_checked_out_base_is_fast_forwarded_and_the_worktree_matches` | left | `SB::test_fast_forward_base[a checked-out clean base behind origin is merged ff-only]`, `S::test_ensure[a stale base is fast-forwarded and reported]`, `G::test_what_each_stale_base_command_does_to_a_repository[merge ff-only in a clean checkout moves main and its files to origin]`, `G::test_what_each_stale_base_command_does_to_a_repository[a worktree cut from origin main after the base moved has nothing on top of main]` | real repositories (Finding 1); proved by the tests named |
```

**T2, `test_cancellation.md:31`.** Replace:

```text
| `test_cancelling_mid_agent_phase_kills_the_process_and_leaves_a_resumable_turn:215` | reshaped | `WR::test_a_killed_walk_resumes_at_the_phase_it_died_in`, `H::test_cancelling_a_bridge_call_kills_the_process_its_launch_started`, `tests/scenario/test_interrupted_run.py::test_ctrl_c_kills_the_agent_and_then_releases_the_run` | a walk killed mid-dispatch stands in for the cancel (Finding 1) |
```

With:

```text
| `test_cancelling_mid_agent_phase_kills_the_process_and_leaves_a_resumable_turn:215` | reshaped | `WR::test_a_killed_walk_resumes_at_the_phase_it_died_in`, `H::test_cancelling_a_bridge_call_kills_the_process_its_launch_started` | a walk killed mid-dispatch stands in for the cancel (Finding 1) |
```

**T2, `test_cli_read_only.md:37`** (the note's replay clause is dropped). Replace:

```text
| `test_a_milestone_dry_run_on_an_unknown_repo_creates_nothing:200` | reshaped | `tests/acceptance/test_engine_commands.py::test_a_milestone_dry_run_of_a_repository_never_recorded_creates_nothing`, `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[contract_run]` | `am`'s `fresh` and `populated` folders are rows `no run database` and `a run database holding another repository's run`; the replay's `dry-run-creates-nothing` probe |
```

With:

```text
| `test_a_milestone_dry_run_on_an_unknown_repo_creates_nothing:200` | reshaped | `tests/acceptance/test_engine_commands.py::test_a_milestone_dry_run_of_a_repository_never_recorded_creates_nothing` | `am`'s `fresh` and `populated` folders are rows `no run database` and `a run database holding another repository's run` |
```

**T2, `test_dispatch.md:143`.** Replace:

```text
| `test_the_production_runner_factory_resolves_1800_for_every_phase:1173` | reshaped | `L::test_timeout_for[neither is 1800]`, `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[one_card_run]` | the default; the recording holds each dispatch's timeout, 1800, through the real wiring |
```

With:

```text
| `test_the_production_runner_factory_resolves_1800_for_every_phase:1173` | reshaped | `L::test_timeout_for[neither is 1800]` | the default |
```

**T2, `test_dispatch.md:228`.** Replace:

```text
| `test_the_default_runner_factory_restores_the_runs_recorded_limit_wait:3120` | reshaped | `tests/modules/runs/application/services/test_card_run_service.py::test_the_driver_is_built_once_from_the_recorded_started_run`, `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[wiring_usage_limit_waited]` | the run row reaches the driver; `WorkflowSubtaskWalker` hands its recorded limit wait to the walk, which waits out a limit the recording's run allowed |
```

With:

```text
| `test_the_default_runner_factory_restores_the_runs_recorded_limit_wait:3120` | reshaped | `tests/modules/runs/application/services/test_card_run_service.py::test_the_driver_is_built_once_from_the_recorded_started_run` | the run row reaches the driver; `WorkflowSubtaskWalker` hands its recorded limit wait to the walk |
```

**T1 (R), `test_engine.md:112`.** Replace:

```text
| `test_the_default_clock_stamps_an_aware_utc_time:1451` | reshaped | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[one_card_run]` | no default clock: the walk is always given its `Clock`, and `build_app` gives it the `SystemClock`, whose aware UTC stamps the replay compares (Finding 3) |
```

With:

```text
| `test_the_default_clock_stamps_an_aware_utc_time:1451` | left |  | the replay of `one_card_run` that proved it left with the scenario tier (milestone M11, owner decision 12-09); the recording stays in `tests/recordings`; it was `reshaped`: no default clock: the walk is always given its `Clock`, and `build_app` gives it the `SystemClock` (Finding 3) |
```

**T2 (note only, P2 S), `test_cli.md:580`.** Replace:

```text
| `test_run_card_drives_the_task_workflow_to_done:1378` | reshaped | `KR::test_a_card_run_ends` | row `done`: the run, story and subtask rows end `done` and the payload says so; the walk itself is `WorkflowSubtaskWalker`'s, run end to end by `tests/scenario/test_bootstrap_card_run.py::test_a_card_run_drives_the_subtask_to_done_through_the_real_wiring` |
```

With:

```text
| `test_run_card_drives_the_task_workflow_to_done:1378` | reshaped | `KR::test_a_card_run_ends` | row `done`: the run, story and subtask rows end `done` and the payload says so; the walk itself is `WorkflowSubtaskWalker`'s, run end to end by the scenario test that proved it, which left with the scenario tier (milestone M11, owner decision 12-09) |
```

**T2, `test_cli.md:600`.** Replace:

```text
| `test_the_run_story_and_subtask_rows_land_in_the_machine_db:2092` | reshaped | `KR::test_a_done_run_is_held_recorded_driven_and_released_in_order`, `KR::test_recorded_holds_then_records_started_and_yields_the_token`, `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[one_card_run]` | the rows are read back from the real store; the replay compares them with `am`'s |
```

With:

```text
| `test_the_run_story_and_subtask_rows_land_in_the_machine_db:2092` | reshaped | `KR::test_a_done_run_is_held_recorded_driven_and_released_in_order`, `KR::test_recorded_holds_then_records_started_and_yields_the_token` | the rows are read back from the real store |
```

**T1 (R), `test_cli.md:602`.** Replace:

```text
| `test_the_events_open_with_the_run_story_and_subtask_lines:2147` | reshaped | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[one_card_run]` | the recording's events open `lease_acquired`, `run_upsert`, `story_upsert`, `subtask_upsert`, and the replay compares them |
```

With:

```text
| `test_the_events_open_with_the_run_story_and_subtask_lines:2147` | left |  | the replay of `one_card_run` that proved it left with the scenario tier (milestone M11, owner decision 12-09); the recording stays in `tests/recordings`; it was `reshaped`: the recording's events open `lease_acquired`, `run_upsert`, `story_upsert`, `subtask_upsert` |
```

**T2, `test_cli.md:1104`.** Replace:

```text
| `test_the_production_runner_factory_launches_through_the_recorded_mode:17008` | reshaped | `KR::test_the_driver_is_built_once_from_the_recorded_started_run`, `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[signals_bwrap_foreground]` | the run row reaches the driver; `WorkflowSubtaskWalker`, in `unlit/bootstrap/`, hands its launcher to the harness |
```

With:

```text
| `test_the_production_runner_factory_launches_through_the_recorded_mode:17008` | reshaped | `KR::test_the_driver_is_built_once_from_the_recorded_started_run` | the run row reaches the driver; `WorkflowSubtaskWalker`, in `unlit/bootstrap/`, hands its launcher to the harness |
```

**T1 (R), `test_cli.md:1152`.** Replace:

```text
| `test_default_runner_factory_without_timeouts_keeps_the_default:18104` | reshaped | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[one_card_run]` | the recording holds each dispatch's timeout, 1800, for a run that set none |
```

With:

```text
| `test_default_runner_factory_without_timeouts_keeps_the_default:18104` | left |  | the replay of `one_card_run` that proved it left with the scenario tier (milestone M11, owner decision 12-09); the recording stays in `tests/recordings`; it was `reshaped`: the recording holds each dispatch's timeout, 1800, for a run that set none |
```

**T1 (S), `test_orchestrate.md:446`** ("its lanes drive every subtask" is the scenario's claim and is dropped).
Replace:

```text
| `test_no_driver_resolves_to_cli_drive_subtask_async_at_call_time:1676` | reshaped | `tests/scenario/test_bootstrap_milestone_run.py::test_a_milestone_run_resolves_a_merged_base_and_an_integration_conflict_through_the_real_wiring` | the drivers are `_runs`' `SuperviseFactory`, built from the run's walker, never read at call time; its lanes drive every subtask (Finding 43) |
```

With:

```text
| `test_no_driver_resolves_to_cli_drive_subtask_async_at_call_time:1676` | left |  | the scenario test that proved it left with the scenario tier (milestone M11, owner decision 12-09); it was `reshaped`: the drivers are `_runs`' `SuperviseFactory`, built from the run's walker, never read at call time (Finding 43) |
```

**T1 (S), `test_orchestrate.md:448`.** Replace:

```text
| `test_no_runner_factory_gives_integrate_cli_default_runner_factory_at_call_time:1703` | reshaped | `tests/scenario/test_bootstrap_milestone_run.py::test_a_milestone_run_resolves_a_merged_base_and_an_integration_conflict_through_the_real_wiring`, `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[integrate_conflict_resolved]` | Integrate's walker is `_runs`' `IntegrationFactory`, built from the run's walker (Finding 43) |
```

With:

```text
| `test_no_runner_factory_gives_integrate_cli_default_runner_factory_at_call_time:1703` | left |  | the scenario test that proved it left with the scenario tier (milestone M11, owner decision 12-09); it was `reshaped`: Integrate's walker is `_runs`' `IntegrationFactory`, built from the run's walker (Finding 43) |
```

- [ ] **Step 3: Correct the recording paths of the `Source:` lines**

Run:

```bash
cd docs/project/engine-test-map && sed -i '3s#tests/scenario/recordings/#tests/recordings/#' launcher_seam.md outside_proof.md steps_seam_docs_commit.md steps_seam_integrate.md steps_seam_plan_check.md steps_seam_rollup.md steps_seam_stale_base.md steps_seam_verify.md steps_seam_worktree.md && cd - >/dev/null
grep -rn 'tests/scenario/recordings' docs/project/engine-test-map | cut -d: -f1,2
```

Expected: only `docs/project/engine-test-map/replay.md:3` and `docs/project/engine-test-map/README.md:1006` (Task 3
changes the README line). `outside_proof.md:3` now reads ``... the recordings of milestone 0, `tests/recordings/*.json`
(not `seams/`); design §7``; the eight seam maps now name `tests/recordings/seams/launcher.json` or
`tests/recordings/seams/steps.json`, which exist since card 1.1 (`ls tests/recordings/seams` prints `launcher.json`
and `steps.json`).

- [ ] **Step 4: Run the checks (GREEN)**

Run:

```bash
grep -n 'tests/scenario/[a-z_]*[.]py' docs/project/engine-test-map/*.md | grep '^[^:]*:[0-9]*:|' | grep -v '/replay.md:'
grep -c '^| `[^|]*` | left |' docs/project/engine-test-map/test_engine.md docs/project/engine-test-map/test_cli.md docs/project/engine-test-map/test_orchestrate.md
for spec in steps_seam_stale_base.md:31 steps_seam_stale_base.md:32 steps_seam_stale_base.md:33 steps_seam_stale_base.md:34 test_cancellation.md:31 test_cli_read_only.md:37 test_dispatch.md:143 test_dispatch.md:228 test_engine.md:112 test_cli.md:580 test_cli.md:600 test_cli.md:602 test_cli.md:1104 test_cli.md:1152 test_orchestrate.md:446 test_orchestrate.md:448; do f=${spec%%:*}; l=${spec##*:}; echo "$spec $(sed -n "${l}p" docs/project/engine-test-map/$f | tr -cd '|' | wc -c)"; done
grep -n '`, |\|| reshaped |  |\|| reshaped | |' docs/project/engine-test-map/*.md | grep -v '/replay.md:'
for f in docs/project/engine-test-map/*.md; do tr -s ' \n' ' ' < $f; echo; done | grep -o 'the scenario tier (milestone M11, owner decision 12-09)' | wc -l
for f in docs/project/engine-test-map/*.md; do echo "$(basename $f) $(grep -o '](../engine-deviations.md#' $f | wc -l)"; done
timeout 600 uv run pytest -q tests/architecture/test_map_rows_name_real_tests.py tests/architecture/test_findings_name_their_closing.py
```

Expected, in order: no output (no table row names a scenario file); `test_engine.md:1`, `test_cli.md:27`,
`test_orchestrate.md:7`; every changed row prints `5`; no output; `59`; the same link counts as Step 1; pytest ends
`passed` with no failure.

- [ ] **Step 5: Run the frozen test-map scenario test (outside the gates)**

Run: `timeout 600 uv run pytest -q tests/scenario/test_test_map.py`
Expected: passes (it reads `tests/scenario/TEST_MAP.md`, not this folder). If it fails, name the row it pins in the
report and stop; never edit the file.

- [ ] **Step 6: Commit**

```bash
git add docs/project/engine-test-map
git commit -m "docs: the test-map rows that name scenario tests drop them or become left

Five rows that named only scenario tests become left, each note naming
the replay or scenario test that left with the scenario tier, the former
verdict and the former note: test_engine.md:112, test_cli.md:602 and
:1152 (replays of one_card_run), test_orchestrate.md:446 and :448. Rows
that also named another test keep their verdict and drop the scenario
name: test_cancellation.md:31, test_cli_read_only.md:37,
test_dispatch.md:143 and :228, test_cli.md:580 (note only), :600 and
:1104; steps_seam_stale_base.md:31-34 were left already. The Source lines
of nine maps name tests/recordings, where card 1.1 moved the recordings.

Plan-Hash: <hash>"
```

Use the `Plan-Hash` value the workflow gives you in place of `<hash>`.

### Task 2: The Findings prose of the map files

**Files:**
- Modify: `docs/project/engine-test-map/steps_seam_stale_base.md:9-12` (Finding 1)
- Modify: `docs/project/engine-test-map/test_bases.md:15-43` (Findings 1-3)
- Modify: `docs/project/engine-test-map/test_base_branch.md:20-25` (Finding 3)
- Modify: `docs/project/engine-test-map/test_cancellation.md:11-12` (Finding 1)
- Modify: `docs/project/engine-test-map/test_comments.md:17-19,27-29` (Findings 1, 4)
- Modify: `docs/project/engine-test-map/test_integration.md:15-41` (Findings 1-3)
- Modify: `docs/project/engine-test-map/test_runs.md:46-48` (Finding 5)
- Modify: `docs/project/engine-test-map/test_stale_base.md:7-11,22-27` (Findings 1, 4)
- Modify: `docs/project/engine-test-map/test_board.md:25-26` (Finding 2)
- Modify: `docs/project/engine-test-map/test_cli.md:109-132,151-157,166-168,195-197,205-206,224-225,272-275,301-307,317-318`
  (Findings 32, 33, 35, 40, 41, 45, 46, 50, 61, 68, 70)
- Modify: `docs/project/engine-test-map/test_orchestrate.md:92-97,129-132,146-148,207-209,232-233,239-241,272-275,301-304`
  (Findings 7, 12, 16, 31, 35, 37, 43, 48)
- Test: `tests/architecture/test_findings_name_their_closing.py`, `tests/architecture/test_map_rows_name_real_tests.py`
  (existing, unchanged)

**Interfaces:**
- Consumes: Task 1's edits (the folder's joined phrase count is 59 when this task starts).
- Produces: the map entries that `README.md` findings 6, 23, 57 and 70 mirror (Task 3 copies their changed words):
  `test_stale_base.md` Finding 1, `test_board.md` Finding 2, `test_cancellation.md` Finding 1,
  `steps_seam_stale_base.md` Finding 1.

Every Replace block below is the exact current text (including its leading spaces) and occurs exactly once in its file,
except the one marked "all 3 occurrences".

- [ ] **Step 1: See the check fail (RED)**

Run:

```bash
grep -rn 'tests/scenario/[a-z_]*[.]py\|test_bootstrap_\|test_interrupted_run\|replay rows\? `' docs/project/engine-test-map | grep -v '^docs/project/engine-test-map/replay.md\|^docs/project/engine-test-map/README.md' | cut -d: -f1,2
```

Expected: 49 lines in the eleven files listed above, plus `test_comments.md:23` and `test_cli.md:74` (the
out-of-scope helper citations `masking.py` and `feed_contract.py`, which stay).

- [ ] **Step 2: Edit `steps_seam_stale_base.md`, `test_bases.md`, `test_base_branch.md`, `test_cancellation.md`**

**`steps_seam_stale_base.md` Finding 1** (P2 S; the closing stays). Replace:

```text
   records their final state, not the git calls, so the step cannot be replayed over `FakeGitPort`. The four `ensure`
   cases that fast-forward are driven over real repositories by `tests/scenario/test_bootstrap_stale_base.py`
   ([test_stale_base.md, Finding 1](test_stale_base.md#findings)); `without_the_flag_the_base_never_moves` and the four
```

With:

```text
   records their final state, not the git calls, so the step cannot be replayed over `FakeGitPort`. The four `ensure`
   cases that fast-forward were driven over real repositories by the scenario test that proved them, which left with
   the scenario tier (milestone M11, owner decision 12-09)
   ([test_stale_base.md, Finding 1](test_stale_base.md#findings)); `without_the_flag_the_base_never_moves` and the four
```

**`test_bases.md` Finding 1** (P2 S, P3 card closing). Replace:

```text
   `runstore`'s contract has `RecordStory`. Closed by card `67fd98f3`:
   `tests/scenario/test_bootstrap_milestone_run.py::test_a_milestone_run_resolves_a_merged_base_and_an_integration_conflict_through_the_real_wiring`
   builds a merged base, resolver included, through them.
```

With:

```text
   `runstore`'s contract has `RecordStory`. Closed by card `67fd98f3`: a merged base, resolver included, was built
   through them by the scenario test that proved it, which left with the scenario tier (milestone M11, owner decision
   12-09).
```

**`test_bases.md` Finding 2** (P2: R for `resume_killed_milestone`, S for the three scenario tests; the sha closing
stays). Replace:

```text
   `test_git_cli_integrate.py::test_what_each_integrate_command_does_to_a_repository`. End to end,
   `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[resume_killed_milestone]` builds a clean
   merged base and
   `tests/scenario/test_bootstrap_milestone_run.py::test_a_milestone_run_resolves_a_merged_base_and_an_integration_conflict_through_the_real_wiring`
   a conflicting one that the resolver finishes. A conflict left in progress and then continued by a resumed resolver
   is
   `tests/scenario/test_bootstrap_resolver_paths.py::test_a_base_whose_resolver_does_not_finish_is_left_mid_merge_and_a_resume_continues_it`;
   a relaunch that re-merges nothing after a person finished the merge, and adds back the removed worktree, is
   `tests/scenario/test_bootstrap_resolver_paths.py::test_a_relaunch_keeps_the_base_a_person_merged_and_adds_back_its_removed_worktree`.
```

With:

```text
   `test_git_cli_integrate.py::test_what_each_integrate_command_does_to_a_repository`. End to end, the replay of
   `resume_killed_milestone`, which left with the scenario tier (milestone M11, owner decision 12-09), built a clean
   merged base; the recording stays in `tests/recordings`. A conflicting one that the resolver finishes, a conflict
   left in progress and then continued by a resumed resolver, and a relaunch that re-merges nothing after a person
   finished the merge and adds back the removed worktree were driven by the scenario tests that proved them, which
   left with the scenario tier (milestone M11, owner decision 12-09).
```

**`test_bases.md` Finding 3** (P2 S; P3 replaces "(the paths are driven end to end)"). Replace:

```text
3. That the resolver's story, subtask and phases land in a real store in the order story, subtask, phase, with a `done`
   checkpoint, is proved by
   `tests/scenario/test_bootstrap_milestone_run.py::test_a_milestone_run_resolves_a_merged_base_and_an_integration_conflict_through_the_real_wiring`.
   An `escalated` resolver checkpoint is proved by
   `tests/scenario/test_bootstrap_resolver_paths.py::test_a_base_whose_resolver_does_not_finish_is_left_mid_merge_and_a_resume_continues_it`,
   a `parked` one, resumed at `verify`, by
   `tests/scenario/test_bootstrap_resolver_paths.py::test_a_resolver_paused_after_its_merge_is_parked_and_a_resume_continues_at_verify`,
   and two bases in one run leaving one `bases` story by
   `tests/scenario/test_bootstrap_resolver_paths.py::test_two_merged_bases_of_one_run_share_one_bases_story_and_the_run_replays_from_its_events`.
   None, by design (the paths are driven end to end).
```

With:

```text
3. That the resolver's story, subtask and phases land in a real store in the order story, subtask, phase, with a `done`
   checkpoint, an `escalated` resolver checkpoint, a `parked` one resumed at `verify`, and two bases in one run leaving
   one `bases` story were proved by the scenario tests that proved them, which left with the scenario tier (milestone
   M11, owner decision 12-09). None, by design (the end-to-end proof left with the scenario tier, milestone M11, owner
   decision 12-09).
```

**`test_base_branch.md` Finding 3** (P2 S, P3 card closing). Replace:

```text
   `::test_the_short_symbolic_ref_lookups_of_a_base_branch` and its `for-each-ref` rows, and a card run with no
   `--base-branch` derives one through the real wiring. Closed by card `67fd98f3`:
   `tests/scenario/test_bootstrap_card_run.py::test_a_card_run_drives_the_subtask_to_done_through_the_real_wiring`.
```

With:

```text
   `::test_the_short_symbolic_ref_lookups_of_a_base_branch` and its `for-each-ref` rows, and a card run with no
   `--base-branch` derived one through the real wiring. Closed by card `67fd98f3`: the scenario test that proved it
   left with the scenario tier (milestone M11, owner decision 12-09).
```

**`test_cancellation.md` Finding 1** (P2 S; the deviation closing stays). Replace:

```text
   and the resumable turn are proved apart: through the real composition, Ctrl-C on a card run and on a story run kills
   the agent's process before the run's lease is released (`tests/scenario/test_interrupted_run.py::test_ctrl_c_kills_the_agent_and_then_releases_the_run`); a killed walk's resumable turn is proved by `WR`.
```

With:

```text
   and the resumable turn are proved apart: through the real composition, the scenario test that proved it, which left
   with the scenario tier (milestone M11, owner decision 12-09), showed Ctrl-C on a card run and on a story run killing
   the agent's process before the run's lease was released; a killed walk's resumable turn is proved by `WR`.
```

- [ ] **Step 3: Edit `test_comments.md`, `test_integration.md`, `test_runs.md`, `test_stale_base.md`, `test_board.md`**

**`test_comments.md` Finding 1** (P1: `test_card_run_service.py::test_a_card_run_ends` carries the claim). Replace:

```text
   `tests/modules/runs/application/services/test_card_run_service.py::test_a_card_run_ends` row `done` passes the
   drive's results, and `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[one_card_run]`
   compares the done comment's spec, plan and `Plan-Hash` lines, which come from them.
```

With:

```text
   `tests/modules/runs/application/services/test_card_run_service.py::test_a_card_run_ends` row `done` passes the
   drive's results.
```

**`test_comments.md` Finding 4** (P2 S, P3 card closing; the `F::` clause stays). Replace:

```text
   Finding 4](test_runs.md#findings); its tests lie in no tier). Closed by card `67fd98f3`:
   `tests/scenario/test_bootstrap_milestone_run.py::test_a_milestone_run_resolves_a_merged_base_and_an_integration_conflict_through_the_real_wiring`
   posts a run's comments through both; a flush writes each comment under `RunsBoard.write_lock`
```

With:

```text
   Finding 4](test_runs.md#findings); its tests lie in no tier). Closed by card `67fd98f3`: a run's comments were
   posted through both by the scenario test that proved it, which left with the scenario tier (milestone M11, owner
   decision 12-09); a flush writes each comment under `RunsBoard.write_lock`
```

**`test_integration.md` Finding 1** (P2 S, P3 card closing). Replace:

```text
   ([test_bases.md](test_bases.md#findings) Finding 1). Closed by card `67fd98f3`:
   `tests/scenario/test_bootstrap_milestone_run.py::test_a_milestone_run_resolves_a_merged_base_and_an_integration_conflict_through_the_real_wiring`
   integrates a milestone, resolver included, through them.
```

With:

```text
   ([test_bases.md](test_bases.md#findings) Finding 1). Closed by card `67fd98f3`: a milestone, resolver included,
   was integrated through them by the scenario test that proved it, which left with the scenario tier (milestone
   M11, owner decision 12-09).
```

**`test_integration.md` Finding 2** (P2: R, R, S; P3 replaces "(the paths are driven end to end)"). Replace:

```text
   `test_git_cli_integrate.py::test_what_each_integrate_command_does_to_a_repository`. End to
   end, `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[integrate_clean]` compares the
   integration branch's merges and the untouched base,
   `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[integrate_red_suite]` the suite run in
   the integration worktree, and
   `tests/scenario/test_bootstrap_resolver_paths.py::test_an_unfinished_integration_merge_is_left_for_a_person_whose_commit_a_relaunch_keeps`
   the `MERGE_HEAD` a resolver that does not finish leaves and the person's commit a relaunch keeps. None, by design
   (the paths are driven end to end).
```

With:

```text
   `test_git_cli_integrate.py::test_what_each_integrate_command_does_to_a_repository`. End to end, the replays of
   `integrate_clean` (the integration branch's merges and the untouched base) and `integrate_red_suite` (the suite run
   in the integration worktree), which left with the scenario tier (milestone M11, owner decision 12-09), compared
   them with their recordings; the recordings stay in `tests/recordings`. The `MERGE_HEAD` a resolver that does not
   finish leaves and the person's commit a relaunch keeps were driven by the scenario test that proved them, which
   left with the scenario tier (milestone M11, owner decision 12-09). None, by design (the end-to-end proof left with
   the scenario tier, milestone M11, owner decision 12-09).
```

**`test_integration.md` Finding 3** (P2: S and R, then S; P3 replaces "(the comparison replays the run from its
events)"). Replace:

```text
3. That the Integrate story, its subtasks and the resolver's phases land in a real store, with a `done` checkpoint, is
   proved by
   `tests/scenario/test_bootstrap_milestone_run.py::test_a_milestone_run_resolves_a_merged_base_and_an_integration_conflict_through_the_real_wiring`
   and `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[integrate_conflict_resolved]`. That a
   run holding them rebuilds from its events (`am` checked `rebuild_from_events`) is proved by `unlit status`'s
   comparison of the events with the stored run, clean for a finished and for an escalated resolver:
   `tests/scenario/test_bootstrap_resolver_paths.py::test_two_merged_bases_of_one_run_share_one_bases_story_and_the_run_replays_from_its_events`
   and
   `tests/scenario/test_bootstrap_resolver_paths.py::test_an_unfinished_integration_merge_is_left_for_a_person_whose_commit_a_relaunch_keeps`.
   None, by design (the comparison replays the run from its events).
```

With:

```text
3. That the Integrate story, its subtasks and the resolver's phases land in a real store, with a `done` checkpoint, was
   proved by a scenario test and the replay of `integrate_conflict_resolved`, which left with the scenario tier
   (milestone M11, owner decision 12-09); the recording stays in `tests/recordings`. That a run holding them rebuilds
   from its events (`am` checked `rebuild_from_events`) was proved by `unlit status`'s comparison of the events with
   the stored run, clean for a finished and for an escalated resolver, in the scenario tests that proved it, which
   left with the scenario tier (milestone M11, owner decision 12-09). None, by design (the end-to-end proof left with
   the scenario tier, milestone M11, owner decision 12-09).
```

**`test_runs.md` Finding 5** (P2 S, in the card closing). Replace:

```text
   `AgentSettings`, in `unlit/bootstrap/` (its tests lie in no tier), run through the real wiring by
   `tests/scenario/test_bootstrap_card_run.py::test_a_card_run_drives_the_subtask_to_done_through_the_real_wiring`.
```

With:

```text
   `AgentSettings`, in `unlit/bootstrap/` (its tests lie in no tier), run through the real wiring by the scenario test
   that proved it, which left with the scenario tier (milestone M11, owner decision 12-09).
```

**`test_stale_base.md` Finding 1** (P2 S, plural; the closing stays). Replace:

```text
   its origin now fast-forward a checked-out base and one checked out nowhere, and leave a base with local-only commits
   (checked out or not) and a dirty checkout alone, through the built app
   (`tests/scenario/test_bootstrap_stale_base.py::test_a_stale_checked_out_base_is_fast_forwarded_and_the_card_is_cut_from_it`
   and its four neighbours). None, by design (the git tier still proves each command and the services their order).
```

With:

```text
   its origin fast-forwarded a checked-out base and one checked out nowhere, and left a base with local-only commits
   (checked out or not) and a dirty checkout alone, through the built app (the scenario tests that proved it, which
   left with the scenario tier (milestone M11, owner decision 12-09)). None, by design (the git tier still proves each
   command and the services their order).
```

**`test_stale_base.md` Finding 4** (P2 S; the deviation link stays the sentence's end). Replace:

```text
   (`WorktreeService.cut_ref`) for the cut, the briefs and the docs commit, proved end to end by
   `tests/scenario/test_bootstrap_stale_base_review.py`; see
```

With:

```text
   (`WorktreeService.cut_ref`) for the cut, the briefs and the docs commit, proved end to end by a scenario test,
   which left with the scenario tier (milestone M11, owner decision 12-09); see
```

**`test_board.md` Finding 2** (P2 R, P3 card closing; `README.md` finding 23 mirrors it). Replace:

```text
   (`A`). Closed by card `77cfa7d5`: the replay row `one_card_run` (deviation) rolls the subtask's `done` up to its story
   and milestone on the real board.
```

With:

```text
   (`A`). Closed by card `77cfa7d5`: the replay of `one_card_run`, which left with the scenario tier (milestone M11,
   owner decision 12-09), rolled the subtask's `done` up to its story and milestone on the real board; the recording
   stays in `tests/recordings`.
```

- [ ] **Step 4: Edit `test_cli.md`**

**`test_cli.md` Findings 32, 33 and 35** (P2 S; all 3 occurrences, each the end of a card closing). Replace all 3
occurrences (Edit with `replace_all: true`; the text is two lines, 4-space indent on the second):

```text
run through the real wiring by
    `tests/scenario/test_bootstrap_card_run.py::test_a_card_run_drives_the_subtask_to_done_through_the_real_wiring`.
```

With:

```text
run through the real wiring by
    the scenario test that proved it, which left with the scenario tier (milestone M11, owner decision 12-09).
```

Then `grep -c 'run through the real wiring by$' docs/project/engine-test-map/test_cli.md` prints `3` and the next line
of each is the new one.

**`test_cli.md` Finding 40** (P1 for the acceptance list, P2 S for the recorded and applied request). Replace:

```text
    `tests/modules/runstore/application/test_request_control.py` proves the use case,
    `tests/acceptance/test_engine_commands.py::test_a_pause_of_a_run_nobody_holds_is_refused_as_the_store_says` the
    refusal envelope, and
    `tests/scenario/test_bootstrap_card_run.py::test_a_cancelled_run_launches_nothing_after_the_cancel` a recorded and
    applied request, through `RunstoreRunRecords` (in `unlit/bootstrap/` (its tests lie in no tier), run through the
    real wiring by those tests).
```

With:

```text
    `tests/modules/runstore/application/test_request_control.py` proves the use case and
    `tests/acceptance/test_engine_commands.py::test_a_pause_of_a_run_nobody_holds_is_refused_as_the_store_says` the
    refusal envelope, through `RunstoreRunRecords` (in `unlit/bootstrap/` (its tests lie in no tier), run through the
    real wiring by those tests); the scenario test that drove a recorded and applied request left with the scenario
    tier (milestone M11, owner decision 12-09).
```

**`test_cli.md` Finding 41** (P2 S). Replace:

```text
    wiring; the recorded-request case is
    `tests/scenario/test_bootstrap_card_run.py::test_a_cancelled_run_launches_nothing_after_the_cancel`.
```

With:

```text
    wiring; the recorded-request case was proved by the scenario test that left with the scenario tier (milestone
    M11, owner decision 12-09).
```

**`test_cli.md` Finding 45** (P2 R). Replace:

```text
    `::test_a_reset_of_a_live_run_is_refused` drive `reset` through the real wiring; the done, reset and
    already-canceled rows are the replay's,
    `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[contract_reset]`.
```

With:

```text
    `::test_a_reset_of_a_live_run_is_refused` drive `reset` through the real wiring; the done, reset and
    already-canceled rows were proved by the replay of `contract_reset`, which left with the scenario tier (milestone
    M11, owner decision 12-09); the recording stays in `tests/recordings`.
```

**`test_cli.md` Finding 46** (P2 R). Replace:

```text
    the exact events a reset leaves are compared with the recording by
    `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[contract_reset]`.
```

With:

```text
    the exact events a reset leaves were compared with the recording by the replay of `contract_reset`, which left
    with the scenario tier (milestone M11, owner decision 12-09); the recording stays in `tests/recordings`.
```

**`test_cli.md` Finding 50** (P2 R). Replace:

```text
    a resume are compared with the recording by
    `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[resume_killed_milestone]`.
```

With:

```text
    a resume were compared with the recording by the replay of `resume_killed_milestone`, which left with the
    scenario tier (milestone M11, owner decision 12-09); the recording stays in `tests/recordings`.
```

**`test_cli.md` Finding 61** (P2 S, inside the card closing). Replace:

```text
    cycle, and `RunsController` is built with it by `_runs`
    (`tests/scenario/test_bootstrap_card_run.py::test_a_card_run_drives_the_subtask_to_done_through_the_real_wiring`
    resolves the launcher through it).
```

With:

```text
    cycle, and `RunsController` is built with it by `_runs` (the scenario test that resolved the launcher through it
    left with the scenario tier (milestone M11, owner decision 12-09)).
```

**`test_cli.md` Finding 68** (P1: the acceptance tests stay). Replace:

```text
    (`tests/acceptance/test_composition.py::test_the_app_holds_the_workflow_and_runs_controllers_and_registers_the_engine_commands`),
    `tests/acceptance/test_engine_commands.py::test_a_dry_run_of_a_story_previews_it_and_writes_no_run` and
    `::test_a_run_in_a_folder_that_is_no_repository_is_refused` drive it through the real wiring, and
    `tests/scenario/test_bootstrap_card_run.py::test_a_card_run_drives_the_subtask_to_done_through_the_real_wiring`
    runs a whole card.
```

With:

```text
    (`tests/acceptance/test_composition.py::test_the_app_holds_the_workflow_and_runs_controllers_and_registers_the_engine_commands`),
    and `tests/acceptance/test_engine_commands.py::test_a_dry_run_of_a_story_previews_it_and_writes_no_run` and
    `::test_a_run_in_a_folder_that_is_no_repository_is_refused` drive it through the real wiring.
```

(The first line of the Replace text also occurs in Finding 41 and Finding 51, so the whole five-line block is the
unique match; never replace that first line alone.)

**`test_cli.md` Finding 70** (P2 R; the closing `Closed by card \`67fd98f3\`.` stays). Replace:

```text
    prove the store raises the lost lease and refuses a busy write. The busy store is driven end to end by the replay
    (`tests/scenario/test_replay_runs.py::test_a_scenario_whose_form_is_left_still_passes_its_checks[store_busy_exit_3]`).
```

With:

```text
    prove the store raises the lost lease and refuses a busy write. The busy store was driven end to end by the replay
    of `store_busy_exit_3`, which left with the scenario tier (milestone M11, owner decision 12-09); the recording
    stays in `tests/recordings`.
```

- [ ] **Step 5: Edit `test_orchestrate.md`**

**`test_orchestrate.md` Finding 7** (P2: R, S, S, in the card closing). Replace:

```text
   are in `unlit/bootstrap/` (its tests lie in no tier), and through the real wiring a resume reads the run in
   `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[resume_killed_milestone]`, a milestone
   run refreshes git in
   `tests/scenario/test_bootstrap_milestone_run.py::test_a_milestone_run_resolves_a_merged_base_and_an_integration_conflict_through_the_real_wiring`,
   and a relaunch sets a stale story's card status in
   `tests/scenario/test_bootstrap_milestone_run.py::test_a_relaunch_rolls_a_stale_story_up_through_the_real_wiring`.
```

With:

```text
   are in `unlit/bootstrap/` (its tests lie in no tier), and through the real wiring a resume read the run in the
   replay of `resume_killed_milestone` (the recording stays in `tests/recordings`), and a milestone run refreshed git
   and a relaunch set a stale story's card status in the scenario tests that proved them; each left with the scenario
   tier (milestone M11, owner decision 12-09).
```

**`test_orchestrate.md` Finding 12** (P2 R, in the card closing). Replace:

```text
    (`tests/modules/runs/domain/test_resume.py::test_a_checkpoint_names_no_saved_time_and_no_floor_unless_given`), and
    `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[milestone_card_killed_in_plan]`
    resumes a recorded checkpoint through the walker.
```

With:

```text
    (`tests/modules/runs/domain/test_resume.py::test_a_checkpoint_names_no_saved_time_and_no_floor_unless_given`), and
    the replay of `milestone_card_killed_in_plan`, which left with the scenario tier (milestone M11, owner decision
    12-09), resumed a recorded checkpoint through the walker; the recording stays in `tests/recordings`.
```

**`test_orchestrate.md` Finding 16** (P2 S, in the card closing). Replace:

```text
    tier); a milestone run reads both through it in
    `tests/scenario/test_bootstrap_milestone_run.py::test_a_milestone_run_resolves_a_merged_base_and_an_integration_conflict_through_the_real_wiring`.
```

With:

```text
    tier); a milestone run read both through it in the scenario test that proved it, which left with the scenario
    tier (milestone M11, owner decision 12-09).
```

**`test_orchestrate.md` Finding 31** (P2 S, in the card closing). Replace:

```text
    tier), and that walker resolves a merged base's conflict through the real wiring in
    `tests/scenario/test_bootstrap_milestone_run.py::test_a_milestone_run_resolves_a_merged_base_and_an_integration_conflict_through_the_real_wiring`.
```

With:

```text
    tier), and that walker resolved a merged base's conflict through the real wiring in the scenario test that proved
    it, which left with the scenario tier (milestone M11, owner decision 12-09).
```

**`test_orchestrate.md` Finding 35** (P2 S, in the card closing; one occurrence in this file). Replace:

```text
    `unlit/bootstrap/` (its tests lie in no tier), run through the real wiring by
    `tests/scenario/test_bootstrap_card_run.py::test_a_card_run_drives_the_subtask_to_done_through_the_real_wiring`.
```

With:

```text
    `unlit/bootstrap/` (its tests lie in no tier), run through the real wiring by
    the scenario test that proved it, which left with the scenario tier (milestone M11, owner decision 12-09).
```

**`test_orchestrate.md` Finding 37** (P2 R, P3 card closing). Replace:

```text
37. A real agent finishing its phase and parking before the next on a pause (`t:5724`) is the walk's, and is proved end
    to end only by the replay. Closed by card `4bde458b`:
    `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[live_pause_resume]`.
```

With:

```text
37. A real agent finishing its phase and parking before the next on a pause (`t:5724`) is the walk's, and was proved end
    to end only by the replay. Closed by card `4bde458b`: the replay of `live_pause_resume` that proved it left with
    the scenario tier (milestone M11, owner decision 12-09); the recording stays in `tests/recordings`.
```

**`test_orchestrate.md` Finding 43** (P2 S, then R in the parenthesis; in the card closing). Replace:

```text
    tier), and a milestone run posts its comments and resolves an Integrate conflict through them in
    `tests/scenario/test_bootstrap_milestone_run.py::test_a_milestone_run_resolves_a_merged_base_and_an_integration_conflict_through_the_real_wiring`
    (also `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[integrate_conflict_resolved]`).
```

With:

```text
    tier), and a milestone run posted its comments and resolved an Integrate conflict through them in the scenario
    test that proved it (also the replay of `integrate_conflict_resolved`, whose recording stays in
    `tests/recordings`), which left with the scenario tier (milestone M11, owner decision 12-09).
```

**`test_orchestrate.md` Finding 48** (P2 R for both, P3 card closing). Replace:

```text
    `story_detached_*`, `detached_board*`). Closed by card `4b324ec4`:
    `tests/scenario/test_replay_runs.py::test_a_scenario_whose_form_is_left_still_passes_its_checks[detached_milestone]`
    (the files' modes, the lease's pid and the report) and
    `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[story_detached_pause_resume]`.
```

With:

```text
    `story_detached_*`, `detached_board*`). Closed by card `4b324ec4`: the replays of `detached_milestone` (the files'
    modes, the lease's pid and the report) and `story_detached_pause_resume` that proved it left with the scenario
    tier (milestone M11, owner decision 12-09); the recordings stay in `tests/recordings`.
```

- [ ] **Step 6: Run the checks (GREEN)**

Run:

```bash
grep -rn 'tests/scenario/[a-z_]*[.]py::' docs/project/engine-test-map | grep -v '^docs/project/engine-test-map/replay.md\|^docs/project/engine-test-map/README.md'
grep -rn 'tests/scenario/[a-z_]*\.py' docs/project/engine-test-map | grep -v '^docs/project/engine-test-map/replay.md\|^docs/project/engine-test-map/README.md' | cut -d: -f1,2
grep -rn 'test_bootstrap_\|test_interrupted_run\|test_ctrl_c_kills\|replay rows\? `' docs/project/engine-test-map | grep -v '^docs/project/engine-test-map/README.md' | cut -d: -f1,2
for f in docs/project/engine-test-map/*.md; do tr -s ' \n' ' ' < $f; echo; done | grep -o 'the scenario tier (milestone M11, owner decision 12-09)' | wc -l
for f in docs/project/engine-test-map/*.md; do echo "$(basename $f) $(grep -o '](../engine-deviations.md#' $f | wc -l)"; done
timeout 600 uv run pytest -q tests/architecture/test_map_rows_name_real_tests.py tests/architecture/test_findings_name_their_closing.py
```

Expected, in order: no output; `test_comments.md:22` (the `masking.py` line, one line up since Finding 1 shrank)
and `test_cli.md:74` only; no output; `94`; the same link
counts as Task 1 Step 1; pytest ends `passed` with no failure. If `test_every_finding_names_what_closes_it` names a
line, the entry starting there lost its closing: fix the wording against the With text above, never the test.

- [ ] **Step 7: Commit**

```bash
git add docs/project/engine-test-map
git commit -m "docs: the map findings no longer name scenario tests as proof

Each Findings entry that named a file of tests/scenario/ drops the name
where another test carries the claim, and otherwise says that the scenario
test, or the replay whose recording stays in tests/recordings, that proved
it left with the scenario tier (milestone M11, owner decision 12-09). Every
closing keeps its kind; 'the paths are driven end to end' and 'the
comparison replays the run from its events' become 'the end-to-end proof
left with the scenario tier'.

These findings now rest on proof that leaves with the tier, for the owner
to reopen if wanted: test_bases.md 1-3, test_integration.md 1-3,
test_base_branch.md 3, test_cancellation.md 1, test_comments.md 4,
test_runs.md 5, test_stale_base.md 1 and 4, steps_seam_stale_base.md 1,
test_cli.md 32, 33, 35, 40, 41, 45, 46, 50, 61 and the busy-store claim of
70, test_orchestrate.md 7, 12, 16, 31, 35, 37, 43 and 48, test_board.md 2.

Plan-Hash: <hash>"
```

Use the `Plan-Hash` value the workflow gives you in place of `<hash>`.

### Task 3: `README.md`: findings prose, the recording path and the counts

**Files:**
- Modify: `docs/project/engine-test-map/README.md` (lines 228-230, 763-765, 840-842, 991, 997, 1004-1006, 1017-1020,
  1066-1070, 1083-1087, 1096, 1110-1112, 1139-1140, 1155-1156, 1183-1184, 1233-1235, 1256-1263, 1283-1286,
  1312-1314, 1319-1320, 1325-1326, 1333-1335, 1343-1345, 1358-1360, 1394, 1417, 1419, 1422-1423, 1426-1427)
- Test: `tests/architecture/test_findings_name_their_closing.py`, `tests/architecture/test_map_rows_name_real_tests.py`
  (existing, unchanged)

**Interfaces:**
- Consumes: Task 1's five `left` rows (`test_engine.md` 1 `left`, `test_cli.md` 27, `test_orchestrate.md` 7) and
  Task 2's changed words of `test_stale_base.md` Finding 1, `test_board.md` Finding 2, `test_cancellation.md` Finding
  1 and `steps_seam_stale_base.md` Finding 1 (the README mirrors use the same words). The joined phrase count is 94
  when this task starts.
- Produces: nothing later tasks use.

- [ ] **Step 1: See the checks fail (RED) and confirm the milestone of the two `test_cli.md` rows**

Run:

```bash
grep -n 'tests/scenario/[a-z_]*[.]py\|replay rows\? `\|replay row.s\|tests/scenario/recordings' docs/project/engine-test-map/README.md | cut -d: -f1
grep -n '| 91 | 91 | 0 | 10 |\|| 807 | 758 | 49 | 244 |\|Each of the 49 `left` rows\|| 415 | 392 | 23 | 88 |\|| 376 | 371 | 5 | 179 |\|623 mapped' docs/project/engine-test-map/README.md | cut -d: -f1
sed -n '2147,2149p;18104,18106p' /home/mtts/Code/agent-manager-pin/tests/test_cli.py
```

Expected: the first command prints lines 229, 764, 842, 1006, 1068, 1086, 1096, 1111, 1139, 1235, 1258, 1262, 1285,
1313, 1319, 1325, 1334, 1344, 1359, 1394 (1156 and 1184 hold "row `one_card_run`" on the line after "the replay" and
are edited too); the second prints 991, 997, 1017, 1417, 1419, 1426. The third shows `cli.run_card(` under `:2147`
and `cli.default_runner_factory(` under `:18104`: both test `run`'s write path, so both rows are milestone-5 rows
(counted in the `test_cli.md` row of `## Milestone 5: the files mapped`), and the milestone 2 table's `test_cli.md`
row (`README.md:288`) does not change. If either showed a read command instead, its count would move in the milestone
2 table and in the `:1426-1427` sentence instead; say so in the commit body.

- [ ] **Step 2: Edit the milestone findings that name a scenario test (P1, P2, P3, P4)**

**`README.md` milestone 2 finding 1** (P1: the acceptance file stays). Replace:

```text
   the real wiring (`tests/acceptance/test_engine_commands.py`,
   `tests/scenario/test_bootstrap_card_run.py::test_a_card_run_drives_the_subtask_to_done_through_the_real_wiring`).
```

With:

```text
   the real wiring (`tests/acceptance/test_engine_commands.py`).
```

**`README.md` finding 6** (mirrors `test_stale_base.md` Finding 1, P4). Replace:

```text
   its origin now fast-forward a checked-out base and one checked out nowhere, and leave a base with local-only commits
   (checked out or not) and a dirty checkout alone, through the built app
   (`tests/scenario/test_bootstrap_stale_base.py::test_a_stale_checked_out_base_is_fast_forwarded_and_the_card_is_cut_from_it`
   and its four neighbours). None, by design (the git tier still proves each command and the services their order).
```

With:

```text
   its origin fast-forwarded a checked-out base and one checked out nowhere, and left a base with local-only commits
   (checked out or not) and a dirty checkout alone, through the built app (the scenario tests that proved it, which
   left with the scenario tier (milestone M11, owner decision 12-09)). None, by design (the git tier still proves each
   command and the services their order).
```

**`README.md` finding 45** (P2 S, P3). Replace:

```text
    `CheckpointService` over `RunstoreJournal` and the `SystemClock` of `build_app`, and
    `tests/scenario/test_bootstrap_card_run.py::test_a_card_run_drives_the_subtask_to_done_through_the_real_wiring`
    walks a card through it. [test_checkpoint.md, Finding 1](test_checkpoint.md#findings)
```

With:

```text
    `CheckpointService` over `RunstoreJournal` and the `SystemClock` of `build_app`, and the scenario test that walked
    a card through it left with the scenario tier (milestone M11, owner decision 12-09). [test_checkpoint.md, Finding
    1](test_checkpoint.md#findings)
```

**`README.md` finding 52** (P2 S, P3). Replace:

```text
    and `tests/scenario/test_bootstrap_card_run.py::test_a_card_run_drives_the_subtask_to_done_through_the_real_wiring`
    walks one to done. [test_walk.md, Finding 3](test_walk.md#findings)
```

With:

```text
    and the scenario test that walked one to done left with the scenario tier (milestone M11, owner decision 12-09).
    [test_walk.md, Finding 3](test_walk.md#findings)
```

**`README.md` finding 53** (P2 S, P3). Replace:

```text
    card `67fd98f3`:
    `tests/scenario/test_bootstrap_card_run.py::test_a_card_run_drives_the_subtask_to_done_through_the_real_wiring`
    reads back, through `unlit events` and `unlit status`, what the walk recorded into `runs.db`. [test_walk.md, Finding
    4](test_walk.md#findings)
```

With:

```text
    card `67fd98f3`: the scenario test that read back, through `unlit events` and `unlit status`, what the walk
    recorded into `runs.db` left with the scenario tier (milestone M11, owner decision 12-09). [test_walk.md, Finding
    4](test_walk.md#findings)
```

**`README.md` finding 57** (mirrors `test_cancellation.md` Finding 1, P4; the deviation closing stays). Replace:

```text
57. An `asyncio` cancel of the walk and the kill of its turn's process were not driven end to end. Ctrl-C through the
    real composition now kills the agent before the run's lease is released
    (`tests/scenario/test_interrupted_run.py::test_ctrl_c_kills_the_agent_and_then_releases_the_run`), and a killed
    walk's resumable turn is proved by the resume tests. Closed by the deviation
```

With:

```text
57. An `asyncio` cancel of the walk and the kill of its turn's process were not driven end to end. Through the real
    composition, the scenario test that proved it, which left with the scenario tier (milestone M11, owner decision
    12-09), showed Ctrl-C killing the agent before the run's lease was released, and a killed walk's resumable turn is
    proved by the resume tests. Closed by the deviation
```

**`README.md` finding 70** (mirrors `steps_seam_stale_base.md` Finding 1, P4). Replace:

```text
    cases that fast-forward are driven over real repositories by `tests/scenario/test_bootstrap_stale_base.py`
    ([test_stale_base.md, Finding 1](test_stale_base.md#findings)); `without_the_flag_the_base_never_moves` and the
```

With:

```text
    cases that fast-forward were driven over real repositories by the scenario test that proved them, which left with
    the scenario tier (milestone M11, owner decision 12-09)
    ([test_stale_base.md, Finding 1](test_stale_base.md#findings)); `without_the_flag_the_base_never_moves` and the
```

**`README.md` milestone-wide bullet at `:1394`** (P1: the runners' own tests pin the behaviour; the parenthesis is
about the scenario test and goes with it). Replace (one line):

```text
  Closed by card `67fd98f3`: the wiring is `_workflow` in `unlit/bootstrap/app.py` (both runners get `ThreadBridge.cancelled`), the behaviour is pinned by the runners' own tests, and `tests/scenario/test_bootstrap_card_run.py::test_a_cancelled_run_launches_nothing_after_the_cancel` runs a cancel through the real composition (it also passes without the argument, since the cancel is applied at a phase boundary, so only the runners' tests pin it).
```

With:

```text
  Closed by card `67fd98f3`: the wiring is `_workflow` in `unlit/bootstrap/app.py` (both runners get `ThreadBridge.cancelled`), and the behaviour is pinned by the runners' own tests.
```

- [ ] **Step 3: Edit the findings that name a replay row (rule P with R, P3, P4)**

**`README.md` finding 47** (`:229`). Replace:

```text
    `7cdbb736`: the replay row `integrate_conflict_resolved` (deviation) loads the eight shipped roles of `task()` and
    `integrate()` through the `PackagedRoleFiles` that `_workflow` in `unlit/bootstrap/app.py` builds.
```

With:

```text
    `7cdbb736`: the replay of `integrate_conflict_resolved`, which left with the scenario tier (milestone M11, owner
    decision 12-09), loaded the eight shipped roles of `task()` and `integrate()` through the `PackagedRoleFiles` that
    `_workflow` in `unlit/bootstrap/app.py` builds; the recording stays in `tests/recordings`.
```

**`README.md` finding 159** (`:764`). Replace:

```text
     by card `3c8f5d48`: the replay row `resume_killed_milestone` (deviation). [outside_proof.md, Finding
     1](outside_proof.md#findings)
```

With:

```text
     by card `3c8f5d48`: the replay of `resume_killed_milestone` that proved it left with the scenario tier (milestone
     M11, owner decision 12-09); the recording stays in `tests/recordings`. [outside_proof.md, Finding
     1](outside_proof.md#findings)
```

**`README.md` finding 9** (`:1085-1087`). Replace:

```text
   Closed by card `77cfa7d5`:
   the replay row `one_card_run` (deviation) runs `plan_check` on disk. [test_plan_check.md, Finding
   1](test_plan_check.md#findings)
```

With:

```text
   Closed by card `77cfa7d5`: the replay of `one_card_run`, which left with the scenario tier (milestone M11, owner
   decision 12-09), ran `plan_check` on disk; the recording stays in `tests/recordings`. [test_plan_check.md, Finding
   1](test_plan_check.md#findings)
```

**`README.md` finding 11** (`:1096`). Replace:

```text
    halves. Closed by card `77cfa7d5`: the replay row `one_card_run` (deviation) runs `docs_commit` on real git.
```

With:

```text
    halves. Closed by card `77cfa7d5`: the replay of `one_card_run`, which left with the scenario tier (milestone M11,
    owner decision 12-09), ran `docs_commit` on real git; the recording stays in `tests/recordings`.
```

**`README.md` finding 13** (`:1110-1112`). Replace:

```text
    not move, the services tier `IntegrateService` and `MergeGateService` over fakes. Closed by card `7cdbb736`: the
    replay rows `integrate_clean` and `integrate_conflict_resolved` (deviation) run `IntegrateService` and
    `MergeGateService` on real git. [test_integrate_step.md, Finding 1](test_integrate_step.md#findings)
```

With:

```text
    not move, the services tier `IntegrateService` and `MergeGateService` over fakes. Closed by card `7cdbb736`: the
    replays of `integrate_clean` and `integrate_conflict_resolved`, which left with the scenario tier (milestone M11,
    owner decision 12-09), ran `IntegrateService` and `MergeGateService` on real git; the recordings stay in
    `tests/recordings`. [test_integrate_step.md, Finding 1](test_integrate_step.md#findings)
```

**`README.md` finding 20** (`:1139-1140`). Replace:

```text
    may hold a service and an adapter together. Closed by card `77cfa7d5`: the replay row `one_card_run` (deviation)
    runs `VerifyService` over the real `SubprocessCommandRunner`. [test_verify.md, Finding 5](test_verify.md#findings)
```

With:

```text
    may hold a service and an adapter together. Closed by card `77cfa7d5`: the replay of `one_card_run`, which left
    with the scenario tier (milestone M11, owner decision 12-09), ran `VerifyService` over the real
    `SubprocessCommandRunner`; the recording stays in `tests/recordings`. [test_verify.md, Finding
    5](test_verify.md#findings)
```

**`README.md` finding 23** (`:1155-1156`, mirrors `test_board.md` Finding 2, P4). Replace:

```text
    `WorkflowController.set_card_status` (card `8742a042`) is now that use case. Closed by card `77cfa7d5`: the replay
    row `one_card_run` (deviation) rolls the subtask's `done` up to its story and milestone on the real board.
```

With:

```text
    `WorkflowController.set_card_status` (card `8742a042`) is now that use case. Closed by card `77cfa7d5`: the replay
    of `one_card_run`, which left with the scenario tier (milestone M11, owner decision 12-09), rolled the subtask's
    `done` up to its story and milestone on the real board; the recording stays in `tests/recordings`.
```

**`README.md` finding 31** (`:1183-1184`). Replace:

```text
    `WorkflowSubtaskWalker` the run folder `StoreLayout.run_path` names, the one `OpenRunFolder` answers, and the replay
    row `one_card_run` (deviation, card `77cfa7d5`) finds every attempt's files there. [test_dispatch.md, Finding
```

With:

```text
    `WorkflowSubtaskWalker` the run folder `StoreLayout.run_path` names, the one `OpenRunFolder` answers, and the replay
    of `one_card_run` (card `77cfa7d5`), which left with the scenario tier (milestone M11, owner decision 12-09), found
    every attempt's files there; the recording stays in `tests/recordings`. [test_dispatch.md, Finding
```

**`README.md` finding 63** (`:1312-1314`). Replace:

```text
63. The real-runner cases are proved in two halves joined by `RUNS`, never in one test. Closed by card `77cfa7d5`: the
    replay row `one_card_run` (deviation), whose `verify` phase runs the suite through the real
    `SubprocessCommandRunner`. [steps_seam_verify.md, Finding 2](steps_seam_verify.md#findings)
```

With:

```text
63. The real-runner cases are proved in two halves joined by `RUNS`, never in one test. Closed by card `77cfa7d5`: the
    replay of `one_card_run`, which left with the scenario tier (milestone M11, owner decision 12-09), whose `verify`
    phase ran the suite through the real `SubprocessCommandRunner`; the recording stays in `tests/recordings`.
    [steps_seam_verify.md, Finding 2](steps_seam_verify.md#findings)
```

**`README.md` finding 64** (`:1319-1320`). Replace:

```text
    proved in two halves. Closed by card `77cfa7d5`: the replay row `one_card_run` (deviation), whose `docs_commit`
    phase commits on a real repository. [steps_seam_docs_commit.md, Finding 1](steps_seam_docs_commit.md#findings)
```

With:

```text
    proved in two halves. Closed by card `77cfa7d5`: the replay of `one_card_run`, which left with the scenario tier
    (milestone M11, owner decision 12-09), whose `docs_commit` phase committed on a real repository; the recording
    stays in `tests/recordings`. [steps_seam_docs_commit.md, Finding 1](steps_seam_docs_commit.md#findings)
```

**`README.md` finding 65** (`:1325-1326`; three replays). Replace:

```text
    proved in two halves. Closed by card `7cdbb736`: the replay rows `integrate_clean`, `integrate_conflict_resolved`
    and `integrate_red_suite` (deviation) merge on a real repository. [steps_seam_integrate.md, Finding
```

With:

```text
    proved in two halves. Closed by card `7cdbb736`: the replays of `integrate_clean`, `integrate_conflict_resolved`
    and `integrate_red_suite`, which left with the scenario tier (milestone M11, owner decision 12-09), merged on a
    real repository; the recordings stay in `tests/recordings`. [steps_seam_integrate.md, Finding
```

**`README.md` finding 66** (`:1333-1335`; P1: the acceptance test carries the claim). Replace:

```text
    `tests/acceptance/test_composition.py::test_a_worktree_step_holds_the_repositorys_git_lock_across_processes` runs
    `ensure` over the real `GitCli`, and every replay row's `worktree` phase does too. [steps_seam_worktree.md, Finding
    1](steps_seam_worktree.md#findings)
```

With:

```text
    `tests/acceptance/test_composition.py::test_a_worktree_step_holds_the_repositorys_git_lock_across_processes` runs
    `ensure` over the real `GitCli`. [steps_seam_worktree.md, Finding 1](steps_seam_worktree.md#findings)
```

**`README.md` finding 68** (`:1344-1346`). Replace:

```text
    Closed by card `77cfa7d5`: the replay row `one_card_run`
    (deviation), whose `plan_check` phase runs on disk. [steps_seam_plan_check.md, Finding
    1](steps_seam_plan_check.md#findings)
```

With:

```text
    Closed by card `77cfa7d5`: the replay of `one_card_run`, which left with the scenario tier (milestone M11, owner
    decision 12-09), whose `plan_check` phase ran on disk; the recording stays in `tests/recordings`.
    [steps_seam_plan_check.md, Finding 1](steps_seam_plan_check.md#findings)
```

- [ ] **Step 4: Edit the recording path and the counts**

**`README.md:1006`** (the recording path card 1.1 moved). Replace:

```text
The seven `steps_seam_*.md` rows count recorded cases of `tests/scenario/recordings/seams/steps.json`, not tests, and
```

With:

```text
The seven `steps_seam_*.md` rows count recorded cases of `tests/recordings/seams/steps.json`, not tests, and
```

**`README.md:991`** (milestone 4 table, `test_engine.md`). Replace:

```text
| [test_engine.md](test_engine.md) | `tests/test_engine.py` | `e12a99f9`, `6215a331` | 91 | 91 | 0 | 10 |
```

With:

```text
| [test_engine.md](test_engine.md) | `tests/test_engine.py` | `e12a99f9`, `6215a331` | 91 | 90 | 1 | 10 |
```

**`README.md:997`** (milestone 4 total). Replace:

```text
| **Total** | | | 807 | 758 | 49 | 244 |
```

With:

```text
| **Total** | | | 807 | 757 | 50 | 244 |
```

**The sentence after the milestone 4 table** (a new paragraph between the table's last row, `:1004`, and the
paragraph that starts "The seven `steps_seam_*.md` rows"). Replace:

```text
| [steps_seam_stale_base.md](steps_seam_stale_base.md) | — (the steps' seam recording, step `stale_base`) | `217474fe`, `9f7e3355` | — | 0 | 9 | 0 |

The seven `steps_seam_*.md` rows count recorded cases of `tests/recordings/seams/steps.json`, not tests, and
```

With:

```text
| [steps_seam_stale_base.md](steps_seam_stale_base.md) | — (the steps' seam recording, step `stale_base`) | `217474fe`, `9f7e3355` | — | 0 | 9 | 0 |

The `test_engine.md` row was 91 mapped and 0 left until 2026-12-22, when
`test_the_default_clock_stamps_an_aware_utc_time` became `left` with the scenario tier (milestone M11,
[replay.md](replay.md)'s rule).

The seven `steps_seam_*.md` rows count recorded cases of `tests/recordings/seams/steps.json`, not tests, and
```

(This Replace text already holds the `:1006` change above; make that change first.)

**`README.md:1017`.** Replace:

```text
Each of the 49 `left` rows and each of the 100 left cases gives its reason in its map, and none waits for a later
```

With:

```text
Each of the 50 `left` rows and each of the 100 left cases gives its reason in its map, and none waits for a later
```

**`README.md:1021`** (the paragraph that lists the `left` rows by map gets `test_engine.md`'s one). Replace:

```text
built without a recorded run, which cannot be built. `test_worktree.md`'s 3 are threads on real git (its Finding 5).
```

With:

```text
built without a recorded run, which cannot be built. `test_worktree.md`'s 3 are threads on real git (its Finding 5).
`test_engine.md`'s one is the default clock, whose replay left with the scenario tier (milestone M11).
```

**`README.md:1417`** (milestone 5 table, `test_cli.md`; the row's other cells stay). Replace:

```text
| 415 | 392 | 23 | 88 |
```

With:

```text
| 415 | 390 | 25 | 88 |
```

**`README.md:1419`** (milestone 5 table, `test_orchestrate.md`). Replace:

```text
| 376 | 371 | 5 | 179 |
```

With:

```text
| 376 | 369 | 7 | 179 |
```

**`README.md:1422-1423`** (the sentence beside the `test_runs.md` one). Replace:

```text
The `test_runs.md` row was 24 mapped and 8 left before this count; the map file holds 26 mapped and 6 left, and the
row now gives the file's numbers.
```

With:

```text
The `test_runs.md` row was 24 mapped and 8 left before this count; the map file holds 26 mapped and 6 left, and the
row now gives the file's numbers. Four rows, two of `test_cli.md` and two of `test_orchestrate.md`, became `left` on
2026-12-22 with the scenario tier (milestone M11, [replay.md](replay.md)'s rule); those two rows give the numbers
after it.
```

**`README.md:1426-1427`.** Replace:

```text
417 `left` rows it ended with. Over milestones 2 and 5 together the file's 648 `am` tests are 623 mapped (231 by
milestone 2's cards, 392 by milestone 5's) and 25 `left` (the 23 above and 2 of milestone 2's own), with 88 `## Added`
```

With:

```text
417 `left` rows it ended with. Over milestones 2 and 5 together the file's 648 `am` tests are 621 mapped (231 by
milestone 2's cards, 390 by milestone 5's) and 27 `left` (the 25 above and 2 of milestone 2's own), with 88 `## Added`
```

- [ ] **Step 5: Run the checks (GREEN)**

Run:

```bash
grep -rn 'tests/scenario/[a-z_]*[.]py::' docs/project/engine-test-map
grep -rn 'tests/scenario/[a-z_]*\.py' docs/project/engine-test-map | grep -v '^docs/project/engine-test-map/replay.md' | cut -d: -f1,2
grep -rn 'tests/scenario/recordings' docs/project/engine-test-map | cut -d: -f1,2
grep -rn 'replay rows\? `\|replay row.s ' docs/project/engine-test-map
grep -rn 'test_bootstrap_\|test_interrupted_run\|test_ctrl_c_kills' docs/project/engine-test-map
grep -c '^| `[^|]*` | left |' docs/project/engine-test-map/test_engine.md docs/project/engine-test-map/test_cli.md docs/project/engine-test-map/test_orchestrate.md
grep -n '| 91 | 90 | 1 | 10 |\|| 807 | 757 | 50 | 244 |\|Each of the 50 `left` rows\|| 415 | 390 | 25 | 88 |\|| 376 | 369 | 7 | 179 |\|621 mapped' docs/project/engine-test-map/README.md | cut -d: -f1
for f in docs/project/engine-test-map/*.md; do tr -s ' \n' ' ' < $f; echo; done | grep -o 'the scenario tier (milestone M11, owner decision 12-09)' | wc -l
grep -rhoE '`[A-Z]{1,2}` (is )?`tests/scenario' docs/project/engine-test-map
for f in docs/project/engine-test-map/*.md; do echo "$(basename $f) $(grep -o '](../engine-deviations.md#' $f | wc -l)"; done
git diff --stat HEAD~2 -- docs/project/engine-test-map | tail -1
timeout 600 uv run pytest -q tests/architecture/test_map_rows_name_real_tests.py tests/architecture/test_findings_name_their_closing.py
timeout 600 uv run pytest -q tests/scenario/test_test_map.py
uv run ruff check
uv run xarch check --strict
```

Expected, in order: no output; `test_comments.md:22` and `test_cli.md:74` only; `replay.md:3` only; no output; no
output; `test_engine.md:1`, `test_cli.md:27`, `test_orchestrate.md:7` (the `left` counts the README now gives:
1 for the milestone 4 `test_engine.md` row; 25 + 2 = 27 for `test_cli.md`; 7 for `test_orchestrate.md`); the six
line numbers `992`, `998`, `1022`, `1431`, `1433`, `1442`; `112`; no output; the same link counts as Task 1 Step 1;
about 375 changed lines over the three tasks (insertions plus deletions; the spec estimated about 250 before the
wording was fixed; far more, say over 450, means a Replace/With was applied twice); both pytest runs pass; ruff and
xarch print no error.

- [ ] **Step 6: Commit**

```bash
git add docs/project/engine-test-map/README.md
git commit -m "docs: the test map README follows the rows that left with the scenario tier

The milestone findings that named a scenario test or a replay row drop
the name where another test carries the claim, or say that the scenario
test or replay that proved it left with the scenario tier (milestone M11,
owner decision 12-09), the recording staying in tests/recordings; the
mirrors of test_stale_base.md 1, test_board.md 2, test_cancellation.md 1
and steps_seam_stale_base.md 1 use their maps' words. The steps recording
is named at tests/recordings/seams/steps.json.

Counts: test_engine.md 90 mapped and 1 left (milestone 4 total 757 and
50), test_cli.md 390 and 25, test_orchestrate.md 369 and 7, and over
milestones 2 and 5 test_cli.md is 621 mapped and 27 left. Both test_cli.md
rows test run's write path, so they are milestone-5 rows.

Findings that now rest on proof that left, for the owner: README findings
6, 9, 11, 13, 20, 23, 31, 45, 47, 52, 53, 57, 63, 64, 65, 68, 70 and 159.

Plan-Hash: <hash>"
```

Use the `Plan-Hash` value the workflow gives you in place of `<hash>`.

## Out of scope (from the spec; flagged, not done)

- `replay.md:3-12` names `tests/scenario/recordings/`, `replay_subject.py`, `replay_expected.py` and `uv run pytest
  tests/scenario`; card 1.5 excludes the engine test map, so no card owns it now.
- The helper citations `test_comments.md:23` (`tests/scenario/masking.py`), `test_cli.md:74`
  (`tests/scenario/feed_contract.py:41`), `test_cli.md:321` (`tests/scenario/NOT_RECORDED.md`), `README.md:1696` and
  `:1706` (`tests/scenario/TEST_MAP.md`) go stale when card 1.4 deletes the folder.
- `test_cli.md:581` ("end to end it is the replay's, `one_card_run`") and the README's "replay of `am`" entries.
<!-- task-pipeline: validated -->
