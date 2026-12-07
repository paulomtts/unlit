# 03.5.9.1 replay: the harness and the subject

Card `77cfa7d5`, story S9 ("The replay") of milestone 5, the first of its seven cards. Parent design:
`docs/superpowers/specs/2026-12-03-phase-03-milestone-5-runs-design.md` (cited as **M5**), and the phase design
`docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (cited as **P3**). Frozen inputs read, never edited:
`tests/scenario/` as it stands (`drive.py`, `sandbox.py`, `recorder.py`, `masking.py`, `recording.py`,
`production_wiring.py`, the recordings). `one_card_run.json:N` is a line of
`tests/scenario/recordings/one_card_run.json`, `wiring_card_run.json:N` the same for that recording.

## 1. Goal

Build the replay: a way to run a recorded scenario, unchanged, against `unlit` where it ran `am`, and compare the masked
result with the recording after `as_unlit` and the recorded deviations. Prove it on `one_card_run` and
`wiring_card_run`. Create the replay map, `docs/project/engine-test-map/replay.md`, with one row for each of the 70
scenarios.

What the spec author found by probing (a throwaway script outside the worktree, nothing written in it): with the subject
of section 4, both scenarios run to `done` under `unlit`, their own checks pass, and the masked result differs from
`as_unlit(recording)` in exactly four ways, each a decided difference (section 5). No `unlit` defect showed. If the
implementer's run shows another difference, it is classified by the rule of section 6.

## 2. Inherited constraints

- New files under `tests/scenario/` only, named `replay_*.py` and `test_replay_*.py`; no existing file there is
  modified or deleted; recordings, masks, checks and the stand-in are never edited (M5 §7 l. 142-153, §7a l. 169-174,
  §10 Call 5 l. 215; card).
- The scenario functions and their checks are reused, not copied (M5 §7 l. 142-149).
- The subject: the argv, the `UNLIT_` environment for `AM_`, the stand-in `claude` first on `PATH` as the sandbox already
  does, the board through `unlit` commands, a `brd` shim on `PATH` (M5 §7 l. 142-148).
- A difference is (a) an `unlit` defect: fixed in the module that owns it, failing test first; (b) an `am` defect the
  recording carried: a deviation in `docs/project/engine-deviations.md` with the scenario and the recording's line, and
  the replay's expected form says so; (c) a mask that hid something: a finding, never a widened mask (M5 §7 l. 154-157).
- The replay map: one row per scenario, `replayed`, `deviation` with the link, or `left` with the reason; the
  `NOT_RECORDED.md` scenarios are not rows (M5 §7 l. 158-159).
- The six groups and their cards (M5 §7 l. 163-167, §8 l. 192); the cards on the board are `39a191fc` 03.5.9.2 (contract
  and feed), `7cdbb736` 03.5.9.3 (one-card, wiring, integrate), `3c8f5d48` 03.5.9.4 (milestone, story, parallel),
  `5ca8f66f` 03.5.9.5 (board), `4b324ec4` 03.5.9.6 (live, detached, signals), `4bde458b` 03.5.9.7 (multi-process and
  store).
- The replay runs in CI's `scenario` job (`uv run pytest tests/scenario -q`), never under `uv run pytest -q`, which
  does not collect `tests/scenario/` (`pyproject.toml` `norecursedirs`; M5 §7 l. 150-153, §10 Call 6).
- Waits on events, files and pids, never on time budgets (M5 §7 l. 160-161).
- The engine speaks as `unlit` (P3 §5 l. 112-117); its data is its own (P3 §6 l. 144: "Its own database file,
  `runs.db`, beside `unlit.db`").
- The event line, the envelope and the exit codes 0, 1, 3 are frozen; a scenario that cannot pass without changing one
  stops the card (M5 §7a l. 172-174).
- No `#` comments; contract-only docstrings; no skip, no xfail; no test reaches a private name (`private-imports` guard);
  never loosen a guard, a gate or a test (`CLAUDE.md`).
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green. The replay itself is run
  with `uv run pytest tests/scenario -k <name> -q`.

## 3. Placement (each checked with `uv run xarch where`)

| File | Kind |
|---|---|
| `tests/scenario/replay_subject.py` (new) | support, scenario tier |
| `tests/scenario/replay_expected.py` (new) | support, scenario tier |
| `tests/scenario/test_replay_runs.py` (new) | test, scenario tier |
| `docs/project/engine-test-map/replay.md` (new) | the replay map |
| `docs/project/engine-deviations.md` (two new sections, two amended) | deviations |

