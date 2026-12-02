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
