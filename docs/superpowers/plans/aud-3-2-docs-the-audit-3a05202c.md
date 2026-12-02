# AUD.3.2 docs: the audit trigger rule in CLAUDE.md

Card `3a05202c`, the second subtask of story S3 ("The audit workflow, the skill and the trigger rule", card `9fc7ec85`)
of the audit milestone (card `c2ae8a53`). As in AUD.3.1 (`docs/superpowers/specs/aud-3-1-audit-the-skill-10d6d624.md`
l. 6-11), the milestone has no design document; its design is the milestone card's description, cited as "milestone,
¶ n" (¶ 1 "Build `unlit`'s audit suite", ¶ 2 "Rule: what `xarch` can enforce", ¶ 3 "Three axes", ¶ 4 "Three
meta-tests", ¶ 5 "One workflow", ¶ 6 "Trigger when a milestone finishes", ¶ 7 "Out of scope"). The card's own
description is cited as "card".

This card writes one file and nothing else: `CLAUDE.md` at the repository root. There is none today, neither in this
worktree nor in the main checkout. `.gitignore` does not ignore it, so no `git add -f` is needed.

## 1. Inherited constraints

| Constraint | Source |
|---|---|
| The mechanical checks run on every gate, through the three meta-tests | milestone ¶ 6, item 1; ¶ 4 |
| Standing rule in `CLAUDE.md`: when a run goes `done`, the shepherding session runs the audit on the integrate branch, verifies the findings, and reports them before offering the pull request; a fixed finding becomes a new scenario or test | milestone ¶ 6, item 2 |
| No CI step runs the audit now (API key, token cost, findings vary); revisit after a few runs | milestone ¶ 6, item 3 |
| The audit itself never fixes anything; fixing is a separate step | AUD.3.1 spec §3.2 item 5 (l. 115-119); `.claude/skills/audit/SKILL.md` "Step 4: Report" |
| What `xarch` can enforce, `xarch` enforces | milestone ¶ 2; card |
| Obvious, fixable issues are fixed even when that deviates from `am`; deviations are listed in `docs/project/engine-deviations.md` | card ("maintainer's standing rule") |
| No `#` comments, contract-only docstrings, `tests/scenario/` frozen, the pinned `am` checkout never edited | card |
| Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green after the card | card; `unlit.toml` `[verify]` l. 6-7 |
| Under 60 lines; nothing that is not true of the repository today | card |
| Prose plain and short | card |

## 2. Observable behavior: what `CLAUDE.md` says

`CLAUDE.md` is a Markdown file of fewer than 60 lines (`wc -l CLAUDE.md` prints a number below 60). It has these
sections, in this order, and each statement in it holds today, by the source given.

### 2.1 What the repository is (two lines)

- `unlit` is a dark software factory: a board and a run engine in one tool; command line `unlit`, alias `un`
  (`README.md` l. 1-4).
- The board is built (phase 02); the run engine is being ported from `am` and is not built yet (`README.md` l. 6).
- The first two bullets are the two lines; the pointer below is one extra line after them: `AGENTS.md` carries the architecture instructions (`xarch where`, `xarch check --strict`, test shape);
  `CLAUDE.md` does not repeat them.

### 2.2 The gates

The three commands, verbatim, in a code block or list: `uv run pytest -q`, `uv run ruff check`,
`uv run xarch check --strict` (`unlit.toml` l. 7; `.github/workflows/ci.yml` job `check`). One line each on what is
true of them:

- `uv run pytest -q` does not collect `tests/scenario/` or `tests/soak/` (`pyproject.toml` `[tool.pytest.ini_options]`
  `norecursedirs`); the scenarios run as their own CI job, `scenario` (`ci.yml`).
- Every card leaves all three green (card).

### 2.3 Rules for every card

One bullet each:

1. No `#` comments in `unlit/` or `tests/`; tool directives (`# noqa`, `# type: ignore`, `# pragma:`) stay. Enforced
   by the `xarch` guard `no-comments` (`architecture/unlit/unlit.yaml` l. 382; `docs/project/testing.md` l. 393).
2. Docstrings state the contract only (what a caller can rely on), not history, implementation or `am` comparison
   (card; the practice is recorded in `docs/project/engine-test-map/README.md` l. 101 and `test_phases.md` l. 31).
3. `tests/scenario/` is frozen: its recordings stay as `am` made them; never edit them
   (`docs/project/engine-deviations.md` opening paragraph; card).
4. The pinned `am` checkout (`/home/mtts/Code/agent-manager-pin`, commit `74cc2a0`) is read, never edited
   (card; `engine-deviations.md` names the commit).
