# 03.1.6.1 docs: the engine test map's index and the milestone's findings — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Write `docs/project/engine-test-map/README.md`, the index the maintainer reads to land milestone 1, and correct the per-file map rows and findings that are no longer true.

**Architecture:** Documentation only. A throwaway checker, `/tmp/bc54c9b2/check_test_map.py`, which is never committed, reads the 18 per-file maps, the `am` pin at `/home/mtts/Code/agent-manager-pin` and this tree's `tests/`, and proves C1-C3 (spec section 5), the section 6.1 correction (check `S6`) and R1-R5 (spec section 7). Task 1 corrects five maps. Task 2 writes the README. Each task is red before green on the checker.

**Tech Stack:** Markdown; Python 3 standard library (`ast`, `re`, `pathlib`) for the throwaway checker; the gates are `uv run pytest -q`, `uv run ruff check` and `uv run xarch check --strict`.

**Spec:** `docs/superpowers/specs/03-1-6-1-docs-the-bc54c9b2.md` (also appended verbatim at the end of this plan).

## Global Constraints

- Change no code and no test: nothing under `unlit/`, `tests/`, `pyproject.toml` or the profile. `git diff --stat` against the base shows only `docs/project/engine-test-map/*.md` (and the spec and this plan, which the workflow commits).
- The pin is `/home/mtts/Code/agent-manager-pin` at `74cc2a0`. It is read, never edited, never imported.
- Nothing under `tests/scenario/` is edited.
- Do not edit `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md`. Where what was built differs from it, that is a finding of the README.
- The checker lives outside the worktree (`/tmp/bc54c9b2/`) and is never committed. Run it with `python3 -I` so it imports nothing from the current folder.
- Every count in the README is recounted by the checker after Task 1's corrections, never copied from the spec.
- Gates: `uv run pytest -q`, `uv run ruff check` and `uv run xarch check --strict` must all be green. Never loosen a profile, guard or test to get there. If a gate fails on a markdown-only change, stop and say so in the result note.
- R8: `am` is named only as the source. No text names `unlit`'s own command or variable as `am`.
- Process safety: no `pkill`, `killall` or `kill` by pattern. Stop a stuck command with `timeout` (for example `timeout 600 uv run pytest -q`).

## Review Focus

1. **A count copied rather than recounted.** The README's table must equal the checker's printed table cell for cell, which R4 enforces. `test_results.py`'s five carried tests must be counted once (55 mapped and 0 left in `test_results.md`, and not counted again for `test_reducers.md`). Pinned by Task 2, Step 4, where R4 compares every cell.
2. **A per-file finding dropped while gathering.** `test_prompt.md` has twelve numbered findings plus a closing paragraph, 13 entries in all. R5 compares the number of per-file entries with the number of README links to `<map>.md#findings`, per map. Pinned by Task 2, Step 4.
3. **A pin file named in no table**, such as `tests/legacyhelpers.py`, `tests/store/test_legacy.py` or `tests/eventlines.py`. R3 walks every `.py` file of the pin's `src/agent_manager/` and `tests/` (outside `tests/e2e/`) and expands `{a,b}` brace lists. Pinned by Task 2, Step 4, and by the negative check in Task 2, Step 5.
4. **A `G::` short name in a corrected `test_results.md` row.** `test_results.md`'s legend has no `G`. The corrected rows use the full path `tests/modules/workflow/application/logic/test_gates.py::…`, which C2 resolves and `S6` requires. Pinned by Task 1, Step 4.
5. **Card 03.1.2.1's work stated as fact.** The README must say only that card `41de951f` owns `tests/test_fake_board.py` and that its map is not in this tree. A reviewer reads milestone-wide finding 2 and the first row of the test-files table for any claim beyond that. This is not machine-checked.

---

## File structure

| File | Change | Responsibility |
|---|---|---|
| `/tmp/bc54c9b2/check_test_map.py` | create, never committed | the C1-C3, S6, R1-R5 check, plus the count table the README copies |
| `/tmp/bc54c9b2/apply_corrections.py` | create, never committed | the exact-text edits of Task 1, each asserted to match once |
| `docs/project/engine-test-map/test_results.md` | modify | five `left` rows become `reshaped` (spec 6.1); Findings 1 and 2 updated (spec 6.3) |
| `docs/project/engine-test-map/test_reducers.md` | modify | Finding 4 no longer says `test_results.md` is not edited (spec 6.3) |
| `docs/project/engine-test-map/test_phases.md` | modify | Findings 1 and 2: the loader and `INPUT_NAMES` now exist (spec 6.3) |
| `docs/project/engine-test-map/test_prompt.md` | modify | Finding 4: `task_stem` now exists in this tree (spec 6.3) |
| `docs/project/engine-test-map/README.md` | create | the index: what the map is, the files mapped, the findings, what is not yet brought over |

At the base, C1, C2 and C3 are clean for all 18 maps (the planner ran the checker). So spec 6.2 needs no row change, and the corrections are exactly the ones listed above. The planner also applied Task 1's edits and Task 2's README to a sandbox copy of the folder, and the checker printed `ALL OK 0`.

---

### Task 1: The checker, and the corrections to the per-file maps

**Files:**
- Create (outside the worktree, never committed): `/tmp/bc54c9b2/check_test_map.py`, `/tmp/bc54c9b2/apply_corrections.py`
- Modify: `docs/project/engine-test-map/test_results.md` (Findings 1 and 2, lines 7-17; the five rows at lines 86-90)
- Modify: `docs/project/engine-test-map/test_reducers.md` (Finding 4, lines 19-21)
- Modify: `docs/project/engine-test-map/test_phases.md` (Finding 1, line 10; Finding 2, line 16)
- Modify: `docs/project/engine-test-map/test_prompt.md` (Finding 4, line 20)

**Interfaces:**
- Consumes: nothing.
- Produces: `python3 -I /tmp/bc54c9b2/check_test_map.py <worktree> <pin> [--maps-only]`. It prints `C1|C2|C3 <map>: ok|<names>`, `S6: ok|<list>`, a markdown count table (`| Map | am test file | Card | Tests | Mapped | Left | Added |`, one row per map in spec section 3 order, then `total`), then `R1:`…`R5:` lines unless `--maps-only` is given, and finally `ALL OK 0` or `FAIL <n>`. It exits 0 only on `ALL OK`. Task 2 copies the count table into the README.

- [ ] **Step 1: Write the checker**

Create `/tmp/bc54c9b2/check_test_map.py` with exactly this content (`mkdir -p /tmp/bc54c9b2` first):

