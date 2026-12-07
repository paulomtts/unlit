<!-- The spec, prepended verbatim; the plan follows the rule below. -->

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

---

# 03.5.9.1 Replay: the harness and the subject — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Run the recorded scenarios `one_card_run` and `wiring_card_run`, unchanged, against `unlit` where they ran
`am`, and prove each masked result equals its recording after `as_unlit` and four decided deviations; create the replay
map with one row per scenario (70).

**Architecture:** Three new files under `tests/scenario/` (scenario tier, imports from `tests/scenario/` only):
`replay_subject.py` (shims named `am` and `brd` that `execve` `unlit`, a sandbox whose `PATH` puts them first, the
pin pointing at this repository, `as_am`, `replay`), `replay_expected.py` (the recording renamed and rewritten by four
`Expectation`s), and `test_replay_runs.py`. `unlit` is reached only as a process: every scenario runs
`uv run --project <pin.folder> am ...`, and with the pin at this repository (whose environment holds no `am`), `uv`
finds the shim on `PATH`. Docs: two new and two amended sections in `docs/project/engine-deviations.md`, and the new map
`docs/project/engine-test-map/replay.md`.

**Tech Stack:** Python 3.13, pytest (`monkeypatch`, `tmp_path`), `uv`, real `git`, the stand-in `claude`
(`tests/scenario/fake_claude.py`), the `unlit` CLI.

**Spec:** `docs/superpowers/specs/03-5-9-1-replay-the-77cfa7d5.md` (prepended in full above this plan). Read it before Task 1.

## Global Constraints

- New files under `tests/scenario/` only, named `replay_*.py` and `test_replay_*.py`; no existing file there is modified or deleted; recordings, masks, checks and the stand-in are never edited.
- The scenario functions and their checks are reused, not copied.
- The scenario tier imports only from `tests/scenario/`; no fake, no `unlit` module is imported. `unlit` is reached only as a process.
- The replay runs in CI's `scenario` job (`uv run pytest tests/scenario -q`), never under `uv run pytest -q` (which does not collect `tests/scenario/`).
- Waits on events, files and pids, never on time budgets; no test asserts on the wall clock.
- The event line, the envelope and the exit codes 0, 1, 3 are frozen; a scenario that cannot pass without changing one stops the card.
- No `#` comments in `unlit/` or `tests/` (a `#!` inside a Python string literal is not a comment); contract-only docstrings; no skip, no xfail; no test reaches a private name; never loosen a guard, a gate or a test.
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green.
- ruff: line length 140; `pytest.mark.parametrize` names as one comma-separated string, values as a list, rows as tuples or `pytest.param`.
- Never edit `tests/scenario/recordings/`, `masking.py`, the pinned `am` checkout, or the map README (`docs/project/engine-test-map/README.md`).

## Review Focus

1. An `Expectation` whose `deviation` anchor names no `##` heading of `docs/project/engine-deviations.md` (a typo, or a heading renamed later) must fail a test, not pass silently. Pinned in Task 2 by `test_each_expectation_names_a_section_of_the_deviations`.
2. A shim given an argument holding spaces (`--verify "git rev-parse --verify HEAD"`, which every scenario passes) must hand it to `unlit` whole, and `unlit`'s exit code (3 for a refusal) must reach `uv` and the scenario unchanged, since exit codes are frozen. Pinned in Task 1 by the rows `am-hands-an-argument-with-spaces-on-whole`, `am-hands-back-the-exit-code`, `brd-hands-back-the-exit-code`.
3. The `am` shim run with no `AM_VERIFY_JSON` (most commands: `status`, `runs`, `events`, `logs`) must add no `UNLIT_VERIFY_JSON`. Pinned in Task 1 by the row `am-without-a-verify-list-adds-none`.
4. `as_am` given non-string scalars (ints, `None`, booleans, floats) and nested containers must return them as they are and leave its input unchanged, because the replay keeps using the body after a check reads it. Pinned in Task 1 by `test_as_am_rebuilds_lists_and_dicts_and_leaves_its_input`.
5. A `deviation` row of the replay map whose note links an anchor missing from `engine-deviations.md`, or a row whose verdict is not one of `replayed`, `deviation`, `left`, must fail. Pinned in Task 4 by `test_the_replay_map_has_one_row_per_scenario`.

---

## Background the engineer needs

- `tests/scenario/drive.py`: `run_am(sandbox, pin, *args)` runs `[uv, "run", "--project", str(pin.folder), "am", *args]`
  with `am_environment(sandbox)` (drops `VIRTUAL_ENV`, every `AM_` variable, sets `UV_FROZEN=1`); `run_dir(sandbox,
  run_id)` is `sandbox.data_home / "agent-manager" / "runs" / run_id`; `VERIFY_VARIABLE = "AM_VERIFY_JSON"`;
  `Pin(folder: Path, commit: str)`; `answered_ok(entry)`, `printed(entry)`.
- `tests/scenario/sandbox.py`: `build_sandbox(base, *, search_path=None)` finds `git` and `brd` on `search_path`, makes
  `base/project`, `base/data`, `base/config`, `base/state`, `base/bin` (with the stand-in `claude`), sets
  `PATH = f"{base/'bin'}{os.pathsep}{search_path}"`, and runs `brd init --name scenario-board`. `brd(sandbox, *args)`
  returns the `data` of an ok envelope. `git(env, cwd, *args)` returns stdout.
- `tests/scenario/recorder.py`: `SCENARIOS` (70 names, in record order), `CHECKS`, and `one_card_run`, which calls the
  module-global `one_card_run_failures(body)` (so patching `recorder.one_card_run_failures` changes what it calls;
  `recorder.CHECKS["one_card_run"]` still holds the original function). That check asserts the comment author `am`
  and `am-key:`; `unlit` writes `unlit` and `unlit-key:`, hence `in_am_form`.
- `tests/scenario/masking.py`: `mask(body, temp_root)`; `as_unlit(value)` renames `am-key:` → `unlit-key:`, `AM_X` →
  `UNLIT_X`, the word `am` → `unlit` with boundaries `KEY_PREFIX = (?<![A-Za-z0-9_-])am-key:`,
  `VARIABLE_PREFIX = (?<![A-Za-z0-9_])AM_(?=[A-Z])`, `PROGRAM = (?<![A-Za-z0-9_-])am(?![A-Za-z0-9_-])`, and keeps a
  whole recording's top-level `am` key untouched.
- `tests/scenario/recording.py`: `RECORDINGS_DIR`, `load(path)`, `dump(value)` (canonical text), `format_of(body)`.
- `tests/scenario/conftest.py` is autouse: it strips `GIT_*` from the test's environment and points
  `GIT_CONFIG_GLOBAL` at a file in `tmp_path`.
- The planner ran the drafts below against the real recordings before writing this plan: both scenarios replay to
  `done`, their checks pass, and the masked result equals `expected_form` exactly (zero diff lines); tests 2-7 pass in
  about 1.3 s; ruff, `xarch check --strict` and `tests/architecture` were green with all the files in place.
- `unlit runs --repo-dir <fresh sandbox>` answers `{"ok": true, "data": {"as_of_seq": 0, "runs": [], "store_id": null}}`.

## File Structure