5. An obvious, fixable issue is fixed even when that deviates from `am` or a recording; each deviation gets a
   section in `docs/project/engine-deviations.md` (card; that file's opening paragraph states the section shape).
6. Never loosen the profile, a guard, a gate or an existing test (card; `AGENTS.md` "What not to do").

### 2.4 The audit rule

1. **Mechanical, every gate.** Three meta-tests in `tests/architecture/` run under `uv run pytest -q`, so on every
   card and on the integrate branch:
   - `test_map_rows_name_real_tests.py`: every row of `docs/project/engine-test-map/` whose verdict is not `left`
     names tests that exist;
   - `test_findings_name_their_closing.py`: every Findings entry of the test map ends with what closes it;
   - `test_no_wall_clock.py`: no test asserts on the wall clock; only `wait_until` in
     `tests/modules/runstore/wait.py` waits on a deadline.
   (`tests/architecture/test_rules.py` is the `xarch` guard, not one of the three; the file may say so or not
   name it.)
2. **Judgment, when a run finishes.** When an `am` run goes `done`, the session that shepherds it runs `/audit` on
   the run's integrate branch (the `branch` scope of `.claude/skills/audit/SKILL.md`), verifies the findings, fixes
   the real ones, and reports before it offers the pull request. A fixed finding becomes a new test or scenario so it
   stays closed. `/audit` itself changes no code (`SKILL.md`).
3. **Not in place.** No CI step runs the audit on a pull request: it needs an API key and costs tokens. Revisit after
   a few audit runs.

The three axes are named once, by folder, as `.claude/skills/audit/dimensions/` (domain-correctness, test-quality,
parity); their contents are not restated.

### 2.5 Error paths (what makes the file wrong)

- A statement with no source in the repository today (for example "CI runs the audit", "the run engine is built",
  a fourth gate, a meta-test that does not exist) is a defect; the reviewer checks each sentence against §2.1-§2.4.
- 60 lines or more is a defect.
- Restating `AGENTS.md`'s `xarch` instructions instead of pointing to them is a defect (it doubles what must be kept in
  sync).
- A `#`-heading is Markdown, not a Python comment; the no-comments rule does not apply to `.md` files.

## 3. Tests

No new automated test. Reason: `CLAUDE.md` is prose for agents; no tier in `docs/project/testing.md` covers a
repository-root doc, and adding a tier or a doc-checking meta-test would be a profile or guard change, which is the
maintainer's to approve (`AGENTS.md` "When the rules themselves must change"). The proof is:

| Check | Tier / kind | Why |
|---|---|---|
| `wc -l CLAUDE.md` < 60 | manual, mechanical | card's length limit |
| each sentence traced to a source in §2 | review, judgment | card: "nothing that is not true of the repository today" |
| the three file names in §2.4 item 1 exist (`ls tests/architecture/`) | manual, mechanical | the rule names real tests |
| `.claude/skills/audit/SKILL.md` exists and has a `branch` scope | manual, mechanical | the rule names a real skill and scope |
| `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` green | gates | card: every card leaves them green; a root `.md` is outside every `xarch` part, so this confirms no side effect |

## 4. Out of scope

- The memory entry that milestone ¶ 6 item 2 also asks for ("written in `CLAUDE.md` and in memory"): memory lives in
  the user's `~/.claude/`, outside the repository and outside what this card may touch; the result note says so.
- The audit skill and workflow (AUD.3.1, done), the checklists and examples (AUD.2.1, AUD.2.2), the meta-tests
  (AUD.1.1 to AUD.1.3).
- A CI job or GitHub Action running the audit (milestone ¶ 6, item 3).
- Running `/audit` for real.
- Editing `AGENTS.md`, `README.md`, `docs/project/engine-deviations.md`, or any code or test.

## 5. For the planner

One task: write `CLAUDE.md` per §2, check it per §3, commit as `AUD.3.2: CLAUDE.md with the gates, the card rules
and the audit rule`. No `git add -f` needed.

---

# AUD.3.2 CLAUDE.md Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a root `CLAUDE.md` (under 60 lines) that states what the repository is, the three gates, the rules for
every card and the audit rule, each statement true of the repository today.

**Architecture:** One Markdown file at the repository root. No code, no test, no profile change. The "test" is a set of
mechanical shell checks (§3 of the spec) that fail before the file exists and pass after, plus the three gates.

**Tech Stack:** Markdown; `uv`, `pytest`, `ruff`, `xarch` for the gates.

