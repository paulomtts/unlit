"""Guard: every findings entry of the engine test map ends in a statement of what closes it."""

import re
from pathlib import Path

import pytest

PROJECT = Path(__file__).parents[2]
MAPS = "docs/project/engine-test-map"

_SECTION = re.compile(r"## (?:Findings|Milestone \d+: findings)(?: \(.*\))?")
_ENTRY = re.compile(r"\d+\. |- ")
_SENTENCE_END = re.compile(r"(?<=[.!?])(?:\*\*)?\s+(?=[A-Z`*])")
_LINKS = re.compile(r"(?<=\.)(?:\s+\[[^\]]+\]\([^)\s]+\))+\.?\s*$")
_ENDS = r"(?=$|[.,:;]| \()"
_CLOSING = re.compile(
    r"Closed by card `[0-9a-f]{8}`" + _ENDS + ".*"
    r"|Closed by .*\]\([^)\s]*engine-deviations\.md(?:#[^)\s]*)?\)\.?"
    r"|Milestones? [345](?: and [345])*" + _ENDS + ".*"
    r"|Milestone \d+, the maintainer's call" + _ENDS + ".*"
    r"|None, by design" + _ENDS + ".*"
)


def _sections(text: str) -> list[list[tuple[int, str]]]:
    """Every findings section of a map's text, as its lines after the heading, each with its 1-based number."""
    sections: list[list[tuple[int, str]]] = []
    inside = False
    for number, line in enumerate(text.splitlines(), start=1):
        if line.startswith("## "):
            inside = _SECTION.fullmatch(line.rstrip()) is not None
            if inside:
                sections.append([])
        elif inside:
            sections[-1].append((number, line))
    return sections


def _entries(section: list[tuple[int, str]]) -> list[tuple[int, str]]:
    """Every entry of a findings section, as the line it starts on and its text joined into one line."""
    entries: list[tuple[int, list[str]]] = []
    current: list[str] | None = None
    for number, line in section:
        start = _ENTRY.match(line)
        if start is not None:
            current = [line[start.end():].strip()]
            entries.append((number, current))
        elif not line.strip() or line.startswith("#"):
            current = None
        elif current is not None:
            current.append(line.strip())
    return [(number, " ".join(lines)) for number, lines in entries]


def _closes(text: str) -> bool:
    """Whether an entry's last sentence, less the links after it, is a closing statement and nothing else."""
    return _CLOSING.fullmatch(_LINKS.sub("", _SENTENCE_END.split(text)[-1])) is not None


def _map_problems(name: str, text: str) -> list[str]:
    """The report lines of one map."""
    where = f"{MAPS}/{name}"
    sections = _sections(text)
    if not sections:
        return [f"{where}: no Findings section"]
    return [f"{where}:{number}: finding names no closing"
            for section in sections for number, entry in _entries(section) if not _closes(entry)]


def _problems(maps: dict[str, str]) -> list[str]:
    """Every map with no findings section and every findings entry with no closing, as sorted, distinct report lines."""
    return sorted({problem for name, text in maps.items() for problem in _map_problems(name, text)})


def test_every_finding_names_what_closes_it():
    maps = {path.name: path.read_text() for path in (PROJECT / MAPS).glob("*.md")}
    problems = _problems(maps)
    assert problems == [], "\n".join(problems)


_F = "## Findings\n\n"
_AT_3 = [f"{MAPS}/m.md:3: finding names no closing"]


