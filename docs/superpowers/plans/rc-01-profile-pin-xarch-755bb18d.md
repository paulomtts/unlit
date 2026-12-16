# RC.01 The profile: pin `xarch` v0.4.1, only edge ports need a fake, integration tests may import `bootstrap/`

Card `755bb18d`, story SA (Foundations), milestone M09 Real-code tests. Plan Task 1 ("The profile allows the new rule").

Parent design spec: `docs/superpowers/specs/2026-12-09-real-code-tests-design.md` on the local branch
`docs/real-code-tests-spec` (commit `f649c345`); it is not in this checkout's tree. Read it with
`git show f649c345:docs/superpowers/specs/2026-12-09-real-code-tests-design.md`. Line numbers below are of that file.

## 1. Goal

After this card, the toolchain and the profile allow the milestone's rule ("tests run real code, only the edges are
faked") without any change to `unlit/` or `tests/`:

- the dev dependency `xarch` is the release v0.4.1, which has the `fakes.only` key;
- the `stand-ins` guard asks a fake only of the seven edge ports that are read;
- an integration test may import `unlit.bootstrap`;
- `xarch where <integration test path>` tells an agent the new rule (litmus, what a test may touch, where its data
  comes from).

Nothing is enforced more loosely than the parent spec allows (parent 3.4, line 208: "No guard is switched off, no
`uses.never` entry is dropped").

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| The profile changes in three places, all in this task and nowhere else | parent 3.4, lines 178-208 |
| `fakes.only` lists exactly seven read edge ports; `Sleeper`, `Reexec`, `Clock`, `IdSource` are not listed | parent 3.4, lines 180-201 |
| `tiers.integration.imports.also: [parts.bootstrap]` | parent 3.4, line 203; question 2, lines 528-531 |
| `litmus`, `docs.may_touch`, `docs.data` of `tiers.integration` take section 3.3's wording | parent 3.4, lines 205-206; 3.3, lines 113, 117-121, 157 |
| The release is chosen by the owner; the pin changes and the profile changes only; any new finding the pin brings stops the task, reported, not worked around | parent 9, rows at lines 499-500; question 1, lines 522-527 |
| `xarch` itself is out of scope | parent 10 |

Owner's decisions on this card (they replace the plan's "Blocked on the owner" line and the `main`-commit wording of
the risk row at line 500): the release is `xarch` **v0.4.1** (v0.4.0 plus the `fakes.only` key), from GitHub's
`main`, tag `v0.4.1`. Questions 1 and 2 are settled as the parent spec assumed; they are not reopened.

## 3. What exists today (the code wins over the card)

- `pyproject.toml:28`: `dev = ["pytest", "ruff", "xarch @ git+https://github.com/paulomtts/xarch@v0.4.0"]`.
  (The card says line 28; the explore step said 29; the file says 28.)
- `uv.lock:396` and `uv.lock:402` pin `rev=v0.4.0#178950231e...`.
- `architecture/unlit/unlit.yaml:244-261` is `tiers.integration`; it has no `imports` key.
  The acceptance tier (line ~305) has `imports: {may: [parts.bootstrap]}`, the model for the spelling.
- `architecture/unlit/unlit.yaml:370-373`: `fakes: {folder: fakes, for: [ports], prefix: Fake}`, no `only`.
- The tag `v0.4.1` exists on `github.com/paulomtts/xarch` and points at commit `6754bdf0240f6207d7866e2d4991188a1c266abb`. Its `keys.yaml` spells the key
  `fakes.only`, a list of `<file below the app>:<port>`, which matches the parent spec's proposed spelling.
- All seven ports of parent 3.4 exist and are read ports (each has a method that returns a value):
  `ProcessLauncher`, `ProbeRunner`, `Detacher` (harness), `CommandRunner`, `GitPort` (workflow), `Polls`,
  `Processes` (runstore).

## 4. Required behaviour

### 4.1 The pin