The scenario tier imports only from `tests/scenario/`; no fake, no `unlit` module is imported. `unlit` is reached only
as a process.

## 4. The subject (`replay_subject.py`)

The central fact: every scenario module imports `run_am`, `start_am`, `Follower`, `brd`, `add_card` by name, so the
subject cannot be passed in. It does not need to be: every `am` command a scenario runs is
`uv run --project <pin.folder> am <args>` (`drive._am_argv`), and `uv run` runs a command its project's environment does
not hold from `PATH`. This repository's environment holds `unlit` and no `am`, so with the pin pointing at this
repository and a shim named `am` first on the search path, every scenario runs `unlit` with no patch of any drive
function. The sandbox's `brd` calls resolve the same way.

### 4.1 Values

- `UNLIT: Path`: the `unlit` entry point of this interpreter's environment, `Path(sys.executable).with_name("unlit")`
  (the form `tests/scenario/test_bootstrap_card_run.py` uses).
- `REPOSITORY: Path`: this repository's root (`Path(__file__).parents[2]`).
- `SHIM_FOLDER = "subject"`: the folder, beside the sandbox in the replay's temporary folder, that holds the shims.
- `RUN_TREE_LINK = "agent-manager"`: the name under the sandbox's data folder that `drive.run_dir` reads; linked to
  `unlit`'s data folder (`"unlit"`).
- `def replay_pin() -> Pin`: `Pin(REPOSITORY, <full sha of this repository's HEAD>)`. Scenarios use `pin.folder` only as
  `uv run --project`; the commit is recorded nowhere the replay compares.

### 4.2 `install_shims(folder: Path, target: Path = UNLIT) -> tuple[Path, Path]`

Writes two executables into `folder` (made if missing), each a Python script run by `sys.executable` (the shape of
`sandbox.install_stand_in`), and returns `(am, brd)`:

- `folder / "am"`: replaces itself (`os.execve`) with `target`, argv `[str(target), *sys.argv[1:]]`, in the same
  working folder, with the environment it was given except: `AM_VERIFY_JSON`, when present, is removed and its value
  set as `UNLIT_VERIFY_JSON` (an empty value kept as empty). No other variable is renamed or added; `drive.am_environment`
  has already removed every other `AM_` variable.
- `folder / "brd"`: replaces itself with `target`, argv `[str(target), *sys.argv[1:]]`, environment unchanged.

Because each shim replaces itself, the pid `uv` waits for is `unlit`'s, and `kill_am`'s group kill reaches it exactly as
it reached `am`.

### 4.3 `build_replay_sandbox(folder: Path) -> Sandbox`

Given the replay's temporary folder (the one masking is given as its temp root, as `recorder._masked_pass` gives its
`TemporaryDirectory`):

1. `install_shims(folder / SHIM_FOLDER)`.
2. Makes `folder / "sandbox" / "data"` and in it the relative symbolic link `agent-manager -> unlit`, so
   `drive.run_dir` (`<data>/agent-manager/runs/<run>`, `drive.py` l. 652-654), and with it `fake_log` and
   `launches_by_card`, read the run tree `unlit` writes (`<data>/unlit/runs/<run>`, `StoreLayout.runs_path`). Nothing in
   `unlit` reads or writes `agent-manager`; the link changes no output of `unlit`.
3. Returns `build_sandbox(folder / "sandbox", search_path=f"{folder / SHIM_FOLDER}{os.pathsep}{os.environ['PATH']}")`.
   `build_sandbox` finds `brd` on that search path (the shim), runs `brd init --name scenario-board` through it (so
   `unlit init`), and puts its own `bin` folder (the stand-in `claude`) before the shims. A scenario that writes its
   own `brd` into `bin` (`board_comments.BrdShim`) finds the replay's shim as "the real `brd`" behind it; that is the
   board cards' concern, not this card's.

The sandbox's `PATH` is therefore `<sandbox>/bin : <folder>/subject : <inherited PATH>`: the real `am` and `brd`, if
installed, are shadowed.

### 4.4 `as_am(value: object) -> object`

