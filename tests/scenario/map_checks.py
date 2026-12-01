"""The checks of `TEST_MAP.md` against the inventory, the recordings and `NOT_RECORDED.md`, as one pure function."""

import re
from collections import Counter

from tests.scenario.pin_inventory import (
    INVENTORY,
    LAUNCHER_NOT_RECORDED,
    SEAM_ENTRY_PREFIXES,
    STEPS_IN_PART,
    STEPS_NOT_RECORDED,
    UNRECORDED,
)

FINDINGS = "Findings"
"""The heading of the section that must come first: what `am` does that nothing here records."""

NO_TEST = "Recordings with no am test"
"""The heading of the section that lists each recording or seam case no row names, with why it is kept."""

ITEM = r"`(?:(?:launcher|steps):[\w.]+\*?|\w+)`"
"""One named proof: a top-level recording, or a seam case (`launcher:<id>`, `steps:<id>`, `<prefix>_*` for several)."""

ROW = re.compile(
    rf"^\| `(?P<test>test_\w+)(?:\[(?P<case>[^\]]+)\])?` \| (?P<proof>{ITEM}(?:, {ITEM})*|carried|left|not recorded) \|(?P<why>.*)\|$"
)
"""One row of an inventory section: the `am` test (and its case), what proves it, and why."""

NO_TEST_ROW = re.compile(rf"^\| (?P<name>{ITEM}) \| (?P<why>.+) \|$")
"""One row of the section of recordings with no `am` test: the recording or seam case, and why it is kept."""

CARRIED = re.compile(r"`(?P<path>tests/scenario/\w+\.py)::(?P<function>test_\w+)`")
"""The carried test a `carried` row names in its third cell."""

SEAM_SECTIONS = {
    "tests/harness/test_launcher.py": "launcher",
    **{file: "steps" for file in INVENTORY if file.startswith("tests/steps/")},
}
"""The inventory sections whose rows a seam proves, with the seam's name."""

SEAM_NOT_RECORDED = {"launcher": LAUNCHER_NOT_RECORDED, "steps": STEPS_NOT_RECORDED}
"""The names a seam section's `not recorded` row may carry, by seam."""


def _sections(text):
    sections, current = [], None
    for line in text.splitlines():
        if line.startswith("## "):
            current = (line[3:].strip(), [])
            sections.append(current)
        elif current is not None:
            current[1].append(line)
    return sections


def _table(lines):
    headers = {index - 1 for index, line in enumerate(lines) if line.startswith("|---")}
    return [line for index, line in enumerate(lines) if line.startswith("|") and not line.startswith("|---") and index not in headers]


def _findings(sections):
    if not sections or sections[0][0] != FINDINGS:
        first = sections[0][0] if sections else "none"
        return [f"findings: the first ## heading is {first!r}, not {FINDINGS!r}"]
    if not any(line.startswith("- ") for line in sections[0][1]):
        return [f"findings: {FINDINGS!r} has no bullet"]
    return []


def _rows(sections):
    rows, failures = [], []
    for heading, lines in sections:
        if heading in (FINDINGS, NO_TEST):
            continue
        for line in _table(lines):
            found = ROW.match(line)
            if found is None:
                failures.append(f"bad row: {heading}: {line}")
            else:
                rows.append({"file": heading, **found.groupdict(), "why": found["why"].strip()})
    return rows, failures


def _no_test(sections):
    names, failures = [], []
    for heading, lines in sections:
        if heading != NO_TEST:
            continue
        for line in _table(lines):
            found = NO_TEST_ROW.match(line)
            if found is None:
                failures.append(f"bad row: {heading}: {line}")
            else:
                names.append(found["name"].strip("`"))
    return names, failures


def _inventory(sections, rows):
    failures, headings = [], [heading for heading, _ in sections]
    for heading in headings:
        if heading not in INVENTORY and heading not in (FINDINGS, NO_TEST):
            failures.append(f"unknown test: the section {heading!r} is not in the inventory")
    for file, tests in INVENTORY.items():
        if file not in headings:
            failures.append(f"missing test: {file}: the section is missing")
            continue
        got = list(dict.fromkeys(row["test"] for row in rows if row["file"] == file))
        failures += [f"missing test: {file}::{test}" for test in tests if test not in got]
        failures += [f"unknown test: {file}::{test}" for test in got if test not in tests]
        known = [test for test in got if test in tests]
        order = [test for test in tests if test in known]
        if known != order:
            first = next(mine for mine, theirs in zip(known, order) if mine != theirs)
            failures.append(f"out of order: {file}::{first}")
    return failures


def _twice(rows):
    failures, keys = [], Counter((row["file"], row["test"], row["case"]) for row in rows)
    failures += [f"twice: {file}::{test}{f'[{case}]' if case else ''}" for (file, test, case), count in keys.items() if count > 1]
    whole = {(file, test) for file, test, case in keys if case is None}
    cased = {(file, test) for file, test, case in keys if case is not None}
    failures += [f"twice: {file}::{test} has a whole row and case rows" for file, test in sorted(whole & cased)]
    return failures