```python
"""Throwaway check of docs/project/engine-test-map (card bc54c9b2). Never committed.

Usage: python3 -I /tmp/bc54c9b2/check_test_map.py <worktree> <pin> [--maps-only]
Prints one line per check, `ok` or the failing names, then the count table.
--maps-only skips the README checks (R1-R5); without it an absent README fails.
"""

import ast
import re
import sys
from pathlib import Path

WORKTREE = Path(sys.argv[1])
PIN = Path(sys.argv[2])
MAPS_ONLY = "--maps-only" in sys.argv[3:]
CARRIED = [
    "test_a_dumped_clean_review_passes_the_real_review_gate",
    "test_a_dump_without_by_alias_is_judged_by_the_real_review_gate_too",
    "test_a_dumped_review_with_no_commits_blocks_on_implement",
    "test_a_dumped_explore_result_passes_the_real_exploration_output_gate",
    "test_the_models_leave_an_empty_summary_for_the_gate_to_judge",
]
GATES = "tests/modules/workflow/application/logic/test_gates.py"
MAPS = WORKTREE / "docs/project/engine-test-map"
VERDICTS = {"moved", "reshaped", "carried", "left", "added"}
ORDER = [
    "test_errors", "test_stop", "test_limits", "test_models", "test_census", "test_dag",
    "test_phases", "test_declared", "test_integrate", "test_task", "test_results",
    "test_reducers", "test_loader", "test_critic_briefs", "test_document_briefs",
    "test_one_shot_briefs", "test_reviewer_brief", "test_prompt",
]
TABLES = ("## Tests", "## Added", "## Carried from test_results.py")


def pin_tests(path: Path) -> list[str]:
    """Top-level and class-level test functions, by the AST (never text inside a string)."""
    tree = ast.parse(path.read_text())
    names = []
    for node in tree.body:
        bodies = [node] if not isinstance(node, ast.ClassDef) else node.body
        for item in bodies:
            if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)) and item.name.startswith("test_"):
                names.append(item.name)
    return names


def sections(text: str) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    current = None
    for line in text.splitlines():
        if line.startswith("## "):
            current = line.strip()
            out[current] = []
        elif current is not None:
            out[current].append(line)
    return out


def rows(lines: list[str]) -> list[list[str]]:
    table = []
    for line in lines:
        if not line.startswith("|") or set(line) <= set("|-: "):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if cells[0] in ("`am` test", "verdict", "`unlit` test"):
            continue
        table.append(cells)
    return table


def legend(text: str) -> dict[str, str]:
    return dict(re.findall(r"`([A-Z])`(?:\s+is)?\s+`(tests/[^`]+\.py)`", text))


def defined(path: Path) -> set[str]:
    tree = ast.parse(path.read_text())
    return {n.name for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}


def unlit_refs(cell: str, letters: dict[str, str]) -> list[tuple[str, str]]:
    refs = []
    last_path = None
    for token in re.findall(r"`([^`]+)`", cell):
        token = re.sub(r"\[.*\]$", "", token)
        if "::" not in token:
            continue
        head, func = token.split("::", 1)
        if head in letters:
            path = letters[head]
        elif head.startswith("tests/"):
            path = head
        elif head == "" and last_path:
            path = last_path
        else:
            refs.append((f"<unresolved {head}>", func))
            continue
        last_path = path
        refs.append((path, func))
    return refs


def main() -> int:
    failures = 0
    counts = []
    found = sorted(p.stem for p in MAPS.glob("test_*.md"))
    if found != sorted(ORDER):
        print("R2 maps in folder:", sorted(set(found) ^ set(ORDER)))
        failures += 1
    carried_from_results: set[str] = set()
    for stem in ORDER:
        text = (MAPS / f"{stem}.md").read_text()
        src = re.search(r"tests/[\w/]+\.py", text.split("\n## ")[0]).group(0)
        card = re.search(r"Card\s+`([0-9a-f]{8})`", text).group(1)
        letters = legend(text)
        secs = sections(text)
        bad_verdicts, missing_funcs = [], []
        names: list[str] = []
        left = added = 0
        for heading in TABLES:
            for cells in rows(secs.get(heading, [])):
                if heading == "## Added":
                    verdict, unlit = cells[0], cells[1]
                else:
                    verdict, unlit = cells[1], cells[2]
                if verdict not in VERDICTS:
                    bad_verdicts.append(verdict)
                for path, func in unlit_refs(unlit, letters):
                    file = WORKTREE / path
                    if not file.is_file() or func not in defined(file):
                        missing_funcs.append(f"{path}::{func}")
                if verdict == "added":
                    added += 1
                    continue
                name = re.sub(r"\[\d+\]$", "", cells[0].strip("`").split(":")[0])
                if heading == "## Carried from test_results.py":
                    carried_from_results.add(name)
                    continue
                names.append(name)
                if verdict == "left":
                    left += 1
        pins = pin_tests(PIN / src)
        dupes = sorted({n for n in names if names.count(n) > 1})
        missing = sorted(set(pins) - set(names))
        extra = sorted(set(names) - set(pins))
        c1 = "ok" if not (dupes or missing or extra) else f"missing={missing} extra={extra} dupes={dupes}"
        c2 = "ok" if not missing_funcs else f"{missing_funcs}"
        c3 = "ok" if not bad_verdicts else f"{bad_verdicts}"
        for label, result in (("C1", c1), ("C2", c2), ("C3", c3)):
            print(f"{label} {stem}: {result}")
            failures += result != "ok"
        mapped = len(names) - left
        r4 = mapped + left == len(pins)
        if not r4:
            print(f"R4 {stem}: {mapped} + {left} != {len(pins)}")
            failures += 1
        counts.append((stem, src, card, len(pins), mapped, left, added))
    failures += check_corrections(carried_from_results)
    print()
    print("| Map | am test file | Card | Tests | Mapped | Left | Added |")
    for c in counts:
        print("| {} | {} | {} | {} | {} | {} | {} |".format(*c))
    print("| total | | | {} | {} | {} | {} |".format(*(sum(c[i] for c in counts) for i in range(3, 7))))
    readme = MAPS / "README.md"
    if MAPS_ONLY:
        print("README: skipped (--maps-only)")
    elif readme.exists():
        failures += check_readme(readme.read_text(), counts)
    else:
        print("README: absent")
        failures += 1
    print("FAIL" if failures else "ALL OK", failures)
    return 1 if failures else 0


def check_corrections(carried_from_results: set[str]) -> int:
    """S6: section 6.1 of the spec, test_results.md's five rows and the findings that said they were open."""
    bad = []
    if carried_from_results != set(CARRIED):
        bad.append(f"test_reducers carried section names {sorted(carried_from_results)}")
    results = (MAPS / "test_results.md").read_text()
    for name in CARRIED:
        row = next((l for l in results.splitlines() if l.startswith(f"| `{name}:")), None)
        cells = [c.strip() for c in row.strip().strip("|").split("|")] if row else None
        if not cells or cells[1] != "reshaped" or not cells[2].startswith(f"`{GATES}::") or "`c386b8bf`" not in cells[3]:
            bad.append(name)
    findings = "\n".join(sections(results).get("## Findings", []))
    if "Until 03.1.4.3" in findings or "closed by 03.1.4.3" not in findings.lower():
        bad.append("test_results.md Finding 1 still open")
    reducers = "\n".join(sections((MAPS / "test_reducers.md").read_text()).get("## Findings", []))
    if "are not edited" in reducers:
        bad.append("test_reducers.md Finding 4 still says test_results.md is not edited")
    print("S6:", "ok" if not bad else bad)
    return len(bad)


def check_readme(text: str, counts) -> int:
    failures = 0
    heads = [l for l in text.splitlines() if l.startswith("## ") or l.startswith("### ")]
    want = ["## Milestone 1: the files mapped", "## Findings", "### Milestone-wide findings", "## Not yet brought over"]
    got = [h for h in heads if h in want]
    r1 = got == want
    print("R1:", "ok" if r1 else f"headings {heads}")
    failures += not r1
    secs = sections(text)
    table = rows(secs.get("## Milestone 1: the files mapped", []))
    by_map = {}
    for cells in table:
        m = re.match(r"\[(test_\w+)\.md\]\((test_\w+)\.md\)", cells[0])
        if m:
            by_map[m.group(1)] = cells
    r2 = sorted(by_map) == sorted(c[0] for c in counts) and all(
        (MAPS / f"{k}.md").exists() for k in by_map)
    print("R2:", "ok" if r2 else f"rows {sorted(by_map)}")
    failures += not r2
    r4_bad = []
    for stem, src, card, tests, mapped, left, added in counts:
        cells = by_map.get(stem)
        want_cells = [f"`{src}`", f"`{card}`", str(tests), str(mapped), str(left), str(added)]
        if cells is None or cells[1:7] != want_cells:
            r4_bad.append((stem, cells[1:7] if cells else None, want_cells))
    print("R4:", "ok" if not r4_bad else r4_bad)
    failures += bool(r4_bad)
    pin_files = sorted(
        str(p.relative_to(PIN / "src/agent_manager")) for p in (PIN / "src/agent_manager").rglob("*.py")
        if not (p.name == "__init__.py" and p.parent != PIN / "src/agent_manager")  # docstring-only markers
    ) + sorted(
        str(p.relative_to(PIN)) for p in (PIN / "tests").rglob("*.py") if "tests/e2e/" not in str(p.relative_to(PIN)) + "/"
    )
    expanded = expand_braces(text)
    r3_missing = [f for f in pin_files if not mentioned(f, expanded)]
    print("R3:", "ok" if not r3_missing else r3_missing)
    failures += bool(r3_missing)
    findings_text = "\n".join(secs.get("## Findings", []))
    r5_bad = []
    for stem, *_ in counts:
        per_file = per_file_findings((MAPS / f"{stem}.md").read_text())
        links = len(re.findall(rf"\]\({stem}\.md#findings\)", findings_text))
        if links != per_file:
            r5_bad.append((stem, per_file, links))
    print("R5:", "ok" if not r5_bad else f"(map, per-file entries, README links) {r5_bad}")
    failures += bool(r5_bad)
    return failures


def expand_braces(text: str) -> str:
    def one(m):
        pre, alts, post = m.group(1), m.group(2).split(","), m.group(3)
        return " ".join(pre + a + post for a in alts)
    return re.sub(r"([\w/]*)\{([\w,]+)\}([\w.]*)", one, text)


def mentioned(rel: str, text: str) -> bool:
    if rel.startswith("tests/"):
        return rel in text
    return re.search(rf"(?<![\w/]){re.escape(rel)}", text) is not None


def per_file_findings(text: str) -> int:
    body = sections(text).get("## Findings", [])
    joined = "\n".join(body).strip()
    if joined.startswith("None"):
        return 0
    entries = sum(1 for l in body if re.match(r"(\d+\.|-) ", l))
    trailing = 0
    seen_list = False
    for l in body:
        if re.match(r"(\d+\.|-) ", l):
            seen_list = True
        elif seen_list and l and not l.startswith(" "):
            trailing = 1
    return entries + trailing


if __name__ == "__main__":
    sys.exit(main())
```

- [ ] **Step 2: Run it to see S6 fail on the base**

Run from the worktree root:

```bash
python3 -I /tmp/bc54c9b2/check_test_map.py "$PWD" /home/mtts/Code/agent-manager-pin --maps-only | grep -v ': ok$'
```

Expected: every `C1`/`C2`/`C3` line is `ok`, so the `grep` hides all 54 of them. Then:

```
S6: ['test_a_dumped_clean_review_passes_the_real_review_gate', 'test_a_dump_without_by_alias_is_judged_by_the_real_review_gate_too', 'test_a_dumped_review_with_no_commits_blocks_on_implement', 'test_a_dumped_explore_result_passes_the_real_exploration_output_gate', 'test_the_models_leave_an_empty_summary_for_the_gate_to_judge', 'test_results.md Finding 1 still open', 'test_reducers.md Finding 4 still says test_results.md is not edited']
```

The count table shows `| test_results | tests/test_results.py | c21cfc5c | 55 | 50 | 5 | 4 |`, and the last line is `FAIL 7`. If any C1, C2 or C3 line is not `ok`, the base has changed since planning. Fix that row by spec 6.2 (read the pin and `tests/`, name the existing test that proves the row, or mark it `left` with a finding), and record the change in the commit message.

- [ ] **Step 3: Apply the corrections**

Create `/tmp/bc54c9b2/apply_corrections.py` with exactly this content. Each `old` text must occur exactly once, and the script asserts it does:

```python
import sys
from pathlib import Path
M = Path(sys.argv[1]) / "docs/project/engine-test-map"
G = "tests/modules/workflow/application/logic/test_gates.py"
NOTE = "carried by 03.1.4.3 (`c386b8bf`)"
edits = {
"test_results.md": [
("""| `test_a_dumped_clean_review_passes_the_real_review_gate:599` | left | — | needs the gates of `steps/reducers`, brought by 03.1.4.3 (`c386b8bf`); its model half is `R::test_a_review_dumped_by_alias_names_the_two_counts_in_camel_case` (Finding 1) |""",
 f"""| `test_a_dumped_clean_review_passes_the_real_review_gate:599` | reshaped | `{G}::test_a_dumped_review_result_is_judged_by_the_review_gate[a clean review dumped by alias passes]` | {NOTE} |"""),
("""| `test_a_dump_without_by_alias_is_judged_by_the_real_review_gate_too:605` | left | — | needs the gates of `steps/reducers`, brought by 03.1.4.3 (`c386b8bf`); its model half is `R::test_a_plain_dump_names_every_field_in_snake_case` (Finding 1) |""",
 f"""| `test_a_dump_without_by_alias_is_judged_by_the_real_review_gate_too:605` | reshaped | `{G}::test_a_dumped_review_result_is_judged_by_the_review_gate[a clean review dumped plain passes]` | {NOTE} |"""),
("""| `test_a_dumped_review_with_no_commits_blocks_on_implement:615` | left | — | needs the gates of `steps/reducers`, brought by 03.1.4.3 (`c386b8bf`); its model half is `R::test_a_review_dumped_by_alias_names_the_two_counts_in_camel_case` (Finding 1) |""",
 f"""| `test_a_dumped_review_with_no_commits_blocks_on_implement:615` | reshaped | `{G}::test_a_dumped_review_result_is_judged_by_the_review_gate[a dumped review with no commits stops at implement]` | {NOTE} |"""),
("""| `test_a_dumped_explore_result_passes_the_real_exploration_output_gate:632` | left | — | needs the gates of `steps/reducers`, brought by 03.1.4.3 (`c386b8bf`); its model half is `R::test_an_explore_result_dumped_by_alias_names_full_suite_in_camel_case` (Finding 1) |""",
 f"""| `test_a_dumped_explore_result_passes_the_real_exploration_output_gate:632` | reshaped | `{G}::test_a_dumped_explore_result_is_judged_by_the_exploration_output_gate[a real explore result dumped by alias passes]` | {NOTE} |"""),
("""| `test_the_models_leave_an_empty_summary_for_the_gate_to_judge:645` | left | — | needs the gates of `steps/reducers`, brought by 03.1.4.3 (`c386b8bf`); its model half is `R::test_a_valid_payload_is_accepted_as_given[an empty summary is left for the gate to judge]` (Finding 1) |""",
 f"""| `test_the_models_leave_an_empty_summary_for_the_gate_to_judge:645` | reshaped | `{G}::test_a_dumped_explore_result_is_judged_by_the_exploration_output_gate[an empty summary the model allowed is stopped by the gate]` | {NOTE} |"""),
("""1. Until 03.1.4.3 (`c386b8bf`) lands, no `unlit` test proves that a `ReviewResult` dump (by alias or plain) passes or
   blocks the real `review_gate`, or that an `ExploreResult` dump passes `exploration_output_gate` and an empty summary
   is stopped by it. The dumped keys themselves are proved
   (`tests/modules/workflow/domain/test_results.py::test_a_plain_dump_names_every_field_in_snake_case`,
   `::test_a_review_dumped_by_alias_names_the_two_counts_in_camel_case`,
   `::test_an_explore_result_dumped_by_alias_names_full_suite_in_camel_case`). 03.1.4.3 should carry the five tests
   left below against these models.""",
"""1. Closed by 03.1.4.3 (`c386b8bf`). That a `ReviewResult` dump (by alias or plain) passes or blocks the real
   `review_gate`, and that an `ExploreResult` dump passes `exploration_output_gate` while an empty summary is stopped by
   it, is proved by
   `tests/modules/workflow/application/logic/test_gates.py::test_a_dumped_review_result_is_judged_by_the_review_gate`
   and `::test_a_dumped_explore_result_is_judged_by_the_exploration_output_gate`, the five rows below that this map
   once left (`test_reducers.md`, `## Carried from test_results.py`). The dumped keys themselves are proved
   (`tests/modules/workflow/domain/test_results.py::test_a_plain_dump_names_every_field_in_snake_case`,
   `::test_a_review_dumped_by_alias_names_the_two_counts_in_camel_case`,
   `::test_an_explore_result_dumped_by_alias_names_full_suite_in_camel_case`)."""),
("""   The schema is embedded in an agent's prompt by the prompt code that story S5 (`849b7224`) brings. The field names,""",
 """   The schema is embedded in an agent's prompt by `compose_brief`
   (`unlit/modules/workflow/application/logic/brief.py`, card `d461183c`; `test_prompt.md` row 63). The field names,"""),
],
"test_reducers.md": [
("""   `docs/project/engine-test-map/test_results.md`, its Finding 1 and its five `left` rows are not edited (another
   card's file); this map is where they now point.""",
 """   `docs/project/engine-test-map/test_results.md`'s five rows name the same tests and its Finding 1 is closed (card
   `bc54c9b2`); the five count once, as tests of `test_results.py`."""),
],
"test_phases.md": [
("""   the loader that story S5 (`849b7224`) brings over, no `unlit` test proves""",
 """   the loader that story S5 (`849b7224`) brought over (`PackagedRoleFiles`, `test_loader.md`), no `unlit` test proves"""),
("""   `plan_hash`, `merge_tip`, `conflict_files`, `feedback`), and it arrives with S5. Until a caller passes it, no""",
 """   `plan_hash`, `merge_tip`, `conflict_files`, `feedback`), and it is now `INPUT_NAMES` in
   `unlit/modules/workflow/application/logic/prompt.py` (card `d461183c`). Until a caller passes it, no"""),
],
"test_prompt.md": [
("""   (`am:dag.py`); that function lives with `runs` and is not on `main`. The milestone that brings the caller proves it.""",
 """   (`am:dag.py`); that function is `task_stem` in `unlit/modules/runs/application/logic/task_branch.py` (card
   `1608463b`), and no caller passes it yet. The milestone that brings the caller proves it."""),
],
}
for name, pairs in edits.items():
    path = M / name
    text = path.read_text()
    for old, new in pairs:
        assert text.count(old) == 1, (name, old[:80])
        text = text.replace(old, new)
    path.write_text(text)
print("applied")
```

Run from the worktree root:

```bash
python3 -I /tmp/bc54c9b2/apply_corrections.py "$PWD"
```

Expected: `applied`. If an `AssertionError` names a map, its text differs from what was planned. Open the map, make the same change by hand with the Edit tool, and keep the wording of the `new` text.

What changes, and why (this goes in the commit message):

- `test_results.md`, the five rows `test_a_dumped_clean_review_passes_the_real_review_gate`, `test_a_dump_without_by_alias_is_judged_by_the_real_review_gate_too`, `test_a_dumped_review_with_no_commits_blocks_on_implement`, `test_a_dumped_explore_result_passes_the_real_exploration_output_gate` and `test_the_models_leave_an_empty_summary_for_the_gate_to_judge`: `left` becomes `reshaped`. Each `unlit test` cell names the same `test_gates.py` test and case as `test_reducers.md`'s `## Carried from test_results.py`, with the full path, because this map's legend has no `G`. The note says it was carried by 03.1.4.3. The `:<line>` suffixes and every other row stay as they are.
- `test_results.md` Finding 1 now says it was closed by 03.1.4.3 and where. Finding 2 now says the schema is embedded by `compose_brief` (card `d461183c`), not by code that S5 will bring.
- `test_reducers.md` Finding 4 now says `test_results.md` points at the carried rows, not that it is left unedited.
- `test_phases.md` Finding 1 now says the loader was brought over (`PackagedRoleFiles`), and Finding 2 says the real set is now `INPUT_NAMES`. Each still says that no caller passes it.
- `test_prompt.md` Finding 4 now says `task_stem` exists in `unlit/modules/runs/application/logic/task_branch.py` (card `1608463b`), not that it is "not on `main`".

- [ ] **Step 4: Run the checker to see the maps pass**

```bash
python3 -I /tmp/bc54c9b2/check_test_map.py "$PWD" /home/mtts/Code/agent-manager-pin --maps-only | grep -v ': ok$'
```

Expected (C1-C3 and S6 are all `ok`, so the `grep` hides them):

```
| Map | am test file | Card | Tests | Mapped | Left | Added |
| test_errors | tests/test_errors.py | 2ce44800 | 3 | 1 | 2 | 6 |
| test_stop | tests/runtime/test_stop.py | 2ce44800 | 9 | 9 | 0 | 2 |
| test_limits | tests/harness/test_limits.py | 2ce44800 | 3 | 1 | 2 | 1 |
| test_models | tests/test_models.py | bf3ca092 | 87 | 85 | 2 | 3 |
| test_census | tests/test_census.py | 18f9fc75 | 77 | 74 | 3 | 4 |
| test_dag | tests/test_dag.py | 1608463b | 101 | 101 | 0 | 8 |
| test_phases | tests/workflow/test_phases.py | a7d41c09 | 21 | 20 | 1 | 3 |
| test_declared | tests/workflow/test_declared.py | a7d41c09 | 10 | 0 | 10 | 0 |
| test_integrate | tests/workflow/test_integrate.py | a7d41c09 | 10 | 0 | 10 | 0 |
| test_task | tests/workflow/test_task.py | a7d41c09 | 30 | 0 | 30 | 0 |
| test_results | tests/test_results.py | c21cfc5c | 55 | 55 | 0 | 4 |
| test_reducers | tests/steps/test_reducers.py | c386b8bf | 100 | 98 | 2 | 9 |
| test_loader | tests/roles/test_loader.py | 364e862b | 37 | 37 | 0 | 0 |
| test_critic_briefs | tests/roles/test_critic_briefs.py | 999747c8 | 6 | 6 | 0 | 0 |
| test_document_briefs | tests/roles/test_document_briefs.py | 999747c8 | 4 | 4 | 0 | 0 |
| test_one_shot_briefs | tests/roles/test_one_shot_briefs.py | 999747c8 | 6 | 6 | 0 | 0 |
| test_reviewer_brief | tests/roles/test_reviewer_brief.py | 999747c8 | 6 | 6 | 0 | 0 |
| test_prompt | tests/test_prompt.py | d461183c | 87 | 82 | 5 | 0 |
| total | | | 652 | 585 | 67 | 40 |
README: skipped (--maps-only)
ALL OK 0
```

Also run `git diff --stat`. Expected: exactly the four maps `test_results.md`, `test_reducers.md`, `test_phases.md` and `test_prompt.md` under `docs/project/engine-test-map/`.

- [ ] **Step 5: Commit**

```bash
git add docs/project/engine-test-map/test_results.md docs/project/engine-test-map/test_reducers.md docs/project/engine-test-map/test_phases.md docs/project/engine-test-map/test_prompt.md
git commit -F - <<'MSG'
docs: correct the engine test map's rows and findings that are no longer true

test_results.md: the five rows left for 03.1.4.3 (test_a_dumped_clean_review_passes_the_real_review_gate,
test_a_dump_without_by_alias_is_judged_by_the_real_review_gate_too,
test_a_dumped_review_with_no_commits_blocks_on_implement,
test_a_dumped_explore_result_passes_the_real_exploration_output_gate,
test_the_models_leave_an_empty_summary_for_the_gate_to_judge) are reshaped: each names the test_gates.py
test that test_reducers.md's "Carried from test_results.py" gives it, with the full path. Finding 1 is
closed by c386b8bf; Finding 2 says compose_brief (d461183c) now embeds the schema.
test_reducers.md: Finding 4 no longer says test_results.md is left unedited.
test_phases.md: Findings 1 and 2 name the loader and INPUT_NAMES, which now exist; no caller passes them yet.
test_prompt.md: Finding 4 names task_stem, which now exists in runs (1608463b); no caller passes it yet.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
MSG
```

---

### Task 2: The README

**Files:**
- Create: `docs/project/engine-test-map/README.md`

**Interfaces:**
- Consumes: the checker from Task 1 and its count table (Task 1, Step 4).
- Produces: `docs/project/engine-test-map/README.md`, with the headings `## Milestone 1: the files mapped`, `## Findings`, `### Milestone-wide findings` and `## Not yet brought over`, in that order. Later milestones add a section to it.

- [ ] **Step 1: Run the checker to see the README checks fail**

```bash
python3 -I /tmp/bc54c9b2/check_test_map.py "$PWD" /home/mtts/Code/agent-manager-pin | tail -2
```

Expected:

```
README: absent
FAIL 1
```

- [ ] **Step 2: Write the README**

Create `docs/project/engine-test-map/README.md` with exactly this content. The count table is the checker's table from Task 1, Step 4. If your run printed different numbers, use yours, change the `Total` row to match, and check the prose under the table still holds.

````markdown
# The engine test map

This folder lists every `am` test of the code a milestone brings over, each against the `unlit` test or table row
that proves the same thing, or as `left` with the reason. A behaviour that no `unlit` test proves is a finding, not a
footnote. The maintainer reads the map to land each milestone.

- **Source.** `am` at commit `74cc2a0`.
- **Layout.** There is one file per `am` test file, named after it (`tests/test_census.py` is `test_census.md`). Each
  file has a `Source:` line (the `am` path and the card), `## Findings`, `## Where each class went` (or `name`),
  `## Tests` (columns `am test | verdict | unlit test | note`), and sometimes `## Added` or, in `test_reducers.md`,
  `## Carried from test_results.py`.
- **Verdicts.**
  - `moved`: the `unlit` test proves the same thing in the same shape, renamed at most.
  - `reshaped`: the same thing is proved in another shape, for example as a row of a table test or as two tests.
  - `carried`: the test comes over as it is, with its name and assertions kept.
  - `left`: nothing in this milestone proves it. The note gives the reason and, if it has one, the milestone that
    brings it.
  - `added`: an `unlit` test with no `am` test behind it.
- **Growth.** Milestone 1 wrote the rows below. Each of milestones 2 to 5 adds one file for each `am` test file it
  brings over, plus its own section like the next one.

## Milestone 1: the files mapped

`Tests` counts the test functions in the `am` file, not lines, so a `def test_` inside a string is not counted.
`Mapped` counts the rows whose verdict is not `left`. A `left` row that still names an `unlit` test proves the test
only in part, so it counts as `Left`. Each `am` test counts once, even when its row names several `unlit` tests. The
five rows of `test_reducers.md`'s `## Carried from test_results.py` count once, as tests of `test_results.py`.
`Added` counts the rows with the verdict `added`.

| Map | `am` test file | Card | Tests | Mapped | Left | Added |
|---|---|---|---|---|---|---|
| [test_errors.md](test_errors.md) | `tests/test_errors.py` | `2ce44800` | 3 | 1 | 2 | 6 |
| [test_stop.md](test_stop.md) | `tests/runtime/test_stop.py` | `2ce44800` | 9 | 9 | 0 | 2 |
| [test_limits.md](test_limits.md) | `tests/harness/test_limits.py` | `2ce44800` | 3 | 1 | 2 | 1 |
| [test_models.md](test_models.md) | `tests/test_models.py` | `bf3ca092` | 87 | 85 | 2 | 3 |
| [test_census.md](test_census.md) | `tests/test_census.py` | `18f9fc75` | 77 | 74 | 3 | 4 |
| [test_dag.md](test_dag.md) | `tests/test_dag.py` | `1608463b` | 101 | 101 | 0 | 8 |
| [test_phases.md](test_phases.md) | `tests/workflow/test_phases.py` | `a7d41c09` | 21 | 20 | 1 | 3 |
| [test_declared.md](test_declared.md) | `tests/workflow/test_declared.py` | `a7d41c09` | 10 | 0 | 10 | 0 |
| [test_integrate.md](test_integrate.md) | `tests/workflow/test_integrate.py` | `a7d41c09` | 10 | 0 | 10 | 0 |
| [test_task.md](test_task.md) | `tests/workflow/test_task.py` | `a7d41c09` | 30 | 0 | 30 | 0 |
| [test_results.md](test_results.md) | `tests/test_results.py` | `c21cfc5c` | 55 | 55 | 0 | 4 |
| [test_reducers.md](test_reducers.md) | `tests/steps/test_reducers.py` | `c386b8bf` | 100 | 98 | 2 | 9 |
| [test_loader.md](test_loader.md) | `tests/roles/test_loader.py` | `364e862b` | 37 | 37 | 0 | 0 |
| [test_critic_briefs.md](test_critic_briefs.md) | `tests/roles/test_critic_briefs.py` | `999747c8` | 6 | 6 | 0 | 0 |
| [test_document_briefs.md](test_document_briefs.md) | `tests/roles/test_document_briefs.py` | `999747c8` | 4 | 4 | 0 | 0 |
| [test_one_shot_briefs.md](test_one_shot_briefs.md) | `tests/roles/test_one_shot_briefs.py` | `999747c8` | 6 | 6 | 0 | 0 |
| [test_reviewer_brief.md](test_reviewer_brief.md) | `tests/roles/test_reviewer_brief.py` | `999747c8` | 6 | 6 | 0 | 0 |
| [test_prompt.md](test_prompt.md) | `tests/test_prompt.py` | `d461183c` | 87 | 82 | 5 | 0 |
| **Total** | | | 652 | 585 | 67 | 40 |

`test_declared.md`, `test_integrate.md` and `test_task.md` are `left` as a whole, for milestone 4. The code they test,
`workflow/task.py` and `workflow/integrate.py`, comes over with the steps and the runtime.

The brief maps (`test_critic_briefs.md`, `test_document_briefs.md`, `test_one_shot_briefs.md` and
`test_reviewer_brief.md`) prove text that the role files carry.

`test_loader.md` and `test_prompt.md` list their new tests as prose, with no `added` verdict, so the `Added` column
does not count them.

## Findings

Each entry gives the finding in short, then the milestone that should close it, then a link to the full text. "None,
by design" means the finding records a choice and leaves nothing to close.

**test_census.md**

1. `MilestoneNotFoundError`, `CensusOrderError`, `StoryNotFoundError` and `StoryBlockedError` reaching a command's
   `ok: false` envelope through `cli.HANDLED` is not proved. `unlit` proves only that each is a `ValueError`.
   Milestone 5. [test_census.md, Finding 1](test_census.md#findings)

**test_dag.md**

2. `DependencyCycleError` reaching a command's `ok: false` envelope is not proved. `am` did not prove it either.
   Milestone 5. [test_dag.md, Finding 1](test_dag.md#findings)

**test_models.md**

3. A new `RunConfig` no longer picks up the CLI's `--max-limit-wait` by itself, because the context variable did not
   come over. A config built without a value records `0.0`, and no test proves that the CLI default reaches a new run.
   Milestone 5. [test_models.md, Finding 1](test_models.md#findings)

**test_limits.md**

4. `read_tail` has no `unlit` test. Milestone 3. [test_limits.md, Finding 1](test_limits.md#findings)

**test_phases.md**

5. `Workflow.validate()` takes `role_errors` from its caller and no longer loads roles. No test proves that a real
   missing or broken bundle is refused, or that a `role_root` is honoured. Milestone 4.
   [test_phases.md, Finding 1](test_phases.md#findings)
6. `Workflow.validate()` takes `input_names` from its caller. `INPUT_NAMES` now exists, but no caller passes it yet,
   so no test proves that the real resolver table is the one checked. Milestone 4.
   [test_phases.md, Finding 2](test_phases.md#findings)

**test_results.md**

7. Closed by 03.1.4.3 (`c386b8bf`). The five tests showing that dumped results pass or fail the real gates are carried;
   see [test_reducers.md, `## Carried from test_results.py`](test_reducers.md#carried-from-test_resultspy).
   [test_results.md, Finding 1](test_results.md#findings)
8. The class docstrings were rewritten to state the contract, so each model's JSON Schema `description` differs from
   `am`'s, and no test pins the class descriptions. None, by design.
   [test_results.md, Finding 2](test_results.md#findings)
9. `resolve_result_model` lives in `application/logic/` with a type parameter, because `domain/` holds classes only.
   None, by design. [test_results.md, Finding 3](test_results.md#findings)

**test_reducers.md**

10. The placeholder words cannot be reached at the shipped floor of 60. Deleting the placeholder half of the check
    would fail no `unlit` test. None, by design (`unlit` does not rewrite a module's constants in a test).
    [test_reducers.md, Finding 1](test_reducers.md#findings)
11. An infinite count renders as `inf`, not `Infinity`. It is carried as it is and pinned. None, by design.
    [test_reducers.md, Finding 2](test_reducers.md#findings)
12. `review_blockers_gate` renders non-string blockers with Python `str`. It is carried as it is and pinned. None, by
    design. [test_reducers.md, Finding 3](test_reducers.md#findings)
13. The five tests that `test_results.md` left are carried here, and `test_results.md` now points to them. None,
    because this records a carry. [test_reducers.md, Finding 4](test_reducers.md#findings)
14. `review_blockers_gate` raises `TypeError` on a truthy `unresolved_blockers` with no iteration. It is carried as it
    is and pinned. None, by design. [test_reducers.md, Finding 5](test_reducers.md#findings)

**test_loader.md**

15. The role files are 27 data files, not 29, and they were copied byte for byte. None, by design (see milestone-wide
    finding 1). [test_loader.md, Finding 1](test_loader.md#findings)
16. The entry points are renamed to methods of `PackagedRoleFiles`. None, by design.
    [test_loader.md, Finding 2](test_loader.md#findings)
17. `RoleFiles` has no use case yet, so its port test proves the fake and not the adapter. The map names no milestone:
    whichever milestone first gives `RoleFiles` a use case closes it.
    [test_loader.md, Finding 3](test_loader.md#findings)
18. Packaging and byte identity are proved by a command (`uv build --wheel`, `diff -r`), not by a test. None, by
    design. [test_loader.md, Finding 4](test_loader.md#findings)
19. The loader's callers in `am` are not rows of this map. `prompt.py` and the brief tests came over with `d461183c`
    and `999747c8`. `dispatch.py` and `workflow/phases.py`'s loading belong to milestone 4, and `harness/claude.py`
    belongs to milestone 3. [test_loader.md, Finding 5](test_loader.md#findings)
20. A missing file's `RoleBundleError` has no `__cause__`. None, by design.
    [test_loader.md, Finding 6](test_loader.md#findings)

**test_critic_briefs.md**

21. No needle names a tool, and the bundles are unchanged. None, by design.
    [test_critic_briefs.md, Finding 1](test_critic_briefs.md#findings)
22. `VALIDATED_MARKER` is a literal in the test until `plan_check` comes over. Then the test should import it.
    Milestone 4. [test_critic_briefs.md, Finding 2](test_critic_briefs.md#findings)
23. The critics are told to fold fixes into the file, but their policy grants no `Edit` or `Write`. This is an open
    point that is pinned, not resolved. The map names no milestone.
    [test_critic_briefs.md, Finding 3](test_critic_briefs.md#findings)
24. The policy test overlaps the loader's model test and is carried. None, by design.
    [test_critic_briefs.md, Finding 4](test_critic_briefs.md#findings)

**test_document_briefs.md**

25. No needle names a tool, and the bundles are unchanged. None, by design.
    [test_document_briefs.md, Finding 1](test_document_briefs.md#findings)

**test_one_shot_briefs.md**

26. No needle names a tool, and the bundles are unchanged. None, by design.
    [test_one_shot_briefs.md, Finding 1](test_one_shot_briefs.md#findings)
27. One `am` test is split in two, one per role, and a duplicated assertion is dropped. None, by design.
    [test_one_shot_briefs.md, Finding 2](test_one_shot_briefs.md#findings)
28. The helpers `normalised` and `rule_span` are public. None, by design.
    [test_one_shot_briefs.md, Finding 3](test_one_shot_briefs.md#findings)

**test_reviewer_brief.md**

29. No needle names a tool, and the bundles are unchanged. None, by design.
    [test_reviewer_brief.md, Finding 1](test_reviewer_brief.md#findings)
30. One test is renamed so that its name does not name the tool. None, by design.
    [test_reviewer_brief.md, Finding 2](test_reviewer_brief.md#findings)
31. The policy test overlaps the loader's model test and is carried. None, by design.
    [test_reviewer_brief.md, Finding 3](test_reviewer_brief.md#findings)
32. Needle loops are list comprehensions that must come out empty. None, by design.
    [test_reviewer_brief.md, Finding 4](test_reviewer_brief.md#findings)

**test_prompt.md**

33. No caller fills `repo_documents` from `RepoDocReader` yet, so no test proves the read and the formatting
    together. Milestone 4. [test_prompt.md, Finding 1](test_prompt.md#findings)
34. An unreadable document's `EngineError` has no `__cause__`. None, by design.
    [test_prompt.md, Finding 2](test_prompt.md#findings)
35. `RenderedPrompt.write` and its three tests are left, so no test proves that the prompt reaches disk. Milestone 4.
    [test_prompt.md, Finding 3](test_prompt.md#findings)
36. No test proves that the stem a caller passes to `expand_writes` is `task_stem(card)`. The map names no milestone:
    the milestone that brings the caller closes it. [test_prompt.md, Finding 4](test_prompt.md#findings)
37. `dispatch`'s reuse of `FEEDBACK_HEADING` and its `_append_feedback` are left. Milestone 4.
    [test_prompt.md, Finding 5](test_prompt.md#findings)
38. That the real `review` phase declares `plan_hash` is left, together with `TASK`. Milestone 4.
    [test_prompt.md, Finding 6](test_prompt.md#findings)
39. "Composing a contract creates no file" is not a test. A reviewer reads `brief.py` to check it. None, by design.
    [test_prompt.md, Finding 7](test_prompt.md#findings)
40. No `pygents` import is held by `xarch check --strict`, not by a test. None, by design.
    [test_prompt.md, Finding 8](test_prompt.md#findings)
41. `compose_brief`'s `result_model` is typed as the `ResultSchema` protocol. None, by design.
    [test_prompt.md, Finding 9](test_prompt.md#findings)
42. No text that an agent sees changed. None, by design. [test_prompt.md, Finding 10](test_prompt.md#findings)
43. The resolvers take `(phase, name, context)`, not a request record. None, by design.
    [test_prompt.md, Finding 11](test_prompt.md#findings)
44. Needle loops became rows or columns. None, by design. [test_prompt.md, Finding 12](test_prompt.md#findings)
45. The closing paragraph records that `INPUT_NAMES` and the embedded result schemas now exist, which
    `test_phases.md` Finding 2, `test_loader.md` Finding 5 and `test_results.md` Finding 2 were waiting for. None,
    because this records a fact. [test_prompt.md, closing paragraph of Findings](test_prompt.md#findings)

`test_errors.md`, `test_stop.md`, `test_declared.md`, `test_integrate.md` and `test_task.md` have no findings.

### Milestone-wide findings

1. The design says the role files are 29 data files (design l. 118). The `am` pin's `src/agent_manager/roles/bundles/`
   holds 27 files, and `unlit` carries those 27 (`test_loader.md`, Finding 1).
2. The design puts the board interface and its in-memory fake in milestone 1 (design l. 171, l. 155-158). This
   milestone's tree declares no engine board port: that is card 03.1.2.1 (`41de951f`), which is not merged into this
   tree, and its map (`test_fake_board.md`) is not in this folder. The milestone cannot land until that map is here and
   has its row in the table above.
3. The `am` meta tests (the last group of `## Not yet brought over`) have no milestone. The design's table (l. 142-148)
   does not name them.

Here "design" means `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md`.

## Not yet brought over

The owner is a milestone (design l. 171-175) and its module (design l. 142-148). It can also be "not brought over"
(design l. 100-101) or, for the meta tests only, "none". Source paths are relative to the `am` pin's
`src/agent_manager/`. A file milestone 1 brought over in part is listed under its owner with the part that is left.

**Source files**

| Owner | `am` source files |
|---|---|
| 2, `runstore` | `store/{backup,checkpoints,db,events,journal,leases,outbox,projects,queries,replay,writer}.py`, `control.py`, `paths.py`, the read side of `cli.py` (`status`, `runs`, `events`, `watch`, `logs`, `backup`) |
| 3, `harness` | `harness/{base,claude,claude_limits,launcher,registry}.py`, the rest of `harness/limits.py` (`read_tail`, `TAIL_BYTES`), `argv_guard.py`, `detach.py`, `locks.py` |
| 4, `workflow` | `steps/{docs_commit,integrate,plan_check,rollup,verify,worktree}.py`, `runtime/{bridge,checkpoint,compile,context,engine,state,walk}.py`, `dispatch.py`, `workflow/{task,integrate}.py`, the rest of `prompt.py` (`RenderedPrompt.write`, and the parts named by `test_prompt.md`'s findings 1, 3, 5 and 6) |
| 5, `runs` | `bases.py`, `comments.py`, `integration.py`, `orchestrate.py`, `runs.py`, the write side of `cli.py` (`run`, `resume`, `pause`, `cancel`, `reset`) and its error envelope (`HANDLED`), the rest of `models.py` (`DEFAULT_MAX_LIMIT_WAIT_HOURS`, `max_limit_wait_default`, `_default_max_limit_wait`), `board.py` (not carried, but replaced by adapters over the board's controller, design l. 155-158) |
| not brought over | `export.py`, `migrate.py`, `store/legacy.py` (design l. 100-101) |

Every `__init__.py` of the `am` package holds a docstring and no code, except `__init__.py` at the top, which reads
`__version__` from the installed package metadata. That belongs to the package, not the engine, and its owner is
none. The other `__init__.py` files (`harness/`, `roles/`, `runtime/`, `steps/`, `store/`, `workflow/`) are not
listed. Milestone 1 brought over `census.py`, `dag.py`, `errors.py`, `runtime/errors.py`, `runtime/stop.py`,
`results.py`, `steps/reducers.py`, `workflow/phases.py` and `roles/loader.py` in full, and `models.py`, `prompt.py`
and `harness/limits.py` in part.

**Test files**

| Owner | `am` test files |
|---|---|
| 1, card 03.1.2.1 (`41de951f`) | `tests/test_fake_board.py` (its map lands with that card) |
| 2 | `tests/store/test_{backup,checkpoints,contention,db,events,journal,leases,outbox,projects,queries,replay,writer}.py`, `tests/store/conftest.py` (helper), `tests/storehelpers.py` (helper), `tests/test_store.py`, `tests/test_control.py`, `tests/test_paths.py`, `tests/test_cli_backup.py`, `tests/test_cli_read_only.py`, `tests/eventlines.py` (helper) |
| 3 | `tests/harness/test_{base,claude,claude_limits,launcher,registry}.py`, `tests/test_argv_guard.py`, `tests/test_detach.py`, `tests/test_locks.py`, `tests/lockhelpers.py` (helper) |
| 4 | `tests/steps/test_{docs_commit,integrate,plan_check,rollup,stale_base,verify,worktree}.py`, `tests/runtime/test_{bridge,cancellation,checkpoint,compile,context,engine_registry,exactly_once,resume,state,stop_bridge,walk}.py`, `tests/runtime/conftest.py` (helper), `tests/test_dispatch.py`, `tests/test_engine.py`, `tests/test_integrate_workflow.py` |
| 5 | `tests/test_bases.py`, `tests/test_base_branch.py`, `tests/test_comments.py`, `tests/test_integration.py`, `tests/test_orchestrate.py`, `tests/test_runs.py`, `tests/test_board.py` (reshaped into tests of the board adapters, design l. 159-160) |
| 2 and 5, split by command | `tests/test_cli.py` (milestone 0 already maps its command-contract subset, in `tests/scenario/TEST_MAP.md`) |
| not brought over | `tests/test_export.py`, `tests/test_cli_export.py`, `tests/test_cli_migrate.py`, `tests/test_migrate.py`, `tests/store/test_legacy.py`, `tests/legacyhelpers.py` (helper) |
| none | `tests/conftest.py` (helper), `tests/test_architecture_md.py`, `tests/test_audit_suite.py`, `tests/test_claude_md.py`, `tests/test_conftest_tiers.py`, `tests/test_package.py`, `tests/test_readme.py`, `tests/test_spelling.py`, `tests/test_tier_guards.py` |

The "none" row holds `am`'s meta tests: tests of its own documents and test tiers. The design's table (l. 142-148)
names none of them. In this repository, the `xarch` guard and `docs/project/testing.md` cover the same ground. This
README sets them aside as a judgement call (milestone-wide finding 3). `tests/conftest.py` also holds `am`'s fake
board, and that half goes with card 03.1.2.1.

The `am` pin's `tests/e2e/` is not listed. Milestone 0 carried it as recordings or left it as the paid harness
(`tests/scenario/TEST_MAP.md`).
````

How each part maps to the spec, for the reviewer:

- Opening (spec 4.1): what the map is, the source, the layout, the five verdict words (the checker's C3 confirms these are exactly the words the tables use), and how the map grows by milestone.
- `## Milestone 1: the files mapped` (4.2): one row per map in section 3 order, with relative links, the counting rules, the three sentences under the table, and a `Total` row.
- `## Findings` (4.3): 45 entries. That is 1 each for census, dag, models and limits; 2 for phases; 3 for results; 5 for reducers; 6 for loader; 4 for critic; 1 for document; 3 for one-shot; 4 for reviewer; and 12 plus the closing paragraph for prompt. Entry 7 is gathered as closed, not dropped. The five maps with no findings are named in one sentence. Then the three milestone-wide findings. The spec's milestone-wide item 4 ("any other mismatch") has no entry, because C1 and C2 found none.
- `## Not yet brought over` (4.4): the source table, the `__init__.py` sentence (every subpackage `__init__.py` of the pin holds only a docstring; the top-level one reads `__version__`), the test table with helpers marked, the sentence on the "none" row, and the `tests/e2e/` sentence.

- [ ] **Step 3: Check the README by eye for R8**

Run `grep -n '`am`' docs/project/engine-test-map/README.md`. Expected: each hit names `am` as the source (the pin, its files, its tests, its fake board, its meta tests). None names a command or variable of `unlit`.

- [ ] **Step 4: Run the checker to see everything pass**

```bash
python3 -I /tmp/bc54c9b2/check_test_map.py "$PWD" /home/mtts/Code/agent-manager-pin | grep -E '^(S6|R[1-5]):|ALL OK|FAIL'
```

Expected:

```
S6: ok
R1: ok
R2: ok
R4: ok
R3: ok
R5: ok
ALL OK 0
```

If R4 fails, the README's table differs from the recount, so copy the checker's cells. If R5 fails, it prints `(map, per-file entries, README links)`: add or remove entries for that map until the two numbers match. If R3 fails, it lists the pin files that are named nowhere: add each one to its owner's row.

- [ ] **Step 5: Prove the checker catches a dropped file and a dropped finding**

```bash
rm -rf /tmp/bc54c9b2/neg && mkdir -p /tmp/bc54c9b2/neg/docs/project
cp -r docs/project/engine-test-map /tmp/bc54c9b2/neg/docs/project/
ln -s "$PWD/tests" /tmp/bc54c9b2/neg/tests
sed -i 's/, `tests\/legacyhelpers.py` (helper)//; s/^42\. .*$/42. dropped/' /tmp/bc54c9b2/neg/docs/project/engine-test-map/README.md
python3 -I /tmp/bc54c9b2/check_test_map.py /tmp/bc54c9b2/neg /home/mtts/Code/agent-manager-pin | grep -E '^R[35]:|FAIL'
```

Expected:

```
R3: ['tests/legacyhelpers.py']
R5: (map, per-file entries, README links) [('test_prompt', 13, 12)]
FAIL 2
```

This proves that R3 and R5 can fail. The copy lives under `/tmp` and nothing in the worktree changes.

- [ ] **Step 6: Run the gates**

```bash
timeout 600 uv run pytest -q 2>&1 | tail -1
uv run ruff check
uv run xarch check --strict > /dev/null; echo "xarch exit $?"
git status --short
```

Expected: `4588 passed` (or the base's count, unchanged; no failure), `All checks passed!`, `xarch exit 0`, and `git status` showing only `?? docs/project/engine-test-map/README.md` plus the workflow's spec and plan files.

- [ ] **Step 7: Commit**

```bash
git add docs/project/engine-test-map/README.md
git commit -F - <<'MSG'
docs: the engine test map's index and milestone 1's findings

docs/project/engine-test-map/README.md: what the map is and its verdicts; one row per per-file map
with Tests/Mapped/Left/Added recounted against am at 74cc2a0 (652 tests, 585 mapped, 67 left, 40 added);
the 45 per-file findings gathered with their owners and the three milestone-wide findings; and every am
source and test file not yet brought over, with its milestone.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
MSG
```

In the result note, paste the checker's output from Step 4 and Step 5, so the reviewer can see it ran. The reviewer re-runs it from this plan.

---

## Self-review against the spec

1. **Spec coverage.** 4.1, 4.2, 4.3 and 4.4 are in the README of Task 2, Step 2. Section 5 (C1-C3) is the checker of Task 1, Step 1. 6.1 and 6.3 are Task 1, Step 3. 6.2 needed no change at the base (Task 1, Step 2 covers the case where it does). The 6 commit message is in Task 1, Step 5. R1-R5 are Task 2, Step 4. R6 is Task 1, Step 4. R7 is Task 2, Step 6. R8 is Task 2, Step 3. Section 8 (the script's output in the result note) is the end of Task 2. The error path "a gate fails on markdown" is in Global Constraints.
2. **Placeholder scan.** Every step carries its full text: the checker, the correction script, the README and both commit messages. There is no "TBD" and no "similar to".
3. **Consistency.** The README's table cells equal the checker's printed table, which R4 enforces. The README's 45 finding links equal the per-file entry counts, which R5 enforces. The corrected `test_results.md` rows name `tests/modules/workflow/application/logic/test_gates.py::test_a_dumped_review_result_is_judged_by_the_review_gate` and `::test_a_dumped_explore_result_is_judged_by_the_exploration_output_gate`. Both are module-level functions in that file, which C2 checked in the sandbox run.
4. **Review Focus.** Items 1-4 are pinned by the checker's R4, R5, R3 and C2/S6 steps, plus the negative check in Task 2, Step 5. Item 5 is a reading check.

---

## The spec (prepended verbatim)

# 03.1.6.1 docs: the engine test map's index and the milestone's findings

Card `bc54c9b2`, the only subtask of S6 ("The test map, checked against what was built", `7d25d209`) of milestone 1
("Inner rings", `89d3590c`). Parent design: `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (below,
"design"), sections 5 (l. 95-119), 6 (l. 121-162) and 7 (l. 164-204).

This card writes one new document, `docs/project/engine-test-map/README.md`, the page the maintainer reads to land the
milestone, and corrects per-file map rows that are wrong. It changes no code and no test: nothing under `unlit/`,
`tests/`, `pyproject.toml` or the profile.

"The pin" is the clean checkout of `am` at commit `74cc2a0`, `/home/mtts/Code/agent-manager-pin`. It is read, never
edited, never imported.

## 1. Inherited constraints

| Constraint | Source |
|---|---|
| Every `am` test of the code a milestone brings over is listed against the `unlit` test or table row that proves the same thing, or as left with the reason | design l. 186-190 |
| The map is a document of the milestone's pull request and the maintainer reads it | design l. 189-190 |
| A behaviour no `unlit` test proves is a finding, not a footnote | design l. 191 |
| Milestone 1 lands the pure parts: `census`, `dag`, `steps/reducers`, workflow definitions, prompts, role files, result models, the board interface and its in-memory fake, shared kernel types | design l. 171 |
| Milestones 2-5 own `runstore`, `harness`, `workflow` (steps and runtime), `runs` | design l. 172-175 |
| Where each `am` source file goes, by module | design l. 142-148 (table) |
| `export`, `migrate`, the legacy import and the five paid `e2e` tests are not brought over | design l. 100-101 |
| `board.py` is replaced by adapters over the board's controller; the `brd`-tier tests (about 70) are reshaped into tests of those adapters | design l. 155-160 |
| The role files are 29 data files in the design | design l. 118 |
| Read what was built (`unlit/`, `tests/`), not the specs; fix a wrong row; do not change code | card |
| Nothing under `tests/scenario/` is edited | card |
| Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green | card |
| Never run `xarch` or a gate with a loosened profile, guard or test | card; `AGENTS.md` |

## 2. Scope

In scope:

1. `docs/project/engine-test-map/README.md`, new (section 4).
2. The check of each of the 18 per-file maps against the pin and the tree (section 5), and the correction of every
   wrong row and every stale `Findings` entry it turns up, in the per-file map that holds it (section 6).

Out of scope:

- Any code or test change. A row is fixed by editing the map, never by adding, renaming or editing a test. If a row
  can be made true only by a code change, it is written as a finding (section 4.3) and left.
- The board port and its fake (card 03.1.2.1, `41de951f`, a sibling story of this milestone, still in progress and
  not merged into this card's base). Its maps (`test_fake_board.md`, and `test_board.py`'s `left` rows) are that
  card's. This card's README names that card as their owner (section 4.4) and writes no line for files it cannot see.
- The milestone-0 map `tests/scenario/TEST_MAP.md` and everything under `tests/scenario/` (frozen).
- The pin's `tests/e2e/` (25 files): carried by milestone 0 as recordings, or left by the design (paid). The README
  says this in one sentence; it maps nothing there.
- Verifying the `:<line>` suffix of each `am` test name against the pin, and the counts of rows of a parametrized
  table inside a `unlit` test: not asked by the card. Only the existence of the test function (section 5) is checked.
- Any change to `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md`. A place where what was built differs
  from the design is a finding of the README, not an edit of the design.

## 3. The per-file maps this card reads

All 18 files of `docs/project/engine-test-map/` as of the base, each of the shape: a `Source:` line (pin path, card),
`## Findings`, `## Where each class went`, `## Tests` (columns `am test | verdict | unlit test | note`), and optionally
`## Added` or, in `test_reducers.md`, `## Carried from test_results.py`.

| Map | Pin test file | Card |
|---|---|---|
| `test_errors.md` | `tests/test_errors.py` | `2ce44800` |
| `test_stop.md` | `tests/runtime/test_stop.py` | `2ce44800` |
| `test_limits.md` | `tests/harness/test_limits.py` | `2ce44800` |
| `test_models.md` | `tests/test_models.py` | `bf3ca092` |
| `test_census.md` | `tests/test_census.py` | `18f9fc75` |
| `test_dag.md` | `tests/test_dag.py` | `1608463b` |
| `test_phases.md` | `tests/workflow/test_phases.py` | `a7d41c09` |
| `test_declared.md` | `tests/workflow/test_declared.py` | `a7d41c09` |
| `test_integrate.md` | `tests/workflow/test_integrate.py` | `a7d41c09` |
| `test_task.md` | `tests/workflow/test_task.py` | `a7d41c09` |
| `test_results.md` | `tests/test_results.py` | `c21cfc5c` |
| `test_reducers.md` | `tests/steps/test_reducers.py` | `c386b8bf` |
| `test_loader.md` | `tests/roles/test_loader.py` | `364e862b` |
| `test_critic_briefs.md` | `tests/roles/test_critic_briefs.py` | `999747c8` |
| `test_document_briefs.md` | `tests/roles/test_document_briefs.py` | `999747c8` |
| `test_one_shot_briefs.md` | `tests/roles/test_one_shot_briefs.py` | `999747c8` |
| `test_reviewer_brief.md` | `tests/roles/test_reviewer_brief.py` | `999747c8` |
| `test_prompt.md` | `tests/test_prompt.py` | `d461183c` |

The card column is whatever each map's `Source:` line says; the table above is what exploration read and the
implementer copies the `Source:` line, not this table, if they differ.

## 4. `README.md`: what it must contain

Plain markdown, no HTML, in this order. Every count in it is recounted from the maps after section 6's corrections,
never copied from this spec.

### 4.1 What the map is

A short opening, at most one paragraph of prose and one list:

- what the map is (design l. 186-191, in words: every `am` test of the code a milestone brings over, against the
  `unlit` test or table row that proves the same thing, or `left` with the reason; a behaviour nothing proves is a
  finding);
- the source: `am` at `74cc2a0`;
- the per-file layout (one file per pin test file, named after it; the sections of section 3);
- the meaning of each verdict word the maps use: `moved`, `reshaped`, `carried`, `left`, `added`, each in one line;
  the implementer lists exactly the set of verdict words that occur in the `## Tests`, `## Added` and
  `## Carried from test_results.py` tables (at the base: `moved`, `reshaped`, `carried`, `left`, `added`);
- that the map grows by milestone: milestone 1 writes the rows below, milestones 2-5 add a file per pin test file they
  bring over and a line in section 4.2.

### 4.2 The files of this milestone

`## Milestone 1: the files mapped`, one table, one row per map of section 3, in the order of section 3:

| Column | Content |
|---|---|
| Map | link to the per-file map, relative (`[test_census.md](test_census.md)`) |
| `am` test file | the pin path |
| Card | the card id from the map's `Source:` line |
| Tests | the number of `am` test functions in the pin file (`def test_` and `async def test_` at any indent, not text inside a string) |
| Mapped | rows of `## Tests` and `## Carried from test_results.py` whose verdict is not `left`, counted against the pin file they name |
| Left | rows whose verdict is `left` |
| Added | rows with verdict `added` (no `am` test) |

and a total row. For each file `Mapped + Left = Tests` must hold; a file where it does not is a wrong map, fixed under
section 6 before the README is written.

Counting rules, to keep the numbers honest:

- A row whose verdict is `left` but whose `unlit test` cell names a test (the "left in part" rows, for example
  `test_models.md`'s `test_a_new_run_config_records_the_cli_default_but_a_recorded_one_keeps_its_own`) counts as
  `Left`.
- A pin test mapped by one row in its own file counts once, even when its row names several `unlit` tests.
- `test_reducers.md`'s `## Carried from test_results.py` rows count for `test_results.py`, not for
  `test_reducers.py`. After section 6's correction they are also rows of `test_results.md`; they count once.

Expected at the base, for cross-checking only (exploration's count; the README holds the recount):

| Map | Tests | Mapped | Left | Added |
|---|---|---|---|---|
| `test_census.md` | 77 | 74 | 3 | 4 |
| `test_dag.md` | 101 | 101 | 0 | 8 |
| `test_models.md` | 87 | 85 | 2 | 3 |
| `test_errors.md` | 3 | 1 | 2 | 6 |
| `test_stop.md` | 9 | 9 | 0 | 2 |
| `test_limits.md` | 3 | 1 | 2 | 1 |
| `test_results.md` | 55 | 55 after section 6 (50 before) | 0 after (5 before) | 4 |
| `test_reducers.md` | 100 | 98 | 2 | per its `## Added` |
| `test_prompt.md` | 87 | 82 | 5 | 0 |
| `test_loader.md` | 37 | 37 | 0 | 0 |
| `test_critic_briefs.md` | 6 | 6 | 0 | 0 |
| `test_document_briefs.md` | 4 | 4 | 0 | 0 |
| `test_one_shot_briefs.md` | 6 | 6 | 0 | 0 |
| `test_reviewer_brief.md` | 6 | 6 | 0 | 0 |
| `test_phases.md` | 21 | 20 | 1 | 3 |
| `test_declared.md` | 10 | 0 | 10 | 0 |
| `test_integrate.md` | 10 | 0 | 10 | 0 |
| `test_task.md` | 30 | 0 | 30 | 0 |

Under the table, one sentence each for: `test_declared.md`, `test_integrate.md` and `test_task.md` are `left`
wholesale for milestone 4 (the code they test, `workflow/task.py` and `workflow/integrate.py`, comes with the steps
and the runtime); and the role files' briefs maps (`*_briefs.md`, `test_reviewer_brief.md`) prove text the role files
carry.

### 4.3 The findings, gathered

`## Findings`, one numbered list, grouped by map in the order of section 3 under a bold map name. Each entry:

- one or two sentences restating the per-file finding (what nothing proves, or what differs from `am`), not a copy of
  the whole paragraph;
- the milestone that owns closing it, where the per-file finding names one (`milestone 3`, `4` or `5`), or "none,
  by design" when it records a choice (for example the docstrings rewritten to the contract, `xarch` holding a rule an
  `am` test held);
- a link to its source, `[test_<x>.md, Finding <n>](test_<x>.md#findings)`.

Every numbered or bulleted entry under every per-file `## Findings` heading has exactly one entry here. A map whose
`## Findings` says "None" or "None yet" contributes no entry, and the README lists those maps by name in one sentence
after the list (at the base: `test_errors.md`, `test_stop.md`, `test_declared.md`, `test_integrate.md`,
`test_task.md`). The closing paragraph after `test_prompt.md`'s numbered findings (if it states a fact nothing proves)
is an entry too.

A finding that a later card closed is gathered as closed, not dropped: "closed by <card>, see <link>". At the base
this is `test_results.md` Finding 1 (the five dump-versus-gate tests), closed by 03.1.4.3 (`c386b8bf`) in
`test_reducers.md`'s `## Carried from test_results.py`; section 6 also corrects the per-file text.

Then `### Milestone-wide findings`, the findings that belong to no single file, each a fact found while writing the
README, with its evidence:

1. The design says the role files are 29 data files (design l. 118); the pin's `src/agent_manager/roles/bundles/`
   holds 27 files and `unlit` carries 27 (`test_loader.md`). State it; the design is not edited.
2. The design puts the board interface and its in-memory fake in milestone 1 (design l. 171, l. 155-158). Nothing in
   this card's base declares the engine's board port: it is card 03.1.2.1 (`41de951f`), in progress. The milestone
   cannot land until that card's map is in the tree and has its line in section 4.2.
3. The pin's meta tests (section 4.4, last table) are owned by no milestone.
4. Any other mismatch section 5's check turns up that is not a wrong row (for example an `unlit` test a row names
   that exists under a different name and cannot be renamed without a code change).

A finding is a statement of fact; it proposes no fix.

### 4.4 Not yet brought over

`## Not yet brought over`, two tables, every entry with its owner. The owner is a milestone number from design l. 171-175
and the module from design l. 142-148, or "not brought over (design l. 100-101)", or, only for the meta tests, "none".
A file that milestone 1 brought over in part is listed with the part left (for example `harness/limits.py`: `read_tail`,
milestone 3; `prompt.py`: `RenderedPrompt.write`, milestone 4; `models.py`: the `max_limit_wait` default, milestone 5),
taking each part from the per-file maps' `## Where each class went` tables.

**Source files**, every `.py` file under the pin's `src/agent_manager/` that is not wholly brought over (the
`__init__.py` files are listed only where they hold code), each with its owner. At the base the expected owners are:

| Owner | Pin source files |
|---|---|
| 2, `runstore` | `store/{backup,checkpoints,db,events,journal,leases,outbox,projects,queries,replay,writer}.py`, `control.py`, `paths.py`, the read sides of `cli.py` (`status`, `runs`, `events`, `watch`, `logs`, `backup`) |
| 3, `harness` | `harness/{base,claude,claude_limits,launcher,registry}.py`, the rest of `harness/limits.py` (`read_tail`, `TAIL_BYTES`), `argv_guard.py`, `detach.py`, `locks.py` |
| 4, `workflow` | `steps/{docs_commit,integrate,plan_check,rollup,verify,worktree}.py`, `runtime/{bridge,checkpoint,compile,context,engine,state,walk}.py`, `dispatch.py`, `workflow/{task,integrate}.py`, the rest of `prompt.py` (`RenderedPrompt.write`; the parts `test_prompt.md`'s findings name) |
| 5, `runs` | `bases.py`, `comments.py`, `integration.py`, `orchestrate.py`, `runs.py`, the write sides of `cli.py` (`run`, `resume`, `pause`, `cancel`, `reset`) and its error envelope (`HANDLED`), the rest of `models.py`; `board.py` is not carried but replaced by adapters over the board's controller (design l. 155-158) |
| not brought over | `export.py`, `migrate.py`, `store/legacy.py` (design l. 100-101) |

**Test files**, every `.py` file under the pin's `tests/` outside `tests/e2e/` that has no per-file map in section 4.2,
each with its owner, helpers (`conftest.py`, `*helpers.py`, `eventlines.py`) included and marked as helpers. Expected:

| Owner | Pin test files |
|---|---|
| 1, card 03.1.2.1 (`41de951f`) | `tests/test_fake_board.py` (its map lands with that card) |
| 2 | `tests/store/test_{backup,checkpoints,contention,db,events,journal,leases,outbox,projects,queries,replay,writer}.py`, `tests/store/conftest.py`, `tests/storehelpers.py`, `tests/test_store.py`, `tests/test_control.py`, `tests/test_paths.py`, `tests/test_cli_backup.py`, `tests/test_cli_read_only.py`, `tests/eventlines.py` |
| 3 | `tests/harness/test_{base,claude,claude_limits,launcher,registry}.py`, `tests/test_argv_guard.py`, `tests/test_detach.py`, `tests/test_locks.py`, `tests/lockhelpers.py` |
| 4 | `tests/steps/test_{docs_commit,integrate,plan_check,rollup,stale_base,verify,worktree}.py`, `tests/runtime/test_{bridge,cancellation,checkpoint,compile,context,engine_registry,exactly_once,resume,state,stop_bridge,walk}.py`, `tests/runtime/conftest.py`, `tests/test_dispatch.py`, `tests/test_engine.py`, `tests/test_integrate_workflow.py` |
| 5 | `tests/test_bases.py`, `tests/test_base_branch.py`, `tests/test_comments.py`, `tests/test_integration.py`, `tests/test_orchestrate.py`, `tests/test_runs.py`, `tests/test_board.py` (reshaped into tests of the board adapters, design l. 159-160) |
| 2 and 5, split by command | `tests/test_cli.py` (its command-contract subset is already mapped by milestone 0 in `tests/scenario/TEST_MAP.md`) |
| not brought over | `tests/test_export.py`, `tests/test_cli_export.py`, `tests/test_cli_migrate.py`, `tests/test_migrate.py`, `tests/store/test_legacy.py`, `tests/legacyhelpers.py` |
| none (`am`'s own documents and tier machinery; this repository's `xarch` guard and `docs/project/testing.md` hold the same ground) | `tests/conftest.py`, `tests/test_architecture_md.py`, `tests/test_audit_suite.py`, `tests/test_claude_md.py`, `tests/test_conftest_tiers.py`, `tests/test_package.py`, `tests/test_readme.py`, `tests/test_spelling.py`, `tests/test_tier_guards.py` |

The "none" row is this card's one judgement call: the design's table (l. 142-148) does not name these files. The
README says so in a sentence and Milestone-wide finding 3 records it for the maintainer. `tests/conftest.py` also
holds `am`'s fake board, which 03.1.2.1 carries; the README says that half goes with that card.

Under the tables, one sentence: the pin's `tests/e2e/` is not listed, because milestone 0 carried it as recordings or
left it as the paid harness (`tests/scenario/TEST_MAP.md`).

The two tables together with section 4.2 name every `.py` file under the pin's `src/agent_manager/` and `tests/`
(outside `tests/e2e/`) at least once: a file in none of them is a defect of the README (section 7, check R3).

## 5. The check of each per-file map

For each of the 18 maps, against the pin and this card's tree:

- **C1, every pin test has a row.** The set of `am` test names in the map's `## Tests` table (the first cell with the
  `` ` `` and the `:<line>` suffix removed) equals the set of top-level and class-level `def test_` / `async def test_`
  names in the pin file. No missing name, no extra name, no name twice. For `test_results.md` the five tests carried
  by `test_reducers.md` count as rows of `test_results.md` after section 6.
- **C2, every `unlit` test a row names exists.** Each `` `<path>::<function>` `` (or `<letter>::<function>` resolved
  through the map's own letter legend) in a `unlit test` cell names a file under `tests/` that defines that function
  (`def <function>` at module level). A `[case]` suffix is stripped; the case itself is not checked (out of scope,
  section 2).
- **C3, the verdict words are the known set** of section 4.1.

The check is run with a throwaway script outside the worktree (for example under `/tmp`), never committed, reading
the maps, the pin and `tests/` only. Exploration ran such a check at the base and found C1 and C2 clean, with one
merged pair (`test_models.md` names `test_is_canceled_true` / `false`, merged into
`tests/kernel/logic/test_canceled.py::test_is_canceled` and said so in the row; that row is correct as it stands).

## 6. Corrections to the per-file maps

1. **`test_results.md`.** Its five `left` rows (`test_a_dumped_clean_review_passes_the_real_review_gate`,
   `test_a_dump_without_by_alias_is_judged_by_the_real_review_gate_too`,
   `test_a_dumped_review_with_no_commits_blocks_on_implement`,
   `test_a_dumped_explore_result_passes_the_real_exploration_output_gate`,
   `test_the_models_leave_an_empty_summary_for_the_gate_to_judge`) are wrong now: each is proved by the row of the
   same name in `test_reducers.md`'s `## Carried from test_results.py`. Each row's verdict becomes the verdict that
   section gives it (`reshaped`), its `unlit test` cell names the same test as that section with the full path
   (`tests/modules/workflow/application/logic/test_gates.py::...`, or whatever path the `G` legend of
   `test_reducers.md` resolves to), and its note says "carried by 03.1.4.3 (`c386b8bf`)". Finding 1 is rewritten to
   say it is closed and where. The `:<line>` suffixes and every other row stay.
2. **Any row C1, C2 or C3 finds wrong**, fixed in its map to say what the tree holds: a row for a missing pin test
   (verdict and `unlit` test found by reading the tree; `left` with the reason only if no test proves it, plus a
   finding); an extra or duplicate row removed; a wrong `unlit` test name replaced by the existing test that proves
   the row. Never by a code or test change.
3. **A per-file finding that is no longer true** (for example one that says a name does not exist yet that now
   exists) is rewritten to say what is true, in the same numbered slot, so its link from the README still holds.

The commit that makes section 6's changes says, for each map touched, which rows changed and why.

## 7. Observable behaviour and error paths

What a reader (the maintainer, or a later milestone's card) can rely on:

- **R1.** Opening `docs/project/engine-test-map/README.md` shows the four parts of section 4 in that order: what the
  map is, `## Milestone 1: the files mapped`, `## Findings` (with `### Milestone-wide findings`),
  `## Not yet brought over`.
- **R2.** Every per-file map in the folder has exactly one row in section 4.2's table, and its link opens it.
  A map in the folder with no row, or a row whose link points at no file, is a defect.
- **R3.** Every `.py` file of the pin's `src/agent_manager/` and of `tests/` outside `tests/e2e/` is named somewhere
  in the README (section 4.2's table or a table of section 4.4), with an owner.
- **R4.** In section 4.2, `Mapped + Left = Tests` for every row, and `Tests` equals the pin's count for that file.
- **R5.** Every entry under every per-file `## Findings` has one entry in the README's `## Findings`, with a working
  link to its file's `#findings` anchor.
- **R6.** C1, C2 and C3 hold for all 18 maps after the corrections.
- **R7.** The three gates stay green; `git diff --stat` against the base shows only
  `docs/project/engine-test-map/*.md` (and this spec and its plan).
- **R8.** No text of the README or of a corrected row says `am` where it names `unlit`'s own command or variable;
  `am` is named only as the source (design l. 112-116 governs what the engine says, not what the map says about its
  source).

Error paths:

- A per-file map that cannot be made true without changing code: the row stays as close to true as words allow
  (`left`, reason "no `unlit` test proves this; see Findings"), the per-file `## Findings` gains an entry, and the
  README gathers it. The card does not stop.
- A rule that blocks the work (a gate that fails on a markdown change, which no gate should): stop and say so in the
  result note; do not work around it.
- A pin file whose `def test_` lines include text inside strings (as milestone 0 found in `tests/e2e/`): the count is
  of functions, not of lines, and the README's `Tests` column says functions.

## 8. Tests

No automated test is added, and that is deliberate:

| Proof | Tier | Why |
|---|---|---|
| C1, C2, C3 (section 5), run as a throwaway script against the pin, the maps and `tests/` | none (not committed) | the pin is absent at test time in CI (design l. 206-240, milestone 0's rule that nothing reads the pin when tests run), and the card forbids a code change; a committed test of the README would be a new test file the card does not name |
| R2-R5, checked by the same throwaway script over the README | none (not committed) | same |
| `uv run pytest -q` | all tiers of `pytest` | the gate; proves nothing under `tests/` changed behaviour |
| `uv run ruff check` | lint | the gate; nothing it reads changes |
| `uv run xarch check --strict` | architecture | the gate; proves no file was added where no part covers it (markdown under `docs/` is not code) |

The script's output (each check's name and `ok` or the failing names) is pasted into the result note so the reviewer
can see it ran; the reviewer re-runs it.

## 9. For the planner: review focus candidates

1. A count copied from this spec or from a map's prose instead of recounted: R4 must be computed, and the
   `test_results.md` / `test_reducers.md` overlap counted once.
2. A per-file finding dropped while gathering (a map has several numbered findings plus a trailing paragraph, as
   `test_prompt.md` does): R5 compares counts per file.
3. A pin file named in no table (a helper such as `tests/legacyhelpers.py`, or `tests/store/test_legacy.py`, which
   sits under `store/` but belongs to the legacy import): R3 compares the whole file list.
4. A `G::` or `L::` short name in a corrected `test_results.md` row resolved through the wrong legend: C2 resolves
   each map's letters through that map's own legend.
5. A claim about card 03.1.2.1's work written as fact: the README names that card as owner and states that its map is
   not in this tree, nothing more.
<!-- task-pipeline: validated -->