- B1. `pyproject.toml`'s `xarch` dev dependency reads `xarch @ git+https://github.com/paulomtts/xarch@v0.4.1`.
- B2. After `uv sync`, `uv.lock` resolves `xarch` to `rev=v0.4.1#6754bdf0240f6207d7866e2d4991188a1c266abb`, and
  `uv run xarch --version` prints `xarch 0.4.1`.
- B3. With the new pin and the **unchanged** profile, `uv run xarch check --strict` prints `OK: no violations`.

Error paths (each one stops the card: report, change nothing else, pin nothing else):

- E1. `v0.4.1` cannot be fetched (tag missing, network refused, `uv sync` fails): stop; `pyproject.toml` and
  `uv.lock` are restored to `v0.4.0`.
- E2. v0.4.1 has no `fakes.only` key (`uv run xarch profile explain fakes` does not list it): stop, as E1.
- E3. B3 fails: v0.4.1 reports a finding on the unchanged profile. Stop; report the finding verbatim; do not edit the
  profile, `unlit/` or `tests/` to silence it. Do not pin `main` or any other commit instead.

### 4.2 The profile

- B4. `fakes` gains `only`, with exactly these seven entries, in this order, spelled as v0.4.1 spells the key
  (paths relative to the app root `unlit/`):

  ```yaml
  fakes:
    folder: fakes
    for: [ports]
    prefix: Fake
    only:
      - modules/harness/application/ports/process_launcher.py:ProcessLauncher
      - modules/harness/application/ports/probe_runner.py:ProbeRunner
      - modules/harness/application/ports/detacher.py:Detacher
      - modules/workflow/application/ports/command_runner.py:CommandRunner
      - modules/workflow/application/ports/git.py:GitPort
      - modules/runstore/application/ports/polls.py:Polls
      - modules/runstore/application/ports/processes.py:Processes
  ```

  `folder`, `for` and `prefix` keep their values.
- B5. `tiers.integration` gains `imports: {also: [parts.bootstrap]}`. No other tier's `imports` changes.
- B6. `tiers.integration.litmus` is the new litmus of `docs/project/testing.md` section 3.2 as quoted in the parent's
  section 3.3 (parent lines 117-121), verbatim without the leading `**Litmus test.**` label:

  > Does it drive one use case through its real controller, wired as the program wires it, from the state in `given`
  > with the command in `when`, and assert the `Result` in `then`? If yes, it is an integration test. If it asserts
  > what a fake of `unlit`'s own code holds, it proves the fake: assert the `Result`, or what a real read gives back.
  > If it asserts how a row is stored or read back, it is a unit test of the adapter. If it needs a fake that is not
  > an edge, the fake is the bug.
- B7. `tiers.integration.docs.may_touch` is the fourth column of the parent's integration row (line 113):

  > the real controller over the real adapters, other modules included, as `bootstrap/` wires them; fakes only for
  > the edges (section 6); files and SQLite in the sandbox folder; real `git` only in a repository in the sandbox
- B8. `tiers.integration.docs.data` is the parent's section 7 integration row (line 157):

  > the `given` column: what the real stores hold, written through the real controllers or ports by the module's
  > `wired(...)` helper, and what the edges answer; a builder per aggregate for the common shape, never a shared
  > dataset