The inverse of `masking.as_unlit` on a body, for running a check written in `am`'s names over `unlit`'s output: in
every string and key, `unlit-key:` becomes `am-key:`, `UNLIT_X` becomes `AM_X`, and the word `unlit` becomes `am`, with
the same boundaries as `masking.KEY_PREFIX`, `VARIABLE_PREFIX` and `PROGRAM` (the word is not renamed inside
`unlit-...`, `..._unlit` or a longer word). Lists and dicts are rebuilt; other values pass through; the input is not
changed.

### 4.5 `in_am_form(check: Callable[[dict], list[str]]) -> Callable[[dict], list[str]]`

Returns `lambda body: check(as_am(body))`.

### 4.6 `CHECK_SEAMS: dict[str, tuple[ModuleType, str]]`

The scenarios whose function calls its own check through a module attribute and whose check reads `am`'s names, each to
`(module, attribute)`: for this card `{"one_card_run": (recorder, "one_card_run_failures")}` (`recorder.py` l. 210-212
calls `one_card_run_failures(body)` and the check asserts the author `am` and `am-key:` at l. 157-160). The replay test
sets that attribute to `in_am_form(<the original>)` for the run (pytest `monkeypatch`, undone after the test).
`wiring_card_run` needs no seam: its check (`production_wiring.wiring_card_run_failures`) reads no program name, and
it passes on `unlit`'s output as it is.

### 4.7 `REPLAYED: tuple[str, ...]`

The scenarios the replay runs and compares: `("one_card_run", "wiring_card_run")`. Later cards of S9 add theirs.

### 4.8 `replay(name: str, folder: Path) -> dict`

Runs `recorder.SCENARIOS[name](build_replay_sandbox(folder), replay_pin())` and returns
`{**masked, "format": recording.format_of(masked), "scenario": name}` where `masked = masking.mask(body, folder)`: the
recording's shape without its `am` stamp. A `RecordingError`, `SandboxError` or `MaskError` the scenario raises
propagates; the test reports it as the failure.

## 5. The expected form (`replay_expected.py`)

`expected_form(name: str) -> dict`: the recording `recording.RECORDINGS_DIR / f"{name}.json"`, loaded, passed through
`masking.as_unlit`, its `am` key removed, then each expectation of `EXPECTATIONS` applied in order. The recording file is
read, never written.

`Expectation`: a frozen dataclass `(name: str, deviation: str, rewrite: Callable[[object], object])`; `deviation` is the
heading anchor of the section in `docs/project/engine-deviations.md` that decides it. Each rewrite walks the whole value
(strings, keys, lists, dicts), returns a new value and leaves the input unchanged. Applied to every replayed scenario; a
rewrite that matches nothing changes nothing.

The four expectations, each a difference the probe saw in both recordings:

| Name | Rewrite | Deviation | Where (first line, lines in all) |
|---|---|---|---|
| `run-tree` | in every string, `<tmp>/sandbox/data/agent-manager/` becomes `<tmp>/sandbox/data/unlit/` | new: "The run tree lies in `unlit`'s data folder" | `one_card_run.json:1020` (139), `wiring_card_run.json:317` (146) |
| `iso-datetime` | the string value of a key `started_at` or `ended_at` that is `<time:N:space-offset>` becomes `<time:N:iso-offset>` (same `N`); no other time placeholder changes | existing: "Every datetime prints as ISO 8601 with a `T`" | `one_card_run.json:2595` (30), `wiring_card_run.json:291` (30) |
| `repo-docs-root` | in every string, `no CLAUDE.md or AGENTS.md at <tmp>/sandbox/project/.claude/worktrees/<rest of the line>` becomes `no CLAUDE.md or AGENTS.md at <tmp>/sandbox/project` | existing: "The walk seeds `repo_documents` through the reader" (amended, section 7.2) | `one_card_run.json:2076` (1), `wiring_card_run.json:2199` (1) |
| `result-schemas` | in every string, each `am` text of `SCHEMA_DESCRIPTIONS` becomes its `unlit` text | new: "A result schema's descriptions state the contract" | `one_card_run.json:2005` (8), `wiring_card_run.json:2128` (8) |

