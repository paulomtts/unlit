# 12.2 docs: the README, the architecture pages and the roadmap — design

Card `345cf23a`, story 12 (Documents) of milestone M08 (run ergonomics), task 12.2 of the plan
`docs/superpowers/plans/2026-12-16-m08-run-ergonomics-recut.md` (branch `docs/m08-recut-spec`, lines 1231-1247).

## 0. Step limit rule (read first)

In every step of this card (spec, plan, implement, review), never run the whole suite (`uv run pytest -q -n 4`) and
never a whole folder such as `tests/` or `tests/modules/`. A step has a 30-minute limit, and the whole suite with the
run's temp folder on disk does not fit in it; steps of two earlier milestones were killed for this. Run only the test
files this card names (it names none), plus `uv run ruff check` and `uv run xarch check --strict`. The run's own
verify step runs the full gate after review. The reviewer does not run the suite either.

The plan must open with this exact first line:

```
STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.
```

## 1. What it delivers

Five documents say what M08 built, written from the code as it is on this branch, not from the parent spec's
promise of it. No code and no test changes.

| File | What changes |
|---|---|
| `README.md` | a "Time limits" part, a "Usage limits" part, two additions under "Runs", a new "Resources" section |
| `docs/project/testing.md` | section 6, the row "disk or SQLite": `/proc` and `/sys` are files under a root |
| `docs/roadmap.html` | the JSON block: M08 built and what it changed; the run figure's caption on escalation |
| `CLAUDE.md` | the engine's modules name `resources` |
| `docs/project/architecture.md` | nothing (section 5 says why) |

Commit message: `docs: the README and the architecture pages say what M08 built`.

## 2. Inherited constraints

- Parent spec `docs/superpowers/specs/2026-12-16-m08-run-ergonomics-recut-design.md` (branch
  `docs/m08-recut-spec`):
  - §4, lines 97-110: the README gets the part "Time limits", with 1800 s as the built-in limit; the order of
    precedence does not change.
  - §8.2, lines 201-250: the machine file, the profile keys, `UNLIT_RESOURCES=off`, what `auto` gives.
  - §8.5, line 343-345: only new starts are withheld; no step is killed, paused or slowed.
  - §9.2-9.4, lines 412-460: the slot-wait detail, the event `governor_limit`, the key `resources` of `unlit status`.
  - §15, lines 579-589: the deviations belong to `engine-deviations.md` (card 12.1), not to this card.
  - §16, line 604: story 12 runs after all others, so every M08 behavior is on this branch.
- Plan, Global Constraints (lines 20-42): no `#` comments in `unlit/` or `tests/`; nothing in `tests/scenario/`;
  `SCHEMA_VERSION` stays 1; at most about 300 changed lines; the three gates green.
- Project `CLAUDE.md`: never loosen a gate, a guard or a test; `docs/project/engine-deviations.md` is not edited here.
- Roadmap page rule (`docs/roadmap.html` line 8): text fields of the JSON block accept `backticks` for code and
  nothing else.

## 3. Where the code disagrees with the parent spec

Docs follow the code. Two places differ from the parent spec, and the docs state the code's behavior:

1. **The machine file's folder.** The parent spec §8.2 line 203 says `$XDG_CONFIG_HOME/unlit/`, else
   `~/.config/unlit/`. The code agrees (`Settings.config_dir`, `unlit/bootstrap/settings.py:32-33,48`;
   `TomlMachineFile(files, settings.config_dir)`, `unlit/bootstrap/app.py:344`). The exploration and
   `docs/project/engine-deviations.md:1932` say "the data folder"; that is wrong. The README says the config folder.
   Fixing line 1932 is card 12.1's file and out of scope here (see section 7).
2. **No other difference was found** in the facts this card writes.

## 4. What each document must say

Every fact below is cited to the code it was read from; the implementer re-reads the cited lines before writing.
README style: plain English, short sentences, tables where the README already uses them, code in backticks, the
README's existing heading levels.

### 4.1 README "Time limits"