**Spec:** `docs/superpowers/specs/aud-3-2-docs-the-audit-3a05202c.md` (prepended above).

## Global Constraints

- Only `CLAUDE.md` at the repository root is created; no other file is touched (spec §4).
- `wc -l CLAUDE.md` prints a number below 60.
- Nothing in it that is not true of the repository today; each sentence traces to a source in spec §2.
- Prose plain and short.
- Gates, verbatim: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green after the card.
- Do not restate `AGENTS.md`'s `xarch` instructions; point to `AGENTS.md`.
- Never edit `tests/scenario/` or `/home/mtts/Code/agent-manager-pin`.
- No `git add -f` (`.gitignore` does not ignore `CLAUDE.md`).
- Commit message: `AUD.3.2: CLAUDE.md with the gates, the card rules and the audit rule`.

## Review Focus

1. A claim the repository does not back (e.g. "CI runs the audit", "the run engine is built", a fourth gate): the
   reviewer expects every sentence to trace to spec §2; Step 4 greps for the forbidden claims.
2. A file name that drifts from `tests/architecture/` (a typo in a meta-test name): Step 4 checks each named path exists.
3. Length creeping to 60+ lines after a wording tweak: Step 4 checks `wc -l` < 60.
4. Restating `AGENTS.md` (`xarch where` usage, placement order, the "What not to do" list in full): Step 4 greps that
   `Placement order` and `xarch where <path>` do not appear.
5. A side effect on the gates (e.g. `xarch` treating a root file as unplaced): Step 5 runs all three gates.

---

### Task 1: `CLAUDE.md` with the gates, the card rules and the audit rule

**Files:**
- Create: `CLAUDE.md` (repository root)
- Test: none automated (spec §3); mechanical checks below.

**Interfaces:**
- Consumes: nothing from code. It names existing paths: `AGENTS.md`, `tests/scenario/`, `tests/soak/`,
  `docs/project/engine-deviations.md`, `docs/project/engine-test-map/`, `tests/architecture/test_map_rows_name_real_tests.py`,
  `tests/architecture/test_findings_name_their_closing.py`, `tests/architecture/test_no_wall_clock.py`,
  `tests/modules/runstore/wait.py` (function `wait_until`), `.claude/skills/audit/SKILL.md` (scope `branch`),
  `.claude/skills/audit/dimensions/{domain-correctness,test-quality,parity}`.
- Produces: `CLAUDE.md`. No later task.

- [ ] **Step 1: Write the check script (the failing "test")**

Create it outside the repository, e.g. `/tmp/aud-3-2-check.sh` (do not commit it):

```bash
#!/usr/bin/env bash
set -u
fail=0
ok() { echo "ok   $1"; }
ko() { echo "FAIL $1"; fail=1; }

[ -f CLAUDE.md ] && ok "CLAUDE.md exists" || { ko "CLAUDE.md exists"; exit 1; }

lines=$(wc -l < CLAUDE.md)
[ "$lines" -lt 60 ] && ok "length $lines < 60" || ko "length $lines >= 60"

for p in AGENTS.md tests/scenario tests/soak docs/project/engine-deviations.md docs/project/engine-test-map \
         tests/architecture/test_map_rows_name_real_tests.py \
         tests/architecture/test_findings_name_their_closing.py \
         tests/architecture/test_no_wall_clock.py \
         tests/modules/runstore/wait.py .claude/skills/audit/SKILL.md \
         .claude/skills/audit/dimensions/domain-correctness \
         .claude/skills/audit/dimensions/test-quality \
         .claude/skills/audit/dimensions/parity; do
  [ -e "$p" ] && ok "exists $p" || ko "missing $p"
  grep -qF "$(basename "$p")" CLAUDE.md || case "$p" in .claude/skills/audit/dimensions/*) ;; *) ko "CLAUDE.md does not name $p";; esac
done

for g in "uv run pytest -q" "uv run ruff check" "uv run xarch check --strict"; do
  grep -qF "$g" CLAUDE.md && ok "gate $g" || ko "gate missing: $g"
done

grep -q "def wait_until" tests/modules/runstore/wait.py && ok "wait_until defined" || ko "wait_until not defined"
grep -q '| `branch` |' .claude/skills/audit/SKILL.md && ok "SKILL.md has branch scope" || ko "no branch scope"
grep -qF 'norecursedirs = ["scenario", "soak"]' pyproject.toml && ok "pytest skips scenario, soak" || ko "norecursedirs"
grep -q "^  scenario:" .github/workflows/ci.yml && ok "CI job scenario" || ko "CI job scenario"
grep -qF "74cc2a0" docs/project/engine-deviations.md && ok "pin commit 74cc2a0" || ko "pin commit"
grep -qF "no-comments" architecture/unlit/unlit.yaml && ok "guard no-comments" || ko "guard no-comments"

for bad in "CI runs the audit" "run engine is built" "Placement order" "xarch where <path>"; do
  grep -qiF "$bad" CLAUDE.md && ko "forbidden: $bad" || ok "absent: $bad"
done
grep -qF "test_rules.py" CLAUDE.md && grep -qiF "meta-test" <(grep -F "test_rules.py" CLAUDE.md) \
  && ko "test_rules.py called a meta-test" || ok "test_rules.py not called a meta-test"

exit $fail
```

