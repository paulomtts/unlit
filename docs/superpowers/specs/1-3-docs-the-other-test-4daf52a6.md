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
