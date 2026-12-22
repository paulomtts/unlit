STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

## The spec

The spec `docs/superpowers/specs/12-2-docs-the-readme-345cf23a.md`, copied in full; the plan below argues from it.

### 12.2 docs: the README, the architecture pages and the roadmap — design

Card `345cf23a`, story 12 (Documents) of milestone M08 (run ergonomics), task 12.2 of the plan
`docs/superpowers/plans/2026-12-16-m08-run-ergonomics-recut.md` (branch `docs/m08-recut-spec`, lines 1231-1247).

#### 0. Step limit rule (read first)

In every step of this card (spec, plan, implement, review), never run the whole suite (`uv run pytest -q -n 4`) and
never a whole folder such as `tests/` or `tests/modules/`. A step has a 30-minute limit, and the whole suite with the
run's temp folder on disk does not fit in it; steps of two earlier milestones were killed for this. Run only the test
files this card names (it names none), plus `uv run ruff check` and `uv run xarch check --strict`. The run's own
verify step runs the full gate after review. The reviewer does not run the suite either.

The plan must open with this exact first line:

```
STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.
```

#### 1. What it delivers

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

#### 2. Inherited constraints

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

#### 3. Where the code disagrees with the parent spec

Docs follow the code. Two places differ from the parent spec, and the docs state the code's behavior:

1. **The machine file's folder.** The parent spec §8.2 line 203 says `$XDG_CONFIG_HOME/unlit/`, else
   `~/.config/unlit/`. The code agrees (`Settings.config_dir`, `unlit/bootstrap/settings.py:32-33,48`;
   `TomlMachineFile(files, settings.config_dir)`, `unlit/bootstrap/app.py:344`). The exploration and
   `docs/project/engine-deviations.md:1932` say "the data folder"; that is wrong. The README says the config folder.
   Fixing line 1932 is card 12.1's file and out of scope here (see section 7).
2. **No other difference was found** in the facts this card writes.

#### 4. What each document must say

Every fact below is cited to the code it was read from; the implementer re-reads the cited lines before writing.
README style: plain English, short sentences, tables where the README already uses them, code in backticks, the
README's existing heading levels.

##### 4.1 README "Time limits"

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

##### 4.2 README "Usage limits"

Place: under `## Runs`, replacing the clause of README.md:558 "`--max-limit-wait HOURS` waits out a usage limit
instead of escalating", which is now wrong (it implies the default is not to wait). It must say
(`unlit/cli/commands/run.py:105-114`; `engine-deviations.md:1891-1923`):

- By default a phase that hits a usage limit waits up to 5 hours: to the stated reset (plus a minute), else an hour
  at a time, at most 5 waits; then it escalates.
- `--max-limit-wait HOURS` sets the cap; `0` never waits.
- A wait does not use up an attempt and holds no resource slot.
- The value is recorded in the run and kept on resume; `unlit resume --max-limit-wait HOURS` replaces it
  (`unlit/cli/commands/resume.py:64-73`).

##### 4.3 README "Runs": the stuck story and the resume flags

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

##### 4.4 README "Resources"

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

##### 4.5 `docs/project/testing.md` section 6

The row "disk or SQLite" (testing.md:248) gains: `/proc` and `/sys` are folders under a root (`Settings.host_root`,
`/` in production); a test writes the files it needs (`proc/meminfo`, `proc/pressure/memory`, ...) into its sandbox
and the production reader reads them, so no fake is added. An example adapter name joins the examples column:
`FolderHostReader` (`unlit/modules/resources/adapters/folder_host_reader.py`; the implementer confirms the class name
with `grep -n '^class' unlit/modules/resources/adapters/folder_host_reader.py`). Parent spec §8.8 lines 372-375.

##### 4.6 `docs/roadmap.html`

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

##### 4.7 `CLAUDE.md`

Line 4-5: "the engine is the modules `harness`, `runs`, `runstore` and `workflow`" names `resources` too (the machine's
slot limits). Nothing else in `CLAUDE.md` changes.

