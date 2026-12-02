# AUD.3.1 audit: the skill and the workflow

Card `10d6d624`, the first subtask of story S3 ("The audit workflow, the skill and the trigger rule", card `9fc7ec85`)
of the audit milestone (card `c2ae8a53`, "Audits: three axes, three meta-tests, and a run of them when a milestone
finishes"). As in AUD.2.1 and AUD.2.2 (`docs/superpowers/specs/aud-2-1-audit-the-5fa6d32a.md`,
`docs/superpowers/specs/aud-2-2-audit-the-test-baa3ac9e.md`), the milestone has no design document under
`docs/superpowers/specs/`; its design is the milestone card's description, cited as "milestone, ¶ n" (paragraphs counted
from the top, read with `brd list` from the main checkout: ¶ 1 "Build `unlit`'s audit suite", ¶ 2 "Rule: what `xarch`
can enforce", ¶ 3 "Three axes", ¶ 4 "Three meta-tests", ¶ 5 "One workflow", ¶ 6 "Trigger when a milestone finishes",
¶ 7 "Out of scope"). The card's own description is cited as "card".

This card writes two files and nothing else:

- `.claude/skills/audit/SKILL.md`, the front door: `/audit`;
- `.claude/workflows/audit.js`, the one Workflow call the skill makes.

"Nomica's model" is `/home/mtts/Code/nomica/.claude/skills/audit/SKILL.md` (108 lines) and
`/home/mtts/Code/nomica/.claude/workflows/audit.js` (275 lines). They are read, never edited. Line numbers below
("Nomica l. n") are of those two files as they stand on 2026-12-02.

`.claude/` is tracked in this repository and `.gitignore` does not ignore `.claude/workflows/` (`git check-ignore`
exits 1), so no `git add -f` is needed; if that changes before the commit, add with `-f` and say so in the message
(card).

## 1. Inherited constraints

| Constraint | Source |
|---|---|
| The suite is modelled on Nomica's, cut down to what `xarch` and the tests cannot do | milestone ¶ 1; card |
| What `xarch` can enforce, `xarch` enforces; no axis repeats a profile check | milestone ¶ 2; card |
| Three axes: domain-correctness, test-quality, parity, each `.claude/skills/audit/dimensions/<axis>/CHECKLIST.md` with frontmatter `id, name, detection, scopes, applies-to, guard` | milestone ¶ 3; AUD.2.1 spec §3.1; AUD.2.2 spec §3.1 |
| One workflow, `audit.js` as in Nomica, that selects the checks that apply to a diff or a module, verifies each finding adversarially, and reports | milestone ¶ 5 |
| The skill resolves the scope (a diff, a PR, a branch such as a milestone's integrate branch, or a module), gathers the git facts, and makes one Workflow call | card |
| The workflow selects checks whose `applies-to` matches, runs them, verifies each finding with a second pass that tries to refute it, bundles the confirmed findings, and reports them as a typed list | card |
| The audit never fixes anything; fixing is a separate step the maintainer or the shepherd chooses | card; `docs/roadmap.html` decision Q3 ("Audits stay something the owner starts by hand") |
| Nomica's access-tenancy, runtime-coherence and usability axes, `app/`, `.pjx` and the UI stay out | milestone ¶ 7; card |
| `tests/scenario/` is frozen: a finding there is reported, never fixed | card; test-quality CHECKLIST.md opening |
| The workflow file parses (`node --check` if node is available) and every file it names exists | card |
| Gates `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` stay green | card |
| Never edit `tests/scenario/`, the profile, a guard, `/home/mtts/Code/agent-manager-pin`, Nomica, or `~/.local`; never `uv tool install` | card |
| Prose is plain and short | card |

## 2. What changes from Nomica's model

| Nomica | Here | Why |
|---|---|---|
| ten axes in the skill's `description` (Nomica SKILL l. 3) | the three axes of this repository | milestone ¶ 3, ¶ 7 |
| scopes `diff`, `pr`, `module` (Nomica SKILL l. 28-32) | `diff`, `pr`, `branch`, `module` | card names a branch, e.g. an integrate branch |
| a `module` is a bounded context mapped by an agent over `app/` (Nomica audit.js l. 105-124) | the skill lists the module's files with `git ls-files`; no mapping agent | `unlit`'s tests mirror its code (`unlit/modules/<m>` ↔ `tests/modules/<m>`), so the surface is listed, not discovered |
| excludes `app/adapters/web/static/vendor` and `uv.lock` (Nomica SKILL l. 45) | excludes `uv.lock` only | there is no vendored web asset here |
| agents read the checked-out tree | agents read a detached worktree of the audited head, made by the skill | a branch or PR audit must read that branch, and a Confirm-by step that edits a file (TQ1) must never touch the user's tree |
| Select skips a mechanical check with a guard other than `pending` (Nomica audit.js l. 165) | same rule; a judgment check is never skipped for having a guard | here every check is `judgment`, and a guard holds only a pre-filter (test-quality, parity CHECKLIST.md "What this axis leaves to others") |
| findings cite `docs/standards/**` (Nomica audit.js l. 54, 203) and contract sheets (l. 201, 212) | findings cite a section of a doc in the checklist's own `standards:` list, or the check's section of the CHECKLIST.md | there is no `docs/standards/` or contract sheet here |
| severities `critical, major, moderate, minor` (Nomica audit.js l. 55) | `high, medium, low` | the checklists' **Severity:** lines use these three |
| Bundle then Fix in worktree agents that open draft PRs, `fix`, `baseBranch`, `fixModel` args (Nomica audit.js l. 244-275; SKILL l. 73-97) | Bundle proposes groups only; no Fix phase, no fix arguments, no branch, commit, push or PR | card |
| `unit/*.md` procedures and `sweep:` workflows (Nomica SKILL l. 104-108) | none | no check here lacks `applies-to`, and no `unit/` folder exists |
| `listFiles`, `gitDir` convenience (Nomica audit.js l. 133-141) | dropped | the skill always gathers the files |

## 3. The skill: `.claude/skills/audit/SKILL.md`

### 3.1 Frontmatter

YAML between `---` lines with exactly two keys, `name: audit` and `description:`. The description names the three axes,
says it runs them against a diff, a PR, a branch or a module, selects the checks that apply, verifies each finding
adversarially and reports without changing code, and lists triggers: `/audit`, "audit this diff/branch/PR", "audit the
runs module", "run the audits", "audit the integrate branch". It parses with `yaml.safe_load`.

### 3.2 Body

Under 110 lines. Sections in this order:

1. **Opening.** What the suite is: one folder per axis under `dimensions/<axis>/` holding `CHECKLIST.md` and
   `examples.md`; a check's frontmatter fields; what a `guard` means here (the meta-test in `tests/architecture/`, or
   `xarch`, that holds the mechanical part, while the agent audits the rest). The skill's job: resolve the scope,
   gather the git facts, make one Workflow call, report. It never changes code.
2. **Step 1: Resolve the scope.** A table:

   | What the user gave | Scope | Range | Head |
   |---|---|---|---|
   | nothing, "this diff", "my branch", a base ref | `diff` | `<base>...HEAD`, base `main` unless named | `HEAD` |
   | a PR number or URL | `pr` | merged: `<sha>^1 <sha>` from `mergeCommit`; open: `origin/<baseRefName>...origin/<headRefName>` after `git fetch origin <baseRefName> <headRefName>` | merged: `<sha>`; open: `origin/<headRefName>` |
   | a branch name, e.g. `m032-integrate` or `aud/base-9fc7ec85` | `branch` | `<base>...<branch>`, base `main` unless named | `<branch>` |
   | a module (`board`, `harness`, `profile`, `projects`, `runs`, `runstore`, `workflow`) or a top-level part (`bootstrap`, `cli`, `infra`, `kernel`) | `module` | none | `HEAD` |

   If a word could be both a module and a branch (`git rev-parse --verify --quiet <word>` succeeds and the word names a
   module), ask; do not guess.
3. **Step 2: Gather the git facts.** The Workflow runtime has no shell and no files, so the skill runs git:
   - `diff`, `pr`, `branch`: `git diff --name-only <range> -- . ':(exclude)uv.lock'`.
   - `module` `<m>` under `unlit/modules/`: `git ls-files -- unlit/modules/<m> tests/modules/<m>`; a top-level part
     `<p>`: `git ls-files -- unlit/<p> tests/<p>`.
   - an empty list: say there is nothing to audit and stop, with no Workflow call.
   - `diff` scope with a dirty working tree (`git status --porcelain` not empty): say that uncommitted changes are not
     audited, and go on.
   - Make the audit tree: `git worktree add --detach "$(mktemp -d)/audit" <head>`, and pass its absolute path as
     `root`.
4. **Step 3: Dispatch.** Exactly one call, with this argument shape:

   ```
   Workflow({ name: "audit", args: {
     scope: "diff" | "pr" | "branch" | "module",
     files: [...],              // from step 2
     root: "/tmp/.../audit",    // the detached worktree from step 2
     head: "<ref or sha>",      // what root is checked out at, for the label and the diff
     range: "main...HEAD",      // diff, pr, branch only
     base: "main",              // diff and branch only, for the label
     branch: "m032-integrate",  // branch only, for the label
     pr: 41,                    // pr only, for the label
     module: "runs",            // module only
     includeGuarded: false,     // optional, see Notes
     notes: "..."               // optional, passed to every agent
   }})
   ```

