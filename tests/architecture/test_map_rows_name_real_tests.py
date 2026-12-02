"""Guard: every row of the engine test map whose verdict is not `left` names tests that exist."""

import ast
import re
from pathlib import Path

import pytest

PROJECT = Path(__file__).parents[2]
MAPS = "docs/project/engine-test-map"

_NAME = r"[A-Za-z_]\w*"
_REFERENCE = re.compile(
    r"(?:(?P<path>(?<![\w/])tests/[\w/]+\.py)|(?P<base>(?<![\w/])test_\w+\.py)|(?P<alias>(?<![\w/])[A-Z]{1,2}))"
    rf"::(?P<first>{_NAME})(?:::(?P<second>{_NAME}))?"
)
_ALIAS = re.compile(r"`(?P<alias>[A-Z]{1,2})`(?: is)? `(?P<path>tests/[\w/]+\.py)`")
_AS_IN = re.compile(r"Abbreviations: as in \[(?P<other>[^\]]+\.md)\]")


def _own_aliases(text: str) -> dict[str, str]:
    """The aliases a map's text defines, each to the file it stands for."""
    return {found["alias"]: found["path"] for found in _ALIAS.finditer(re.sub(r"\s+", " ", text))}


def _cells(line: str) -> list[str]:
    """A table line's cells, each stripped of whitespace and backticks."""
    return [cell.strip().replace("`", "") for cell in line.strip().removeprefix("|").removesuffix("|").split("|")]


def _tables(text: str) -> list[list[tuple[int, str]]]:
    """Every run of consecutive table lines, each line with its 1-based number."""
    runs: list[list[tuple[int, str]]] = []
    previous = False
    for number, line in enumerate(text.splitlines(), start=1):
        is_table = line.startswith("|")
        if is_table and not previous:
            runs.append([])
        if is_table:
            runs[-1].append((number, line))
        previous = is_table
    return runs


def _defines(tree: ast.Module, first: str, second: str | None) -> bool:
    """Whether a parsed test file defines the function `first`, or the method `second` of the class `first`."""
    if second is None:
        return any(isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef) and node.name == first for node in ast.walk(tree))
    return any(
        isinstance(node, ast.ClassDef) and node.name == first and any(
            isinstance(inner, ast.FunctionDef | ast.AsyncFunctionDef) and inner.name == second for inner in ast.walk(node))
        for node in tree.body)


def _reason(found: re.Match[str], aliases: dict[str, str], tests: dict[str, str]) -> str | None:
    """Why a reference does not resolve to a defined test, or None when it does."""
    path = found["path"]
    if found["alias"]:
        path = aliases.get(found["alias"])
        if path is None:
            return f"alias {found['alias']} is not defined"
    if found["base"]:
        named = [each for each in tests if each.rsplit("/", 1)[-1] == found["base"]]
        if not named:
            return f"no file named {found['base']} under tests/"
        if len(named) > 1:
            return f"{found['base']} names several files under tests/"
        path = named[0]
    if path not in tests:
        return f"no file {path}"
    try:
        tree = ast.parse(tests[path])
    except SyntaxError:
        return f"{path} does not parse"
    if _defines(tree, found["first"], found["second"]):
        return None
    if found["second"]:
        return f"no method {found['first']}.{found['second']} in {path}"
    return f"no function {found['first']} in {path}"


def _map_problems(name: str, maps: dict[str, str], tests: dict[str, str]) -> list[str]:
    """The report lines of one map."""
    text = maps[name]
    where = f"{MAPS}/{name}"
    problems: list[str] = []
    aliases: dict[str, str] = {}
    for number, line in enumerate(text.splitlines(), start=1):
        for found in _AS_IN.finditer(line):
            other = found["other"]
            if other in maps:
                aliases.update(_own_aliases(maps[other]))
            else:
                problems.append(f"{where}:{number}: Abbreviations: as in {other}: no such map")
    aliases.update(_own_aliases(text))
    for table in _tables(text):
        header = _cells(table[0][1])
        if "unlit test" not in header:
            continue
        for number, line in table[2:]:
            row = dict(zip(header, _cells(line), strict=False))
            if row.get("verdict", "").lower() == "left":
                continue
            for found in _REFERENCE.finditer(row.get("unlit test", "")):
                reason = _reason(found, aliases, tests)
                if reason is not None:
                    problems.append(f"{where}:{number}: {found[0]}: {reason}")
    return problems