Place: a new `#### Time limits` right after `#### A prompt, a model, a time limit` (README.md:262-287), or the
`timeout_minutes` bullet (README.md:284-286) moved into it with a link left behind. It must say:

- The order of precedence, first set wins (unchanged, README.md:284-286): `--harness-timeout PHASE=SECONDS` or
  `harness.timeouts.<phase>` (built-in step names only), then the step's `timeout_minutes`, then
  `--harness-timeout SECONDS` or `harness.timeout`, then the built-in 1800 seconds.
- The keys: `harness.timeout` and `harness.timeouts.<phase>` in `unlit.toml`, each 60 to 86400 seconds
  (`unlit/modules/profile/domain/settings.py:140,152-154`).
- The flag: `--harness-timeout [PHASE=]SECONDS`, repeatable, 60 to 86400, recorded with the run
  (`unlit/cli/commands/run.py:177-186`). On `unlit resume` it replaces both recorded values and is recorded; without
  it the run keeps its timeouts (`unlit/cli/commands/resume.py:45-54`).
- The near-limit flag: an attempt that did not time out and ran at least 80% of its limit (`NEAR_LIMIT_SHARE = 0.8`,
  `unlit/modules/workflow/application/logic/near_limit.py:3`) adds the warning
  `phase '<phase>': attempt <n> ran <m> of <m> min (<percent>% of its limit)` to the report and records a `warning`
  event with the code `step_near_limit` on the run (parent spec §4 lines 100-104; deviation section
  `engine-deviations.md:1799`). A timed-out attempt is not flagged: it fails as before. Any phase of any flow is
  flagged the same way.

### 4.2 README "Usage limits"

Place: under `## Runs`, replacing the clause of README.md:558 "`--max-limit-wait HOURS` waits out a usage limit
instead of escalating", which is now wrong (it implies the default is not to wait). It must say
(`unlit/cli/commands/run.py:105-114`; `engine-deviations.md:1891-1923`):

- By default a phase that hits a usage limit waits up to 5 hours: to the stated reset (plus a minute), else an hour
  at a time, at most 5 waits; then it escalates.
- `--max-limit-wait HOURS` sets the cap; `0` never waits.
- A wait does not use up an attempt and holds no resource slot.
- The value is recorded in the run and kept on resume; `unlit resume --max-limit-wait HOURS` replaces it
  (`unlit/cli/commands/resume.py:64-73`).

### 4.3 README "Runs": the stuck story and the resume flags

Under `## Runs` (README.md:537-579), near the "escalates" bullet (README.md:559):

- **A stuck story stops alone.** A story that escalates (its drive escalates or its merged base fails) is recorded
  `escalated`; running sibling stories finish, every story that does not depend on it still starts, and only its
  dependents wait. The run ends `escalated`, with no integrate branch, once no story runs and none can start.
  `unlit resume` picks the stuck story and its dependents up. `unlit pause` and `unlit cancel` still stop the whole
  run (`engine-deviations.md:1856-1889`).
- **Resume can change the bounds.** `unlit resume RUN_ID --max-concurrent N` sets how many stories run at once from
  there on, for a milestone run; `--max-limit-wait HOURS` sets the usage-limit cap. Each replaces the recorded value
  and is recorded; without it the run keeps the value it started with (`unlit/cli/commands/resume.py:55-73`).
  `unlit run --max-concurrent` defaults to the profile's `run.max_concurrent`, else 4
  (`unlit/cli/commands/run.py:115-125`).

### 4.4 README "Resources"

A new `## Resources` section, after `## Runs` and its subsections (before the next `##`). It must say:

- **What it is.** Every run of every project of the user shares two limits on this machine: `agent` slots (one per
  agent attempt) and `gate` slots (one per verification suite: the suite steps and the verification of a merged base
  and of the integrated branch). `run.max_concurrent` still bounds the stories of one run
  (`engine-deviations.md:1925-1945`).
- **Only new starts are withheld.** A running step is never killed, paused or slowed. A step that waits shows in
  `unlit status` as its phase `started` with the detail `waiting for a <class> slot: <n> running, limit <limit>
  (<reason>)`; it asks again every 5 seconds; `unlit pause` or `unlit cancel` ends the wait and the step runs on
  resume (parent spec §9.2 lines 412-422).