- B9. B6-B8 are written as `>-` folded scalars (the file's existing style); each value parses to the single line
  quoted above, with no stray line breaks or doubled spaces.
- B10. Nothing else in the profile changes: `proves`, `subject`, `one_file_per`, `cases_from`, `example`, `helpers`
  of the integration tier; every other tier; `guards` (including `guards.dead-code.known`); `checks`; `files`
  (including `files.AGENTS.md`); `docs`.

### 4.3 What the tools report after the change

- B11. `uv run xarch profile check` prints `OK: the profile is valid`. Its looser-than-`cli` lines gain exactly two,
  both expected and owner-approved (not new findings), and nothing else:
  `the integration tests may also import parts.bootstrap (tiers.integration.imports.also)` and
  `only the read ports fakes.only names need a fake (fakes.only)` (v0.4.1 lists any `fakes.only` the bundled `cli`
  profile does not write as looser). The litmus and `docs` edits add no looser line. The same two lines appear in
  `xarch check --strict`'s enforcement section, which still ends `OK: no violations`. Any other new line stops the
  card (E4). (All of B11-B13 were confirmed against v0.4.1 on a scratch copy of this tree during spec review.)
- B12. `uv run xarch where tests/modules/runs/application/test_run.py` names `bootstrap/` (last) under `may import`,
  its `tier may touch` is the B7 sentence and its `tier litmus` the B6 sentence, each on one line.
- B13. `uv run xarch check --strict` prints `OK: no violations` with the edited profile. Every existing fake in
  `tests/fakes/` stays allowed: v0.4.1 does not reject a fake of an unlisted port.
- B14. `uv run pytest -q` and `uv run ruff check` stay green; the test count is the count before the card.

Error paths:

- E4. B11 shows a looser line other than the two named, or `profile check` refuses the file: fix the spelling to what
  v0.4.1 accepts; if the only way to pass is to loosen something else, stop and report.
- E5. An entry of `fakes.only` is reported stale (fire-only, no methods, or names no port): the code wins; report the
  entry and the release's message; do not drop it silently and do not add a port to make it pass.
- E6. B13 reports a violation: stop and report; do not edit `unlit/` or `tests/` in this card.

## 5. Tests that prove it

This card adds no test file: it edits configuration only, and the card forbids changes to `tests/`
(`tests/architecture/test_rules.py` is not edited). The proof is the toolchain's own checks, run as commands:

| Check | Tier / why | Proves |
|---|---|---|
| `uv sync`; `grep xarch uv.lock`; `uv run xarch --version` | build: the dependency resolves | B1, B2, E1 |
| `uv run xarch profile explain fakes` lists `only` | tool contract: the release has the key | E2 |
| `uv run xarch check --strict` before the profile edit | architecture gate: the pin alone brings no finding | B3, E3 |
| `uv run xarch profile check` | profile validation: the file is valid; the looser lines are exactly the expected ones | B4-B11, E4, E5 |
| `uv run xarch where tests/modules/runs/application/test_run.py` | the documentary keys reach an agent | B5, B7, B12 |
| `python -c` / `yq` read of the three keys, or `xarch where` output | the folded scalars parse to the quoted sentences | B9 |
| `git diff --stat` shows only `pyproject.toml`, `uv.lock`, `architecture/unlit/unlit.yaml` | scope | B10 |
| `uv run xarch check --strict`, `uv run pytest -q`, `uv run ruff check` after the edit | the three gates; the existing architecture meta-tests (`tests/architecture/`) run under pytest and read the profile | B13, B14 |

The guard behaviour that `fakes.only` enables (a fake for an unlisted read port is no longer required) is first
exercised by the later cards that delete own-code fakes; `tests/architecture/test_fakes_are_edges.py` (parent 3.3,
section 6 wording) belongs to a sibling card.

## 6. Out of scope

- Any change to `unlit/` or `tests/`, `AGENTS.md`, or `docs/project/testing.md` (the wording of parent 3.2 and 3.3 in
  those files is plan Task 2 and later).
- Any other profile key; `files.AGENTS.md`; `guards.dead-code.known`.
- `bootstrap/`'s `Edges` seam and `App.ports` (parent 5.1, 5.2), `tests/fakes/edges.py` (5.3), the guard
  `test_fakes_are_edges.py` (6): sibling cards of story SA.
- `xarch` itself, pinning `main` or any commit other than tag `v0.4.1`.
- Milestone-wide exclusions (parent 10): `tests/scenario/`, `tests/soak/`, `tests/acceptance/`, `tests/cli/`,
  `pytest-xdist`.

## 7. Hand-off to the planner

- One task: the three files change together and no reviewer could accept the pin without the profile edit (the card
  is one commit: `profile: only edge ports need a fake; integration tests may import bootstrap`). Steps follow the
  card's six steps; step 2 (`xarch check --strict` on the pin alone) is a hard stop point.
- The commit body notes "the card says `pyproject.toml:28`; the file agrees" only if a line number differs at the
  time of the edit; and names the `fakes.only` looser line if `profile check` prints one.
- Hand commits in a run need the `Plan-Hash` trailer.
- Review Focus candidates: E3 (a finding from the pin alone), E5 (a stale `only` entry), B9 (a folded scalar that
  parses with a backtick or colon broken), B10 (an unrelated key reformatted by an editor), B11 (an unexpected
  looser line).

---

# RC.01 Pin `xarch` v0.4.1 and allow the real-code rule in the profile: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Pin the dev dependency `xarch` to tag v0.4.1, then edit three places of `architecture/unlit/unlit.yaml`
(`fakes.only`, `tiers.integration.imports.also`, the integration tier's `litmus` / `docs.may_touch` / `docs.data`), with
no change to `unlit/` or `tests/`.

**Architecture:** Configuration only. The pin comes first and is checked alone against the unchanged profile (a hard
stop point). Then the profile is edited and checked with `xarch profile check`, `xarch where` and the three gates.
The spec above is the contract; this plan only orders the work and gives the exact text.

**Tech Stack:** `uv` (dependency groups, `uv.lock`), `xarch` v0.4.1 (architecture checker, YAML profile), PyYAML (comes
with `xarch`, used to read the folded scalars back), pytest, ruff.

**Spec:** `docs/superpowers/specs/rc-01-profile-pin-xarch-755bb18d.md` (prepended above). Parent design:
`git show f649c345:docs/superpowers/specs/2026-12-09-real-code-tests-design.md`.

## Global Constraints

- The pin is exactly `xarch @ git+https://github.com/paulomtts/xarch@v0.4.1`; never `main` or any other commit.
- `uv.lock` resolves `xarch` to `rev=v0.4.1#6754bdf0240f6207d7866e2d4991188a1c266abb` (tag v0.4.1); no other commit.
- Only three files change: `pyproject.toml`, `uv.lock`, `architecture/unlit/unlit.yaml`.
- No change to `unlit/`, `tests/`, `AGENTS.md`, `docs/project/testing.md`, or any other profile key (`guards`,
  `checks`, `files`, `docs`, other tiers, the integration tier's `proves`/`subject`/`one_file_per`/`cases_from`/
  `example`/`helpers`).
- Never loosen the profile, a guard, a gate or an existing test. A finding the pin brings is reported, never worked
  around.
- `fakes.only` lists exactly the seven ports of B4, in B4's order.
- The edited `litmus`, `docs.may_touch`, `docs.data` are `>-` folded scalars, lines at most 120 characters.
- No `#` comments added anywhere.
- The commit carries the `Plan-Hash` trailer copied from this branch's spec-and-plan commit.
- Process safety: never `pkill`/`killall`/`kill` by pattern; wrap long commands in `timeout`.

## Review Focus

- E3: the pin alone makes `xarch check --strict` report a finding on the unchanged profile; the expected behavior is
  that the engineer stops, restores `v0.4.0`, and reports the finding verbatim (Task 1 Step 4 is the stop point).
- E5: v0.4.1 reports an entry of `fakes.only` stale (fire-only, no methods, names no port); expected: stop and report,
  never drop the entry or add a port (Task 1 Step 9 checks the `profile check` output for any line naming an entry).
- B9: a folded scalar wraps at a backtick, a colon or an apostrophe (`` `unlit`'s ``, `wired(...)`) and parses to a
  different sentence; expected: each value reads back exactly as the spec's sentence (Task 1 Step 8 compares them
  with PyYAML).
- B10: an editor reformats an unrelated key (quotes, flow style, line wrap); expected: the profile diff shows only
  the three edits (Task 1 Step 11 checks the diff line by line).
- B11: `profile check` prints a looser-than-`cli` line other than the two named; expected: stop per E4 (Task 1 Step 9
  diffs the looser lines against the baseline).

---

### Task 1: Pin `xarch` v0.4.1 and allow the real-code rule in the profile

**Files:**
- Modify: `pyproject.toml:28`
- Modify: `uv.lock` (regenerated by `uv sync`, lines ~396 and ~402)
- Modify: `architecture/unlit/unlit.yaml:244-260` (`tiers.integration`) and `architecture/unlit/unlit.yaml:370-373`
  (`fakes`)
- Test: none added (the spec forbids changes to `tests/`); the checks are the commands below.

**Interfaces:**
- Consumes: nothing from other tasks.
- Produces: the profile keys `fakes.only` (seven `<file>:<port>` entries) and `tiers.integration.imports.also:
  [parts.bootstrap]` that sibling cards of story SA rely on (they delete own-code fakes and import `unlit.bootstrap`
  from integration tests).

- [ ] **Step 1: Record the baseline**

Run each and keep the output in a scratch file outside the worktree (for example `/tmp/rc01-before.txt`):

```bash
mkdir -p /tmp/rc01
uv run xarch --version > /tmp/rc01/version-before.txt
uv run xarch profile check > /tmp/rc01/profile-check-before.txt 2>&1
uv run xarch check --strict > /tmp/rc01/check-before.txt 2>&1
timeout 900 uv run pytest -q > /tmp/rc01/pytest-before.txt 2>&1; tail -1 /tmp/rc01/pytest-before.txt
uv run ruff check
git log -1 --format='%(trailers:key=Plan-Hash)'
```

Expected: `xarch 0.4.0`; `profile check` ends `OK: the profile is valid` and lists six "looser than cli" lines (all
`parts.adapters`, `parts.domain`, `parts.kernel` imports); `check --strict` prints `OK: no violations`; pytest is green
(note the passed count `N`); ruff prints `All checks passed!`; the last line prints `Plan-Hash: <hex>` (keep `<hex>`
for Step 12; if it prints nothing, run `git log --format='%h %(trailers:key=Plan-Hash)' -5` and take the newest one on
this branch).

- [ ] **Step 2: Change the pin**

In `pyproject.toml` line 28, replace

```toml
dev = ["pytest", "ruff", "xarch @ git+https://github.com/paulomtts/xarch@v0.4.0"]
```

with

```toml
dev = ["pytest", "ruff", "xarch @ git+https://github.com/paulomtts/xarch@v0.4.1"]
```

If the line is not at 28 when you edit it, note the real line for the commit body (spec section 7).

- [ ] **Step 3: Resolve and check the pin (B1, B2, E1, E2)**

```bash
timeout 300 uv sync
grep -n 'xarch' uv.lock
uv run xarch --version
uv run xarch profile explain fakes
```

Expected:
- `uv sync` succeeds;
- `uv.lock` shows `{ name = "xarch", git = "https://github.com/paulomtts/xarch?rev=v0.4.1" }` and
  `source = { git = "https://github.com/paulomtts/xarch?rev=v0.4.1#6754bdf0240f6207d7866e2d4991188a1c266abb" }`;
- `xarch 0.4.1`;
- `profile explain fakes` lists a key `only`.

If `uv sync` fails, the tag is missing, the commit differs, or `only` is not listed (E1/E2): run
`git checkout -- pyproject.toml uv.lock && uv sync`, stop, and report the command and its output. Do not try another
ref.

- [ ] **Step 4: HARD STOP POINT: the pin alone brings no finding (B3, E3)**

```bash
uv run xarch check --strict > /tmp/rc01/check-pin-only.txt 2>&1; echo "exit $?"; cat /tmp/rc01/check-pin-only.txt
uv run xarch profile check > /tmp/rc01/profile-check-pin-only.txt 2>&1; diff /tmp/rc01/profile-check-before.txt /tmp/rc01/profile-check-pin-only.txt
```

Expected: `OK: no violations`, exit 0; `profile check` still ends `OK: the profile is valid` (a difference in the
`match:` numbers is acceptable; a new "looser than cli" line is not and is reported like a finding).

If `check --strict` reports any violation: copy the output verbatim into your report, run
`git checkout -- pyproject.toml uv.lock && uv sync`, and stop. Do not edit the profile, `unlit/` or `tests/`, and do
not pin another commit.

- [ ] **Step 5: Add `fakes.only` (B4)**

In `architecture/unlit/unlit.yaml`, replace

```yaml
fakes:
  folder: fakes
  for: [ports]
  prefix: Fake
```

with

```yaml
fakes:
  folder: fakes
  for: [ports]
  prefix: Fake
  only:
    - modules/harness/application/ports/process_launcher.py:ProcessLauncher
    - modules/harness/application/ports/probe_runner.py:ProbeRunner
    - modules/harness/application/ports/detacher.py:Detacher
    - modules/workflow/application/ports/command_runner.py:CommandRunner
    - modules/workflow/application/ports/git.py:GitPort
    - modules/runstore/application/ports/polls.py:Polls
    - modules/runstore/application/ports/processes.py:Processes
```

- [ ] **Step 6: Replace the integration tier's litmus and add `imports.also` (B5, B6, B9)**

In `architecture/unlit/unlit.yaml`, replace the whole `litmus` value of `tiers.integration` (lines 246-251 today):

```yaml
    litmus: >-
      Does it drive one use case through its real controller, from the state in `given` with the command in `when`,
      and assert the `Result` in `then`? If yes, it is an integration test. If it asserts what a fake holds instead of
      the `Result`, check first that the `Result` would not already say it. If it asserts how a row is stored or read
      back, it is a unit test of the adapter. If it mocks a repo to assert it was called, fake the repo and assert the
      `Result`.
    docs:
```

with (the `imports` line sits between `litmus` and `docs`, as in the `rendering` tier):

```yaml
    litmus: >-
      Does it drive one use case through its real controller, wired as the program wires it, from the state in `given`
      with the command in `when`, and assert the `Result` in `then`? If yes, it is an integration test. If it asserts
      what a fake of `unlit`'s own code holds, it proves the fake: assert the `Result`, or what a real read gives back.
      If it asserts how a row is stored or read back, it is a unit test of the adapter. If it needs a fake that is not
      an edge, the fake is the bug.
    imports: {also: [parts.bootstrap]}
    docs:
```

- [ ] **Step 7: Replace `docs.may_touch` and `docs.data` of the integration tier (B7, B8, B9)**

Replace

```yaml
      may_touch: real controllers only; their ports are `tests/fakes/`, or `Mock(spec=<Port>)` for fire-only ports
```

with

```yaml
      may_touch: >-
        the real controller over the real adapters, other modules included, as `bootstrap/` wires them; fakes only for
        the edges (section 6); files and SQLite in the sandbox folder; real `git` only in a repository in the sandbox
```

and replace

```yaml
      data: >-
        the `given` column: the state the fakes start with; a builder per aggregate for the common shape, never a
        shared dataset
```

with

```yaml
      data: >-
        the `given` column: what the real stores hold, written through the real controllers or ports by the module's
        `wired(...)` helper, and what the edges answer; a builder per aggregate for the common shape, never a shared
        dataset
```

Leave `subject`, `one_file_per`, `cases_from`, `example`, `helpers` and `proves` as they are. The `data:` key that
changes is the one under `tiers.integration.docs` (the line after `cases_from: "a Given / When / Then table: ..."`),
not the `unit` or `git` tier's.

- [ ] **Step 8: Read the keys back and compare with the spec (B4, B5, B6, B7, B8, B9)**

Write this script to `/tmp/rc01/readback.py` (outside the worktree, so it is never committed):

```python
import sys

import yaml

LITMUS = (
    "Does it drive one use case through its real controller, wired as the program wires it, from the state in "
    "`given` with the command in `when`, and assert the `Result` in `then`? If yes, it is an integration test. If it "
    "asserts what a fake of `unlit`'s own code holds, it proves the fake: assert the `Result`, or what a real read "
    "gives back. If it asserts how a row is stored or read back, it is a unit test of the adapter. If it needs a fake "
    "that is not an edge, the fake is the bug."
)
MAY_TOUCH = (
    "the real controller over the real adapters, other modules included, as `bootstrap/` wires them; fakes only for "
    "the edges (section 6); files and SQLite in the sandbox folder; real `git` only in a repository in the sandbox"
)
DATA = (
    "the `given` column: what the real stores hold, written through the real controllers or ports by the module's "
    "`wired(...)` helper, and what the edges answer; a builder per aggregate for the common shape, never a shared "
    "dataset"
)
ONLY = [
    "modules/harness/application/ports/process_launcher.py:ProcessLauncher",
    "modules/harness/application/ports/probe_runner.py:ProbeRunner",
    "modules/harness/application/ports/detacher.py:Detacher",
    "modules/workflow/application/ports/command_runner.py:CommandRunner",
    "modules/workflow/application/ports/git.py:GitPort",
    "modules/runstore/application/ports/polls.py:Polls",
    "modules/runstore/application/ports/processes.py:Processes",
]

profile = yaml.safe_load(open(sys.argv[1]))
integration = profile["tiers"]["integration"]
assert integration["litmus"] == LITMUS, integration["litmus"]
assert integration["docs"]["may_touch"] == MAY_TOUCH, integration["docs"]["may_touch"]
assert integration["docs"]["data"] == DATA, integration["docs"]["data"]
assert integration["imports"] == {"also": ["parts.bootstrap"]}, integration["imports"]
assert profile["fakes"] == {"folder": "fakes", "for": ["ports"], "prefix": "Fake", "only": ONLY}, profile["fakes"]
for name, tier in profile["tiers"].items():
    if name != "integration" and "imports" in tier:
        print(name, tier["imports"])
print("readback OK")
```

Run:

```bash
uv run python /tmp/rc01/readback.py architecture/unlit/unlit.yaml
git show HEAD:architecture/unlit/unlit.yaml > /tmp/rc01/unlit-before.yaml
uv run python - <<'EOF'
import yaml
before = yaml.safe_load(open("/tmp/rc01/unlit-before.yaml"))
after = yaml.safe_load(open("architecture/unlit/unlit.yaml"))
for name in before["tiers"]:
    if name != "integration":
        assert before["tiers"][name] == after["tiers"][name], name
for key in before:
    if key not in ("tiers", "fakes"):
        assert before[key] == after[key], key
b, a = dict(before["tiers"]["integration"]), dict(after["tiers"]["integration"])
for k in ("litmus", "imports"):
    b.pop(k, None); a.pop(k, None)
bd, ad = dict(b.pop("docs")), dict(a.pop("docs"))
for k in ("may_touch", "data"):
    bd.pop(k); ad.pop(k)
assert b == a and bd == ad
before_lines = set(open("/tmp/rc01/unlit-before.yaml").read().splitlines())
added = [line for line in open("architecture/unlit/unlit.yaml").read().splitlines() if line not in before_lines]
assert all(len(line) <= 120 and line.rstrip() == line for line in added), added
print("unchanged OK")
EOF
```

Expected: the other tiers with `imports` print as before (`rendering`, `git`, `acceptance`, `scenario`, `soak`,
`guard`), then `readback OK`, then `unchanged OK`. Any `AssertionError` prints the value that differs: fix the YAML
text and run again.

- [ ] **Step 9: `profile check` names exactly the two expected looser lines (B11, E4, E5)**

```bash
uv run xarch profile check > /tmp/rc01/profile-check-after.txt 2>&1; echo "exit $?"
grep -E '^    ' /tmp/rc01/profile-check-before.txt | grep -v -E '^    only here' > /tmp/rc01/looser-before.txt
grep -E '^    ' /tmp/rc01/profile-check-after.txt | grep -v -E '^    only here' > /tmp/rc01/looser-after.txt
diff /tmp/rc01/looser-before.txt /tmp/rc01/looser-after.txt
tail -1 /tmp/rc01/profile-check-after.txt
```

Expected: exit 0; the `diff` shows exactly two added lines and no removed line:

```
>     the integration tests may also import parts.bootstrap (tiers.integration.imports.also)
>     only the read ports fakes.only names need a fake (fakes.only)
```

(their order in the file may differ); the last line is `OK: the profile is valid`.

If `profile check` refuses the file, or the diff shows any other line (E4): fix the spelling to what v0.4.1 accepts
(`uv run xarch profile explain fakes`, `uv run xarch profile explain tiers` print the accepted keys); if the only way
to pass is to loosen something else, restore all three files (`git checkout -- pyproject.toml uv.lock
architecture/unlit/unlit.yaml && uv sync`), stop, and report. If any line names one of the seven `fakes.only` entries
as stale, unknown, fire-only or without methods (E5): stop and report the entry and the message verbatim; do not drop
the entry and do not add a port.

- [ ] **Step 10: `xarch where` tells an agent the new rule (B12), and the gates stay green (B13, B14)**

```bash
uv run xarch where tests/modules/runs/application/test_run.py
uv run xarch check --strict; echo "exit $?"
timeout 900 uv run pytest -q 2>&1 | tail -1
uv run ruff check
```

Expected:
- `xarch where`: the `may import:` line ends with `bootstrap/` (after `kernel/logic/`); `tier may touch:` is, on one
  line, `the real controller over the real adapters, other modules included, as `bootstrap/` wires them; fakes only for
  the edges (section 6); files and SQLite in the sandbox folder; real `git` only in a repository in the sandbox`;
  `tier litmus:` is, on one line, the B6 sentence starting `Does it drive one use case through its real controller,
  wired as the program wires it,`.
- `xarch check --strict`: the enforcement section holds the six earlier looser lines plus the two of Step 9, and the
  output ends `OK: no violations` (it may print that line first, as it does today); exit 0. A violation (E6), for
  example a fake under `tests/fakes/` reported for an unlisted port: stop and report, do not edit `unlit/` or
  `tests/`.
- pytest: green, the same passed count `N` as in Step 1.
- ruff: `All checks passed!`.

- [ ] **Step 11: Scope check (B10)**

```bash
git status --short
git diff --stat
git diff architecture/unlit/unlit.yaml
```

Expected: `git diff --stat` lists only `architecture/unlit/unlit.yaml`, `pyproject.toml`, `uv.lock`. The profile diff
changes only the lines of the three edits (git may merge the first two into one hunk): the `litmus` text plus the new
`imports` line of `tiers.integration`, the `may_touch` and `data` values under its `docs`, and the eight added `only:`
lines under `fakes`; no other line, quote style or wrap changes. The `uv.lock` diff changes only
the `xarch` lines (the `rev=v0.4.0` → `rev=v0.4.1` source and, if the release changed them, the `xarch` package's own
dependency lines); if it changes other packages, run `git checkout -- uv.lock`, then `timeout 300 uv lock
--upgrade-package xarch` and check again. `git status` shows no other modified or untracked file except the
already-untracked spec and plan under `docs/superpowers/` (commit those only if the workflow has not already).

- [ ] **Step 12: Commit**

Replace `<hex>` with the value from Step 1. Add the line about `pyproject.toml:28` only if the line number differed in
Step 2.

```bash
git add pyproject.toml uv.lock architecture/unlit/unlit.yaml
git commit -F - <<'EOF'
profile: only edge ports need a fake; integration tests may import bootstrap

Pin the dev dependency xarch to v0.4.1, the release with the fakes.only
key. With the pin alone, xarch check --strict reports no violation.

The profile changes in three places:
- fakes.only lists the seven edge ports that are read: ProcessLauncher,
  ProbeRunner, Detacher, CommandRunner, GitPort, Polls, Processes;
- tiers.integration.imports.also: [parts.bootstrap];
- the integration tier's litmus, docs.may_touch and docs.data take the
  real-code wording of the testing guide.

xarch profile check lists two new looser-than-cli lines, both expected:
tiers.integration.imports.also and fakes.only.

Plan-Hash: <hex>
Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
EOF
git log -1 --format='%h %(trailers:key=Plan-Hash)'
```

Expected: the commit is created; the last command prints the short hash and `Plan-Hash: <hex>`.
<!-- task-pipeline: validated -->