`SCHEMA_DESCRIPTIONS: tuple[tuple[str, str], ...]`: literal pairs `(am text, unlit text)`, each text exactly as it
stands inside a brief's embedded JSON schema (that is, the JSON-encoded `description` string without its quotes, as it
appears in the brief string once the recording is loaded). The `am` side is copied from the recording; the `unlit` side
is the `description` the matching model of `unlit/modules/workflow/domain/results.py` gives in
`model_json_schema()` (its docstring). The pairs needed now: the `description` of `ExploreVerification` (nested,
`What Explore reports about how this repo is verified (addendum R1).`) and of the result models of `explore`, `spec`,
`validate_spec`/`validate_plan`, `plan`, `implement` and `review`. The table is the deliberate pin of the brief text: a
change to one of those docstrings changes what agents are shown and fails the replay until the table and the deviation
are updated. The `resolve` model is not reached by these two scenarios; card 03.5.9.3 adds its pair.

## 6. Classifying a difference the implementer's run shows

The probe's run is not proof. If `test_the_replay_matches_its_recording` shows a difference not removed by section 5:

1. It is an `unlit` defect when `unlit` departs from `am` with no decision behind it (no section of
   `engine-deviations.md`, nothing in P3 §5): write a failing test in the owning module's tests (its tier per
   `xarch where`), fix the module, and the difference disappears. Name the fix in the replay map's note.
2. It is an `am` defect the recording carried when `am`'s output is obviously wrong: add a deviation section (format of
   section 7), add an `Expectation` whose `deviation` names it, and mark the row `deviation`.
3. It is a hiding mask when a placeholder covers a value that differs in meaning: write a `## Findings` entry in
   `replay.md` ending `Milestone 5, the maintainer's call.`; never edit `masking.py`.
4. If it can only pass by changing the event line, the envelope or an exit code, stop and say so.

## 7. Documents

### 7.1 `docs/project/engine-deviations.md`: two new sections, at the end, in the file's format

**The run tree lies in `unlit`'s data folder**

- **`am`.** Keeps a run's files (the journal, each attempt's `prompt.txt`, `result.json`, `stdout.log`, the stand-in's
  `fake-claude.log`) under `$XDG_DATA_HOME/agent-manager/runs/<run>`.
- **`unlit`.** Under `$XDG_DATA_HOME/unlit/runs/<run>` (`StoreLayout.runs_path`, data folder from
  `unlit/bootstrap/settings.py`), decided by the phase design (P3 §5, §6 `runstore`: the store is `unlit`'s own).
- **Differs from.** Every recording that names a run file: `one_card_run` (`one_card_run.json:1020`, 139 lines),
  `wiring_card_run` (`wiring_card_run.json:317`, 146 lines), and the other recordings that read logs or the stand-in's
  log.
- **Commit.** `300f085` (milestone 2, which made `StoreLayout`).
- **Milestone 5.** The replay expects `<tmp>/sandbox/data/unlit/` where a recording says
  `<tmp>/sandbox/data/agent-manager/` (`replay_expected.py`, `run-tree`); the replay's sandbox links
  `data/agent-manager` to `data/unlit` so the scenarios' own `run_dir` finds the tree.

**A result schema's descriptions state the contract**

- **`am`.** A result model's docstring is the `description` of the JSON schema embedded in every agent brief, and those
  docstrings carry `am`'s implementation notes: `reducers.review_gate ... (lines 187-188)`,
  `walk._document_paths`, `addendum R1`, `D6`. An agent is shown notes about the engine's code that mean nothing to it.
- **`unlit`.** The models of `unlit/modules/workflow/domain/results.py` state the contract only (this repository's
  docstring rule), so the embedded schemas carry those texts.
- **Differs from.** Every brief of every recording with a phase result: `one_card_run.json:2005` (8 lines),
  `wiring_card_run.json:2128` (8 lines). P3 §5 l. 118-119 ("No other word changes") speaks of the role files; the
  embedded schema is text shown to agents too, so this is flagged for the maintainer (section 10).
- **Commit.** `48ae9e1` (milestone 1, which made the result models).
- **Milestone 5.** The replay expects each `unlit` description where the recording holds `am`'s
  (`replay_expected.py`, `SCHEMA_DESCRIPTIONS`).

### 7.2 `docs/project/engine-deviations.md`: two sections amended

- "Every datetime prints as ISO 8601 with a `T`": its **Differs from** gains `one_card_run` (`one_card_run.json:2595`)
  and `wiring_card_run` (`wiring_card_run.json:291`), 30 values each; its **Milestone 5** line gains "(`replay_expected.py`,
  `iso-datetime`)". Nothing else changes.