#### 5. `docs/project/architecture.md`: no change

The card names "the module `resources` in the tree and the list of modules". The file has no such tree or list: it is
the generic `xarch` architecture page, its tree is the template `app/modules/<module>/` (architecture.md:40-59) and it
names no `unlit` module. Adding one module would make it the only page that half-lists them. The list of the engine's
modules lives in `CLAUDE.md` (4.7). So this card leaves `architecture.md` as it is and says so in the commit body and
in its report.

#### 6. Proof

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

#### 7. Out of scope

- Any code or test change.
- `docs/project/engine-deviations.md` and `docs/project/engine-test-map/` (card 12.1). The wrong folder at
  `engine-deviations.md:1932` ("the data folder") is reported in the result note, not fixed here.
- A table of contents for the README; re-flowing README parts M08 did not change.
- `docs/project/architecture.md` (section 5).
- Publishing the roadmap artifact (a later, by-hand step of the owner's session).

#### 8. Review focus for the planner

1. A README fact copied from the parent spec rather than the code (the machine file's folder above all).
2. The README still saying a usage limit escalates by default, anywhere (grep `limit` in README.md).
3. The README implying a profile can raise the machine's limit.
4. The roadmap JSON no longer parsing, or a text field holding markup other than backticks.
5. The README saying a waiting or running step is paused, killed or slowed by the governor.

---


# 12.2 docs: the README, the architecture pages and the roadmap Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Four documents (`README.md`, `docs/project/testing.md`, `docs/roadmap.html`, `CLAUDE.md`) say what M08
built, written from the code on this branch; `docs/project/architecture.md` stays as it is.

**Architecture:** A docs-only card. No file under `unlit/` or `tests/` changes. Each edit below is an exact text
replacement; the "failing test" of each file is an ad-hoc `grep` or `python -c` check that shows the old text is there
or the new text is missing, run again after the edit to show it changed. One commit at the end, with the message the
spec fixes.

**Tech Stack:** Markdown, one HTML page with a JSON block, `python3` for the JSON parse check, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/12-2-docs-the-readme-345cf23a.md` (prepended in full above, under "The spec").

## Global Constraints

- In no step run `uv run pytest -q -n 4`, nor any whole folder (`tests/`, `tests/modules/`, ...). This card names no
  test file. Run only `uv run ruff check` and `uv run xarch check --strict`, and the ad-hoc checks below.
- No code and no test change: nothing under `unlit/` or `tests/` is edited.
- `docs/project/engine-deviations.md` and `docs/project/engine-test-map/` are not edited (card 12.1).
- `docs/project/architecture.md` is not edited (spec section 5).
- Nothing in `tests/scenario/`; `SCHEMA_VERSION` stays 1; at most about 300 changed lines.
- Never loosen a gate, a guard or a test.
- Roadmap page rule: text fields of the JSON block accept `backticks` for code and nothing else (no HTML, no
  Markdown links, no `**`).
- Docs follow the code. The machine file is `config.toml` in `$XDG_CONFIG_HOME/unlit/`, else `~/.config/unlit/`
  (`unlit/bootstrap/settings.py:32-33`), never "the data folder".
- README style: plain English, short sentences, code in backticks, the README's existing heading levels.
- Commit message: `docs: the README and the architecture pages say what M08 built`.

## Review Focus

1. A README fact copied from the parent spec rather than the code — above all the machine file's folder: it must say
   `$XDG_CONFIG_HOME/unlit/`, else `~/.config/unlit/`. Pinned by Task 1 Step 9 (`grep -n 'data folder' README.md`
   finds nothing new, and `grep -n 'XDG_CONFIG_HOME' README.md` finds the Resources line).
2. The README still saying, anywhere, that a usage limit escalates by default. Pinned by Task 1 Step 9 (`grep -n
   'instead of escalating' README.md` finds nothing).
3. The README implying a profile can raise the machine's limit. Pinned by Task 1 Step 9 (`grep -n 'only lower'
   README.md` finds the Resources line).
4. The roadmap JSON no longer parsing, or a text field holding markup other than backticks. Pinned by Task 1 Step 9
   (the `python3` parse check, and its scan for `<`, `**` and `](` inside the strings of `stopped`, the only ones this card edits; an older string in `phases` holds a `<name>` placeholder and must not fail the scan).
5. The README saying a waiting or running step is paused, killed or slowed by the governor. Pinned by Task 1 Step 9
   (`grep -n 'never killed, paused or slowed' README.md` finds the Resources line, and the reviewer reads the
   Resources section for any sentence that says otherwise).

---

### Task 1: The README, `testing.md`, the roadmap and `CLAUDE.md` say what M08 built

One task: the whole card is one docs change with one commit, and a reviewer judges the five documents together
(they must agree with each other and with the code).

**Files:**
- Modify: `README.md:284-286` (the `timeout_minutes` bullet), insert before `README.md:289` (`#### The engine notes`),
  `README.md:558` (the `--detach` / `--max-limit-wait` bullet) and its neighbour `README.md:559`, and append after the
  last line, `README.md:916`
- Modify: `docs/project/testing.md:248` (the row "disk or SQLite" of section 6)
- Modify: `docs/roadmap.html:13-14` (`draft`, `updated`), `docs/roadmap.html:18-19` (`stopped.note`,
  `stopped.resume`), `docs/roadmap.html:315` (the run figure's caption)
- Modify: `CLAUDE.md:4-5`
- Test: none committed; ad-hoc checks in Steps 1 and 9

**Interfaces:**
- Consumes: nothing from other tasks. The facts come from the code; every one is cited next to the text that uses it.
- Produces: the anchor `#time-limits` (heading `#### Time limits`) and the anchor `#resources` (heading
  `## Resources`) in `README.md`; the README links to both from its own text.

- [ ] **Step 1: Run the checks and see them fail (RED)**

Run:

```bash
grep -n 'waits out a usage limit instead of escalating' README.md
grep -c 'governor_limit\|UNLIT_RESOURCES\|config.toml\|^#### Time limits\|^## Resources' README.md
grep -n 'FolderHostReader' docs/project/testing.md
grep -n '"draft": 60' docs/roadmap.html
grep -n 'A failure anywhere stops the run' docs/roadmap.html
grep -n '`runs`, `runstore` and `workflow`' CLAUDE.md
```

Expected: the first prints line 558; the count prints `0`; the `FolderHostReader` grep prints nothing; the three
last greps each print one line (13, 315 and 5). This is the failing state: the old text is there and the new is not.

Then confirm the facts the edits rely on, so nothing is copied from the parent spec unchecked:

```bash
grep -n '^class' unlit/modules/resources/adapters/folder_host_reader.py
sed -n 3p unlit/modules/workflow/application/logic/near_limit.py
sed -n 18p unlit/modules/workflow/application/logic/near_limit.py
grep -n 'XDG_CONFIG_HOME\|UNLIT_RESOURCES' unlit/bootstrap/settings.py
grep -n 'FILE_NAME' unlit/modules/resources/adapters/toml_machine_file.py
grep -n 'state: Literal' unlit/modules/resources/domain/limits.py
grep -n '"mode": "off"' unlit/modules/resources/application/services/governor_service.py
grep -n 'SLOT_POLL =\|def slot_waiting_detail' -A3 unlit/modules/workflow/application/logic/slot_wait.py
grep -n 'resources\.' unlit/modules/profile/domain/settings.py
grep -n 'CAP =\|PER_\(AGENT\|GATE\)' unlit/modules/resources/application/logic/ceilings.py
```

Expected: `class FolderHostReader:`; `NEAR_LIMIT_SHARE = 0.8`; the warning f-string
`phase {phase!r}: attempt {n} ran {duration / 60:.1f} of {timeout / 60:.1f} min ({percent:.0f}% of its limit)`;
`XDG_CONFIG_HOME` and `UNLIT_RESOURCES` in `settings.py`; `FILE_NAME = "config.toml"`;
`state: Literal["live", "stale", "empty", "damaged"]` (plus `"fixed"` from `resources_view.py` when there is no
reading); `return {"mode": "off"}`; `SLOT_POLL = 5.0` and the detail
`waiting for a {kind} slot: {answer.running} running, limit {answer.limit} ({answer.reason})`; the three profile keys
`resources.agents_max`, `resources.gates_max` (`Whole(1, 64)`) and `resources.gate_nice` (`Whole(0, 19)`);
`AGENT_CAP = 8`, `GATE_CAP = 4`, `ROTATIONAL_GATE_CAP = 2`, `CORES_PER_AGENT = 2`, `CORES_PER_GATE = 4`,
`GIB_PER_AGENT = 2`, `GIB_PER_GATE = 4`, `GIB_PER_GATE_ON_TMPFS = 6`. If any differs, write the code's value in the
steps below, not the plan's.

- [ ] **Step 2: README — the `timeout_minutes` bullet points to the new part**

In `README.md`, replace exactly these three lines (284-286):

```markdown
- `timeout_minutes` is the step's real time limit. The first that is set wins: `--harness-timeout PHASE=SECONDS` or
  `harness.timeouts.<phase>` (built-in step names only), then `timeout_minutes`, then the run's
  `--harness-timeout SECONDS` or `harness.timeout`, then 1800 seconds.
```

with:

```markdown
- `timeout_minutes` is the step's real time limit; [Time limits](#time-limits) says which limit wins.
```

- [ ] **Step 3: README — add the part "Time limits"**

In `README.md`, directly before the line `#### The engine notes`, insert this block (followed by one blank line, so a
blank line separates it from `#### The engine notes`):

````markdown
#### Time limits

Every agent step has a real time limit. The first one that is set wins:

1. `--harness-timeout PHASE=SECONDS`, or `harness.timeouts.<phase>` in `unlit.toml` (built-in step names only);
2. the step's `timeout_minutes`;
3. `--harness-timeout SECONDS`, or `harness.timeout` in `unlit.toml`;
4. the built-in 1800 seconds (30 minutes).

- `harness.timeout` and `harness.timeouts.<phase>` take 60 to 86400 seconds.
- `--harness-timeout [PHASE=]SECONDS` also takes 60 to 86400, and you can give it more than once: a bare value is the
  run's default, `PHASE=SECONDS` sets one phase. `unlit run` records it with the run. On `unlit resume` it replaces
  both recorded values and is recorded; without it, the run keeps the timeouts it started with.
- **A step near its limit is flagged.** An attempt that did not time out, but ran at least 80% of its limit, adds a
  warning to the report and records a `warning` event with the code `step_near_limit` on the run, so `unlit watch`
  shows it:

  ```text
  phase 'implement': attempt 1 ran 25.0 of 30.0 min (83% of its limit)
  ```

  Every agent step of every flow is flagged the same way. An attempt that timed out is not flagged: it fails, as
  before.
````

Sources: `unlit/modules/profile/domain/settings.py:140,152-154` (60 to 86400), `unlit/cli/commands/run.py:177-186`,
`unlit/cli/commands/resume.py:45-54`, `unlit/modules/workflow/application/logic/near_limit.py:3,18`,
`unlit/modules/workflow/application/services/agent_runner.py:130-133`.

- [ ] **Step 4: README — "Runs": usage limits, the stuck story, the resume bounds**

In `README.md`, replace exactly these two lines (558-559):

```markdown
- `--detach` runs in the background. `--max-limit-wait HOURS` waits out a usage limit instead of escalating.
- A run **escalates** when it needs you: read `unlit status` and `unlit logs`, fix the cause, then `unlit resume`.
```

with:

```markdown
- `--detach` runs in the background.
- **Usage limits.** By default, a phase that hits a usage limit of its harness waits up to 5 hours: to the reset the
  limit states, plus a minute, else an hour at a time, at most 5 waits. Then it escalates. `--max-limit-wait HOURS`
  sets the cap; `0` never waits. A wait does not use up an attempt and holds no [resource slot](#resources). The run
  records the value and keeps it on resume; `unlit resume RUN_ID --max-limit-wait HOURS` replaces it.
- A run **escalates** when it needs you: read `unlit status` and `unlit logs`, fix the cause, then `unlit resume`.
- **A stuck story stops alone.** A story that escalates (its drive escalates, or its merged base fails) is recorded
  `escalated`. Running sibling stories finish, every story that does not depend on it still starts, and only its
  dependents wait. The run ends `escalated`, with no integrate branch, once no story runs and none can start.
  `unlit resume` picks up the stuck story and its dependents. `unlit pause` and `unlit cancel` still stop the whole
  run.
- **A resume can change the bounds.** `unlit resume RUN_ID --max-concurrent N` sets how many stories run at once from
  there on, for a milestone run; `--max-limit-wait HOURS` sets the usage-limit cap. Each replaces the recorded value
  and is recorded; without it, the run keeps the value it started with. `unlit run --max-concurrent` defaults to the
  profile's `run.max_concurrent`, else 4.
```

Sources: `unlit/cli/commands/run.py:105-125`, `unlit/cli/commands/resume.py:55-73`,
`docs/project/engine-deviations.md:1856-1923` (the stuck story; the wait: reset plus 60 s, else an hour, the sixth
hit escalates; a wait holds no slot).

- [ ] **Step 5: README — add the section "Resources" at the end**

`## Runs` and its subsections run to the end of `README.md` (last line 916, "A story run or a card run has no
Integrate, ..."). Append, after one blank line following that last line:

````markdown
## Resources

Every run of every project of yours shares two limits on this machine:

- `agent` slots: one per agent attempt;
- `gate` slots: one per verification suite (the suite steps, and the verification of a merged base and of the
  integrated branch).

`run.max_concurrent` still bounds the stories of one run.

**Only new starts are withheld.** A running step is never killed, paused or slowed. A step that waits for a slot shows
in `unlit status` as its phase `started`, with the detail
`waiting for a <class> slot: <n> running, limit <limit> (<reason>)`. It asks again every 5 seconds. `unlit pause` or
`unlit cancel` ends the wait, and the step runs on resume.

**The limit.** In `adaptive` mode (the default) the limit of a class starts at 1. It rises by 1 after a calm minute in
which the class was full, and it halves (of what ran) under memory, swap, IO or CPU pressure. It never passes the
class's ceiling. In `fixed` mode the limit is the ceiling.

**The machine file.** `config.toml` in `$XDG_CONFIG_HOME/unlit/`, else in `~/.config/unlit/`. With no file, the
defaults apply.

```toml
version = 1

[resources]
mode = "adaptive"      # or "fixed"
agents_max = "auto"    # an integer from 1 to 64, or "auto"
gates_max = "auto"     # an integer from 1 to 64, or "auto"
gate_nice = 10         # 0 to 19: the niceness verification commands run at
```

Every key of `[resources]` is optional; the values above are the defaults. Any other key is refused. A file that breaks
a rule makes the first step fail, naming the file and the key, and the run escalates.

**What `auto` gives.** `RAM GiB` is the machine's memory in whole GiB.

- Agents: `min(cores // 2, RAM GiB // 2)`, at least 1, at most 8.
- Gates: `min(cores // 4, RAM GiB // G)`, at least 1, at most 4, where `G` is 6 when the temp folder is on tmpfs and 4
  otherwise; at most 2 when a disk spins.

An explicit number is used as it is, above the `auto` caps too.

| Machine | `auto` agents | `auto` gates |
|---|---|---|
| 16 cores, 32 GiB, temp folder on tmpfs | 8 | 4 |
| 8 cores, 16 GiB, temp folder on disk | 4 | 2 |

**The profile's keys.** A repository's `unlit.toml` can set `[resources]` too:

- `agents_max`, `gates_max`: 1 to 64, the most slots of that class one run of this repository holds at once;
- `gate_nice`: 0 to 19; it replaces the machine's value.

The profile can only lower the limits, never raise the machine's. It is read live, so a resume uses what the file says
then.

**Off.** `UNLIT_RESOURCES=off` in the environment turns the governor off for that process: every step starts, no slot
is taken and nothing is sampled.

**The event.** Each change of a limit is a `governor_limit` event on the run of the step that met it, with `class`,
`old`, `new`, `reason` and `inputs` (the sample and the counts it was judged on; shortened here). `unlit watch`
carries it:

```json
{"class": "gate", "old": 4, "new": 2, "reason": "memory pressure", "inputs": {"seq": 811, "mem_some10": 14.2, "running": {"agent": 3, "gate": 4}}}
```

**`unlit status`.** For a live run the envelope gains the key `resources`: `mode`, `state` (`live`, `stale`, `empty`,
`damaged` or `fixed`), `sampled_at`, `limits`, `running`, `ceilings`, `costs`, `gate_nice`, `pressure` and `facts`.
With the governor off it is `{"mode": "off"}`; when the view cannot be built it is `{"error": "<kind>: <message>"}`.
The key is absent for a run that is not live. `unlit status` takes no slot and writes no sample.

**Costs.** Each agent attempt and each suite records a `step_cost` event; the governor keeps memory free for one more
step at the measured cost.

**Nice.** A verification command runs under `nice -n <gate_nice>` when `nice` is on the `PATH`.
````

Note on the TOML block: the `#` comments are inside a TOML example in `README.md`, not in `unlit/` or `tests/`, so
the `no-comments` guard does not apply.

Sources: `docs/project/engine-deviations.md:1925-1990` (classes, nice, costs);
`unlit/modules/workflow/application/logic/slot_wait.py:5,12-16` (poll, detail);
`unlit/modules/resources/application/logic/control_law.py:21-22,128-148,218-226` (start at 1, raise after 4 calm
samples with the class full, cut to half of what ran); `unlit/bootstrap/settings.py:32-33,42`;
`unlit/modules/resources/adapters/toml_machine_file.py:8`;
`unlit/modules/resources/application/logic/machine_config.py:12-48`;
`unlit/modules/resources/application/logic/ceilings.py:31-55` (the table: 16 cores / 32 GiB / tmpfs gives agents
`min(8, 16) = 8`, gates `min(4, 32 // 6 = 5) = 4`; 8 cores / 16 GiB / disk gives agents `min(4, 8) = 4`, gates
`min(2, 16 // 4 = 4) = 2`); `unlit/modules/profile/domain/settings.py:160-164`;
`unlit/modules/workflow/adapters/resources_step_slots.py:33-37` (the event keys);
`unlit/cli/commands/status.py:20-53`; `unlit/modules/resources/application/logic/resources_view.py:13-29`;
`unlit/modules/resources/application/services/governor_service.py:70-80`.

- [ ] **Step 6: `docs/project/testing.md` — `/proc` and `/sys` are files under a root**

In `docs/project/testing.md`, replace exactly this line (248):

```markdown
| disk or SQLite | the production adapter, over files and databases in the sandbox folder | `DiskFiles`, `DbCardRepo`, `DbStatusReader` |
```

with:

```markdown
| disk or SQLite | the production adapter, over files and databases in the sandbox folder. `/proc` and `/sys` are folders under a root (`Settings.host_root`, `/` in production): a test writes the files it needs (`proc/meminfo`, `proc/pressure/memory`, ...) into its sandbox and the production reader reads them, so no fake is added | `DiskFiles`, `DbCardRepo`, `DbStatusReader`, `FolderHostReader` |
```

Source: `unlit/modules/resources/adapters/folder_host_reader.py:6`, `unlit/bootstrap/settings.py:32` (`host_root`
is always `/`).

- [ ] **Step 7: `docs/roadmap.html` — M08 built, and the caption**

7a. Replace exactly:

```text
  "draft": 60,
```

with:

```text
  "draft": 61,
```

Keep `"updated": "2026-12-22"` if the commit is made on 2026-12-22; otherwise set it to the commit date. Also keep
`stopped.date` the same way (`"date": "2026-12-22"`, line 17), or set it to the commit date.

7b. In line 18 (`"note": ...`), replace exactly the closing sentence:

```text
 Phases 08 and 09 still wait for the owner's work.",
```

with:

```text
 Milestone `M08 Run ergonomics` was built by an `unlit` run of 12 stories. A step near its time limit is flagged. A resume can change `--max-concurrent` and `--max-limit-wait`. A stuck story stops alone: its siblings go on and only its dependents wait. A usage limit is waited out for up to 5 hours by default. The new module `resources` limits how many agent steps and suites run at once across every project of the machine, and `unlit status` shows it. A step's cost is recorded, and suites run under `nice`. A mark the board missed is applied again. M08 goes to `dev` through a pull request after its audit. Phases 08 and 09 still wait for the owner's work.",
```

7c. Replace the whole of line 19 (`"resume": ...`), which today begins `"resume": "Next, in this order (owner
decisions of 12-09). First, milestone `M08 Run ergonomics`, on the board and to be re-cut ...`, with exactly:

```text
    "resume": "Next, in this order (owner decisions of 12-09). First, milestone `M08 Run ergonomics` goes to `dev` through a pull request once its audit is clean. Agent steps keep the 30-minute limit, and cards are cut so each step finishes well inside it. M08 is not a numbered phase; the compact-flow trial waits behind it. The memory fix (pull request 50, agent temp files on disk) is in 0.2.0 and slows test suites that write many databases. Do not run the `untangle` cards."
```

(Line 19 is the last key of `stopped`: it ends with `"` and no comma, and line 20 is `  },`. Keep it that way.)

`stand.lead` lists releases, not the milestones built, so it does not change. No phase entry is added and no `id`
changes.

7d. In the caption (line 315), replace exactly:

```text
A failure anywhere stops the run as <code>escalated</code>; <code>unlit resume</code> continues it.
```

with:

```text
A story that fails stops alone: the others go on, and the run ends <code>escalated</code> when nothing more can start; <code>unlit resume</code> continues it.
```

(The caption is HTML outside the JSON block, so `<code>` is right there.)

- [ ] **Step 8: `CLAUDE.md` — the engine's modules name `resources`**

In `CLAUDE.md`, replace exactly these two lines (4-5):

```markdown
The board and the run engine are built, and replaced `brd` and `am` on 2026-12-07; the engine is the modules `harness`,
`runs`, `runstore` and `workflow` in `unlit/modules/`.
```

with:

```markdown
The board and the run engine are built, and replaced `brd` and `am` on 2026-12-07; the engine is the modules `harness`,
`resources` (the machine's slot limits), `runs`, `runstore` and `workflow` in `unlit/modules/`.
```

- [ ] **Step 9: Run the checks and see them pass (GREEN)**

Run:

```bash
grep -n 'instead of escalating' README.md
grep -n 'data folder' README.md
grep -n 'governor_limit\|UNLIT_RESOURCES\|config.toml\|max-limit-wait\|max-concurrent' README.md
grep -n '^#### Time limits\|^## Resources\|XDG_CONFIG_HOME\|only lower\|never killed, paused or slowed' README.md
grep -n 'FolderHostReader' docs/project/testing.md
grep -n '`resources`' CLAUDE.md
grep -n 'A failure anywhere' docs/roadmap.html
python3 - <<'EOF'
import json, re
page = open("docs/roadmap.html", encoding="utf-8").read()
block = re.search(r'<script type="application/json" id="roadmap-data">(.*?)</script>', page, re.S).group(1)
data = json.loads(block)
assert data["draft"] == 61, data["draft"]
def strings(node):
    if isinstance(node, str):
        yield node
    elif isinstance(node, dict):
        for value in node.values():
            yield from strings(value)
    elif isinstance(node, list):
        for value in node:
            yield from strings(value)
bad = [text[:80] for text in strings(data["stopped"]) if "<" in text or "**" in text or "](" in text]
assert not bad, bad
assert "M08 Run ergonomics` was built" in data["stopped"]["note"]
print("roadmap JSON ok")
EOF
git diff --stat
```

Expected:
- `instead of escalating`: nothing.
- `data folder`: nothing (the README never had it; the machine file is in the config folder).
- the topic grep: lines for `--max-limit-wait` (Runs), `--max-concurrent` (Runs), `config.toml`, `UNLIT_RESOURCES`,
  `governor_limit` (Resources).
- the anchor grep: `#### Time limits`, `## Resources`, the `XDG_CONFIG_HOME` line, the `only lower` line, the
  `never killed, paused or slowed` line.
- `FolderHostReader`: line 248. `` `resources` ``: line 5 of `CLAUDE.md`. `A failure anywhere`: nothing.
- `roadmap JSON ok`.
- `git diff --stat`: exactly `CLAUDE.md`, `README.md`, `docs/project/testing.md`, `docs/roadmap.html`; nothing
  under `unlit/` or `tests/`, no `engine-deviations.md`, no `architecture.md`. About 130 lines changed in all.

Then run the two gates (and not the suite):

```bash
uv run ruff check
uv run xarch check --strict
```

Expected: both pass (the card touches no Python and moves no file in `unlit/`).

Finally read the new `## Resources` section once from top to bottom, and check that no sentence says a waiting or
running step is paused, killed or slowed, and no sentence says the profile can raise a limit.

- [ ] **Step 10: Commit**

```bash
git add README.md docs/project/testing.md docs/roadmap.html CLAUDE.md
git commit -F - <<'EOF'
docs: the README and the architecture pages say what M08 built

The README gains "Time limits" (the order of precedence, the keys and the
flag, the near-limit flag), the usage-limit wait, the stuck story and the
resume bounds under "Runs", and a new "Resources" section (the machine
file in the config folder, auto, the profile's keys, UNLIT_RESOURCES=off,
governor_limit, the resources key of unlit status, costs and nice).
testing.md says /proc and /sys are files under a root. The roadmap says
M08 was built; CLAUDE.md names the module resources.

docs/project/architecture.md is not changed: it is the generic xarch page
and names no unlit module, so the list of the engine's modules lives in
CLAUDE.md.

Plan-Hash: <hash>
EOF
```

Replace `<hash>` with the `plan_hash` given to the implement step (the engine passes it; a commit on a card branch
must carry the `Plan-Hash` trailer).

---

## Self-review against the spec

| Spec section | Where in this plan |
|---|---|
| §0 step limit, first line | the plan's first line; Global Constraints; Step 9 runs only ruff and xarch |
| §1 the five documents, the commit message | Steps 2-8; Step 10 |
| §3 the machine file's folder is the config folder | Step 5 "The machine file"; Review Focus 1; Step 9 grep |
| §4.1 Time limits | Steps 2-3 |
| §4.2 Usage limits (the old clause gone) | Step 4; Step 9 grep |
| §4.3 the stuck story and the resume flags | Step 4 |
| §4.4 Resources (all ten points, the two-machine table) | Step 5 |
| §4.5 testing.md section 6 | Step 6 |
| §4.6 roadmap: draft, updated, note, resume, stand.lead unchanged, no phase, caption, JSON parses | Step 7; Step 9 parse check |
| §4.7 CLAUDE.md | Step 8 |
| §5 architecture.md not changed, said in the commit body | Global Constraints; Step 10 body |
| §6 proof table | Steps 1 and 9 |
| §7 out of scope (engine-deviations, test map, architecture.md) | Global Constraints; Step 9 `git diff --stat` |
| §8 review focus | Review Focus 1-5, each pinned in Step 9 |

Out of scope, for the report: `docs/project/engine-deviations.md:1932` says the machine file is "in the data
folder"; the code puts it in the config folder. Card 12.1 owns that file.

<!-- task-pipeline: validated -->