| File | Responsibility |
|---|---|
| `tests/scenario/replay_subject.py` (new) | the subject: constants, `install_shims`, `replay_pin`, `build_replay_sandbox`, `as_am`, `in_am_form`, `REPLAYED`, `CHECK_SEAMS`, `replay` |
| `tests/scenario/replay_expected.py` (new) | `Expectation`, `SCHEMA_DESCRIPTIONS`, `EXPECTATIONS`, `expected_form` |
| `tests/scenario/test_replay_runs.py` (new) | every test of spec section 8, plus the Review Focus tests |
| `docs/project/engine-deviations.md` (modify) | two sections amended, two appended |
| `docs/project/engine-test-map/replay.md` (new) | the replay map, 70 rows |

---

### Task 1: The subject's shims, sandbox, pin and `as_am`

**Files:**
- Create: `tests/scenario/replay_subject.py`
- Create: `tests/scenario/test_replay_runs.py`

**Interfaces:**
- Consumes: `tests.scenario.drive.VERIFY_VARIABLE: str`, `tests.scenario.drive.Pin(folder: Path, commit: str)`,
  `tests.scenario.sandbox.build_sandbox(base: Path, *, search_path: str | None = None) -> Sandbox`,
  `tests.scenario.sandbox.git(env, cwd, *args) -> str`.
- Produces (in `tests/scenario/replay_subject.py`):
  - `UNLIT: Path`, `REPOSITORY: Path`, `SHIM_FOLDER = "subject"`, `RUN_TREE_LINK = "agent-manager"`,
    `UNLIT_DATA = "unlit"`, `UNLIT_VERIFY_VARIABLE = "UNLIT_VERIFY_JSON"`,
    `REPLAYED: tuple[str, ...] = ("one_card_run", "wiring_card_run")`
  - `install_shims(folder: Path, target: Path = UNLIT) -> tuple[Path, Path]` (returns `(am, brd)`)
  - `replay_pin() -> Pin`
  - `build_replay_sandbox(folder: Path) -> Sandbox`
  - `as_am(value: object) -> object`
  - `in_am_form(check: Callable[[dict], list[str]]) -> Callable[[dict], list[str]]`

- [ ] **Step 1: Write the failing tests**

Create `tests/scenario/test_replay_runs.py` with exactly:

```python
"""The replay: each replayed scenario run against `unlit` gives its recording's expected form, and the support the replay
rests on (the shims, the sandbox, the renaming back, the expectations, the replay map) does what it says."""

import copy
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from tests.scenario import drive, recording, sandbox
from tests.scenario.masking import as_unlit
from tests.scenario.replay_subject import REPLAYED, SHIM_FOLDER, as_am, build_replay_sandbox, install_shims, replay_pin

REPORTED = ("AM_VERIFY_JSON", "UNLIT_VERIFY_JSON", "REPLAY_PROBE")
"""The variables the shims' test target reports."""

TARGET_BODY = """import json
import os
import sys

print(json.dumps({"argv": sys.argv[1:], "env": {name: os.environ.get(name) for name in NAMES}}))
sys.exit(3 if sys.argv[1:2] == ["fail"] else 0)
"""


@pytest.mark.parametrize(
    "shim, args, added, code, argv, reported",
    [
        pytest.param("am", ["run", "--card", "x"], {"AM_VERIFY_JSON": '["true"]'}, 0, ["run", "--card", "x"],
                     {"AM_VERIFY_JSON": None, "UNLIT_VERIFY_JSON": '["true"]', "REPLAY_PROBE": "kept"},
                     id="am-moves-the-verify-list-to-unlit"),
        pytest.param("am", ["run"], {"AM_VERIFY_JSON": ""}, 0, ["run"],
                     {"AM_VERIFY_JSON": None, "UNLIT_VERIFY_JSON": "", "REPLAY_PROBE": "kept"},
                     id="am-keeps-an-empty-verify-list-empty"),
        pytest.param("am", ["runs"], {}, 0, ["runs"],
                     {"AM_VERIFY_JSON": None, "UNLIT_VERIFY_JSON": None, "REPLAY_PROBE": "kept"},
                     id="am-without-a-verify-list-adds-none"),
        pytest.param("am", ["run", "--verify", "git rev-parse --verify HEAD"], {}, 0,
                     ["run", "--verify", "git rev-parse --verify HEAD"],
                     {"AM_VERIFY_JSON": None, "UNLIT_VERIFY_JSON": None, "REPLAY_PROBE": "kept"},
                     id="am-hands-an-argument-with-spaces-on-whole"),
        pytest.param("am", ["fail"], {}, 3, ["fail"],
                     {"AM_VERIFY_JSON": None, "UNLIT_VERIFY_JSON": None, "REPLAY_PROBE": "kept"},
                     id="am-hands-back-the-exit-code"),
        pytest.param("brd", ["list"], {"AM_VERIFY_JSON": '["true"]'}, 0, ["list"],
                     {"AM_VERIFY_JSON": '["true"]', "UNLIT_VERIFY_JSON": None, "REPLAY_PROBE": "kept"},
                     id="brd-changes-no-variable"),
        pytest.param("brd", ["fail"], {}, 3, ["fail"],
                     {"AM_VERIFY_JSON": None, "UNLIT_VERIFY_JSON": None, "REPLAY_PROBE": "kept"},
                     id="brd-hands-back-the-exit-code"),
    ],
)
def test_the_shims_hand_unlit_the_arguments_and_the_verify_list(shim, args, added, code, argv, reported, tmp_path):
    target = tmp_path / "target"
    target.write_text(f"#!{sys.executable}\nNAMES = {REPORTED!r}\n{TARGET_BODY}", encoding="utf-8")
    target.chmod(0o755)
    am, brd = install_shims(tmp_path / SHIM_FOLDER, target=target)
    env = {name: value for name, value in os.environ.items() if name not in REPORTED}
    env.update({"REPLAY_PROBE": "kept", **added})

    completed = subprocess.run(
        [str({"am": am, "brd": brd}[shim]), *args], env=env, capture_output=True, text=True, stdin=subprocess.DEVNULL,
        check=False,
    )

    assert (completed.returncode, json.loads(completed.stdout)) == (code, {"argv": argv, "env": reported}), completed.stderr


def test_a_replay_sandbox_answers_am_and_brd_as_unlit(tmp_path):
    built = build_replay_sandbox(tmp_path)

    found = [shutil.which(name, path=built.env["PATH"]) for name in ("am", "brd")]
    listing = drive.run_am(built, replay_pin(), "runs", "--repo-dir", str(built.root))

    assert [Path(path) for path in found] == [tmp_path / SHIM_FOLDER / "am", tmp_path / SHIM_FOLDER / "brd"]
    assert drive.answered_ok(listing), drive.printed(listing)
    assert listing["envelope"]["data"]["runs"] == []
    assert sandbox.brd(built, "list") == []
    assert drive.run_dir(built, "x").parent.resolve() == (built.data_home / "unlit" / "runs").resolve()


@pytest.mark.parametrize("name", list(REPLAYED))
def test_as_am_undoes_as_unlit(name):
    loaded = recording.load(recording.RECORDINGS_DIR / f"{name}.json")

    assert as_am(as_unlit(loaded)) == loaded


@pytest.mark.parametrize(
    "text, expected",
    [
        pytest.param("unlit-key: a", "am-key: a", id="the-key-prefix"),
        pytest.param("UNLIT_RUN_ID", "AM_RUN_ID", id="a-variable"),
        pytest.param("run unlit status", "run am status", id="the-word"),
        pytest.param("unlit-docs-commit-x", "unlit-docs-commit-x", id="not-inside-a-hyphenated-name"),
        pytest.param("x_unlit", "x_unlit", id="not-after-an-underscore"),
        pytest.param("unlitted", "unlitted", id="not-inside-a-longer-word"),
        pytest.param("data/unlit/runs", "data/am/runs", id="between-slashes"),
    ],
)
def test_as_am_renames_each_form_back(text, expected):
    assert as_am(text) == expected


def test_as_am_rebuilds_lists_and_dicts_and_leaves_its_input():
    value = {"UNLIT_X": ["unlit", 3, None, True, {"unlit": 1.5}]}
    kept = copy.deepcopy(value)

    renamed = as_am(value)

    assert (renamed, value) == ({"AM_X": ["am", 3, None, True, {"am": 1.5}]}, kept)
```