def _problems(maps: dict[str, str], tests: dict[str, str]) -> list[str]:
    """Every reference of a checked row that names no defined test, as sorted, distinct report lines."""
    return sorted({problem for name in maps for problem in _map_problems(name, maps, tests)})


def test_every_map_row_names_a_test_that_exists():
    maps = {path.name: path.read_text() for path in (PROJECT / MAPS).glob("*.md")}
    tests = {path.relative_to(PROJECT).as_posix(): path.read_text() for path in (PROJECT / "tests").rglob("*.py")}
    problems = _problems(maps, tests)
    assert problems == [], "\n".join(problems)


_HEAD = "| `am` test | verdict | `unlit` test | note |\n|---|---|---|---|\n"
_B = "tests/a/test_b.py"
_C = {_B: "def test_c():\n    pass\n"}


@pytest.mark.parametrize("maps, tests, problems", [
    pytest.param({"m.md": _HEAD + "| `x:1` | moved | `tests/a/test_b.py::test_c` | |\n"}, _C, [],
                 id="a full reference to a defined function passes"),
    pytest.param({"m.md": _HEAD + "| `x:1` | moved | `tests/a/test_b.py::test_d` | |\n"}, _C,
                 [f"{MAPS}/m.md:3: tests/a/test_b.py::test_d: no function test_d in tests/a/test_b.py"],
                 id="a full reference whose function is missing is reported"),
    pytest.param({"m.md": _HEAD + "| `x:1` | moved | `tests/a/test_b.py::test_c` | |\n"}, {},
                 [f"{MAPS}/m.md:3: tests/a/test_b.py::test_c: no file tests/a/test_b.py"],
                 id="a full reference to a missing file is reported"),
    pytest.param({"m.md": _HEAD + "| `x:1` | Left | `tests/a/test_b.py::test_c` | |\n"}, {}, [],
                 id="a left row's missing reference is not reported"),
    pytest.param({"m.md": _HEAD + "| `x:1` | reshaped | `tests/a/test_b.py::test_c[one, two]` | |\n"}, _C, [],
                 id="a parametrised id after the function passes"),
    pytest.param({"m.md": _HEAD + "| `x:1` | reshaped | `tests/a/test_b.py::test_c`, `tests/a/test_b.py::test_d` | |\n"}, _C,
                 [f"{MAPS}/m.md:3: tests/a/test_b.py::test_d: no function test_d in tests/a/test_b.py"],
                 id="of two references in one cell only the missing one is reported"),
    pytest.param({"m.md": "Abbreviations: `R` is `tests/a/test_b.py`.\n\n" + _HEAD + "| `x:1` | moved | `R::test_c` | |\n"}, _C, [],
                 id="an alias defined with is resolves"),
    pytest.param({"m.md": "`D` is `tests/a/test_d.py`, `B`\n`tests/a/test_b.py`.\n\n" + _HEAD + "| `x:1` | moved | `B::test_c` | |\n"},
                 _C, [], id="an alias of the comma list whose definition wraps a line resolves"),
    pytest.param({"a.md": "`R` is `tests/a/test_b.py`.\n", "b.md": _HEAD + "| `x:1` | moved | `R::test_c` | |\n"}, _C,
                 [f"{MAPS}/b.md:3: R::test_c: alias R is not defined"],
                 id="an alias defined in another map is reported as not defined"),
    pytest.param({"a.md": "`R` is `tests/a/test_b.py`.\n",
                  "b.md": "Abbreviations: as in [a.md](a.md#tests).\n\n" + _HEAD + "| `x:1` | moved | `R::test_c` | |\n"}, _C, [],
                 id="an alias taken by abbreviations as in another map resolves"),
    pytest.param({"b.md": "Abbreviations: as in [a.md](a.md#tests).\n"}, {},
                 [f"{MAPS}/b.md:1: Abbreviations: as in a.md: no such map"],
                 id="abbreviations as in a map that does not exist is reported"),
    pytest.param({"m.md": _HEAD + "| `x:1` | moved | `test_b.py::test_c` | |\n"}, {},
                 [f"{MAPS}/m.md:3: test_b.py::test_c: no file named test_b.py under tests/"],
                 id="a basename no file has is reported"),
    pytest.param({"m.md": _HEAD + "| `x:1` | moved | `test_b.py::test_c` | |\n"}, _C, [],
                 id="a basename one file has resolves"),
    pytest.param({"m.md": _HEAD + "| `x:1` | moved | `test_b.py::test_c` | |\n"}, {**_C, "tests/z/test_b.py": "def test_c():\n    pass\n"},
                 [f"{MAPS}/m.md:3: test_b.py::test_c: test_b.py names several files under tests/"],
                 id="a basename two files have is reported"),
    pytest.param({"m.md": _HEAD + "| `x:1` | moved | `tests/a/test_b.py::test_c` | |\n"},
                 {**_C, "tests/z/test_b.py": "def test_c():\n    pass\n"}, [],
                 id="a basename inside a full path is read only as the path"),
    pytest.param({"m.md": _HEAD + "| `x:1` | moved | `tests/a/test_b.py::TestB::test_c` | |\n"},
                 {_B: "class TestB:\n    def test_c(self):\n        pass\n"}, [],
                 id="a class and method reference resolves when the class has the method"),
    pytest.param({"m.md": _HEAD + "| `x:1` | moved | `tests/a/test_b.py::TestB::test_d` | |\n"},
                 {_B: "class TestB:\n    def test_c(self):\n        pass\n"},
                 [f"{MAPS}/m.md:3: tests/a/test_b.py::TestB::test_d: no method TestB.test_d in tests/a/test_b.py"],
                 id="a class and method reference is reported when the class lacks the method"),
    pytest.param({"m.md": _HEAD + "| `x:1` | moved | `tests/a/test_b.py::test_c` | |\n"},
                 {_B: "class TestB:\n    def test_c(self):\n        pass\n"}, [],
                 id="a method of a class satisfies a reference to the function alone"),
    pytest.param({"m.md": "| verdict | `unlit` test |\n|---|---|\n| carried | `tests/a/test_b.py::test_c` |\n"}, {},
                 [f"{MAPS}/m.md:3: tests/a/test_b.py::test_c: no file tests/a/test_b.py"],
                 id="a table with no am test column and the verdict first is checked"),
    pytest.param({"m.md": "| `unlit` test | what it pins |\n|---|---|\n| `tests/a/test_b.py::test_c` | x |\n"}, {},
                 [f"{MAPS}/m.md:3: tests/a/test_b.py::test_c: no file tests/a/test_b.py"],
                 id="every row of a test table with no verdict column is checked"),
    pytest.param({"m.md": "| `am` name | `unlit` place |\n|---|---|\n| `x` | `tests/a/test_b.py::test_c` |\n"}, {}, [],
                 id="a table with no unlit test column is not read"),
    pytest.param({"m.md": _HEAD + "| `x:1` | moved | `tests/a/test_b.py::test_c` | |\n"}, {_B: "def test_c(:\n"},
                 [f"{MAPS}/m.md:3: tests/a/test_b.py::test_c: tests/a/test_b.py does not parse"],
                 id="a test file that does not parse is reported"),
    pytest.param({"m.md": _HEAD + "| `x:1` | moved | `XYZ::test_c`, `tests/R::test_c` | |\n"}, {}, [],
                 id="a longer upper-case word or a path segment is not read as an alias"),
    pytest.param({"m.md": _HEAD + "| `x:1` | moved | | |\n| `x:2` | carried |\n"}, {}, [],
                 id="a checked row with an empty or missing unlit test cell passes"),
    pytest.param({"b.md": _HEAD + "| `x:1` | moved | `tests/a/test_b.py::test_c`, `tests/a/test_b.py::test_c[x]` | |\n",
                  "a.md": _HEAD + "| `x:1` | moved | `tests/a/test_b.py::test_d` | |\n"}, {},
                 [f"{MAPS}/a.md:3: tests/a/test_b.py::test_d: no file tests/a/test_b.py",
                  f"{MAPS}/b.md:3: tests/a/test_b.py::test_c: no file tests/a/test_b.py"],
                 id="a problem repeated on one row is reported once and two maps come back sorted"),
])
def test_the_map_reader_finds_every_reference_and_reports_each_problem(maps, tests, problems):
    assert _problems(maps, tests) == problems