- **The limit.** In `adaptive` mode (the default) a class starts at 1, rises by 1 after a calm minute in which the
  class was full, and halves (of what ran) under memory, swap, IO or CPU pressure; in `fixed` mode the limit is the
  ceiling (parent spec §8.5-8.7; `engine-deviations.md:1930-1934`).
- **The machine file.** `config.toml` in `$XDG_CONFIG_HOME/unlit/`, else `~/.config/unlit/`; no file means the
  defaults (`unlit/bootstrap/settings.py:32-33`; `unlit/modules/resources/adapters/toml_machine_file.py:8`). A TOML
  example with `version = 1` and `[resources]`: `mode` (`"adaptive"` or `"fixed"`), `agents_max` and `gates_max`
  (an integer 1 to 64, or `"auto"`, the default), `gate_nice` (0 to 19, default 10: the niceness verification
  commands run at). Any other key is refused. A file that breaks a rule makes the first step fail, naming the file
  and the key, and the run escalates (`unlit/modules/resources/application/logic/machine_config.py:22-48`).
- **What `auto` gives.** Agents `min(cores // 2, RAM GiB // 2)`, at least 1, at most 8. Gates
  `min(cores // 4, RAM GiB // G)`, at least 1, at most 4, where `G` is 6 when the temp folder is on tmpfs and 4
  otherwise; at most 2 when a disk spins. An explicit number is used as it is, above the `auto` caps too
  (`unlit/modules/resources/application/logic/ceilings.py:31-55`). A small table of two example machines is
  welcome but not required.