5. **Step 4: Report.** Relay the workflow's `report`; findings grouped by axis, most severe first, each with its
   citation. Say plainly that no code was changed. Then check the audit tree: if `git -C <root> status --porcelain` is
   not empty, an agent left an edit there; say so and list the files. Remove the tree with
   `git worktree remove --force <root>` in every case, including after a workflow error. Fixing a finding is a separate
   step the maintainer or the shepherding session chooses; a fixed finding becomes a test or scenario so it stays
   closed (milestone ¶ 6, item 2).
6. **Notes.** Which checks apply to which paths lives once, in each check's `applies-to`; the skill does not restate or
   select. A mechanical check with a guard other than `pending` is skipped unless `includeGuarded: true`; a judgment
   check is never skipped for its guard. A finding in `tests/scenario/` is reported, never fixed.

Neither file names a path outside this repository, Nomica's included.

## 4. The workflow: `.claude/workflows/audit.js`

### 4.1 Shape

- Begins with `export const meta = { name: 'audit', description, phases }`, a pure literal; phases `Select`, `Audit`,
  `Verify`, `Bundle`, each with a one-line `detail`. No `Scope` phase (the skill gathers the files) and no `Fix` phase.
- Uses only the runtime's globals: `args`, `agent`, `phase`, `log`, `pipeline`, `parallel`. No `require`, no `import`,
  no `fs`, no `process`.
- Schemas: `SELECT_SCHEMA` (as Nomica l. 23-39), `FINDINGS_SCHEMA`, `VERDICT_SCHEMA` (as Nomica l. 64-71),
  `BUNDLE_SCHEMA` (as Nomica l. 73-90, with `theme` and `findingIds`, plus `fixScope`: one sentence on what a fix
  would touch).
- `FINDINGS_SCHEMA` items: `id` (string, prefixed with the check id, e.g. `TQ1:`), `check` (string, e.g. `TQ1`),
  `file` (string, repo-relative), `line` (integer, optional), `what`, `fix` (what a fix would do; not done),
  `standard` (the doc section or CHECKLIST.md section that makes it a violation), `severity`
  (enum `high`, `medium`, `low`). Required: `id`, `check`, `file`, `what`, `fix`, `standard`, `severity`.
- No `agent` call carries `isolation`, `model`, or a prompt that asks to commit, push, branch or open a PR.

### 4.2 Arguments and their errors

`args` may be an object or a JSON string. Each of these throws an `Error` whose message starts `audit:` and names the
argument, before any `agent` call:

| Condition | Message names |
|---|---|
| `scope` not one of `diff`, `pr`, `branch`, `module` (default `diff` when absent) | the scope given and the four allowed |
| `root` missing or empty | `root` |
| `scope` is `diff`, `pr` or `branch` and `range` missing or empty | `range` |
| `scope` is `module` and `module` missing or empty | `module` |

`files` that is not an array is treated as empty.

### 4.3 Flow

1. **Empty surface.** No files: `log` it and return `{status: 'no-scope', findings: []}` (plus `scope`, `label`) with no
   `agent` call.
2. **Label.** `branch <branch> vs <base>`, `PR #<pr>`, `diff vs <base>` (base default `main`), `module <module>`.
3. **Select** (one agent, `effort: 'low'`). The prompt points at `<root>/.claude/skills/audit/dimensions/`, says to
   read only each `CHECKLIST.md`'s frontmatter, and selects a check when its `scopes` include `unit` (module scope) or
   `diff` (the other three), it has an `applies-to`, and at least one file matches it (globs with `{a,b}` braces, or a
   comma-separated list of globs). It skips a `mechanical` check whose `guard` is not `pending` unless
   `includeGuarded`; it never skips a `judgment` check for its guard. `uv.lock` selects nothing. It does not look for
   findings.
4. **Filter.** Keep a selection only when its `dimension` matches `/^[a-z][a-z-]*$/` and it has at least one check id
   matching `/^[A-Z]+[0-9]+$/`; drop the rest. Nothing left: return `{status: 'no-audit-applies', findings: []}`.
5. **Audit** (one agent per selected axis, through `pipeline`). The prompt: apply only the selected ids from
   `<root>/.claude/skills/audit/dimensions/<axis>/CHECKLIST.md`, calibrated by its `examples.md`; work only inside
   `<root>`; for `diff`, `pr`, `branch`, read the diff with `git -C <root> diff <range> --` and report only what the
   diff makes wrong or newly wrong; for `module`, treat every listed file as in scope; cite a section of a doc in the
   checklist's `standards:` list or the check's own section; follow each check's **Confirm by:** and **Not a
   finding:**; never leave a file changed (a Confirm-by step that edits a file to run a test restores it, and
   `git -C <root> status --porcelain` is the same after as before); a finding in `tests/scenario/` is reported, never
   fixed; prefix each id with its check id.
6. **Verify** (one agent per finding, through `parallel`, as the second stage of the same `pipeline`). The prompt asks
   the agent to refute the finding: read the code at `<root>`, the check's **Not a finding:** list and `examples.md`,
   the map rows and `docs/project/engine-deviations.md` entries that may already account for it, and any test that
   already disproves it; `holds: true` only when the finding is real on the audited head. The finding is tagged with
   its `dimension` and `verdict`.
7. **Sort.** Three lists: `findings` (verdict `holds: true`), `refuted` (`holds: false`, each with its reasoning), and
   `unverified` (the verifier returned nothing). `findings` sorted `high`, `medium`, `low`; ties keep their order.
8. **No findings.** Return `status: 'clean'` with no Bundle call.
9. **Bundle** (one agent, `effort: 'low'`). Groups confirmed findings by theme for a later fix step: a `high` finding
   that leaves the machine or loses state gets its own bundle; each id in exactly one bundle. It changes nothing.
   After it returns, the workflow checks the cover: an id in no bundle, or a bundle id that is not a confirmed finding,
   is corrected deterministically (unknown ids dropped, a second listing of an id dropped, missing ids put in a bundle
   named `unbundled`). A null bundle result puts every finding in `unbundled`.
10. **Return** `status: 'reported'`.

### 4.4 Return value

Every return is an object with `scope`, `label`, `status` and `findings`. `clean` and `reported` also carry `head`,
`selected` (`[{dimension, checks}]`), `refuted`, `unverified`, `bundles` (`null` for `clean`) and `report`.

`report` is markdown: `# Audit — <label>`, one line with the counts (confirmed, refuted, unverified) and the axes run,
one `### <id> [<severity>] (<dimension>)` block per confirmed finding with **Where**, **What**, **Standard**, **Fix**,
**Verified**, then a `## Bundles` section (one line per bundle: name, theme, ids, fix scope), then, if any, a
`## Unverified` section listing those ids. It ends with one line: "No file was changed; fixing is a separate step."

## 5. Proof

There is no pytest tier for `.claude/` tooling, and `tests/architecture/` holds the profile and meta-test guards, so
adding one is not this card's to do (section 6). The proof is a set of commands the implementer runs and records in the
commit message; the scratch files they need live under a `mktemp -d` folder outside the repository and are not
committed.