(The test-target body is a string written to a file and run by the interpreter, so its `print` is not linted.)

- [ ] **Step 2: Run them to verify they fail**

Run: `uv run pytest tests/scenario/test_replay_runs.py -q`
Expected: collection error, `ModuleNotFoundError: No module named 'tests.scenario.replay_subject'`.

- [ ] **Step 3: Write the subject**

Create `tests/scenario/replay_subject.py` with exactly:

```python
"""The replay's subject: `unlit` answering every `am` and `brd` command a scenario runs, and the names a check written
for `am` reads.

A scenario runs `uv run --project <pin> am <args>`; with `replay_pin` naming this repository, whose environment holds no
`am`, `uv` finds the `am` shim first on the sandbox's `PATH`, and the shim replaces itself with `unlit`. `unlit` is only
ever reached as a process.
"""

import os
import re
import sys
from collections.abc import Callable
from pathlib import Path

from tests.scenario.drive import VERIFY_VARIABLE, Pin
from tests.scenario.sandbox import Sandbox, build_sandbox, git

UNLIT = Path(sys.executable).with_name("unlit")
"""The `unlit` entry point of this interpreter's environment."""

REPOSITORY = Path(__file__).parents[2]
"""This repository's root: the project `uv run --project` is given in place of the pinned `am`."""

SHIM_FOLDER = "subject"
"""The folder, beside the sandbox in the replay's temporary folder, holding the `am` and `brd` shims."""

RUN_TREE_LINK = "agent-manager"
"""The name under the sandbox's data folder that `drive.run_dir` reads, linked to `unlit`'s data folder."""

UNLIT_DATA = "unlit"
"""`unlit`'s folder under the sandbox's data folder."""

UNLIT_VERIFY_VARIABLE = "UNLIT_VERIFY_JSON"
"""The variable `unlit` reads the verification list from, which the `am` shim sets from `VERIFY_VARIABLE`."""

REPLAYED: tuple[str, ...] = ("one_card_run", "wiring_card_run")
"""The scenarios the replay runs and compares with their recordings."""

AM_SHIM = """import os
import sys

target = {target!r}
environment = dict(os.environ)
if {source!r} in environment:
    environment[{renamed!r}] = environment.pop({source!r})
os.execve(target, [target, *sys.argv[1:]], environment)
"""

BRD_SHIM = """import os
import sys

target = {target!r}
os.execve(target, [target, *sys.argv[1:]], dict(os.environ))
"""

KEY_PREFIX = re.compile(r"(?<![A-Za-z0-9_-])unlit-key:")
VARIABLE_PREFIX = re.compile(r"(?<![A-Za-z0-9_])UNLIT_(?=[A-Z])")
PROGRAM = re.compile(r"(?<![A-Za-z0-9_-])unlit(?![A-Za-z0-9_-])")


def _write_shim(path: Path, source: str) -> Path:
    path.write_text(f"#!{sys.executable}\n{source}", encoding="utf-8")
    path.chmod(0o755)
    return path


def install_shims(folder: Path, target: Path = UNLIT) -> tuple[Path, Path]:
    """Write the executables `folder / "am"` and `folder / "brd"`, making `folder` if missing, and return them.

    Each replaces itself with `target`, its own arguments after `target`, in the same working folder. `brd` keeps its
    environment; `am` moves a present `AM_VERIFY_JSON` to `UNLIT_VERIFY_JSON`, an empty value kept empty, and changes
    nothing else.
    """
    folder.mkdir(parents=True, exist_ok=True)
    am = _write_shim(
        folder / "am", AM_SHIM.format(target=str(target), source=VERIFY_VARIABLE, renamed=UNLIT_VERIFY_VARIABLE)
    )
    brd = _write_shim(folder / "brd", BRD_SHIM.format(target=str(target)))
    return am, brd


def replay_pin() -> Pin:
    """This repository and the full sha of its `HEAD`, standing where a scenario expects the pinned `am`."""
    return Pin(REPOSITORY, git(os.environ, REPOSITORY, "rev-parse", "HEAD").strip())


def build_replay_sandbox(folder: Path) -> Sandbox:
    """A sandbox under `folder / "sandbox"` whose `am` and `brd` are the shims of `folder / SHIM_FOLDER`.

    Its `PATH` is the stand-in's folder, then the shims, then the inherited `PATH`, so an installed `am` or `brd` is
    never reached. Its data folder holds `agent-manager`, a relative link to `unlit`, so a scenario reading `am`'s run
    tree reads `unlit`'s.
    """
    shims = folder / SHIM_FOLDER
    install_shims(shims)
    data = folder / "sandbox" / "data"
    data.mkdir(parents=True, exist_ok=True)
    (data / RUN_TREE_LINK).symlink_to(UNLIT_DATA, target_is_directory=True)
    return build_sandbox(folder / "sandbox", search_path=f"{shims}{os.pathsep}{os.environ['PATH']}")


def _as_am_text(text: str) -> str:
    text = KEY_PREFIX.sub("am-key:", text)
    text = VARIABLE_PREFIX.sub("AM_", text)
    return PROGRAM.sub("am", text)


def as_am(value: object) -> object:
    """`value` with `masking.as_unlit`'s renaming undone in every string and key: `unlit-key:` to `am-key:`, `UNLIT_X` to
    `AM_X`, the word `unlit` to `am`, with `as_unlit`'s boundaries.

    Lists and dicts are rebuilt, other values returned as they are; `value` is not changed.
    """
    if isinstance(value, str):
        return _as_am_text(value)
    if isinstance(value, list):
        return [as_am(item) for item in value]
    if isinstance(value, dict):
        return {_as_am_text(key): as_am(item) for key, item in value.items()}
    return value


def in_am_form(check: Callable[[dict], list[str]]) -> Callable[[dict], list[str]]:
    """`check` run over its body renamed back with `as_am`."""
    return lambda body: check(as_am(body))
```

