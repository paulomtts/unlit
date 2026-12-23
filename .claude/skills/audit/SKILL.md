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
| nothing, "this diff", "my branch", a base ref | `diff` | `<base>...HEAD`, base per the rule below | `HEAD` |
| a PR number or URL | `pr` | merged: `<sha>^1 <sha>`, `<sha>` from `mergeCommit`; open: `origin/<baseRefName>...origin/<headRefName>` after `git fetch origin <baseRefName> <headRefName>` | merged: `<sha>`; open: `origin/<headRefName>` |
| a branch name, e.g. `m032-integrate` or `aud/base-9fc7ec85` | `branch` | `<base>...<branch>`, base per the rule below | `<branch>` |
| a module (`board`, `harness`, `profile`, `projects`, `runs`, `runstore`, `workflow`) or a top-level part (`bootstrap`, `cli`, `infra`, `kernel`) | `module` | none | `HEAD` |

Base for `diff` and `branch`: the one the user named; else the `baseRefName` of the branch's open pull request
(`gh pr view <branch> --json baseRefName`, the current branch for `diff`); else `main`. Pass it as `base`, so the report
label states the base used.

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
  base: "main",              // diff and branch only, the base used; it labels the report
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

`status` is `clean` only when every selected axis ran and every finding was resolved (confirmed or refuted).
`incomplete` (an axis in `unaudited` or a finding in `unverified`) is not a pass: say which. `selection-failed` means
the check selection returned nothing usable; say so, never report it as nothing to audit.

Then check the audit tree: if `git -C "$root" status --porcelain` prints anything, an agent left an edit there; say
so and list the files. Remove the tree with `git worktree remove --force "$root"` in every case, including when the
Workflow call errors (report the error first).

Fixing a finding is a separate step that the maintainer or the shepherding session chooses; a fixed finding becomes
a test, so it stays closed.

## Notes

- Which checks apply to which paths lives once, in each check's `applies-to`. Do not restate it here, and do not
  select checks yourself: the workflow's Select phase reads the frontmatter.
- A `mechanical` check with a guard other than `pending` is skipped unless you pass `includeGuarded: true`. A
  `judgment` check is never skipped for its guard: the guard holds only a pre-filter.
- A finding against a recording in `tests/recordings/` is reported, never fixed: the recordings stay as `am` made them.