@pytest.mark.parametrize("maps, problems", [
    pytest.param({"m.md": _F + "1. A gap. Closed by card `67137ec6`.\n"}, [],
                 id="an entry closed by a card id passes"),
    pytest.param({"m.md": _F + "1. A gap. Closed by card 03.2.1.3.\n"}, _AT_3,
                 id="closed by a dotted card number with no backticked id is reported"),
    pytest.param({"m.md": _F + "1. A gap. Closed by `6e3be04`: both agree now; see [engine-deviations.md](../engine-deviations.md).\n"}, [],
                 id="closed by with a link to engine-deviations.md passes"),
    pytest.param({"m.md": _F + "1. A gap. Closed by `L::test_a`.\n"}, _AT_3,
                 id="closed by a test with no link to engine-deviations.md is reported"),
    pytest.param({"m.md": _F + "1. A gap. Milestone 4.\n"}, [],
                 id="a later milestone passes"),
    pytest.param({"m.md": _F + "1. A gap. Milestones 3 and 5.\n"}, [],
                 id="two later milestones pass"),
    pytest.param({"m.md": _F + "1. A gap. Milestone 5, when a writer runs beside readers.\n"}, [],
                 id="a later milestone followed by when it closes passes"),
    pytest.param({"m.md": _F + "1. A gap. Milestone 4 will not fix this.\n"}, _AT_3,
                 id="a milestone closing that is the start of a longer sentence is reported"),
    pytest.param({"m.md": _F + "1. A gap. Closed by card `67137ec6` is pending.\n"}, _AT_3,
                 id="a card closing that is the start of a longer sentence is reported"),
    pytest.param({"m.md": _F + "1. A gap. Milestone 2, the maintainer's call is open.\n"}, _AT_3,
                 id="the maintainer's call that is the start of a longer sentence is reported"),
    pytest.param({"m.md": _F + "1. A gap. None, by design chosen later.\n"}, _AT_3,
                 id="none by design that is the start of a longer sentence is reported"),
    pytest.param({"m.md": _F + "1. A gap. Milestone 4: the loader brings it.\n"}, [],
                 id="a milestone closing followed by a colon and its reason passes"),
    pytest.param({"m.md": "## Findings (continued)\n\n1. A gap.\n"}, _AT_3,
                 id="an entry under a findings heading with a parenthesis is read"),
    pytest.param({"m.md": "## Findings (continued)\n\n1. A gap. Milestone 4.\n"}, [],
                 id="a closed entry under a findings heading with a parenthesis passes"),
    pytest.param({"m.md": "## Findings of the loader\n\n1. A gap.\n"}, [f"{MAPS}/m.md: no Findings section"],
                 id="a heading that only starts with findings is not a findings section"),
    pytest.param({"m.md": _F + "1. A gap. Milestone 2.\n"}, _AT_3,
                 id="milestone 2 alone is reported"),
    pytest.param({"m.md": _F + "1. A gap. Milestone 50.\n2. A gap. Milestone 2, as in am.\n"},
                 [f"{MAPS}/m.md:3: finding names no closing", f"{MAPS}/m.md:4: finding names no closing"],
                 id="milestone 50 and milestone 2 without the maintainer's call are reported"),
    pytest.param({"m.md": _F + "1. A gap. Milestone 2, the maintainer's call.\n"}, [],
                 id="the maintainer's call passes"),
    pytest.param({"m.md": _F + "1. A choice. None, by design (a reason).\n"}, [],
                 id="none by design with a reason passes"),
    pytest.param({"m.md": _F + "1. A gap. None.\n"}, _AT_3,
                 id="a bare none is reported"),
    pytest.param({"m.md": _F + "1. A gap. Flagged for the maintainer.\n"}, _AT_3,
                 id="flagged for the maintainer is reported"),
    pytest.param({"m.md": _F + "1. A gap left for milestone 5.\n"}, _AT_3,
                 id="a milestone in lower case is reported"),
    pytest.param({"m.md": _F + "1. Closed by card `67137ec6`. The five tests stay.\n"}, _AT_3,
                 id="a closing followed by another sentence is reported"),
    pytest.param({"m.md": _F + "1. A gap. Milestone 5. [test_dag.md, Finding 1](test_dag.md#findings)\n"}, [],
                 id="a link after the closing passes"),
    pytest.param({"m.md": _F + "1. A gap. Milestone 5. `x` stays open.\n"}, _AT_3,
                 id="a backticked sentence after the closing is reported"),
    pytest.param({"m.md": _F + "1. A choice. None, by design (design l. 172).\n2. Left as in design l. 172.\n"},
                 [f"{MAPS}/m.md:4: finding names no closing"],
                 id="an abbreviation followed by a number does not end the sentence"),
    pytest.param({"m.md": _F + "1. **A lead.** None, by design.\n"}, [],
                 id="a bold lead followed by the closing passes"),
    pytest.param({"m.md": _F + "1. **A lead that is the whole entry.**\n"}, _AT_3,
                 id="a bold lead that is the whole entry is reported"),
    pytest.param({"m.md": _F + "1. A gap that\n   wraps. Milestone\n   4.\n"}, [],
                 id="a closing wrapped over indented continuation lines passes"),
    pytest.param({"m.md": _F + "1. A gap that\n   wraps.\n"}, _AT_3,
                 id="a wrapped entry with no closing is reported at its first line"),
    pytest.param({"m.md": _F + "1. A gap that\nwraps lazily. Milestone 4.\n"}, [],
                 id="an unindented lazy continuation belongs to the entry"),
    pytest.param({"m.md": _F + "- A gap. Milestone 4.\n- Another gap.\n"}, [f"{MAPS}/m.md:4: finding names no closing"],
                 id="a bullet entry is read like a numbered one"),
    pytest.param({"m.md": _F + "None. Nothing in this map is open.\n"}, [],
                 id="a findings section with only a none paragraph passes"),
    pytest.param({"m.md": _F + "The findings of the milestone.\n\n**test_x.md**\n\n1. A gap. Milestone 4.\n"}, [],
                 id="a lead paragraph and a bold map name are not entries"),
    pytest.param({"m.md": _F + "1. A gap. Milestone 4.\n\n## Tests\n\n1. Not a finding.\n"}, [],
                 id="a numbered list under the next heading is not read"),
    pytest.param({"m.md": _F + "1. A gap. Milestone 4.\n\n### Milestone-wide findings\n\n1. A wide gap.\n"},
                 [f"{MAPS}/m.md:7: finding names no closing"],
                 id="an entry under a milestone-wide subheading is read"),
    pytest.param({"m.md": "## Milestone 2: findings\n\n1. A gap.\n"}, _AT_3,
                 id="an entry of a milestone findings section is read"),
    pytest.param({"m.md": _F + "1. A gap. Milestone 4.\n\n## Milestone 2: the files mapped\n\n1. Not a finding.\n\n"
                          "## Milestone 2: findings\n\n1. A gap.\n"},
                 [f"{MAPS}/m.md:11: finding names no closing"],
                 id="a section between two findings sections is not read"),
    pytest.param({"m.md": _F + "1. A gap. Closed by `S::t`; see [engine-deviations.md](../engine-deviations.md). [test_store.md, Finding\n"
                          "   11](test_store.md#findings)\n"}, [],
                 id="a link wrapped after a deviation closing passes"),
    pytest.param({"m.md": "# A map\n\n## Tests\n"}, [f"{MAPS}/m.md: no Findings section"],
                 id="a map with no findings section is reported"),
    pytest.param({"m.md": ""}, [f"{MAPS}/m.md: no Findings section"],
                 id="an empty map is reported as having no findings section"),
    pytest.param({"b.md": _F + "1. A gap.\n2. Another gap.\n", "a.md": _F + "1. A gap.\n"},
                 [f"{MAPS}/a.md:3: finding names no closing", f"{MAPS}/b.md:3: finding names no closing",
                  f"{MAPS}/b.md:4: finding names no closing"],
                 id="problems of two maps come back sorted and each once"),
])
def test_the_findings_reader_reads_every_entry_and_reports_each_without_a_closing(maps, problems):
    assert _problems(maps) == problems
