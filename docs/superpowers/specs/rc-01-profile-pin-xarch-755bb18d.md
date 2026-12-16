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