- **The profile's keys.** `unlit.toml` `[resources]`: `agents_max`, `gates_max` (1 to 64: the most slots of that class
  one run of this repository holds at once) and `gate_nice` (0 to 19, replaces the machine's value)
  (`unlit/modules/profile/domain/settings.py:160-164`). The profile can only lower the limits, never raise the
  machine's. It is read live, so a resume uses what the file says then (parent spec §8.2 lines 236-245).
- **Off.** `UNLIT_RESOURCES=off` in the environment turns the governor off for that process: every step starts, no
  slot is taken, nothing is sampled (`unlit/bootstrap/settings.py:42`).
- **The event.** Each change of a limit is a `governor_limit` event on the run of the step that met it, with `class`,
  `old`, `new`, `reason` and `inputs`; `unlit watch` carries it. A one-line JSON example (parent spec §9.3
  lines 424-442; `unlit/modules/workflow/application/services/slot_wait.py:40,65`).
- **`unlit status`.** For a live run the envelope gains the key `resources`: `mode`, `state` (`live`, `stale`,
  `empty`, `damaged` or `fixed`), `sampled_at`, `limits`, `running`, `ceilings`, `costs`, `gate_nice`, `pressure`,
  `facts`; `{"mode": "off"}` with the governor off; `{"error": "<kind>: <message>"}` when the view cannot be built.
  The key is absent for a run that is not live. The command takes no slot and writes no sample
  (`unlit/cli/commands/status.py:20-35`; `unlit/modules/resources/application/logic/resources_view.py:13-29`).
  The implementer confirms the `state` values and the off view in `resources_view.py` before writing them.
- **Costs and nice, one line each.** Each agent attempt and each suite records a `step_cost` event; the governor keeps
  memory for one more step at the measured cost. A verification command runs under `nice -n <gate_nice>` when
  `nice` is on the `PATH` (`engine-deviations.md:1973-1990`).

### 4.5 `docs/project/testing.md` section 6

The row "disk or SQLite" (testing.md:248) gains: `/proc` and `/sys` are folders under a root (`Settings.host_root`,
`/` in production); a test writes the files it needs (`proc/meminfo`, `proc/pressure/memory`, ...) into its sandbox
and the production reader reads them, so no fake is added. An example adapter name joins the examples column:
`FolderHostReader` (`unlit/modules/resources/adapters/folder_host_reader.py`; the implementer confirms the class name
with `grep -n '^class' unlit/modules/resources/adapters/folder_host_reader.py`). Parent spec §8.8 lines 372-375.

### 4.6 `docs/roadmap.html`

The JSON block only, plus one caption:

- `draft` goes from 60 to 61; `updated` is the commit date (2026-12-22 or later).
- `stopped.note` and `stopped.resume` (lines 18-19) stop calling M08 next or on hold. They say M08 Run ergonomics was
  built by an `unlit` run (12 stories), and list what it changed in one sentence each: a step near its time limit is
  flagged; a resume can change `--max-concurrent` and `--max-limit-wait`; a stuck story stops alone; a usage limit is
  waited out for up to 5 hours by default; the new module `resources` limits how many agent steps and suites run at
  once across every project of the machine (`unlit status` shows it); a step's cost is recorded and suites run under
  `nice`; a mark the board missed is applied again. It goes to `dev` through a pull request after the audit; the page
  does not claim a merge commit or a release that does not exist yet. What comes next keeps the order already
  written after M08 in `resume`.
- `stand.lead` gains one sentence on M08 if it lists the milestones built; nothing else in `stand` changes.
- No phase entry is added and no `id` is renumbered: M08 is not a numbered phase (`stopped.resume` says so).
- The caption at line 315, "A failure anywhere stops the run as `escalated`", becomes: a story that fails stops
  alone; the others go on, and the run ends `escalated` when nothing more can start.
- The JSON block still parses (section 6).

### 4.7 `CLAUDE.md`

Line 4-5: "the engine is the modules `harness`, `runs`, `runstore` and `workflow`" names `resources` too (the machine's
slot limits). Nothing else in `CLAUDE.md` changes.

## 5. `docs/project/architecture.md`: no change

The card names "the module `resources` in the tree and the list of modules". The file has no such tree or list: it is
the generic `xarch` architecture page, its tree is the template `app/modules/<module>/` (architecture.md:40-59) and it
names no `unlit` module. Adding one module would make it the only page that half-lists them. The list of the engine's
modules lives in `CLAUDE.md` (4.7). So this card leaves `architecture.md` as it is and says so in the commit body and
in its report.

## 6. Proof

No test of its own: a docs card. The proof is:

| Check | Tier | Why |
|---|---|---|
| `uv run ruff check` | gate | the card touches no Python; it must stay green |
| `uv run xarch check --strict` | gate | no file in `unlit/` moves; it must stay green |
| `python -c` that extracts the `<script id="roadmap-data">` block of `docs/roadmap.html` and runs `json.loads` on it | ad-hoc, not committed | the page renders from that block; a broken comma blanks it |
| `grep -n 'waits out a usage limit instead of escalating' README.md` finds nothing | ad-hoc | the outdated clause is gone |
| `grep -n 'governor_limit\|UNLIT_RESOURCES\|config.toml\|max-limit-wait\|max-concurrent' README.md` finds the new parts | ad-hoc | each required topic is present |
| `git diff --stat` shows only the four files of section 1 (and the plan) | ad-hoc | no code, no `engine-deviations.md` |

The full `uv run pytest -q -n 4` is run by the run's verify step, not by any step of this card (section 0). The
meta-tests in `tests/architecture/` read `docs/project/engine-test-map/`, which this card does not touch.

## 7. Out of scope

- Any code or test change.
- `docs/project/engine-deviations.md` and `docs/project/engine-test-map/` (card 12.1). The wrong folder at
  `engine-deviations.md:1932` ("the data folder") is reported in the result note, not fixed here.
- A table of contents for the README; re-flowing README parts M08 did not change.
- `docs/project/architecture.md` (section 5).
- Publishing the roadmap artifact (a later, by-hand step of the owner's session).

## 8. Review focus for the planner

1. A README fact copied from the parent spec rather than the code (the machine file's folder above all).
2. The README still saying a usage limit escalates by default, anywhere (grep `limit` in README.md).
3. The README implying a profile can raise the machine's limit.
4. The roadmap JSON no longer parsing, or a text field holding markup other than backticks.
5. The README saying a waiting or running step is paused, killed or slowed by the governor.