- [ ] **Step 2: Run it to verify it fails**

Run: `bash /tmp/aud-3-2-check.sh`
Expected: `FAIL CLAUDE.md exists`, exit 1.

- [ ] **Step 3: Write `CLAUDE.md`**

Create `CLAUDE.md` at the repository root with exactly this content:

````markdown
# unlit

`unlit` is a dark software factory: a board and a run engine in one tool; command line `unlit`, alias `un`.
The board is built (phase 02); the run engine is being ported from `am` and is not built yet.
`AGENTS.md` carries the architecture instructions (`xarch where`, `xarch check --strict`, test shape); this file does
not repeat them.

## Gates

```
uv run pytest -q
uv run ruff check
uv run xarch check --strict
```

- `uv run pytest -q` does not collect `tests/scenario/` or `tests/soak/`; the scenarios run as their own CI job,
  `scenario`.
- Every card leaves all three green.

## Rules for every card

- No `#` comments in `unlit/` or `tests/`; tool directives (`# noqa`, `# type: ignore`, `# pragma:`) stay. The `xarch`
  guard `no-comments` enforces it.
- Docstrings state the contract only (what a caller can rely on), not history, implementation or a comparison with `am`.
- `tests/scenario/` is frozen: its recordings stay as `am` made them. Never edit them.
- The pinned `am` checkout (`/home/mtts/Code/agent-manager-pin`, commit `74cc2a0`) is read, never edited.
- An obvious, fixable issue is fixed even when that deviates from `am` or a recording; each deviation gets a section in
  `docs/project/engine-deviations.md`.
- Never loosen the profile, a guard, a gate or an existing test.

## The audit

The audit has three axes, one folder each under `.claude/skills/audit/dimensions/`: domain-correctness, test-quality,
parity.

1. **Mechanical, every gate.** Three meta-tests in `tests/architecture/` run under `uv run pytest -q`, so on every card
   and on the integrate branch:
   - `test_map_rows_name_real_tests.py`: every row of `docs/project/engine-test-map/` whose verdict is not `left` names
     tests that exist;
   - `test_findings_name_their_closing.py`: every Findings entry of the test map ends with what closes it;
   - `test_no_wall_clock.py`: no test asserts on the wall clock; only `wait_until` in `tests/modules/runstore/wait.py`
     waits on a deadline.
2. **Judgment, when a run finishes.** When an `am` run goes `done`, the session that shepherds it runs `/audit` on the
   run's integrate branch (the `branch` scope of `.claude/skills/audit/SKILL.md`), verifies the findings, fixes the
   real ones, and reports before it offers the pull request. A fixed finding becomes a new test or scenario, so it
   stays closed. `/audit` itself changes no code.
3. **Not in place.** No CI step runs the audit on a pull request: it needs an API key and costs tokens. Revisit after a
   few audit runs.
````

- [ ] **Step 4: Run the checks to verify they pass**

Run: `bash /tmp/aud-3-2-check.sh`
Expected: every line `ok`, exit 0, length about 50.

Then read `CLAUDE.md` once against spec §2.1-§2.4: each sentence has its source in the spec's tables and bullets. If a
wording change was needed, re-run the script.

- [ ] **Step 5: Run the gates**

Run:
```bash
timeout 900 uv run pytest -q
uv run ruff check
uv run xarch check --strict
```
Expected: pytest passes (about 7298 tests, none failed), `ruff check` prints `All checks passed!`, `xarch check
--strict` reports no violation. `git status --short` shows only `?? CLAUDE.md` besides the spec and plan files.

- [ ] **Step 6: Commit**

```bash
git add CLAUDE.md
git commit -m "AUD.3.2: CLAUDE.md with the gates, the card rules and the audit rule"
```

The memory entry that milestone ¶ 6 item 2 also asks for is out of scope (spec §4): say so in the result note.
<!-- task-pipeline: validated -->