- "The walk seeds `repo_documents` through the reader": its **Milestone 5** line gains a sentence: when a fresh walk
  finds no documents, the brief's `## repo_docs` line names the repository (`--repo-dir`) where the recording names the
  worktree (`one_card_run.json:2076`, `wiring_card_run.json:2199`; `replay_expected.py`, `repo-docs-root`).

### 7.3 `docs/project/engine-test-map/replay.md` (new)

- Title `# Replay map: the scenario recordings`; a `Source:` line (card `77cfa7d5`, the recordings of milestone 0, M5
  §7); a paragraph saying how a row is proved (`replay` of section 4, compared with `expected_form` of section 5) and
  the command (`uv run pytest tests/scenario -k <scenario> -q`).
- `## Findings`: none from this card; the heading holds one plain sentence saying so (not a list entry).
- `## Scenarios`: one table, header `| scenario | verdict | \`unlit\` test | note |` (the meta-test
  `test_map_rows_name_real_tests.py` checks every table whose header has `unlit test`), one row per key of
  `recorder.SCENARIOS`, in that order (70 rows):
  - `one_card_run` and `wiring_card_run`: verdict `deviation`; `unlit` test
    `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[<name>]`; note: the four deviations as
    links into `../engine-deviations.md#...`.
  - every other scenario: verdict `left`; `unlit` test empty; note `card 03.5.9.N, <group>` with its group by first
    match in this order: `story_detached_*` and `detached_milestone*`, `live_*`, `signals_*`, `timeout_*` → 03.5.9.6
    (live, detached and signals); `detached_board*`, `board_*` → 03.5.9.5 (board); `contract_*`, `feed_*` → 03.5.9.2
    (contract and feed); `wiring_*`, `integrate_*` → 03.5.9.3 (one-card, wiring and integrate); `milestone_*`,
    `story_*`, `parallel_*`, `resume_killed_milestone` → 03.5.9.4 (milestone, story and parallel); `multi_*`, `store_*`
    → 03.5.9.7 (multi-process and store). Counts: 20, 10 left of 12, 9, 12, 10, 7.

The engine map's README milestone 5 section is card 03.5.10.1's; this card does not touch the README.

## 8. Tests (`tests/scenario/test_replay_runs.py`, scenario tier)

Why this tier: every test here either runs `unlit` as a process over real git with the stand-in, or tests the
scenario-tier support those runs depend on; the profile places `tests/scenario/` only in this tier, and the support may
not be imported from any other.

1. `test_the_replay_matches_its_recording[name]`, parametrised over `REPLAYED` (ids are the names). For the name: patch
   each `CHECK_SEAMS` entry with `in_am_form`; `value = replay(name, tmp_path)`; assert
   `CHECKS[name](as_am(value)) == []` (the scenario's own check, reused); then assert
   `recording.dump(value) == recording.dump(expected_form(name))`, the failure message being the unified diff of the
   two texts (labels `expected` and `replay`), at most 200 lines. `tmp_path` is the temp root the mask is given. The
   proof of the card.
2. `test_the_shims_hand_unlit_the_arguments_and_the_verify_list`: `install_shims(tmp_path / "subject", target=<a small
   script written by the test that prints its argv and environment as JSON>)`; running `am run --card x` with
   `AM_VERIFY_JSON='["true"]'` prints argv `["run", "--card", "x"]`, `UNLIT_VERIFY_JSON == '["true"]'` and no
   `AM_VERIFY_JSON`; running it with `AM_VERIFY_JSON=''` gives `UNLIT_VERIFY_JSON == ''`; running `brd list` prints argv
   `["list"]` and an environment equal to the one given (apart from what the interpreter itself adds, which the target
   does not report: the target reports only the names the test asks about).
3. `test_a_replay_sandbox_answers_am_and_brd_as_unlit`: `build_replay_sandbox(tmp_path)`; `shutil.which("am")` and
   `shutil.which("brd")` on the sandbox's `PATH` are the two shims; `drive.run_am(sandbox, replay_pin(), "runs",
   "--repo-dir", str(sandbox.root))` answers ok with an empty `runs` list; `sandbox.brd(<the sandbox>, "list")` (the function `brd` of `sandbox.py`) is `[]`;
   `drive.run_dir(sandbox, "x").parent.resolve()` is `<data>/unlit/runs` resolved.
4. `test_as_am_undoes_as_unlit[name]`, parametrised over `REPLAYED`: for the recording loaded,
   `as_am(as_unlit(r))` equals `r` with its `am` key kept (the inverse holds on every recording the replay checks with
   it); and a table of single strings: `unlit-key: a` → `am-key: a`, `UNLIT_RUN_ID` → `AM_RUN_ID`, `run unlit status`
   → `run am status`, `unlit-docs-commit-x` and `.../unlit/runs` handled per `masking.PROGRAM`'s boundaries
   (`unlit-docs-commit-x` unchanged; `data/unlit/runs` → `data/am/runs`).
5. `test_each_expectation_rewrites_only_its_form`: a table, one row per `EXPECTATIONS` entry and one negative row each:
   `run-tree` rewrites `<tmp>/sandbox/data/agent-manager/runs/x` and leaves `<tmp>/sandbox/agent-manager`; `iso-datetime`
   rewrites `{"started_at": "<time:3:space-offset>"}` and leaves `{"at": "<time:3:space-offset>"}`; `repo-docs-root`
   rewrites the worktree form and leaves `... at <tmp>/sandbox/project`; `result-schemas` rewrites one `am` text of the
   table and leaves an unrelated string. Each asserts the input unchanged afterwards.
6. `test_every_schema_description_pair_is_found_in_a_replayed_recording`: every `am` text of `SCHEMA_DESCRIPTIONS`
   occurs in `as_unlit` of at least one `REPLAYED` recording (a pair that matches nothing is dead).
7. `test_the_replay_map_has_one_row_per_scenario`: parsing `replay.md`'s `## Scenarios` table: its scenario cells are
   exactly the keys of `recorder.SCENARIOS`, each once, in that order; the rows whose verdict is not `left` are exactly
   `REPLAYED`; every `left` row's note starts `card 03.5.9.` followed by 2 to 7. Fast; no `unlit` run.

