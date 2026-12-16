# RC.79 The suite's time over real code: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Measure `uv run pytest -q` now that the tests run real code, and write the measured number, against the
300 s budget, in the repository's testing document.

**Architecture:** Documentation only. One measurement (`uv run pytest -q --durations=25`), one paragraph in
`docs/project/testing.md` section 2, and a commit whose body carries the total, the test count and the 25 slowest
tests. No file under `unlit/` or `tests/` changes, and no speed lever is pulled: the levers are the owner's.

**Tech Stack:** `uv run pytest`, `uv run ruff check`, `uv run xarch check --strict`; Markdown.

**Spec:** the card (`c1cfdb8e`, below) and, for the budget and the levers, the milestone spec
`git show f649c345:docs/superpowers/specs/2026-12-09-real-code-tests-design.md` (section 8; section 11, question 8).
This flow has no spec file of its own; the card is prepended here as the spec.

---

## The card (the spec of this plan)

> **RC.79 docs: the suite's time over real code.** Deliverable: the measured suite time in spec section 8.
> Spec: 8, 11 (question 8). Plan: Story H, Task 79.
>
> **Files:** Modify: `docs/superpowers/specs/2026-12-09-real-code-tests-design.md` (section 8, the measured number)
>
> - Step 1: `uv run pytest -q --durations=25`. Write the total, the test count and the 25 slowest in the commit body.
> - Step 2: Under 300 s: write the number in the spec's section 8. Over 300 s: write the number, and what the slowest
>   files cost, and stop: the levers of section 8 are the owner's to choose.
> - Step 3: Gates, then `git commit -m "docs: the suite's time over real code"`.
>
> Out of scope for this card: adding `pytest-xdist` or any speed lever (the owner's call); the levers of section 8.

The spec's section 8, as it stands (read with `git show f649c345:...`):

> - **Budget: `uv run pytest -q` stays under 300 s** on the owner's machine. The last task measures it and writes the
>   number here. [...]
> - If the budget is missed, the levers, in order: fewer `git` processes per runs test (seed refs with
>   `git update-ref` in the template); a disk or database fake at the `infra/` client where a profile shows the cost;
>   `pytest-xdist` (a new dev dependency, the owner's call).

Question 8 of section 11 (settled): the suite budget is 300 s; `pytest-xdist` is added only if it is missed, and only on
the owner's word.

## Where the code wins over the card (say so in the commit body and the report)

1. **The spec file is not in this tree.** `docs/superpowers/specs/2026-12-09-real-code-tests-design.md` exists only on
   the local branch `docs/real-code-tests-spec` (commit `f649c345`), which this card's branch does not contain; a card
   commits only to its own branch. The number therefore goes into the living document that owns how the suite is run,
   `docs/project/testing.md` section 2 ("Running"), as one paragraph that names the budget, the measured time, the test
   count and the date. The spec on its own branch keeps "The last task measures it and writes the number here"; the
   owner copies the number there when that branch is next touched. The commit body says so.
2. **The plan's file name.** This repository keeps a card's plan under `docs/superpowers/plans/rc-79-...md`, not under
   the date-named path of the methodology.
3. **The temporary folder decides the number.** The test sandbox is `tempfile.mkdtemp(...)` (`tests/fakes/edges.py:27`),
   so it lives under `$TMPDIR`. An agent session's `TMPDIR` is on disk, and SQLite's fsyncs there make the suite many
   times slower: the planner's run in an agent shell had reached only 44% after 600 s. The budget is "on the owner's
   machine", where `TMPDIR` is unset and temp is `/tmp` (a `tmpfs`). The measurement therefore runs with
   `TMPDIR=/tmp PYTEST_DEBUG_TEMPROOT=/tmp`, and the paragraph and the commit body say so. The planner's own run that
   way, on 2026-12-16 at the card's base `0bf29f13`: `15387 passed in 283.47s (0:04:43)`, `real 4m45s`; slowest test
   `tests/architecture/test_map_rows_name_real_tests.py::test_every_map_row_names_a_test_that_exists` at 21.77 s. The
   engineer measures again and writes their own number; 283 s is close to 300 s, so the over-budget branch must stay
   ready.
4. **Gates in Step 5 run the architecture tests, not the whole suite.** Step 2 is itself a full green run of
   `uv run pytest -q` over the same code (only a Markdown file changes after it); the verify step runs the whole suite
   again. Step 5 runs `uv run pytest -q tests/architecture`, which holds the meta-tests a doc edit could break, so the
   card's implement step stays inside 30 minutes.

## Global Constraints

- Gates, all green at the end of the card on its own: `uv run pytest -q`, `uv run ruff check`,
  `uv run xarch check --strict`.
- Budget: `uv run pytest -q` stays under 300 s (spec section 8; section 11, question 8).
- `pytest-xdist` and every other speed lever of section 8 are out of scope: the owner's call. No dependency is added;
  `pyproject.toml` and `uv.lock` are not edited.
- No file under `unlit/` or `tests/` is edited; `tests/scenario/` and `tests/soak/` are not edited.
- The profile `architecture/unlit/unlit.yaml` and `tests/architecture/test_rules.py` are not edited. No guard, gate or
  test is loosened.
- History pages are left as they are: `docs/project/architecture-review-2026-12-08.md`,
  `docs/project/phase-03-review.md`, `docs/superpowers/**` (except this plan).
- The repository is public: no private project name, no personal path (no `/home/...`), no host name and no personal
  detail in the new text or the commit body. Paths in the durations list are repository-relative, as pytest prints them.
- The card starts no run, never calls `unlit run` or `unlit resume`, and pushes nothing.
- Process safety: stop a stuck run with `timeout`, never with `pkill`/`killall` or a pattern.
- The measurement runs with temp in memory: `TMPDIR=/tmp PYTEST_DEBUG_TEMPROOT=/tmp` (`/tmp` is a `tmpfs`; check with
  `df /tmp`). Never pass `--basetemp` to a disk path, and never measure under an on-disk `TMPDIR`.

## Review Focus

1. **A number measured on a warm or partial run.** A run with `-x`, `-k`, a path argument, `--lf` or a failure in it is
   not the suite's time. Expected: the number written is the wall total of one full, green `uv run pytest -q
   --durations=25` with no other argument. Owned by Task 1, Step 2 (the run must end `N passed`, with no `failed` or
   `error`, and the plan rejects any other output). A run under an on-disk `TMPDIR` is not the owner's number either:
   Step 2 checks `df /tmp` and sets `TMPDIR=/tmp PYTEST_DEBUG_TEMPROOT=/tmp`.
2. **The number and the commit body disagreeing.** Expected: the paragraph in `testing.md` and the commit body carry the
   same total and the same test count, from the same run. Owned by Task 1, Step 4 (`grep` of the paragraph against the
   saved run output).
3. **Over budget and a lever pulled anyway.** Expected: over 300 s, the card writes the number and the cost of the
   slowest files and stops; it adds no `xdist`, no fake, no `update-ref` change. Owned by Task 1, Step 6 (`git diff
   --stat` shows only `docs/project/testing.md`).
4. **A personal path or host detail leaking into a public doc.** The durations list and `time` output can carry absolute
   paths. Expected: none in the doc or the commit body. Owned by Task 1, Step 6 (`grep -n "/home/"`).
5. **The testing doc's Index or the "appears here and nowhere else" rule broken.** Expected: the new paragraph is inside
   section 2, adds no heading (so the Index stays right), and repeats no command other than the one the section already
   owns. Owned by Task 1, Step 4.

---

### Task 1: Measure the suite and write the number

**Files:**
- Modify: `docs/project/testing.md` (section 2 "Running", lines 53-59 today: one paragraph added after the bullet
  `- unit, integration, rendering, guard: \`<command>\``)
- Test: none of its own. This is a measurement; the checks are the gates and the greps of Steps 4 and 6.

**Interfaces:**
- Consumes: nothing from another task.
- Produces: nothing a later task uses. The paragraph text, the commit body.

- [ ] **Step 1: Check the starting point**

Run:

```bash
git status --short
git log --oneline -1
```

Expected: no output from `git status --short` (a clean tree), and the tip is the card's base. If the tree is not clean,
stop and report: the measurement must be of the committed suite.

- [ ] **Step 2: Measure the whole suite once**

Run, from the repository root, with nothing else heavy running on the machine. First check `/tmp` is in memory:

```bash
df /tmp | tail -1
```

Expected: the filesystem column reads `tmpfs`. If it does not, stop and report: the number would not be the owner's.

Then measure (it takes about five minutes; the command runs in the foreground with a 600 s tool timeout, or in the
background if the tool's timeout is shorter):

```bash
mkdir -p /tmp/rc79
( time TMPDIR=/tmp PYTEST_DEBUG_TEMPROOT=/tmp timeout 900 uv run pytest -q --durations=25 ) > /tmp/rc79/run.txt 2>&1; echo "exit=$?"
tail -40 /tmp/rc79/run.txt
```

Expected: `exit=0`; the summary line reads `N passed in T s (h:mm:ss)` (pytest's own total, the number this card
writes), optionally followed by `, K skipped` or `, W warnings`; no `failed`, no `error`. The `time` block after it
(`real`, `user`, `sys`) includes `uv`'s start-up; write pytest's total, and quote `real` in the commit body as a check.

If the run is not green, stop: the gates are red before the card started; report the failing test ids and do not write a
number.

If `timeout` fires (exit 124), the suite took over 900 s: that is over budget, and far from the planner's 283 s. Check
that `TMPDIR=/tmp` really reached the run (`df /tmp`), then stop and report the 900 s floor and the last progress
percentage printed; do not re-run for longer: a step must stay inside 30 minutes.

Pull the three facts out:

```bash
grep -E "^=+ .*(passed|failed).* in [0-9.]+s" /tmp/rc79/run.txt
grep -A26 -E "slowest 25 durations" /tmp/rc79/run.txt
grep -E "^real" /tmp/rc79/run.txt
```

Write down: the total `T` (seconds, as pytest prints it, rounded to the whole second for the doc), the test count `N`
(the `passed` count, plus `skipped` if any, named separately), and the 25 lines of durations.

- [ ] **Step 3: Choose the branch of the card's Step 2**

- `T < 300`: the budget holds. Go to Step 4 with the "under" paragraph.
- `T >= 300`: the budget is missed. Find what the slowest files cost:

```bash
TMPDIR=/tmp PYTEST_DEBUG_TEMPROOT=/tmp timeout 900 uv run pytest -q --durations=0 2>&1 \
  | grep -E "^[0-9.]+s (call|setup|teardown) " \
  | awk '{split($3,a,"::"); s[a[1]]+=$1} END {for (f in s) printf "%8.1f s  %s\n", s[f], f}' \
  | sort -rn | head -10 > /tmp/rc79/files.txt
cat /tmp/rc79/files.txt
```

Expected: ten lines, `<seconds> s  tests/.../test_x.py`, the costliest file first. Go to Step 4 with the "over"
paragraph. Do not change any test, fixture, dependency or config: the levers of spec section 8 are the owner's.

- [ ] **Step 4: Write the paragraph in `docs/project/testing.md` section 2**

Open `docs/project/testing.md`. Section 2 today reads:

```markdown
## 2. Running

One command runs every tier. It appears here and nowhere else.

- unit, integration, rendering, guard: `<command>`

The project also ships a linter config, `ruff.toml`, for the rules ...
```

Insert one paragraph between the bullet line and the `The project also ships a linter config` paragraph, with a blank
line before and after it. Fill `<N>`, `<T>` and the date (`YYYY-MM-DD`, the day of the run) from Step 2.

Under budget (`T < 300`):

```markdown
The suite has a time budget: the one command above stays under 300 s on the maintainer's machine, so it can gate every card. Measured on <YYYY-MM-DD>, with every test over real code and fakes only at the edges, and the temporary folder in memory (a `tmpfs`; with it on disk, SQLite's writes make the suite many times slower): <N> tests in <T> s. If the budget is missed, the levers, in order: fewer `git` processes per runs test (seed refs with `git update-ref` in the template repository); a disk or database fake at the `infra/` client where a profile shows the cost; running the tests in parallel with `pytest-xdist`, a new dev dependency and the maintainer's call.
```

Over budget (`T >= 300`), with the three costliest files of `/tmp/rc79/files.txt`:

```markdown
The suite has a time budget: the one command above stays under 300 s on the maintainer's machine, so it can gate every card. Measured on <YYYY-MM-DD>, with every test over real code and fakes only at the edges, and the temporary folder in memory (a `tmpfs`; with it on disk, SQLite's writes make the suite many times slower): <N> tests in <T> s, over the budget. The costliest files: `<file 1>` (<s1> s), `<file 2>` (<s2> s), `<file 3>` (<s3> s). The levers, in order, are the maintainer's to choose: fewer `git` processes per runs test (seed refs with `git update-ref` in the template repository); a disk or database fake at the `infra/` client where a profile shows the cost; running the tests in parallel with `pytest-xdist`, a new dev dependency.
```

The paragraph adds no heading, so the Index of the file stays right; it names no command, so "It appears here and
nowhere else" stays true of `<command>`. Keep the file's style: one paragraph on one line, as the rest of section 2.

Check the paragraph against the run:

```bash
grep -n "Measured on" docs/project/testing.md
grep -E "^=+ .* in [0-9.]+s" /tmp/rc79/run.txt
```

Expected: one hit in `testing.md`, inside section 2 (a line number between the `## 2. Running` and `## 3. Placement`
headings: `grep -n "^## [23]\." docs/project/testing.md`); its `<N>` and `<T>` match pytest's summary line.

- [ ] **Step 5: Run the gates**

```bash
TMPDIR=/tmp PYTEST_DEBUG_TEMPROOT=/tmp timeout 600 uv run pytest -q tests/architecture
uv run ruff check
uv run xarch check --strict
```

Expected: the architecture tests end `passed` with no `failed` (they hold the meta-tests a doc edit could break; the
whole suite was green in Step 2 over the same code, and the verify step runs it again); `ruff` prints
`All checks passed!`; `xarch check --strict` exits 0 with no violation.

- [ ] **Step 6: Check the diff is the doc alone and carries nothing private**

```bash
git diff --stat
git diff | grep -n "/home/\|/tmp/" ; echo "private-hits=$?"
```

Expected: `git diff --stat` lists exactly one file, `docs/project/testing.md`, `1 file changed, 2 insertions(+)` (the
paragraph and its blank line); `private-hits=1` (grep found nothing). Any other file in the stat is reverted with
`git checkout -- <file>` before the commit.

- [ ] **Step 7: Commit, with the measurement in the body**

Build the body from `/tmp/rc79/run.txt`. Strip any absolute path prefix from the durations lines (pytest prints them
repository-relative; check). Then:

```bash
git add docs/project/testing.md
git commit -F - <<'EOF'
docs: the suite's time over real code

Measured `uv run pytest -q --durations=25` on <YYYY-MM-DD>, the whole suite, green,
with TMPDIR=/tmp and PYTEST_DEBUG_TEMPROOT=/tmp (temp in memory, as on the owner's machine):
<N> passed[, <K> skipped] in <T> s (pytest's total; `time` real <R> s, with uv's start-up).
Budget (spec section 8): 300 s. <Under budget. | Over budget: the levers of section 8 are the owner's; none is pulled.>

The 25 slowest:
<the 25 lines of "slowest 25 durations", verbatim>

<Over budget only:>
The costliest files:
<the ten lines of /tmp/rc79/files.txt>

The code wins over the card: the spec file
docs/superpowers/specs/2026-12-09-real-code-tests-design.md is not in this tree
(it lives only on the local branch docs/real-code-tests-spec, f649c345), so the
number is written in docs/project/testing.md section 2, the living document that
owns how the suite is run. Spec section 8 keeps "the last task measures it and
writes the number here" until that branch is next touched.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
EOF
git log -1 --stat
```

Expected: one commit, one file changed. If `T >= 300`, stop here and report the number and the costliest files to the
owner: the card is done, and the lever is theirs to choose.

---

## Self-review against the card

1. **Spec coverage.** Card Step 1 (measure; total, count, 25 slowest in the body): Task 1 Steps 2 and 7. Card Step 2
   (under 300 s: the number written; over: the number and the slowest files' cost, then stop): Steps 3, 4 and 7. Card
   Step 3 (gates, commit with the card's subject): Steps 5 and 7. Out of scope (no lever, no `xdist`): Global
   Constraints and Step 6's `--stat` check. The deliverable's place (spec section 8) is moved to `testing.md` section 2
   and said so ("Where the code wins").
2. **Placeholders.** The `<N>`, `<T>`, `<R>`, `<YYYY-MM-DD>` and file slots are the measurement itself, filled from the
   commands of Step 2 and Step 3; nothing else is left open.
3. **Consistency.** One file (`docs/project/testing.md`), one paragraph, one commit subject
   (`docs: the suite's time over real code`) throughout.
4. **Review Focus.** Each of the five lines is owned by a step above (Steps 2, 4, 6).