| # | Check | Tier and why | Expected |
|---|---|---|---|
| P1 | Syntax: the workflow with `export ` removed from `export const meta`, wrapped in `(async () => { ... })()`, passes `node --check` | tooling check: the runtime runs the body as an async function with top-level `return`, which plain `node --check` rejects | exit 0 |
| P2 | Behaviour: the body run under node as an `AsyncFunction` with stub `agent`, `phase`, `log`, `pipeline`, `parallel`, `args`, one case per row below, each asserted with `node:assert` | tooling check: the only way to drive the workflow's own logic without spending model calls | all cases pass |
| P3 | Every repository path the two files name exists: each `.claude/...`, `docs/...`, `tests/...`, `unlit/...` path, with globs and `<m>`, `<axis>` placeholders expanded over their real values | tooling check, the card's "every file it names exists" | no missing path |
| P4 | No Nomica name: `grep -nE 'access-tenancy|runtime-coherence|usability|placement-boundaries|contract-fidelity|single-source|economy|honesty|app/|\.pjx|docs/standards|contracts/|static/vendor|sweep|listFiles|fixModel|baseBranch|isolation|gh pr create'` over both files | tooling check, card's "keep every Nomica path, name and axis out" | no match |
| P5 | `SKILL.md` frontmatter loads with `uv run python -c` and `yaml.safe_load` into exactly `{name, description}`, `name == 'audit'` | tooling check | prints the two keys |
| P6 | Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` | the card's three gates | all green |

P2 cases:

| id | Given | Expected |
|---|---|---|
| bad-scope | `scope: 'sweep'` | throws, message starts `audit:` and names `sweep`; no agent call |
| no-root | `scope: 'diff'`, `range` set, no `root` | throws naming `root`; no agent call |
| no-range | `scope: 'branch'`, `root` set, no `range` | throws naming `range` |
| no-module | `scope: 'module'`, `root` set, no `module` | throws naming `module` |
| json-args | `args` a JSON string of a valid empty-files call | parsed; returns `no-scope` |
| no-scope | valid args, `files: []` | `status: 'no-scope'`, zero agent calls |
| nothing-selected | Select returns `{selections: []}` | `status: 'no-audit-applies'`, one agent call |
| bad-dimension | Select returns `{dimension: '../x', checks: ['TQ1']}` and `{dimension: 'parity', checks: ['bogus']}` | `no-audit-applies` |
| unit-for-module | `scope: 'module'` | Select prompt contains the quoted scope word `"unit"` and not `"diff"` (with the quotes; the word may appear elsewhere in prose); Audit prompt has no `git -C` diff command |
| diff-for-branch | `scope: 'branch'`, `range: 'main...m032-integrate'` | Select prompt contains `"diff"`; Audit prompt contains `git -C <root> diff main...m032-integrate --` |
| all-refuted | one axis, two findings, both verdicts `holds: false` | `status: 'clean'`, `refuted` length 2, no Bundle call |
| mixed | three findings `low`, `high`, `medium` that hold, one refuted, one with a null verdict | `status: 'reported'`; `findings` ordered high, medium, low; `refuted` 1; `unverified` 1; `report` has the `## Unverified` section and the closing "No file was changed" line |
| bundle-cover | Bundle returns one bundle that omits one id, repeats another, and names an unknown id | every confirmed id in exactly one bundle; the missing one in `unbundled`; the unknown id gone |
| bundle-null | Bundle agent returns `null` | one bundle `unbundled` with every confirmed id |
| no-fix-opts | any reported run | no recorded agent call has `isolation` or `model` in its options, and no prompt contains `git commit`, `git push` or `gh pr` |

## 6. Out of scope

- `CLAUDE.md` and the standing rule that runs `/audit` when an `am` run goes `done`: card AUD.3.2 (`3a05202c`).
- Fixing any finding, and any Fix phase or fix argument (card; roadmap decision Q3).
- Changing the three checklists or examples (AUD.2.1, AUD.2.2). Their `guard:` values still name cards AUD.1.1 to
  AUD.1.3 although the meta-test files now exist in `tests/architecture/`; updating them belongs to those checklists'
  owners and is reported in this card's result note, not done here.
