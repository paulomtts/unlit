# Handover: what `unlit plan` replaces in the plugin skills

`unlit plan check` and `unlit plan apply` ([README, Planning a milestone](../../README.md#planning-a-milestone)) take
over part of what two skills of the `leave-me-alone` plugin say in prose. This note is the input for changing the
plugin. The plugin is changed in its own repository, in a later step; this note changes nothing in it.

Read as installed: plugin version 6.5.0,
`~/.claude/plugins/marketplaces/paulomtts-plugins/plugins/leave-me-alone/skills/setup-milestone/SKILL.md` and
`.../skills/feature/SKILL.md`.

## `setup-milestone`

### What `unlit plan check` now enforces

| Today's prose | Rule |
|---|---|
| The opening section: milestone, story and subtask by `--parent`; "What `blocked_by` means": "milestone→milestone, story→story, subtask→subtask"; "Chain every subtask" (section "Order is stack order, and it must be reproducible") | `STRUCTURE` |
| Section "Sizing: one subtask = one green local branch": "it touches few files, in one layer" | `FILES`: a subtask names its files, each a repository-relative path |
| The same section: "more than about ten files" | `SIZE`: `est_lines` at most `MAX_LINES` (300), at most `MAX_FILES` (10) counted files, not counting `__init__.py` files or paths that start with `tests/` |
| Section "Start from a spec, not from the milestone": "every subtask must trace to something the spec asked for" | `COVERAGE`, in part: every requirement is named in some subtask's `spec_refs`, and every ref is a listed requirement; a subtask with no `spec_refs` is not reported |
| Section "Subtasks that ship no behavior", Docs: a docs card belongs "*after* that work in the stack, or in a story blocked by it" | `DOCS-AFTER-CODE` |
| None: the skill allows the opposite (below) | `OVERLAP` |

### What changes

1. **Section "Sequence", steps 1 to 5** (the `unlit add` and `unlit block` loop: milestone, story cards, subtask
   cards, chaining, story dependencies) are replaced by:
   1. write `proposal.json` beside the plan;
   2. run `unlit plan check proposal.json` and fix the findings until it reports none;
   3. show the user the tree the file describes, and its metrics;
   4. after the user approves the file, run `unlit plan apply proposal.json`.

   The `slug` names one milestone for good: pick one not yet on the board and never reuse it for another milestone.

   The file is now the written-down DAG that step 5 asks for. Step 6's `unlit check` is run by the apply; reading
   the tree back (`unlit tree <milestone id>`) and comparing it to the file stays. Step 7, the dry run of
   `unlit run`, stays.
2. **OVERLAP contradicts today's prose.** Two stories with no dependency path between them may not share a file: add
   a story edge or merge them. The composition root (`unlit/bootstrap/app.py`) is not exempt in this version. These
   lines are replaced:
   - Section "What `blocked_by` means", under "It is NOT for:": "**Conflict avoidance.** Overlapping files are a
     merge-time concern, resolved at Integrate — not a reason to serialize."
   - The paragraph "**Same-level stories run in parallel lanes**", which is not a heading of its own but a bold
     paragraph at the end of section "Order is stack order, and it must be reproducible": "Overlapping files are
     allowed. Nothing fails during the run — a conflict surfaces at Integrate, not mid-run, and is resolved there.
     Put a real dependency edge between two stories only when one needs the other's code, never just because they
     touch the same files."

   The rest of "What `blocked_by` means" (an edge means B needs A's output; not for priority or machine load) stays.
3. **A `docs` card lists in `files` the code files it documents**, beside its own pages, so `DOCS-AFTER-CODE` can
   hold it behind the cards that change them. Add this to section "Subtasks that ship no behavior", Docs.
4. **Section "Sizing: one subtask = one green local branch" stays prose** and names the two limits `unlit` enforces
   (`SIZE`: `MAX_LINES` 300, `MAX_FILES` 10, not counting `__init__.py` or `tests/`). Its own guide ("more than about
   ten files, more than about 700 lines of tests to move") is replaced by those numbers.

### What stays prose

- "Its deliverable fits in one sentence with no 'and'" (no `and` in a title): `unlit` does not check it.
- "You can list its tests before any code exists" (name the tests first): `unlit` does not check it.
- "The full suite is green with it alone", the 30-minute step, "Too big" and "Too small".
- "Rule zero: discover, don't invent", "Do not reorder subtasks once their branches exist", the per-edge test of
  "What `blocked_by` means", the worked example (its docs story is blocked by the code story, so `OVERLAP` and
  `DOCS-AFTER-CODE` agree with it), "Short ids must stay unique" and "Gotchas".

## `feature`

### What changes

- **Section "2. Milestone (Opus)"**: the Opus agent writes the proposal file, following `setup-milestone`, and runs
  `unlit plan check` until it reports no finding. It creates no card. It reports the file's path and the check's
  output (the metrics) instead of a milestone id.
- The session shows the user the tree the file describes and asks before it runs `unlit plan apply`. Only after the
  apply does the session have the milestone id, `unlit tree <id>` and the dry run of `unlit run`.
- "Check the report against the spec": `COVERAGE` now proves that every requirement has a subtask; the session still
  checks the intended dependencies.

### What `unlit plan check` now enforces

The same rules as for `setup-milestone`; `/feature` reaches them through that skill.

### What stays prose

Steps 1 (spec and plan by Fable) and 3 (run and watch), "Parsing the arguments" and "Common mistakes".