Notes: `#!` sits inside a string literal, so the `no-comments` guard does not see it (`sandbox.install_stand_in` does
the same). `os.execve` keeps the working folder and makes the pid `uv` waits for `unlit`'s, so `drive.kill_am`'s group
kill reaches it.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/scenario/test_replay_runs.py -q`
Expected: `18 passed` (7 shim rows, 1 sandbox, 2 inverse, 7 string rows, 1 rebuild).

- [ ] **Step 5: Lint and architecture**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: `All checks passed!` and `OK: no violations`.

- [ ] **Step 6: Commit**

```bash
git add tests/scenario/replay_subject.py tests/scenario/test_replay_runs.py
git commit -m "test(scenario): the replay's subject: am and brd shims that exec unlit, its sandbox and as_am"
```

---

### Task 2: The expected form and its deviations

**Files:**
- Create: `tests/scenario/replay_expected.py`
- Modify: `tests/scenario/test_replay_runs.py` (imports, two helpers, three tests)
- Modify: `docs/project/engine-deviations.md:30-34` (datetime section), `:632-633` (walk-seeds section), end of file
  (two new sections)

**Interfaces:**
- Consumes: `tests.scenario.recording.load`, `recording.RECORDINGS_DIR`, `tests.scenario.masking.as_unlit`;
  `tests.scenario.replay_subject.REPLAYED`, `REPOSITORY` (Task 1).
- Produces (in `tests/scenario/replay_expected.py`):
  - `@dataclass(frozen=True) class Expectation: name: str; deviation: str; rewrite: Callable[[object], object]`
  - `SCHEMA_DESCRIPTIONS: tuple[tuple[str, str], ...]` (7 pairs, `(am text, unlit text)`)
  - `EXPECTATIONS: tuple[Expectation, ...]` with names, in order, `run-tree`, `iso-datetime`, `repo-docs-root`,
    `result-schemas`
  - `expected_form(name: str) -> dict`

- [ ] **Step 1: Write the failing tests**

In `tests/scenario/test_replay_runs.py`, replace the import block (from `import copy` through the
`from tests.scenario.replay_subject import ...` line) with:

```python
import copy
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from tests.scenario import drive, recording, sandbox
from tests.scenario.masking import as_unlit
from tests.scenario.replay_expected import EXPECTATIONS, SCHEMA_DESCRIPTIONS
from tests.scenario.replay_subject import (
    REPLAYED,
    REPOSITORY,
    SHIM_FOLDER,
    as_am,
    build_replay_sandbox,
    install_shims,
    replay_pin,
)
```

Directly after the `TARGET_BODY = """..."""` constant, add:

```python
DEVIATIONS = REPOSITORY / "docs" / "project" / "engine-deviations.md"
"""The document whose sections decide every expectation."""


def _anchors(text: str) -> set[str]:
    return {re.sub(r"[^\w\- ]", "", line[3:].strip().lower()).replace(" ", "-") for line in text.splitlines() if line.startswith("## ")}


def _strings(value: object) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        return [text for item in value for text in _strings(item)]
    if isinstance(value, dict):
        return [text for key, item in value.items() for text in [key, *_strings(item)]]
    return []
```

(`_anchors` is GitHub's heading anchor: lower case, every character other than a word character, `-` or space dropped,
spaces to `-`. "The run tree lies in `unlit`'s data folder" becomes `the-run-tree-lies-in-unlits-data-folder`.)

Append at the end of the file:

```python
CRITIC_AM, CRITIC_UNLIT = SCHEMA_DESCRIPTIONS[3]


@pytest.mark.parametrize(
    "name, before, after",
    [
        pytest.param("run-tree", "<tmp>/sandbox/data/agent-manager/runs/x", "<tmp>/sandbox/data/unlit/runs/x",
                     id="run-tree-rewrites-the-run-tree"),
        pytest.param("run-tree", "<tmp>/sandbox/agent-manager", "<tmp>/sandbox/agent-manager",
                     id="run-tree-leaves-another-agent-manager"),
        pytest.param("iso-datetime", {"started_at": "<time:3:space-offset>"}, {"started_at": "<time:3:iso-offset>"},
                     id="iso-datetime-rewrites-a-started-at"),
        pytest.param("iso-datetime", {"at": "<time:3:space-offset>"}, {"at": "<time:3:space-offset>"},
                     id="iso-datetime-leaves-another-key"),
        pytest.param("repo-docs-root",
                     "## repo_docs\nno CLAUDE.md or AGENTS.md at <tmp>/sandbox/project/.claude/worktrees/m1/task-subtask-<uuid8:3>\n",
                     "## repo_docs\nno CLAUDE.md or AGENTS.md at <tmp>/sandbox/project\n",
                     id="repo-docs-root-rewrites-the-worktree"),
        pytest.param("repo-docs-root", "no CLAUDE.md or AGENTS.md at <tmp>/sandbox/project\n",
                     "no CLAUDE.md or AGENTS.md at <tmp>/sandbox/project\n", id="repo-docs-root-leaves-the-repository"),
        pytest.param("result-schemas", [f'"description": "{CRITIC_AM}"'], [f'"description": "{CRITIC_UNLIT}"'],
                     id="result-schemas-rewrites-an-am-description"),
        pytest.param("result-schemas", ["The `critic` phase's result file."], ["The `critic` phase's result file."],
                     id="result-schemas-leaves-an-unrelated-string"),
    ],
)
def test_each_expectation_rewrites_only_its_form(name, before, after):
    expectation = {each.name: each for each in EXPECTATIONS}[name]
    kept = copy.deepcopy(before)

    rewritten = expectation.rewrite(before)

    assert (rewritten, before) == (after, kept)


def test_each_expectation_names_a_section_of_the_deviations():
    anchors = _anchors(DEVIATIONS.read_text(encoding="utf-8"))

    assert [each.deviation for each in EXPECTATIONS if each.deviation not in anchors] == []


def test_every_schema_description_pair_is_found_in_a_replayed_recording():
    texts = [
        text for name in REPLAYED for text in _strings(as_unlit(recording.load(recording.RECORDINGS_DIR / f"{name}.json")))
    ]

    assert [am_text for am_text, _ in SCHEMA_DESCRIPTIONS if not any(am_text in text for text in texts)] == []
```

- [ ] **Step 2: Run them to verify they fail**

Run: `uv run pytest tests/scenario/test_replay_runs.py -q`
Expected: collection error, `ModuleNotFoundError: No module named 'tests.scenario.replay_expected'`.

- [ ] **Step 3: Write the expected form**

Create `tests/scenario/replay_expected.py` with exactly the text below. The `SCHEMA_DESCRIPTIONS` literals are exact:
the `am` side is each `description` as it stands inside a brief's embedded JSON once the recording is loaded (so a
JSON `\n` is the two characters backslash and `n`, written `\\n` in Python, and a JSON `\"` is written `\\\"`); the
`unlit` side is `json.dumps(<Model>.model_json_schema()["description"])[1:-1]` for `Verification`, `ExploreResult`,
`SpecResult`, `CriticResult`, `PlanResult`, `ImplementResult`, `ReviewResult` of
`unlit/modules/workflow/domain/results.py`. Do not retype them; copy them.