- A pytest or JS test tier for `.claude/` tooling (a profile change is the maintainer's to approve, AGENTS.md "When
  the rules themselves must change").
- A CI job or GitHub Action running the audit (milestone ¶ 6, item 3).
- Running the audit for real against a branch (it spends model calls; the first run is the maintainer's or the
  shepherd's, milestone ¶ 1).
- Relaying findings through a host's findings tool: the skill relays the markdown `report`; the typed list is the
  workflow's `findings` value.

## 7. Error paths the skill must state

- Empty file list: stop before the Workflow call, say there is nothing to audit.
- A module name that is neither a folder under `unlit/modules/` nor a top-level part: say so and list the valid ones;
  no Workflow call.
- A PR number `gh` cannot resolve: report `gh`'s error and stop.
- A branch or base ref that does not resolve (`git rev-parse --verify` fails): say so and stop.
- `git worktree add` fails: report it and stop; nothing to remove.
- The Workflow call errors: report the error, then remove the audit tree.

---

# AUD.3.1 audit: the skill and the workflow — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add `/audit`: a skill (`.claude/skills/audit/SKILL.md`) that resolves a scope, gathers git facts, makes one
Workflow call, and a workflow (`.claude/workflows/audit.js`) that selects the checks of the three axes, audits, verifies
each finding by trying to refute it, bundles, and reports — changing no file.

**Architecture:** The skill runs every git command (the Workflow runtime has no shell) and makes a detached worktree of
the audited head; the workflow only talks to agents through the runtime globals (`args`, `agent`, `phase`, `log`,
`pipeline`, `parallel`). There is no pytest tier for `.claude/` tooling, so the proof is a node harness and a Python
path checker kept in a scratch folder outside the repository, never committed (spec §5).

**Tech Stack:** plain JavaScript run by the Claude Code Workflow runtime; node 26 (`node --check`, `node:assert/strict`)
for the proof; Python 3 and `uv run` (PyYAML 6) for the path and frontmatter checks; git.

**Spec:** `docs/superpowers/specs/aud-3-1-audit-the-skill-10d6d624.md` (copied in full above).

## Global Constraints

- Write exactly two files: `.claude/skills/audit/SKILL.md` and `.claude/workflows/audit.js`. Nothing else in the repository changes.
- Never edit `tests/scenario/`, the profile, a guard, `/home/mtts/Code/agent-manager-pin`, Nomica, or `~/.local`; never `uv tool install`.
- Do not change the three checklists or examples under `.claude/skills/audit/dimensions/`.
- Neither file names a path outside this repository; no Nomica axis, path or name (P4's grep list).
- No `agent` call carries `isolation` or `model`; no prompt contains `git commit`, `git push` or `gh pr`.
- Severities are `high`, `medium`, `low`.
- `SKILL.md` body under 110 lines; frontmatter is exactly `name: audit` and `description:`.
- Gates `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` stay green.
- Scratch files (harness, path checker, wrapped copy) live in a `mktemp -d` folder outside the repository and are not committed.
- Prose is plain and short.
- `.claude/workflows/` is not ignored today (`git check-ignore` exits 1). If `git add` refuses a path as ignored, add it with `-f` and say so in the commit message.
- Never run `pkill`/`killall`; stop a stuck command with `timeout`.

## Review Focus

The spec's P2 table is the floor. These five inputs are the ones it implies but does not pin, most likely first; each
has a case in Task 1's harness (case id in brackets):

1. **An axis whose Audit agent errors or returns nothing** must not read as a clean audit: the axis is listed in a new
   `unaudited` field and the report says "Not audited". [`audit-null`]
2. **A Verify agent that throws** must not sink the whole run (all other verdicts already paid for): its finding goes to
   `unverified`. [`verifier-throws`]
3. **A Bundle agent that throws** must still return the confirmed findings, all in `unbundled`. [`bundle-throws`]
4. **Two findings with the same id** (agents do repeat ids) must both survive the bundle cover: the second becomes
   `<id> #2`. [`duplicate-finding-id`]; an id listed twice inside one bundle is kept once [`bundle-cover`].
5. **Select naming the same axis twice, or an id that is not a check id, beside good ones** must run that axis once
   with only the good ids. [`duplicate-dimension`]

Also pinned: a blank `root` (`blank-root`), `files` given as a string (`files-not-array`), a `null` Select result
(`select-null`), the PR label (`pr-label`), and that the scope error lists the four allowed scopes
(`bad-scope-lists-allowed`).

## File structure

| File | Responsibility |
|---|---|
| `.claude/workflows/audit.js` (create) | validate args, Select, filter, Audit + Verify pipeline, sort, Bundle, cover correction, report |
| `.claude/skills/audit/SKILL.md` (create) | resolve scope, gather git facts, make the audit worktree, one Workflow call, report and remove the tree |
| `$S/check-workflow.mjs` (scratch, not committed) | P2 harness: runs the workflow body under stub globals, one case per row |
| `$S/check-paths.py` (scratch, not committed) | P3: every repository path the two files name exists |
| `$S/wrapped.js` (scratch, not committed) | P1: the workflow wrapped in an async IIFE for `node --check` |

`$S` is a scratch folder made once in Task 1 Step 1; its path is saved in `/tmp/aud-3-1-scratch` so every later
command can begin with `S=$(cat /tmp/aud-3-1-scratch)`.

---

### Task 1: The workflow `.claude/workflows/audit.js`

**Files:**
- Create: `.claude/workflows/audit.js`
- Test (scratch, not committed): `$S/check-workflow.mjs`

**Interfaces:**
- Consumes: the runtime globals `args` (object or JSON string), `agent(prompt, {phase, label, schema, effort?}) → Promise<object|null>`,
  `phase(title)`, `log(text)`, `pipeline(items, stage1(item), stage2(result, item)) → Promise<array>`,
  `parallel(thunks) → Promise<array>`; the checklists at `<root>/.claude/skills/audit/dimensions/<axis>/{CHECKLIST.md,examples.md}`.
- Produces (Task 2's skill relies on these): workflow name `audit`; args `scope` (`diff|pr|branch|module`, default `diff`),
  `files: string[]`, `root: string` (required), `head`, `range` (required unless module), `base`, `branch`, `pr`, `module`
  (required for module), `includeGuarded: boolean`, `notes: string`. Return: always `{scope, label, status, findings}`;
  `status` is `no-scope | no-audit-applies | clean | reported`; `clean` and `reported` add `head`, `selected: [{dimension, checks}]`,
  `refuted`, `unverified`, `unaudited: string[]`, `bundles` (`null` for clean, else `[{name, theme, findingIds, fixScope}]`)
  and `report` (markdown ending "No file was changed; fixing is a separate step."). Argument errors throw `Error('audit: ...')`.

- [ ] **Step 1: Make the scratch folder**

```bash
S=$(mktemp -d) && echo "$S" > /tmp/aud-3-1-scratch && echo "$S"
```

Expected: prints a `/tmp/tmp.*` path. It is outside the repository.

- [ ] **Step 2: Write the failing harness (P2)**

Write `$S/check-workflow.mjs` (run `S=$(cat /tmp/aud-3-1-scratch)` first; the file goes in `$S`, not in the repository):

```javascript
// P2: drive .claude/workflows/audit.js under node with stub runtime globals.
// Usage: node check-workflow.mjs <path to audit.js>
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'

const source = readFileSync(process.argv[2], 'utf8').replace(/^export const meta/m, 'const meta')
const AsyncFunction = Object.getPrototypeOf(async function () {}).constructor
const body = new AsyncFunction('args', 'agent', 'phase', 'log', 'pipeline', 'parallel', source)

const ROOT = '/tmp/x/audit'
const pipeline = async (items, ...stages) =>
  Promise.all(items.map(async item => {
    let value = item
    for (const stage of stages) value = await stage(value, item)
    return value
  }))
const parallel = async thunks => Promise.all(thunks.map(thunk => thunk()))

// answers: { select, audit: {<axis>: value}, verify: {<finding id>: value}, bundle }
// A value that is an Error is thrown by the stub agent.
async function run(args, answers = {}) {
  const calls = []
  const pick = (table, key, fallback) => (table && key in table ? table[key] : fallback)
  const answer = value => (value instanceof Error ? Promise.reject(value) : Promise.resolve(value))
  const agent = (prompt, opts = {}) => {
    calls.push({ prompt, opts })
    if (opts.phase === 'Select') return answer(pick(answers, 'select', { selections: [] }))
    if (opts.phase === 'Audit') return answer(pick(answers.audit, opts.label.slice('audit:'.length), { findings: [] }))
    if (opts.phase === 'Verify') return answer(pick(answers.verify, opts.label.slice('verify:'.length), null))
    if (opts.phase === 'Bundle') return answer(pick(answers, 'bundle', { bundles: [] }))
    throw new Error(`unexpected agent phase ${opts.phase}`)
  }
  const result = await body(args, agent, () => {}, () => {}, pipeline, parallel)
  return { result, calls }
}

async function throws(args, word) {
  const calls = []
  await assert.rejects(
    body(args, (p, o) => { calls.push(o); return Promise.resolve(null) }, () => {}, () => {}, pipeline, parallel),
    e => e instanceof Error && e.message.startsWith('audit:') && e.message.includes(word),
  )
  assert.equal(calls.length, 0)
}

const finding = (id, severity, extra = {}) => ({
  id, check: id.split(':')[0], file: 'tests/modules/runs/test_x.py', line: 3,
  what: `what ${id}`, fix: `fix ${id}`, standard: 'docs/project/testing.md §2', severity, ...extra,
})
const holds = { holds: true, reasoning: 'real' }
const refutedVerdict = { holds: false, reasoning: 'a test disproves it' }
const DIFF = { scope: 'diff', root: ROOT, range: 'main...HEAD', head: 'HEAD', files: ['tests/modules/runs/test_x.py'] }
const ONE_AXIS = { selections: [{ dimension: 'test-quality', checks: ['TQ1'] }] }
const MIXED = {
  select: ONE_AXIS,
  audit: { 'test-quality': { findings: [finding('TQ1: a', 'low'), finding('TQ1: b', 'high'), finding('TQ1: c', 'medium'), finding('TQ1: d', 'high'), finding('TQ1: e', 'low')] } },
  verify: { 'TQ1: a': holds, 'TQ1: b': holds, 'TQ1: c': holds, 'TQ1: d': refutedVerdict },
}

const cases = {
  'bad-scope': () => throws({ ...DIFF, scope: 'sweep' }, 'sweep'),
  'bad-scope-lists-allowed': () => throws({ ...DIFF, scope: 'sweep' }, 'diff, pr, branch, module'),
  'no-root': () => throws({ scope: 'diff', range: 'main...HEAD', files: ['a'] }, 'root'),
  'blank-root': () => throws({ ...DIFF, root: '  ' }, 'root'),
  'no-range': () => throws({ scope: 'branch', root: ROOT, files: ['a'] }, 'range'),
  'no-module': () => throws({ scope: 'module', root: ROOT, files: ['a'] }, 'module'),
  'json-args': async () => {
    const { result, calls } = await run(JSON.stringify({ ...DIFF, files: [] }))
    assert.equal(result.status, 'no-scope')
    assert.equal(calls.length, 0)
  },
  'no-scope': async () => {
    const { result, calls } = await run({ ...DIFF, files: [] })
    assert.deepEqual(result, { scope: 'diff', label: 'diff vs main', status: 'no-scope', findings: [] })
    assert.equal(calls.length, 0)
  },
  'files-not-array': async () => {
    const { result, calls } = await run({ ...DIFF, files: 'tests/x.py' })
    assert.equal(result.status, 'no-scope')
    assert.equal(calls.length, 0)
  },
  'nothing-selected': async () => {
    const { result, calls } = await run(DIFF, { select: { selections: [] } })
    assert.equal(result.status, 'no-audit-applies')
    assert.equal(calls.length, 1)
  },
  'select-null': async () => {
    const { result } = await run(DIFF, { select: null })
    assert.equal(result.status, 'no-audit-applies')
  },
  'bad-dimension': async () => {
    const { result, calls } = await run(DIFF, {
      select: { selections: [{ dimension: '../x', checks: ['TQ1'] }, { dimension: 'parity', checks: ['bogus'] }] },
    })
    assert.equal(result.status, 'no-audit-applies')
    assert.equal(calls.length, 1)
  },
  'duplicate-dimension': async () => {
    const { result, calls } = await run(DIFF, {
      select: { selections: [{ dimension: 'parity', checks: ['PA1'] }, { dimension: 'parity', checks: ['PA1', 'PA3', 'bogus'] }] },
    })
    assert.deepEqual(result.selected, [{ dimension: 'parity', checks: ['PA1', 'PA3'] }])
    assert.equal(calls.filter(c => c.opts.phase === 'Audit').length, 1)
  },
  'unit-for-module': async () => {
    const { result, calls } = await run({ scope: 'module', module: 'runs', root: ROOT, files: ['unlit/modules/runs/a.py'] }, { select: ONE_AXIS })
    assert.equal(result.label, 'module runs')
    const select = calls.find(c => c.opts.phase === 'Select').prompt
    assert.ok(select.includes('"unit"'))
    assert.ok(!select.includes('"diff"'))
    const audit = calls.find(c => c.opts.phase === 'Audit').prompt
    assert.ok(!audit.includes(`git -C ${ROOT} diff`))
    assert.ok(audit.includes(`${ROOT}/.claude/skills/audit/dimensions/test-quality/CHECKLIST.md`))
  },
  'diff-for-branch': async () => {
    const { result, calls } = await run(
      { scope: 'branch', branch: 'm032-integrate', base: 'main', range: 'main...m032-integrate', head: 'm032-integrate', root: ROOT, files: ['tests/a.py'] },
      { select: ONE_AXIS },
    )
    assert.equal(result.label, 'branch m032-integrate vs main')
    assert.ok(calls.find(c => c.opts.phase === 'Select').prompt.includes('"diff"'))
    assert.ok(calls.find(c => c.opts.phase === 'Audit').prompt.includes(`git -C ${ROOT} diff main...m032-integrate --`))
  },
  'pr-label': async () => {
    const { result } = await run({ ...DIFF, scope: 'pr', pr: 41, range: 'abc^1 abc' }, { select: { selections: [] } })
    assert.equal(result.label, 'PR #41')
  },
  'all-refuted': async () => {
    const { result, calls } = await run(DIFF, {
      select: ONE_AXIS,
      audit: { 'test-quality': { findings: [finding('TQ1: a', 'low'), finding('TQ1: b', 'high')] } },
      verify: { 'TQ1: a': refutedVerdict, 'TQ1: b': refutedVerdict },
    })
    assert.equal(result.status, 'clean')
    assert.equal(result.refuted.length, 2)
    assert.equal(result.bundles, null)
    assert.equal(calls.filter(c => c.opts.phase === 'Bundle').length, 0)
    assert.ok(result.report.endsWith('No file was changed; fixing is a separate step.'))
  },
  mixed: async () => {
    const { result } = await run(DIFF, MIXED)
    assert.equal(result.status, 'reported')
    assert.deepEqual(result.findings.map(f => f.severity), ['high', 'medium', 'low'])
    assert.deepEqual(result.findings.map(f => f.dimension), ['test-quality', 'test-quality', 'test-quality'])
    assert.equal(result.refuted.length, 1)
    assert.equal(result.refuted[0].verdict.reasoning, 'a test disproves it')
    assert.equal(result.unverified.length, 1)
    assert.equal(result.head, 'HEAD')
    assert.deepEqual(result.selected, [{ dimension: 'test-quality', checks: ['TQ1'] }])
    assert.ok(result.report.startsWith('# Audit — diff vs main\n'))
    assert.ok(result.report.includes('3 confirmed, 1 refuted, 1 unverified'))
    assert.ok(result.report.includes('### TQ1: b [high] (test-quality)'))
    assert.ok(result.report.includes('**Where:** tests/modules/runs/test_x.py:3'))
    assert.ok(result.report.includes('## Bundles'))
    assert.ok(result.report.includes('## Unverified'))
    assert.ok(result.report.endsWith('No file was changed; fixing is a separate step.'))
  },
  'verifier-throws': async () => {
    const { result } = await run(DIFF, { ...MIXED, verify: { ...MIXED.verify, 'TQ1: a': new Error('boom') } })
    assert.equal(result.status, 'reported')
    assert.equal(result.unverified.length, 2)
    assert.equal(result.findings.length, 2)
  },
  'audit-null': async () => {
    const { result } = await run(DIFF, {
      select: { selections: [{ dimension: 'test-quality', checks: ['TQ1'] }, { dimension: 'parity', checks: ['PA1'] }] },
      audit: { 'test-quality': null, parity: new Error('boom') },
    })
    assert.equal(result.status, 'clean')
    assert.deepEqual([...result.unaudited].sort(), ['parity', 'test-quality'])
    assert.ok(result.report.includes('Not audited'))
  },
  'bundle-cover': async () => {
    const { result } = await run(DIFF, {
      ...MIXED,
      bundle: { bundles: [{ name: 'tests', theme: 't', fixScope: 's', findingIds: ['TQ1: b', 'TQ1: b', 'TQ9: unknown'] }] },
    })
    const ids = result.bundles.flatMap(b => b.findingIds)
    assert.deepEqual([...ids].sort(), ['TQ1: a', 'TQ1: b', 'TQ1: c'])
    assert.deepEqual(result.bundles.find(b => b.name === 'unbundled').findingIds.sort(), ['TQ1: a', 'TQ1: c'])
  },
  'bundle-null': async () => {
    const { result } = await run(DIFF, { ...MIXED, bundle: null })
    assert.equal(result.bundles.length, 1)
    assert.equal(result.bundles[0].name, 'unbundled')
    assert.deepEqual([...result.bundles[0].findingIds].sort(), ['TQ1: a', 'TQ1: b', 'TQ1: c'])
  },
  'bundle-throws': async () => {
    const { result } = await run(DIFF, { ...MIXED, bundle: new Error('boom') })
    assert.equal(result.status, 'reported')
    assert.deepEqual(result.bundles.map(b => b.name), ['unbundled'])
  },
  'duplicate-finding-id': async () => {
    const { result } = await run(DIFF, {
      select: ONE_AXIS,
      audit: { 'test-quality': { findings: [finding('TQ1: a', 'low'), finding('TQ1: a', 'low', { file: 'tests/y.py' })] } },
      verify: { 'TQ1: a': holds },
      bundle: null,
    })
    assert.deepEqual(result.findings.map(f => f.id), ['TQ1: a', 'TQ1: a #2'])
    assert.deepEqual(result.bundles[0].findingIds, ['TQ1: a', 'TQ1: a #2'])
  },
  'no-fix-opts': async () => {
    const { calls } = await run(DIFF, { ...MIXED, bundle: { bundles: [{ name: 'x', theme: 't', fixScope: 's', findingIds: ['TQ1: a'] }] } })
    assert.ok(calls.some(c => c.opts.phase === 'Bundle'))
    for (const { prompt, opts } of calls) {
      assert.ok(!('isolation' in opts), opts.label)
      assert.ok(!('model' in opts), opts.label)
      for (const word of ['git commit', 'git push', 'gh pr']) assert.ok(!prompt.includes(word), `${opts.label}: ${word}`)
    }
  },
}

let failed = 0
for (const [id, test] of Object.entries(cases)) {
  try {
    await test()
    console.log(`ok   ${id}`)
  } catch (error) {
    failed += 1
    console.log(`FAIL ${id}: ${error.message}`)
  }
}
console.log(`${Object.keys(cases).length - failed} passed, ${failed} failed`)
process.exit(failed ? 1 : 0)
```

How it works: it strips `export ` from `export const meta`, builds an `AsyncFunction` with the six runtime globals as
parameters (so top-level `await` and `return` work as in the runtime), and answers each `agent` call by its `phase`
and `label` from the case's `answers`. A value that is an `Error` makes the stub agent reject. Every case is a row of
spec §5's P2 table or a Review Focus line.

- [ ] **Step 3: Run it to see it fail**

```bash
S=$(cat /tmp/aud-3-1-scratch); node "$S/check-workflow.mjs" .claude/workflows/audit.js; echo "exit=$?"
```

Expected: `Error: ENOENT: no such file or directory, open '.claude/workflows/audit.js'` and `exit=1`.

- [ ] **Step 4: Write the workflow**

Create `.claude/workflows/audit.js` with exactly this content:

```javascript
export const meta = {
  name: 'audit',
  description: 'Run the three audit axes (domain-correctness, test-quality, parity) against a diff, a PR, a branch or a module: select the checks that apply, audit, verify each finding by trying to refute it, group the confirmed ones and report. Changes no file.',
  phases: [
    { title: 'Select', detail: 'match the files against each check\'s applies-to in .claude/skills/audit/dimensions/' },
    { title: 'Audit', detail: 'one agent per selected axis, applying only the selected checks' },
    { title: 'Verify', detail: 'one agent per finding, trying to refute it' },
    { title: 'Bundle', detail: 'group the confirmed findings by theme for a later fix step; changes nothing' },
  ],
}

const SELECT_SCHEMA = {
  type: 'object',
  properties: {
    selections: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          dimension: { type: 'string', description: 'axis folder name under .claude/skills/audit/dimensions/' },
          checks: { type: 'array', items: { type: 'string' }, description: 'check ids of that axis (e.g. TQ1) whose scopes and applies-to match the files' },
        },
        required: ['dimension', 'checks'],
      },
    },
  },
  required: ['selections'],
}

const FINDINGS_SCHEMA = {
  type: 'object',
  properties: {
    findings: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          id: { type: 'string', description: 'unique, prefixed with the check id, e.g. "TQ1: stub-only assert in test_x"' },
          check: { type: 'string', description: 'the check id, e.g. TQ1' },
          file: { type: 'string', description: 'repo-relative path' },
          line: { type: 'integer' },
          what: { type: 'string' },
          fix: { type: 'string', description: 'what a fix would do; this audit does not do it' },
          standard: { type: 'string', description: 'the section of a doc in the checklist\'s standards list, or the check\'s own section of its CHECKLIST.md, that makes this a violation' },
          severity: { type: 'string', enum: ['high', 'medium', 'low'] },
        },
        required: ['id', 'check', 'file', 'what', 'fix', 'standard', 'severity'],
      },
    },
  },
  required: ['findings'],
}

const VERDICT_SCHEMA = {
  type: 'object',
  properties: {
    holds: { type: 'boolean' },
    reasoning: { type: 'string', description: 'why the finding holds against the audited code, or the concrete evidence refuting it' },
  },
  required: ['holds', 'reasoning'],
}

const BUNDLE_SCHEMA = {
  type: 'object',
  properties: {
    bundles: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          name: { type: 'string', description: 'kebab-case bundle name' },
          theme: { type: 'string', description: 'one sentence: what unites these findings' },
          findingIds: { type: 'array', items: { type: 'string' } },
          fixScope: { type: 'string', description: 'one sentence: what a fix would touch' },
        },
        required: ['name', 'theme', 'findingIds', 'fixScope'],
      },
    },
  },
  required: ['bundles'],
}

const SCOPES = ['diff', 'pr', 'branch', 'module']
const SEVERITY_ORDER = { high: 0, medium: 1, low: 2 }
const CLOSING = 'No file was changed; fixing is a separate step.'

const nonEmpty = value => typeof value === 'string' && value.trim() !== ''

const params = typeof args === 'string' ? JSON.parse(args) : (args || {})
const scope = params.scope || 'diff'
if (!SCOPES.includes(scope)) {
  throw new Error(`audit: unknown scope "${scope}" (expected one of ${SCOPES.join(', ')})`)
}
if (!nonEmpty(params.root)) {
  throw new Error('audit: args.root is required (the absolute path of the detached audit worktree)')
}
if (scope !== 'module' && !nonEmpty(params.range)) {
  throw new Error(`audit: scope "${scope}" requires args.range (e.g. "main...HEAD" or "<sha>^1 <sha>")`)
}
if (scope === 'module' && !nonEmpty(params.module)) {
  throw new Error('audit: scope "module" requires args.module (e.g. "runs")')
}

const root = params.root
const head = nonEmpty(params.head) ? params.head : 'HEAD'
const base = nonEmpty(params.base) ? params.base : 'main'
const files = Array.isArray(params.files) ? params.files.filter(nonEmpty) : []
const notes = nonEmpty(params.notes) ? `Context from the caller: ${params.notes}\n\n` : ''
const dims = `${root}/.claude/skills/audit/dimensions`
const label =
  scope === 'branch' ? `branch ${params.branch || head} vs ${base}`
  : scope === 'pr' ? `PR #${params.pr ?? 'unknown'}`
  : scope === 'module' ? `module ${params.module}`
  : `diff vs ${base}`

if (!files.length) {
  log(`${label}: no file to audit`)
  return { scope, label, status: 'no-scope', findings: [] }
}
log(`${label}: ${files.length} file(s) at ${head}`)

phase('Select')

const includeGuarded = params.includeGuarded === true
const scopeWord = scope === 'module' ? 'unit' : 'diff'
const selected = await agent(
  `Select which audit checks apply to a list of files. Do not look for findings: this is selection only.\n\n` +
  `List ${dims}/. Each folder is an axis; read only the YAML frontmatter of its CHECKLIST.md. ` +
  `Its checks list gives each check an id, a detection, scopes, an applies-to and sometimes a guard.\n\n` +
  `Select a check when all three hold: (1) its scopes include "${scopeWord}"; (2) it has an applies-to; ` +
  `(3) at least one file below matches it. An applies-to is a glob, which may use {a,b} braces, or several globs ` +
  `joined by ", "; a file matches when it matches any of them. Apply every check that matches, not only the first.\n` +
  (includeGuarded ? '' : 'Skip a check whose detection is mechanical and whose guard is anything other than pending: the guard owns it. ') +
  'Never skip a judgment check for having a guard: its guard holds only a pre-filter, and the rest is still audited. ' +
  'uv.lock selects nothing.\n\n' +
  'Return the selected check ids grouped by axis (the folder name), leaving out an axis with none. ' +
  'If nothing matches, return an empty list.\n\n' +
  `Files (${label}):\n${files.join('\n')}`,
  { phase: 'Select', label: 'select', effort: 'low', schema: SELECT_SCHEMA },
)

const checksFor = new Map()
for (const selection of (selected?.selections || [])) {
  if (!selection || typeof selection.dimension !== 'string' || !/^[a-z][a-z-]*$/.test(selection.dimension)) continue
  const ids = (Array.isArray(selection.checks) ? selection.checks : [])
    .filter(id => typeof id === 'string' && /^[A-Z]+[0-9]+$/.test(id))
  if (!ids.length) continue
  const known = checksFor.get(selection.dimension) || []
  checksFor.set(selection.dimension, [...known, ...ids.filter(id => !known.includes(id))])
}
const picks = [...checksFor].map(([dimension, checks]) => ({ dimension, checks }))

if (!picks.length) {
  log(`${label}: no audit check applies to these files`)
  return { scope, label, status: 'no-audit-applies', findings: [] }
}
log(`Selected: ${picks.map(p => `${p.dimension}[${p.checks.join(',')}]`).join(', ')}`)

phase('Audit')

const scopeFraming = scope === 'module'
  ? `There is no diff: this is a pass over the whole of ${label}. Treat every listed file as in scope and follow ` +
    'each check\'s own procedure; where a check says to look across the repository, do so.'
  : `Read the diff with \`git -C ${root} diff ${params.range} --\` (add paths after -- to narrow it). ` +
    'Report only what this diff makes wrong or newly wrong; read the surrounding files too, since a hunk alone is ' +
    'not enough to judge.'

const auditPrompt = dimension =>
  `Apply only these checks: ${checksFor.get(dimension).join(', ')}, from ${dims}/${dimension}/CHECKLIST.md, ` +
  `calibrated by ${dims}/${dimension}/examples.md. Ignore the axis's other checks.\n\n` +
  notes +
  `Work only inside ${root}, a detached checkout of ${head}; read every file there and nowhere else.\n\n` +
  `${scopeFraming}\n\nFiles:\n${files.join('\n')}\n\n` +
  'Rules:\n' +
  '- Follow each check\'s **Confirm by:** before you report, and drop what its **Not a finding:** list covers.\n' +
  '- In standard, cite a section of a doc in the checklist\'s standards list, or the check\'s own section of the CHECKLIST.md.\n' +
  '- Take severity from the check\'s **Severity:** line: high, medium or low.\n' +
  `- Never leave a file changed. A Confirm-by step that edits a file to run a test restores it, and ` +
  `\`git -C ${root} status --porcelain\` prints the same after as before.\n` +
  '- A finding in tests/scenario/ is reported, never fixed.\n' +
  '- Fix nothing: in fix, say what a fix would do.\n' +
  '- Set check to the check id, and start each id with it, e.g. "TQ1: ...". Ids are unique.'

const verifyPrompt = (dimension, finding) =>
  `Try hard to refute one finding of the ${dimension} audit.\n\n` +
  notes +
  `Work only inside ${root}, a detached checkout of ${head}, and change no file. Read: the code at ` +
  `${finding.file}${finding.line ? ':' + finding.line : ''} and what calls it; the check's **Not a finding:** list in ` +
  `${dims}/${dimension}/CHECKLIST.md and ${dims}/${dimension}/examples.md; the rows of ` +
  `${root}/docs/project/engine-test-map/ and the entries of ${root}/docs/project/engine-deviations.md that may ` +
  'already account for it; and any test that already disproves it.\n\n' +
  `Finding ${finding.id} [${finding.severity}]:\n${finding.what}\n` +
  `Standard: ${finding.standard || 'n/a'}\nProposed fix (not done): ${finding.fix}\n\n` +
  `Set holds to true only when the finding is real on ${head}; otherwise false, with the evidence that refutes it.`

const unaudited = []
const results = await pipeline(
  picks.map(p => p.dimension),
  dimension => agent(auditPrompt(dimension), { phase: 'Audit', label: `audit:${dimension}`, schema: FINDINGS_SCHEMA })
    .catch(error => {
      log(`audit:${dimension} failed: ${error?.message || error}`)
      return null
    }),
  (audited, dimension) => {
    if (!audited || !Array.isArray(audited.findings)) {
      unaudited.push(dimension)
      return []
    }
    return parallel(audited.findings.filter(Boolean).map(finding => () =>
      agent(verifyPrompt(dimension, finding), { phase: 'Verify', label: `verify:${finding.id}`, schema: VERDICT_SCHEMA })
        .catch(error => {
          log(`verify:${finding.id} failed: ${error?.message || error}`)
          return null
        })
        .then(verdict => ({ ...finding, dimension, verdict: verdict || null })),
    ))
  },
)

const checked = (results || []).flat().filter(Boolean)
const findings = checked.filter(f => f.verdict && f.verdict.holds === true)
const refuted = checked.filter(f => f.verdict && f.verdict.holds === false)
const unverified = checked.filter(f => !f.verdict || typeof f.verdict.holds !== 'boolean')
findings.sort((a, b) => (SEVERITY_ORDER[a.severity] ?? 9) - (SEVERITY_ORDER[b.severity] ?? 9))
const seen = new Map()
for (const f of findings) {
  const count = (seen.get(f.id) || 0) + 1
  seen.set(f.id, count)
  if (count > 1) f.id = `${f.id} #${count}`
}
log(`${findings.length} confirmed, ${refuted.length} refuted, ${unverified.length} unverified`)

const where = f => `${f.file}${f.line ? ':' + f.line : ''}`
const findingBlock = f =>
  `### ${f.id} [${f.severity}] (${f.dimension})\n` +
  `**Where:** ${where(f)}\n` +
  `**What:** ${f.what}\n` +
  `**Standard:** ${f.standard || 'n/a'}\n` +
  `**Fix:** ${f.fix}\n` +
  `**Verified:** ${f.verdict.reasoning}\n`

const render = bundles => [
  `# Audit — ${label}`,
  '',
  `${findings.length} confirmed, ${refuted.length} refuted, ${unverified.length} unverified; ` +
  `axes run: ${picks.map(p => p.dimension).join(', ')}.`,
  ...(unaudited.length ? [`Not audited (the audit agent returned nothing): ${unaudited.join(', ')}.`] : []),
  '',
  ...findings.map(findingBlock),
  ...(bundles
    ? ['## Bundles', '', ...bundles.map(b => `- **${b.name}**: ${b.theme} (${b.findingIds.join(', ')}). Fix scope: ${b.fixScope}`), '']
    : []),
  ...(unverified.length
    ? ['## Unverified', '', ...unverified.map(f => `- ${f.id} (${f.dimension}): ${where(f)}`), '']
    : []),
  CLOSING,
].join('\n')

const result = { scope, label, head, selected: picks, findings, refuted, unverified, unaudited }

if (!findings.length) {
  return { ...result, status: 'clean', bundles: null, report: render(null) }
}

phase('Bundle')

const bundling = await agent(
  `Group these confirmed audit findings of ${label} by theme, for a fix step the maintainer may choose later. ` +
  'Change no file and fix nothing. Rules: a high finding that sends something off the machine or loses state gets ' +
  'a bundle of its own; group the rest by the seam a fix would touch; every finding id goes in exactly one bundle. ' +
  'Name each bundle in kebab-case, give its theme in one sentence, and in fixScope say in one sentence what a fix ' +
  `would touch.\n\nFindings:\n\n${findings.map(findingBlock).join('\n')}`,
  { phase: 'Bundle', label: 'bundle', effort: 'low', schema: BUNDLE_SCHEMA },
).catch(error => {
  log(`bundle failed: ${error?.message || error}`)
  return null
})

const confirmedIds = new Set(findings.map(f => f.id))
const placed = new Set()
const bundles = []
for (const b of (Array.isArray(bundling?.bundles) ? bundling.bundles : [])) {
  if (!b) continue
  const ids = []
  for (const id of (Array.isArray(b.findingIds) ? b.findingIds : [])) {
    if (!confirmedIds.has(id) || placed.has(id)) continue
    placed.add(id)
    ids.push(id)
  }
  if (ids.length) {
    bundles.push({ name: String(b.name || 'bundle'), theme: String(b.theme || ''), findingIds: ids, fixScope: String(b.fixScope || '') })
  }
}
const missing = findings.map(f => f.id).filter(id => !placed.has(id))
if (missing.length) {
  const left = bundles.find(b => b.name === 'unbundled')
  if (left) left.findingIds.push(...missing)
  else bundles.push({ name: 'unbundled', theme: 'findings the bundle step left out', findingIds: missing, fixScope: 'decided when a fix is chosen' })
}
log(`${bundles.length} bundle(s)`)

return { ...result, status: 'reported', bundles, report: render(bundles) }
```

Notes for the reader:
- The four argument checks run before any `agent` call and in the spec's order (scope, root, range, module).
- Filter (spec §4.3 step 4) also drops bad ids inside a kept selection and merges an axis named twice (Review Focus 5),
  so no prompt carries a bogus id.
- `unaudited` is an addition to spec §4.4 (Review Focus 1): without it, an axis whose agent failed looks clean.
- Ids are made unique after sorting (`<id> #2`) so the bundle cover can work by id (Review Focus 4).
- The words `isolation`, `model`, `git commit`, `git push`, `gh pr` must not appear; P4 and the `no-fix-opts` case check.

- [ ] **Step 5: Run the harness to see it pass (P2)**

```bash
S=$(cat /tmp/aud-3-1-scratch); node "$S/check-workflow.mjs" .claude/workflows/audit.js; echo "exit=$?"
```

Expected: 25 `ok` lines, then `25 passed, 0 failed` and `exit=0`.

- [ ] **Step 6: Syntax check (P1)**

```bash
S=$(cat /tmp/aud-3-1-scratch)
sed 's/^export const meta/const meta/' .claude/workflows/audit.js | { echo '(async () => {'; cat; echo '})()'; } > "$S/wrapped.js"
node --check "$S/wrapped.js"; echo "exit=$?"
```

Expected: `exit=0`. (Plain `node --check .claude/workflows/audit.js` fails on the top-level `return`; that is why it is wrapped.)

- [ ] **Step 7: No Nomica name in the workflow (P4, this file)**

```bash
grep -nE 'access-tenancy|runtime-coherence|usability|placement-boundaries|contract-fidelity|single-source|economy|honesty|app/|\.pjx|docs/standards|contracts/|static/vendor|sweep|listFiles|fixModel|baseBranch|isolation|gh pr create' .claude/workflows/audit.js; echo "exit=$?"
```

Expected: no line printed, `exit=1`.

- [ ] **Step 8: Commit**

```bash
git add .claude/workflows/audit.js
git status --short   # only .claude/workflows/audit.js staged; the scratch folder is outside the repo
git commit -m "$(cat <<'MSG'
AUD.3.1: the audit workflow (select, audit, verify, bundle; changes no file)

Proof, run from a scratch folder outside the repository (not committed):
- P1: the body wrapped in an async IIFE passes node --check.
- P2: a node harness with stub agent/phase/log/pipeline/parallel runs 25
  cases (the spec's P2 table plus the plan's Review Focus): 25 passed.
- P4: no Nomica axis, path or name in the file.

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
MSG
)"
```

---

### Task 2: The skill `.claude/skills/audit/SKILL.md`, and the whole-card proof

**Files:**
- Create: `.claude/skills/audit/SKILL.md`
- Test (scratch, not committed): `$S/check-paths.py`

**Interfaces:**
- Consumes: Task 1's workflow name `audit`, its args (`scope`, `files`, `root`, `head`, `range`, `base`, `branch`, `pr`,
  `module`, `includeGuarded`, `notes`) and its return fields (`report`, `unaudited`).
- Produces: the `/audit` skill. Nothing later depends on it in this card; AUD.3.2 (`3a05202c`) will call it.

- [ ] **Step 1: Write the path checker (P3)**

Write `$S/check-paths.py` (after `S=$(cat /tmp/aud-3-1-scratch)`):

```python
"""P3: every repository path the audit skill and workflow name exists.

Usage: python check-paths.py <repo root> <file> [<file> ...]
"""
import glob
import re
import sys
from pathlib import Path

PLACEHOLDERS = {
    "<m>": ["board", "harness", "profile", "projects", "runs", "runstore", "workflow"],
    "<p>": ["bootstrap", "cli", "infra", "kernel"],
    "<axis>": ["domain-correctness", "test-quality", "parity"],
}
# SKILL.md says in so many words that these two do not exist and git lists nothing there.
KNOWN_ABSENT = {"tests/bootstrap", "tests/infra"}
PATH = re.compile(r"(?<![\w.-])(?:\.claude|docs|tests|unlit)/[\w./<>*-]*")

root = Path(sys.argv[1])
missing = []
named = set()
for name in sys.argv[2:]:
    for raw in PATH.findall(Path(name).read_text()):
        named.add(raw.rstrip(".,:;"))


def expand(path):
    for key, values in PLACEHOLDERS.items():
        if key in path:
            return [p for value in values for p in expand(path.replace(key, value))]
    return [path]


for path in sorted(named):
    for e in expand(path):
        if "<" in e:
            missing.append(f"{path}: unknown placeholder in {e}")
        elif e.rstrip("/") in KNOWN_ABSENT:
            continue
        elif not glob.glob(str(root / e)):
            missing.append(f"{path}: {e}")
print("\n".join(sorted(named)))
print("missing:" if missing else "no missing path")
print("\n".join(missing))
sys.exit(1 if missing else 0)
```

It finds every `.claude/...`, `docs/...`, `tests/...` and `unlit/...` path in the files given (a path inside a
`${...}` template is found from its literal part), expands `<m>`, `<p>` and `<axis>` over their real values, and
globs each under the repository root. `tests/bootstrap` and `tests/infra` are allowed to be absent because the skill
itself says they do not exist.

- [ ] **Step 2: Prove the checker can fail**

```bash
S=$(cat /tmp/aud-3-1-scratch)
printf 'see docs/nope.md and tests/modules/<m>/nope\n' > "$S/bad.md"
python3 "$S/check-paths.py" . "$S/bad.md"; echo "exit=$?"
```

Expected: `missing:` followed by `docs/nope.md: docs/nope.md` and seven `tests/modules/<m>/nope: tests/modules/<module>/nope`
lines, then `exit=1`.

- [ ] **Step 3: Run the frontmatter check to see it fail (P5)**

```bash
uv run python -c "import yaml, pathlib; t = pathlib.Path('.claude/skills/audit/SKILL.md').read_text(); fm = yaml.safe_load(t.split('---')[1]); assert set(fm) == {'name', 'description'} and fm['name'] == 'audit', fm; print(sorted(fm))"; echo "exit=$?"
```

Expected: `FileNotFoundError: ... '.claude/skills/audit/SKILL.md'` and `exit=1`.

- [ ] **Step 4: Write the skill**

Create `.claude/skills/audit/SKILL.md` with exactly this content:

````markdown
---
name: audit
description: >-
  Run this repository's three audit axes (domain-correctness, test-quality, parity) against a diff, a PR, a branch
  or a module: select the checks that apply, verify each finding adversarially, and report, without changing code.
  Use when the user invokes /audit, or asks to "audit this diff/branch/PR", "audit the runs module", "run the
  audits" or "audit the integrate branch".
---

# Audit

The suite is one folder per axis under `dimensions/<axis>/`, each holding a `CHECKLIST.md` and an `examples.md`. A
checklist's frontmatter lists its checks. Each check has an `id` (`TQ1`), a `name`, a `detection` (`judgment` or
`mechanical`), `scopes` (`diff`, `unit`), an `applies-to` glob and sometimes a `guard`. A guard names the meta-test in
`tests/architecture/`, or the `xarch` check, that holds the mechanical part of a check; the agent audits the rest.

Your job is small: resolve the scope, gather the git facts, make one Workflow call, and report. The workflow selects
the checks, audits, verifies and bundles. Nothing here changes code.

## Step 1: Resolve the scope

| What the user gave | Scope | Range | Head |
|---|---|---|---|
| nothing, "this diff", "my branch", a base ref | `diff` | `<base>...HEAD`, base `main` unless named | `HEAD` |
| a PR number or URL | `pr` | merged: `<sha>^1 <sha>`, `<sha>` from `mergeCommit`; open: `origin/<baseRefName>...origin/<headRefName>` after `git fetch origin <baseRefName> <headRefName>` | merged: `<sha>`; open: `origin/<headRefName>` |
| a branch name, e.g. `m032-integrate` or `aud/base-9fc7ec85` | `branch` | `<base>...<branch>`, base `main` unless named | `<branch>` |
| a module (`board`, `harness`, `profile`, `projects`, `runs`, `runstore`, `workflow`) or a top-level part (`bootstrap`, `cli`, `infra`, `kernel`) | `module` | none | `HEAD` |

For a PR, read `gh pr view <n> --json state,mergeCommit,baseRefName,headRefName`. A merged PR's `<sha>` must resolve
locally; if it does not, `git fetch origin <baseRefName>` first.

If a word could be both a module and a branch (`git rev-parse --verify --quiet <word>` succeeds and the word names a
module or part), ask which; do not guess. Stop and say why, with no Workflow call, when:

- a module or part is not one of those in the table: list the valid ones;
- `gh` cannot resolve the PR: report its error;
- a branch or base ref does not resolve (`git rev-parse --verify <ref>` fails).

## Step 2: Gather the git facts

The Workflow runtime has no shell and no files, so you run git:

- `diff`, `pr`, `branch`: `git diff --name-only <range> -- . ':(exclude)uv.lock'`.
- module `<m>`: `git ls-files -- unlit/modules/<m> tests/modules/<m>`. Part `<p>`: `git ls-files -- unlit/<p> tests/<p>`
  (`tests/bootstrap` and `tests/infra` do not exist; git lists nothing there).
- An empty list: say there is nothing to audit and stop, with no Workflow call.
- `diff` scope with a dirty tree (`git status --porcelain` prints something): say that uncommitted changes are not
  audited, and go on.
- Make the audit tree, a detached checkout of the head. Agents read it, so a branch or PR audit reads that branch,
  and a check that edits a file to run a test never touches the user's tree:

  ```bash
  root="$(mktemp -d)/audit"
  git worktree add --detach "$root" <head>
  ```

  If this fails, report it and stop; there is nothing to remove.

## Step 3: Dispatch

Make exactly one call:

```
Workflow({ name: "audit", args: {
  scope: "diff" | "pr" | "branch" | "module",
  files: [...],              // from step 2
  root: "/tmp/.../audit",    // the detached worktree from step 2, absolute
  head: "<ref or sha>",      // what root is checked out at, for the label and the diff
  range: "main...HEAD",      // diff, pr, branch only
  base: "main",              // diff and branch only, for the label
  branch: "m032-integrate",  // branch only, for the label
  pr: 41,                    // pr only, for the label
  module: "runs",            // module only
  includeGuarded: false,     // optional, see Notes
  notes: "..."               // optional, passed to every agent
}})
```

## Step 4: Report

Relay the workflow's `report`: findings grouped by axis, most severe first, each with its citation. Say plainly that
no code was changed. If the result lists axes under `unaudited`, say those axes were not audited.

Then check the audit tree: if `git -C "$root" status --porcelain` prints anything, an agent left an edit there; say
so and list the files. Remove the tree with `git worktree remove --force "$root"` in every case, including when the
Workflow call errors (report the error first).

Fixing a finding is a separate step that the maintainer or the shepherding session chooses; a fixed finding becomes
a test or a scenario, so it stays closed.

## Notes

- Which checks apply to which paths lives once, in each check's `applies-to`. Do not restate it here, and do not
  select checks yourself: the workflow's Select phase reads the frontmatter.
- A `mechanical` check with a guard other than `pending` is skipped unless you pass `includeGuarded: true`. A
  `judgment` check is never skipped for its guard: the guard holds only a pre-filter.
- A finding in `tests/scenario/` is reported, never fixed: that folder is frozen.
````

The description is a YAML folded scalar (`>-`) because it holds `: ` and double quotes, which a plain scalar cannot.

- [ ] **Step 5: Frontmatter loads (P5) and the body is short**

```bash
uv run python -c "import yaml, pathlib; t = pathlib.Path('.claude/skills/audit/SKILL.md').read_text(); fm = yaml.safe_load(t.split('---')[1]); assert set(fm) == {'name', 'description'} and fm['name'] == 'audit', fm; print(sorted(fm))"
wc -l .claude/skills/audit/SKILL.md
```

Expected: `['description', 'name']`, and `97 .claude/skills/audit/SKILL.md` (anything under 110 body lines passes).

- [ ] **Step 6: Every named path exists (P3), both files**

```bash
S=$(cat /tmp/aud-3-1-scratch)
python3 "$S/check-paths.py" . .claude/skills/audit/SKILL.md .claude/workflows/audit.js; echo "exit=$?"
```

Expected: the named paths (`.claude/skills/audit/dimensions`, `.claude/skills/audit/dimensions/`,
`docs/project/engine-deviations.md`, `docs/project/engine-test-map/`, `tests/<p>`, `tests/architecture/`,
`tests/bootstrap`, `tests/infra`, `tests/modules/<m>`, `tests/scenario/`, `unlit/<p>`, `unlit/modules/<m>`), then
`no missing path` and `exit=0`.

- [ ] **Step 7: No Nomica name in either file (P4)**

```bash
grep -nE 'access-tenancy|runtime-coherence|usability|placement-boundaries|contract-fidelity|single-source|economy|honesty|app/|\.pjx|docs/standards|contracts/|static/vendor|sweep|listFiles|fixModel|baseBranch|isolation|gh pr create' .claude/skills/audit/SKILL.md .claude/workflows/audit.js; echo "exit=$?"
grep -n 'nomica' -i .claude/skills/audit/SKILL.md .claude/workflows/audit.js; echo "exit=$?"
```

Expected: no line printed by either, `exit=1` twice.

- [ ] **Step 8: Re-run P1 and P2 (the workflow is unchanged, but prove it on this commit)**

```bash
S=$(cat /tmp/aud-3-1-scratch)
sed 's/^export const meta/const meta/' .claude/workflows/audit.js | { echo '(async () => {'; cat; echo '})()'; } > "$S/wrapped.js"
node --check "$S/wrapped.js" && node "$S/check-workflow.mjs" .claude/workflows/audit.js | tail -1
```

Expected: `25 passed, 0 failed`.

- [ ] **Step 9: Gates (P6)**

```bash
timeout 900 uv run pytest -q
uv run ruff check
uv run xarch check --strict
```

Expected: pytest all passed (no failure, no error); `All checks passed!` from ruff; `xarch` reports no violation and no
`strict:` finding. These files are outside `unlit/` and `tests/`, so a failure here is not caused by this card: stop
and report it, do not change the gates.

- [ ] **Step 10: Commit**

```bash
git add .claude/skills/audit/SKILL.md
git status --short   # only .claude/skills/audit/SKILL.md staged
git commit -m "$(cat <<'MSG'
AUD.3.1: the /audit skill (scope, git facts, one Workflow call, report)

Proof, run from a scratch folder outside the repository (not committed):
- P1: audit.js wrapped in an async IIFE passes node --check.
- P2: the workflow harness: 25 passed, 0 failed.
- P3: every .claude/, docs/, tests/, unlit/ path the two files name
  exists (<m>, <p>, <axis> expanded; tests/bootstrap and tests/infra
  are absent and the skill says so).
- P4: no Nomica axis, path or name in either file.
- P5: SKILL.md frontmatter loads with yaml.safe_load into {name, description}.
- P6: uv run pytest -q, uv run ruff check, uv run xarch check --strict green.

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
MSG
)"
```

- [ ] **Step 11: Clean up the scratch folder**

```bash
S=$(cat /tmp/aud-3-1-scratch); rm -rf -- "$S" /tmp/aud-3-1-scratch
```

---

## Result note for the card (spec §6)

Report, do not do: the checklists' `guard:` values still name cards AUD.1.1 to AUD.1.3 (for example
`'card AUD.1.3 (e3a5abae): ...'`), although the meta-tests now exist in `tests/architecture/`. Updating them belongs to
those checklists' owners. Also report that the workflow adds an `unaudited` field to spec §4.4's return value
(Review Focus 1).

## Self-review against the spec

- §3.1 frontmatter, §3.2 sections 1-6 in order, §7 error paths (bad module, `gh` failure, unresolved ref, empty list,
  `git worktree add` failure, Workflow error then remove the tree): Task 2 Step 4.
- §4.1 shape (meta literal, four phases, globals only, four schemas, no `isolation`/`model`): Task 1 Step 4; checked by
  P1, P4 and `no-fix-opts`.
- §4.2 argument errors and `files` not an array: cases `bad-scope`, `no-root`, `blank-root`, `no-range`, `no-module`,
  `files-not-array`.
- §4.3 steps 1-10: `no-scope`, `json-args`, labels (`diff-for-branch`, `unit-for-module`, `pr-label`, `no-scope`),
  `nothing-selected`, `bad-dimension`, `unit-for-module`/`diff-for-branch` prompts, `all-refuted`, `mixed`,
  `bundle-cover`, `bundle-null`.
- §4.4 return and report layout: `mixed`, `all-refuted`.
- §5 P1-P6: Task 1 Steps 5-7, Task 2 Steps 5-9.
- §6: nothing out of scope is touched; the guard-value note goes in the result note.
<!-- task-pipeline: validated -->