Tests 2-7 run in seconds; test 1 runs two real card runs (a few minutes). None asserts on the wall clock; the shims and
`replay` add no wait of their own.

The gate meta-tests cover the new map: the two `deviation` rows name tests that exist; the Findings heading has no entry.

## 9. Running it

- `uv run pytest tests/scenario -k one_card_run -q` and `uv run pytest tests/scenario -k wiring_card_run -q`: each runs
  the replay row and the recordings' own tests whose names match; report both counts.
- `uv run pytest tests/scenario -k replay -q`: every test of section 8.
- The three gates.
- `git status --porcelain tests/scenario` lists only the three new files; `git diff --stat main -- tests/scenario`
  shows no change to an existing file.

## 10. Calls for the maintainer

1. **The subject is a `PATH` shim, not a patched drive.** `uv run --project <this repository> am` runs the replay's
   `am` shim, which execs `unlit`; no function of `drive.py` is replaced. The one patch is a public module attribute
   (`recorder.one_card_run_failures`), for the run, so a check written in `am`'s names reads `unlit`'s output renamed
   back with `as_am`; the comparison with `as_unlit(recording)` is what proves the names.
2. **The run tree link.** `data/agent-manager -> unlit` in the sandbox lets the frozen `drive.run_dir` read `unlit`'s
   run tree; the paths `unlit` prints still say `unlit` and are compared as such.
3. **The schema descriptions are a deviation**, not an `unlit` defect, though P3 §5 says no word of text shown to agents
   changes: the `am` texts are notes about `am`'s code. Overrule by carrying the `am` texts as the models'
   `json_schema_extra` descriptions, which would delete the `result-schemas` expectation.
4. **The data folder is recorded as a deviation** though it is a design decision, not an `am` defect, so that every
   rewrite of the expected form names one section.

## 11. Out of scope

- The other 68 scenarios: cards 03.5.9.2 to 03.5.9.7. Traps seen while reading, for those cards: the masks
  `backup-stamp` (`am-<stamp>.db`) and `docs-scratch` (after `/agent-manager-docs-commit-`) are named for `am` and will
  not cover `unlit`'s `unlit-<stamp>.db` and `unlit-docs-commit-...`; `production_wiring.CASES` binds each check in a
  frozen dataclass, so a wiring check that read `am`'s names could not be seamed (none of this card's does);
  `board_comments.BrdShim` wraps whatever `brd` it finds; the `resolve` result model's description pair.
- Any change under `unlit/`: none was needed by the probe; section 6 governs if one is.
- The map README's milestone 5 section and the phase's done-when list: card 03.5.10.1.
- CI: the `scenario` job already runs `uv run pytest tests/scenario -q`, which collects the new test file.