```python
"""The form a replayed scenario must take: its recording renamed for `unlit`, with each decided difference applied.

`expected_form` reads a recording and never writes it. Each `Expectation` names the section of
`docs/project/engine-deviations.md` that decides it; its rewrite returns a new value and leaves its input unchanged, and
a rewrite that matches nothing changes nothing.
"""

import re
from collections.abc import Callable
from dataclasses import dataclass

from tests.scenario import recording
from tests.scenario.masking import as_unlit


@dataclass(frozen=True)
class Expectation:
    """One decided difference: its name, the heading anchor of the deviation that decides it, and its rewrite."""

    name: str
    deviation: str
    rewrite: Callable[[object], object]


AM_RUN_TREE = "<tmp>/sandbox/data/agent-manager/"
"""Where a recording names `am`'s run tree."""

UNLIT_RUN_TREE = "<tmp>/sandbox/data/unlit/"
"""Where `unlit` keeps the run tree, as the replay masks it."""

TIMED_KEYS = frozenset({"started_at", "ended_at"})
"""The keys whose time a recording holds in the space form and `unlit` prints in the `T` form."""

SPACE_OFFSET = re.compile(r"<time:(?P<rank>\d+):space-offset>")
"""A masked time in the space form with an offset, as a whole string."""

WORKTREE_DOCS_ROOT = re.compile(r"(?P<root>no CLAUDE\.md or AGENTS\.md at <tmp>/sandbox/project)/\.claude/worktrees/[^\n]*")
"""The `repo_docs` line of a brief that names the worktree, up to the end of its line."""

SCHEMA_DESCRIPTIONS: tuple[tuple[str, str], ...] = (
    (
        "What Explore reports about how this repo is verified (addendum R1).",
        "What the explore phase reports about how the repository is verified.",
    ),
    ("The `explore` phase's result file.", "The explore phase's result file."),
    (
        "The `spec` phase's result file.\\n\\n`PlanResult`'s shape minus `self_reviewed`: nothing asks the spec author to"
        "\\nself-review, so a result claiming it is an unknown key. `path` is what the\\nagent says it wrote; "
        "`walk._document_paths` still derives `spec_path` from\\nthe phase's `writes:` template, so this field is the "
        "agent's claim on record\\nrather than the engine's input. No `serialization_alias` on either field: no\\nreducer "
        "in `steps/reducers.py` reads a spec result, so there is no camelCase\\nport to honour.",
        "The spec phase's result file: the path the agent says it wrote, and an optional note.",
    ),
    (
        "The `validate_spec` and `validate_plan` phases' result file.",
        "The validate_spec and validate_plan phases' result file.",
    ),
    (
        "The `plan` phase's result file.\\n\\nNo `skill_invoked`: D6 inlines the planning methodology into the prompt, so"
        "\\nthere is no skill invocation left to report.",
        "The plan phase's result file.",
    ),
    (
        "The `implement` phase's result file.\\n\\n`plan_hash` carries no format constraint: `reducers.is_plan_hash` owns "
        "the\\n\\\"8 lowercase hex characters\\\" judgement, and a malformed hash has to reach\\nthat gate as data rather than "
        "dying here.",
        "The implement phase's result file.\\n\\nplan_hash is any string; whether it is a well-formed plan hash is a gate's "
        "judgement, not this model's.",
    ),
    (
        "The `review` phase's result file.\\n\\n`commit_count` and `tagged_count` carry camelCase serialisation aliases"
        "\\nbecause `reducers.review_gate` reads `commitCount`/`taggedCount` off the\\ndumped mapping (lines 187-188) -- "
        "that port is a behavioural specification\\nand does not move. Serialisation only: validation stays snake_case, "
        "so the\\nJSON Schema embedded in the agent's prompt names exactly one spelling.",
        "The review phase's result file.\\n\\nValidation reads snake_case only; a dump with by_alias=True writes "
        "commit_count and tagged_count as commitCount and\\ntaggedCount.",
    ),
)
"""Each `(am text, unlit text)` of a result model's description as it stands inside a brief's embedded JSON schema."""


def _in_strings(change: Callable[[str], str]) -> Callable[[object], object]:
    def rewrite(value: object) -> object:
        if isinstance(value, str):
            return change(value)
        if isinstance(value, list):
            return [rewrite(item) for item in value]
        if isinstance(value, dict):
            return {change(key): rewrite(item) for key, item in value.items()}
        return value

    return rewrite


def _run_tree(text: str) -> str:
    return text.replace(AM_RUN_TREE, UNLIT_RUN_TREE)


def _iso_datetimes(value: object) -> object:
    if isinstance(value, list):
        return [_iso_datetimes(item) for item in value]
    if not isinstance(value, dict):
        return value
    rebuilt: dict[str, object] = {}
    for key, item in value.items():
        found = SPACE_OFFSET.fullmatch(item) if key in TIMED_KEYS and isinstance(item, str) else None
        rebuilt[key] = f"<time:{found['rank']}:iso-offset>" if found is not None else _iso_datetimes(item)
    return rebuilt


def _repo_docs_root(text: str) -> str:
    return WORKTREE_DOCS_ROOT.sub(r"\g<root>", text)


def _result_schemas(text: str) -> str:
    for am_text, unlit_text in SCHEMA_DESCRIPTIONS:
        text = text.replace(am_text, unlit_text)
    return text


EXPECTATIONS: tuple[Expectation, ...] = (
    Expectation("run-tree", "the-run-tree-lies-in-unlits-data-folder", _in_strings(_run_tree)),
    Expectation("iso-datetime", "every-datetime-prints-as-iso-8601-with-a-t", _iso_datetimes),
    Expectation("repo-docs-root", "the-walk-seeds-repo_documents-through-the-reader", _in_strings(_repo_docs_root)),
    Expectation("result-schemas", "a-result-schemas-descriptions-state-the-contract", _in_strings(_result_schemas)),
)
"""Every decided difference between a recording and its replay, in the order `expected_form` applies them."""


def expected_form(name: str) -> dict:
    """The recording of the scenario `name`, renamed with `as_unlit`, without its `am` key, with each of `EXPECTATIONS`
    applied in order."""
    renamed = as_unlit(recording.load(recording.RECORDINGS_DIR / f"{name}.json"))
    value: object = {key: item for key, item in renamed.items() if key != "am"}
    for expectation in EXPECTATIONS:
        value = expectation.rewrite(value)
    return value
```

- [ ] **Step 4: Run the tests; only the deviation-anchor test still fails**

Run: `uv run pytest tests/scenario/test_replay_runs.py -q`
Expected: `1 failed, 27 passed`; the failure is `test_each_expectation_names_a_section_of_the_deviations`, listing
`['the-run-tree-lies-in-unlits-data-folder', 'a-result-schemas-descriptions-state-the-contract']` (the two sections
not yet written).

- [ ] **Step 5: Amend the datetime section of `docs/project/engine-deviations.md`**

Replace exactly:

```markdown
- **Differs from.** The recordings that mask those values as `<time:N:space-offset>`: `contract_runs`, `contract_status`
  and the other `contract_*` and `board_*` recordings holding a `runs` or `status` read (3,593 values in all).
- **Commit.** `265c5ed`.
- **Milestone 5.** The replay must expect the `T` form where a recording holds the space form for `started_at` and
  `ended_at`.
```

with:

```markdown
- **Differs from.** The recordings that mask those values as `<time:N:space-offset>`: `contract_runs`, `contract_status`
  and the other `contract_*` and `board_*` recordings holding a `runs` or `status` read (3,593 values in all), and
  `one_card_run` (`one_card_run.json:2595`) and `wiring_card_run` (`wiring_card_run.json:291`), 30 values each.
- **Commit.** `265c5ed`.
- **Milestone 5.** The replay must expect the `T` form where a recording holds the space form for `started_at` and
  `ended_at` (`replay_expected.py`, `iso-datetime`).
```

- [ ] **Step 6: Amend the walk-seeds section**

In the section `## The walk seeds \`repo_documents\` through the reader`, replace exactly:

```markdown
- **Milestone 5.** The replay expects the documents as they were when the walk started; a recording whose worktree
  holds documents that differ from the repository's would show the repository's.
```

with:

```markdown
- **Milestone 5.** The replay expects the documents as they were when the walk started; a recording whose worktree
  holds documents that differ from the repository's would show the repository's. When a fresh walk finds no documents,
  the brief's `## repo_docs` line names the repository (`--repo-dir`) where the recording names the worktree
  (`one_card_run.json:2076`, `wiring_card_run.json:2199`; `replay_expected.py`, `repo-docs-root`).
```

- [ ] **Step 7: Append the two new sections**

The file ends with `- **Milestone 5.** No recording holds either type; the replay expects nothing.` and a newline.
Append (one blank line before the first heading):

```markdown

## The run tree lies in `unlit`'s data folder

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

## A result schema's descriptions state the contract