def _expand(item, recorded):
    if item.endswith("*"):
        return {name for name in recorded if name.startswith(item[:-1])}
    return {item} & recorded


def _recordings(rows, no_test, recorded):
    failures, named = [], set()
    for row in rows:
        if row["proof"] in ("carried", "left", "not recorded"):
            continue
        for item in (part.strip("`") for part in row["proof"].split(", ")):
            found = _expand(item, recorded)
            if not found:
                failures.append(f"missing recording: {item} ({row['file']}::{row['test']})")
            named |= found
    for item in no_test:
        if item not in recorded:
            failures.append(f"missing recording: {item} ({NO_TEST})")
    failures += [f"unmapped recording: {name}" for name in sorted(recorded - named - set(no_test))]
    return failures


def _carried(rows, defined):
    failures = []
    for row in rows:
        if row["proof"] != "carried":
            continue
        found = CARRIED.search(row["why"])
        if found is None:
            failures.append(f"carried: {row['file']}::{row['test']} names no `tests/scenario/<file>.py::<function>`")
        elif found["function"] not in defined.get(found["path"], set()):
            failures.append(f"carried: {row['file']}::{row['test']} names {found['path']}::{found['function']}, which is not defined")
    return failures


def _left(rows):
    return [f"left: {row['file']}::{row['test']} gives no reason" for row in rows if row["proof"] == "left" and not row["why"]]


def _not_recorded(rows, entries, scenarios):
    failures = []
    found = [row for row in rows if row["proof"] == "not recorded" and row["file"] not in SEAM_SECTIONS]
    keys = [(row["file"], row["test"]) for row in found]
    expected = list(UNRECORDED)
    failures += [f"not recorded: {file}::{test} is not in UNRECORDED" for file, test in keys if (file, test) not in UNRECORDED]
    failures += [f"not recorded: {file}::{test} has no not recorded row" for file, test in expected if (file, test) not in keys]
    if not failures and keys != expected:
        failures.append("not recorded: the rows are not in UNRECORDED's order")
    listed = [name for name in entries if not name.startswith(SEAM_ENTRY_PREFIXES)]
    for row in found:
        cited = [name for name in listed if f"`{name}`" in row["why"]]
        wanted = [name for name in [UNRECORDED.get((row["file"], row["test"]))] if name is not None]
        if cited != wanted:
            failures.append(f"not recorded: {row['file']}::{row['test']} cites {cited}, not {wanted}")
    values = {name for name in UNRECORDED.values() if name is not None}
    failures += [f"not recorded: NOT_RECORDED.md lists {name}, which UNRECORDED does not" for name in sorted(set(listed) - values)]
    failures += [f"not recorded: UNRECORDED names {name}, which NOT_RECORDED.md does not list" for name in sorted(values - set(listed))]
    failures += [f"not recorded: {name} is a registered scenario" for name in listed if name in scenarios]
    return failures


def _seam_entries(rows, entries):
    failures = []
    for row in rows:
        seam = SEAM_SECTIONS.get(row["file"])
        if seam is None:
            continue
        name = f"{row['test']}[{row['case']}]" if row["case"] else row["test"]
        if row["proof"] == "not recorded":
            if name not in SEAM_NOT_RECORDED[seam]:
                failures.append(f"seam entry: {row['file']}::{name} is not a {seam} entry")
            if f"`{seam}: {name}`" not in row["why"]:
                failures.append(f"seam entry: {row['file']}::{name} does not cite `{seam}: {name}`")
        elif seam == "steps" and row["test"] in STEPS_IN_PART and f"`steps, in part: {row['test']}`" not in row["why"]:
            failures.append(f"seam entry: {row['file']}::{name} does not cite `steps, in part: {row['test']}`")
    cited = " ".join(row["why"] for row in rows)
    failures += [
        f"seam entry: {name} is cited by no row" for name in entries if name.startswith(SEAM_ENTRY_PREFIXES) and f"`{name}`" not in cited
    ]
    return failures


def map_failures(text: str, recorded: set[str], entries: list[str], defined: dict[str, set[str]], scenarios: set[str]) -> list[str]:
    """Every way the map `text` disagrees with the inventory, the `recorded` names (each recording's stem and each seam
    case as `<seam>:<id>`), the `##` headings of `NOT_RECORDED.md` (`entries`), the test functions `defined` in each
    `tests/scenario/*.py` (by path) and the registered `scenarios`; empty when none does."""
    sections = _sections(text)
    rows, failures = _rows(sections)
    no_test, more = _no_test(sections)
    return [
        *_findings(sections),
        *failures,
        *more,
        *_inventory(sections, rows),
        *_twice(rows),
        *_recordings(rows, no_test, recorded),
        *_carried(rows, defined),
        *_left(rows),
        *_not_recorded(rows, entries, scenarios),
        *_seam_entries(rows, entries),
    ]