- **`am`.** A result model's docstring is the `description` of the JSON schema embedded in every agent brief, and those
  docstrings carry `am`'s implementation notes: `reducers.review_gate ... (lines 187-188)`, `walk._document_paths`,
  `addendum R1`, `D6`. An agent is shown notes about the engine's code that mean nothing to it.
- **`unlit`.** The models of `unlit/modules/workflow/domain/results.py` state the contract only (this repository's
  docstring rule), so the embedded schemas carry those texts.
- **Differs from.** Every brief of every recording with a phase result: `one_card_run.json:2005` (8 lines),
  `wiring_card_run.json:2128` (8 lines). P3 §5 l. 118-119 ("No other word changes") speaks of the role files; the
  embedded schema is text shown to agents too, so this is flagged for the maintainer (card `77cfa7d5`'s spec, section
  10, call 3).
- **Commit.** `48ae9e1` (milestone 1, which made the result models).
- **Milestone 5.** The replay expects each `unlit` description where the recording holds `am`'s
  (`replay_expected.py`, `SCHEMA_DESCRIPTIONS`).
```

- [ ] **Step 8: Run the tests to verify they pass**

Run: `uv run pytest tests/scenario/test_replay_runs.py -q`
Expected: `28 passed`.

- [ ] **Step 9: Lint and architecture**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: `All checks passed!` and `OK: no violations`.

- [ ] **Step 10: Commit**

```bash
git add tests/scenario/replay_expected.py tests/scenario/test_replay_runs.py docs/project/engine-deviations.md
git commit -m "test(scenario): the replay's expected form, its four expectations and their deviations"
```

---

### Task 3: `replay` and the proof on `one_card_run` and `wiring_card_run`

**Files:**
- Modify: `tests/scenario/replay_subject.py` (imports; append `CHECK_SEAMS` and `replay`)
- Modify: `tests/scenario/test_replay_runs.py` (imports, one constant, one test)

**Interfaces:**
- Consumes: `recorder.SCENARIOS: dict[str, Callable[[Sandbox, Pin], dict]]`, `recorder.CHECKS`,
  `recorder.one_card_run_failures`, `masking.mask(body: dict, temp_root: Path) -> dict`,
  `recording.format_of(body: dict) -> int`, `recording.dump`; from Task 1 `build_replay_sandbox`, `replay_pin`,
  `in_am_form`, `as_am`, `REPLAYED`; from Task 2 `expected_form`.
- Produces: `CHECK_SEAMS: dict[str, tuple[ModuleType, str]]`, `replay(name: str, folder: Path) -> dict`.

- [ ] **Step 1: Write the failing test**

In `tests/scenario/test_replay_runs.py`, replace the import block with:

```python
import copy
import difflib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from tests.scenario import drive, recorder, recording, sandbox
from tests.scenario.masking import as_unlit
from tests.scenario.replay_expected import EXPECTATIONS, SCHEMA_DESCRIPTIONS, expected_form
from tests.scenario.replay_subject import (
    CHECK_SEAMS,
    REPLAYED,
    REPOSITORY,
    SHIM_FOLDER,
    as_am,
    build_replay_sandbox,
    in_am_form,
    install_shims,
    replay,
    replay_pin,
)
```

Directly before the `REPORTED = ...` constant, add:

```python
DIFF_LINES = 200
"""The most lines of the diff between the expected form and the replay a failure shows."""
```

Directly before `@pytest.mark.parametrize(\n    "shim, args, added, code, argv, reported",` (the first test), add:

```python
@pytest.mark.parametrize("name", list(REPLAYED))
def test_the_replay_matches_its_recording(name, tmp_path, monkeypatch):
    for module, attribute in [CHECK_SEAMS[name]] if name in CHECK_SEAMS else []:
        monkeypatch.setattr(module, attribute, in_am_form(getattr(module, attribute)))

    value = replay(name, tmp_path)

    assert recorder.CHECKS[name](as_am(value)) == []
    expected, replayed = recording.dump(expected_form(name)), recording.dump(value)
    diff = difflib.unified_diff(expected.splitlines(), replayed.splitlines(), "expected", "replay", lineterm="")
    assert replayed == expected, "\n".join(list(diff)[:DIFF_LINES])
```

(`recorder.CHECKS["one_card_run"]` keeps the original check, which reads `am`'s names; it is given `as_am(value)`.
The patch is what `recorder.one_card_run` calls during the run, on the raw body; `monkeypatch` undoes it after the
test.)

- [ ] **Step 2: Run it to verify it fails**

Run: `uv run pytest tests/scenario/test_replay_runs.py -q`
Expected: collection error, `ImportError: cannot import name 'CHECK_SEAMS' from 'tests.scenario.replay_subject'`.

- [ ] **Step 3: Write `CHECK_SEAMS` and `replay`**

In `tests/scenario/replay_subject.py`, replace the import block with:

```python
import os
import re
import sys
from collections.abc import Callable
from pathlib import Path
from types import ModuleType

from tests.scenario import masking, recorder, recording
from tests.scenario.drive import VERIFY_VARIABLE, Pin
from tests.scenario.sandbox import Sandbox, build_sandbox, git
```

Append at the end of the file:

```python
CHECK_SEAMS: dict[str, tuple[ModuleType, str]] = {"one_card_run": (recorder, "one_card_run_failures")}
"""Each replayed scenario whose function calls its own check through a module attribute and whose check reads `am`'s
names, to that `(module, attribute)`: the replay sets it to `in_am_form` of itself while the scenario runs."""


def replay(name: str, folder: Path) -> dict:
    """Run the scenario `name` in a replay sandbox under `folder` and return its masked body stamped with `format` and
    `scenario`, as a recording is, without `am`.

    `folder` is the temporary root the mask is given. A `RecordingError`, `SandboxError` or `MaskError` the scenario
    raises propagates.
    """
    body = recorder.SCENARIOS[name](build_replay_sandbox(folder), replay_pin())
    masked = masking.mask(body, folder)
    return {**masked, "format": recording.format_of(masked), "scenario": name}
```

- [ ] **Step 4: Run the proof**

Run: `timeout 1800 uv run pytest tests/scenario/test_replay_runs.py -q`
Expected: `30 passed` (the two replay rows take a few minutes; the planner's run of the same code matched with zero
diff lines).

- [ ] **Step 5: If a replay row fails, classify each difference by spec section 6 before changing anything**

Read the failure's diff (`--- expected` / `+++ replay`). For each difference not removed by `EXPECTATIONS`:
1. `unlit` departs from `am` with no decision (no section of `engine-deviations.md`, nothing in P3 §5): it is an
   `unlit` defect. Write a failing test in the owning module's tests (find the tier with `uv run xarch where <path>`),
   fix the module under `unlit/`, re-run. Name the fix in that scenario's replay-map note in Task 4.
2. `am`'s output is obviously wrong: add a `## ...` section to `docs/project/engine-deviations.md` in the format of
   Task 2 Step 7, add an `Expectation` whose `deviation` is that heading's anchor to `EXPECTATIONS`, add a row pair to
   `test_each_expectation_rewrites_only_its_form`, and link the section from the row's note in Task 4.
3. A placeholder hides a value that differs in meaning: never edit `masking.py`; write a numbered entry under
   `## Findings` in `replay.md` (Task 4) ending with the sentence `Milestone 5, the maintainer's call.`
4. It can only pass by changing the event line, the envelope or an exit code: stop the card and report it.
A `RecordingError` raised by the scenario itself (its own check failed during the run) is classified the same way from
its message. Never widen a mask, loosen a check or edit a recording.

- [ ] **Step 6: Lint and architecture**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: `All checks passed!` and `OK: no violations`.

- [ ] **Step 7: Commit**

```bash
git add tests/scenario/replay_subject.py tests/scenario/test_replay_runs.py
git commit -m "test(scenario): replay one_card_run and wiring_card_run against unlit and match their recordings"
```

---

### Task 4: The replay map

**Files:**
- Create: `docs/project/engine-test-map/replay.md`
- Modify: `tests/scenario/test_replay_runs.py` (constants, one helper, one test)

**Interfaces:**
- Consumes: `recorder.SCENARIOS` (70 keys), `REPLAYED`, `_anchors`, `DEVIATIONS`, `REPOSITORY`.
- Produces: the map file the gate meta-tests `tests/architecture/test_map_rows_name_real_tests.py` and
  `tests/architecture/test_findings_name_their_closing.py` read.

- [ ] **Step 1: Write the failing test**

In `tests/scenario/test_replay_runs.py`, directly after the `DEVIATIONS = ...` constant and its docstring, add:

```python
REPLAY_MAP = REPOSITORY / "docs" / "project" / "engine-test-map" / "replay.md"
"""The replay map: one row per scenario."""

VERDICTS = frozenset({"replayed", "deviation", "left"})
"""The verdicts a row of the replay map may hold."""

LEFT_NOTE = re.compile(r"card 03\.5\.9\.[2-7], ")
"""How a `left` row's note starts: the card of S9 that replays it."""

DEVIATION_LINK = re.compile(r"\(\.\./engine-deviations\.md#(?P<anchor>[^)\s]+)\)")
"""A link from the replay map into a section of `engine-deviations.md`."""
```

Directly after the `_strings` helper, add:

```python
def _map_rows() -> list[dict[str, str]]:
    lines = REPLAY_MAP.read_text(encoding="utf-8").split("\n## Scenarios\n", 1)[1].split("\n## ", 1)[0].splitlines()
    table = [line for line in lines if line.startswith("|")]
    header = [cell.strip().replace("`", "") for cell in table[0].strip("|").split("|")]
    return [dict(zip(header, (cell.strip() for cell in line.strip("|").split("|")), strict=True)) for line in table[2:]]
```

Append at the end of the file:

```python
def test_the_replay_map_has_one_row_per_scenario():
    rows = _map_rows()
    anchors = _anchors(DEVIATIONS.read_text(encoding="utf-8"))

    assert [row["scenario"].strip("`") for row in rows] == list(recorder.SCENARIOS)
    assert [row["verdict"] for row in rows if row["verdict"] not in VERDICTS] == []
    assert tuple(row["scenario"].strip("`") for row in rows if row["verdict"] != "left") == REPLAYED
    assert [row["scenario"] for row in rows if row["verdict"] == "left" and not LEFT_NOTE.match(row["note"])] == []
    linked = [found["anchor"] for row in rows if row["verdict"] == "deviation" for found in DEVIATION_LINK.finditer(row["note"])]
    assert linked != [] and [anchor for anchor in linked if anchor not in anchors] == []
```

- [ ] **Step 2: Run it to verify it fails**

Run: `uv run pytest tests/scenario/test_replay_runs.py -q -k replay_map`
Expected: `FileNotFoundError` for `docs/project/engine-test-map/replay.md`.

- [ ] **Step 3: Write the map**

Create `docs/project/engine-test-map/replay.md` with exactly the text below (72 table lines: header, separator, 70
rows in `recorder.SCENARIOS` order; group of each `left` row by first match: `story_detached_*`,
`detached_milestone*`, `live_*`, `signals_*`, `timeout_*` → 03.5.9.6; `detached_board*`, `board_*` → 03.5.9.5;
`contract_*`, `feed_*` → 03.5.9.2; `wiring_*`, `integrate_*` → 03.5.9.3; `milestone_*`, `story_*`, `parallel_*`,
`resume_killed_milestone` → 03.5.9.4; `multi_*`, `store_*` → 03.5.9.7; counts 20, 10 left of 12, 9, 12, 10, 7). If
Task 3 Step 5 added a deviation, a fix or a finding, add it to the affected row's note or to `## Findings` as that
step says.

````markdown
# Replay map: the scenario recordings

Source: card `77cfa7d5`, the recordings of milestone 0 (`tests/scenario/recordings/`), milestone 5 design §7.

A row is proved by `replay` (`tests/scenario/replay_subject.py`): the scenario's own function runs unchanged against
`unlit`, where it ran `am`, its own check passes over the result renamed back to `am`'s names, and the masked result
equals `expected_form` (`tests/scenario/replay_expected.py`): the recording after `as_unlit`, with each decided
difference of `docs/project/engine-deviations.md` applied. Run one row with
`uv run pytest tests/scenario -k <scenario> -q`. A row is `replayed` when the replay equals the recording renamed,
`deviation` when it equals it only with the linked deviations applied, and `left` when no card has replayed it yet, with
the card that will.

## Findings

None: the replays of this card show no difference that a mask hid.

## Scenarios

| scenario | verdict | `unlit` test | note |
|---|---|---|---|
| `one_card_run` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[one_card_run]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t), [repo docs root](../engine-deviations.md#the-walk-seeds-repo_documents-through-the-reader), [result schemas](../engine-deviations.md#a-result-schemas-descriptions-state-the-contract) |
| `wiring_card_run` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[wiring_card_run]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t), [repo docs root](../engine-deviations.md#the-walk-seeds-repo_documents-through-the-reader), [result schemas](../engine-deviations.md#a-result-schemas-descriptions-state-the-contract) |
| `wiring_critic_spec_once` | left | | card 03.5.9.3, one-card, wiring and integrate |
| `wiring_critic_plan_once` | left | | card 03.5.9.3, one-card, wiring and integrate |
| `wiring_critic_spec_twice` | left | | card 03.5.9.3, one-card, wiring and integrate |
| `wiring_critic_both_once` | left | | card 03.5.9.3, one-card, wiring and integrate |
| `wiring_ignored_documents` | left | | card 03.5.9.3, one-card, wiring and integrate |
| `wiring_usage_limit_far` | left | | card 03.5.9.3, one-card, wiring and integrate |
| `wiring_usage_limit_waited` | left | | card 03.5.9.3, one-card, wiring and integrate |
| `story_blocked_refused` | left | | card 03.5.9.4, milestone, story and parallel |
| `story_two_in_sequence` | left | | card 03.5.9.4, milestone, story and parallel |
| `story_detached_pause_resume` | left | | card 03.5.9.6, live, detached and signals |
| `feed_snapshot_race` | left | | card 03.5.9.2, contract and feed |
| `feed_cursor_above_head` | left | | card 03.5.9.2, contract and feed |
| `feed_cursor_at_head` | left | | card 03.5.9.2, contract and feed |
| `feed_replaced_larger` | left | | card 03.5.9.2, contract and feed |
| `feed_replaced_smaller` | left | | card 03.5.9.2, contract and feed |
| `feed_from_now` | left | | card 03.5.9.2, contract and feed |
| `feed_refusals` | left | | card 03.5.9.2, contract and feed |
| `feed_since_seq_resume` | left | | card 03.5.9.2, contract and feed |
| `milestone_review_fail_relaunch` | left | | card 03.5.9.4, milestone, story and parallel |
| `milestone_card_killed_in_plan` | left | | card 03.5.9.4, milestone, story and parallel |
| `milestone_parked_continues` | left | | card 03.5.9.4, milestone, story and parallel |
| `resume_killed_milestone` | left | | card 03.5.9.4, milestone, story and parallel |
| `parallel_two_lanes` | left | | card 03.5.9.4, milestone, story and parallel |
| `parallel_one_lane` | left | | card 03.5.9.4, milestone, story and parallel |
| `parallel_relaunch_after_escalation` | left | | card 03.5.9.4, milestone, story and parallel |
| `board_two_independent` | left | | card 03.5.9.5, board |
| `board_blocked_pair` | left | | card 03.5.9.5, board |
| `board_escalated_blocks_dependent` | left | | card 03.5.9.5, board |
| `board_one_slot` | left | | card 03.5.9.5, board |
| `board_claim_refused` | left | | card 03.5.9.5, board |
| `board_two_blockers_refused` | left | | card 03.5.9.5, board |
| `board_stacks_on_blocker` | left | | card 03.5.9.5, board |
| `board_three_chain` | left | | card 03.5.9.5, board |
| `board_relaunch_stacks` | left | | card 03.5.9.5, board |
| `board_down_comments` | left | | card 03.5.9.5, board |
| `integrate_clean` | left | | card 03.5.9.3, one-card, wiring and integrate |
| `integrate_conflict_resolved` | left | | card 03.5.9.3, one-card, wiring and integrate |
| `integrate_red_suite` | left | | card 03.5.9.3, one-card, wiring and integrate |
| `detached_milestone` | left | | card 03.5.9.6, live, detached and signals |
| `detached_board` | left | | card 03.5.9.5, board |
| `detached_milestone_pause_resume` | left | | card 03.5.9.6, live, detached and signals |
| `detached_board_pause_resume` | left | | card 03.5.9.5, board |
| `live_pause_resume` | left | | card 03.5.9.6, live, detached and signals |
| `live_cancel_relaunch` | left | | card 03.5.9.6, live, detached and signals |
| `live_reset_relaunch` | left | | card 03.5.9.6, live, detached and signals |
| `signals_unisolated_detached` | left | | card 03.5.9.6, live, detached and signals |
| `signals_bwrap_foreground` | left | | card 03.5.9.6, live, detached and signals |
| `signals_bwrap_detached` | left | | card 03.5.9.6, live, detached and signals |
| `timeout_killed_and_resumed` | left | | card 03.5.9.6, live, detached and signals |
| `multi_repo_dir_refused` | left | | card 03.5.9.7, multi-process and store |
| `multi_claimed_card_refused` | left | | card 03.5.9.7, multi-process and store |
| `multi_two_prefixes` | left | | card 03.5.9.7, multi-process and store |
| `multi_prefix_in_use_refused` | left | | card 03.5.9.7, multi-process and store |
| `multi_resume_takes_over` | left | | card 03.5.9.7, multi-process and store |
| `store_two_processes_in_order` | left | | card 03.5.9.7, multi-process and store |
| `store_busy_exit_3` | left | | card 03.5.9.7, multi-process and store |
| `contract_am` | left | | card 03.5.9.2, contract and feed |
| `contract_run` | left | | card 03.5.9.2, contract and feed |
| `contract_status` | left | | card 03.5.9.2, contract and feed |
| `contract_runs` | left | | card 03.5.9.2, contract and feed |
| `contract_events` | left | | card 03.5.9.2, contract and feed |
| `contract_logs` | left | | card 03.5.9.2, contract and feed |
| `contract_watch` | left | | card 03.5.9.2, contract and feed |
| `contract_backup` | left | | card 03.5.9.2, contract and feed |
| `contract_resume` | left | | card 03.5.9.2, contract and feed |
| `contract_pause` | left | | card 03.5.9.2, contract and feed |
| `contract_cancel` | left | | card 03.5.9.2, contract and feed |
| `contract_reset` | left | | card 03.5.9.2, contract and feed |
````

The `## Findings` section holds one plain sentence, not a list entry, so
`test_findings_name_their_closing.py` reads no entry; the `unlit test` header makes
`test_map_rows_name_real_tests.py` check the two `deviation` rows, whose references resolve to
`test_the_replay_matches_its_recording` in `tests/scenario/test_replay_runs.py`.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/scenario/test_replay_runs.py -q -k "not matches_its_recording"`
Expected: `29 passed, 2 deselected`.

Run: `uv run pytest tests/architecture -q`
Expected: all pass (the planner's run: `128 passed`).

- [ ] **Step 5: Commit**

```bash
git add docs/project/engine-test-map/replay.md tests/scenario/test_replay_runs.py
git commit -m "docs(test-map): the replay map, one row per scenario"
```

---

### Task 5: Verify the card end to end (spec section 9)

**Files:** none changed unless a step fails; a failure is fixed in the task that owns the file and committed there.

- [ ] **Step 1: The replay rows with each recording's own tests**

Run: `timeout 1800 uv run pytest tests/scenario -k one_card_run -q`
Run: `timeout 1800 uv run pytest tests/scenario -k wiring_card_run -q`
Expected: both green; write down both pass counts for the report.

- [ ] **Step 2: Every replay test**

Run: `timeout 1800 uv run pytest tests/scenario -k replay -q`
Expected: every test of `tests/scenario/test_replay_runs.py` passes (31 with this plan's rows; `-k replay` also
selects any other test whose name holds `replay`, which must pass too).

- [ ] **Step 3: The three gates**

Run: `uv run pytest -q`
Run: `uv run ruff check`
Run: `uv run xarch check --strict`
Expected: all green.

- [ ] **Step 4: Nothing frozen was touched**

Run: `git status --porcelain tests/scenario`
Expected: empty (everything committed).

Run: `git diff --stat main -- tests/scenario`
Expected: exactly three files, all new: `tests/scenario/replay_expected.py`, `tests/scenario/replay_subject.py`,
`tests/scenario/test_replay_runs.py`; no change to an existing file and nothing under `tests/scenario/recordings/`.

Run: `git diff --stat main -- unlit docs/project/engine-test-map/README.md`
Expected: empty, unless Task 3 Step 5 fixed an `unlit` defect (then only that module and its test).

- [ ] **Step 5: Report**

Report the pass counts of Steps 1-2, the gate results, and the spec's four calls for the maintainer (section 10),
unchanged unless the run showed otherwise.

---

## Self-review against the spec

- §4.1 values → Task 1 (`UNLIT`, `REPOSITORY`, `SHIM_FOLDER`, `RUN_TREE_LINK`, `replay_pin`). §4.2 `install_shims` →
  Task 1. §4.3 `build_replay_sandbox` → Task 1. §4.4 `as_am`, §4.5 `in_am_form`, §4.7 `REPLAYED` → Task 1. §4.6
  `CHECK_SEAMS`, §4.8 `replay` → Task 3.
- §5 `expected_form`, `Expectation`, the four expectations, `SCHEMA_DESCRIPTIONS` (7 pairs: Verification, explore,
  spec, validate_spec/validate_plan, plan, implement, review; `resolve` left to 03.5.9.3) → Task 2.
- §6 classification → Task 3 Step 5.
- §7.1, §7.2 deviations → Task 2 Steps 5-7. §7.3 the map → Task 4.
- §8 tests: 1 → Task 3; 2, 3, 4 → Task 1; 5, 6 → Task 2; 7 → Task 4; Review Focus tests → Tasks 1, 2, 4.
- §9 running it → Task 5.
- Out of scope (§11) untouched: other 68 scenarios, `unlit/` (unless §6), the map README, CI.

<!-- task-pipeline: validated -->
