"""Guard: no test outside `tests/scenario/` asserts on the wall clock, and none waits on it outside `wait_until`."""

import ast
from collections.abc import Iterator
from pathlib import Path

import pytest

PROJECT = Path(__file__).parents[2]
FROZEN = "tests/scenario/"
HELPER_FILE = "tests/modules/runstore/wait.py"
HELPER = "wait_until"

_READS = "assert reads the wall clock"
_BUDGET = "assert compares a duration with a literal budget"
_LOOP = f"deadline loop outside {HELPER}"
_CLOCK_FUNCTIONS = frozenset({"monotonic", "monotonic_ns", "perf_counter", "perf_counter_ns", "time", "time_ns"})
_NOW = frozenset({"now", "utcnow", "today"})
_DURATIONS = frozenset({"elapsed", "duration"})
_DURATION_SUFFIXES = ("_seconds", "_elapsed", "_duration")
_FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)


def _clocks(tree: ast.Module) -> dict[str, str]:
    """Every name the file's imports bind to the clock, anywhere in it, mapped to its kind.

    The kinds are `time` (the time module), `clock` (a clock function of it), `datetime` (the datetime module) and
    `class` (its `datetime` or `date` class).
    """
    clocks: dict[str, str] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            clocks.update({alias.asname or alias.name: alias.name for alias in node.names
                           if alias.name in ("time", "datetime")})
        elif isinstance(node, ast.ImportFrom) and node.module == "time":
            clocks.update({alias.asname or alias.name: "clock" for alias in node.names
                           if alias.name in _CLOCK_FUNCTIONS})
        elif isinstance(node, ast.ImportFrom) and node.module == "datetime":
            clocks.update({alias.asname or alias.name: "class" for alias in node.names
                           if alias.name in ("datetime", "date")})
    return clocks


def _reads_clock(call: ast.Call, clocks: dict[str, str]) -> bool:
    """Whether a call reads the clock through one of the file's clock names."""
    function = call.func
    if isinstance(function, ast.Name):
        return clocks.get(function.id) == "clock"
    if not isinstance(function, ast.Attribute):
        return False
    owner = function.value
    if isinstance(owner, ast.Name):
        kind = clocks.get(owner.id)
        return (kind == "time" and function.attr in _CLOCK_FUNCTIONS) or (kind == "class" and function.attr in _NOW)
    return (isinstance(owner, ast.Attribute) and isinstance(owner.value, ast.Name)
            and clocks.get(owner.value.id) == "datetime"
            and ((owner.attr == "datetime" and function.attr in _NOW)
                 or (owner.attr == "date" and function.attr == "today")))


def _dotted(node: ast.AST) -> str:
    """The dotted name of a name or of an attribute chain on a name (`self.start`), else the empty string."""
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        owner = _dotted(node.value)
        return f"{owner}.{node.attr}" if owner else ""
    return ""


def _clocked(expression: ast.AST, clocks: dict[str, str], tainted: frozenset[str]) -> bool:
    """Whether an expression holds a clock read or a clock-tainted name or attribute."""
    return any((isinstance(node, ast.Call) and _reads_clock(node, clocks))
               or (isinstance(node, (ast.Name, ast.Attribute)) and _dotted(node) in tainted)
               for node in ast.walk(expression))


def _is_duration(node: ast.expr) -> bool:
    """Whether an operand is a name or attribute named like a duration."""
    name = node.id if isinstance(node, ast.Name) else node.attr if isinstance(node, ast.Attribute) else ""
    return name in _DURATIONS or name.endswith(_DURATION_SUFFIXES)


def _is_number(node: ast.expr) -> bool:
    """Whether an operand is an int or float literal, not a bool, optionally negated."""
    inner = node.operand if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub) else node
    return isinstance(inner, ast.Constant) and type(inner.value) in (int, float)


def _is_budget(compare: ast.Compare) -> bool:
    """Whether a comparison caps a duration-named operand with a number literal: `elapsed < 2`, `2 > elapsed`.

    A floor (`duration > 0`, `poll_seconds >= 1`) is not a budget.
    """
    operands = [compare.left, *compare.comparators]
    return any((isinstance(operator, (ast.Lt, ast.LtE)) and _is_duration(left) and _is_number(right))
               or (isinstance(operator, (ast.Gt, ast.GtE)) and _is_number(left) and _is_duration(right))
               for operator, left, right in zip(compare.ops, operands[:-1], operands[1:], strict=True))


def _budgeted(expression: ast.AST) -> bool:
    """Whether an expression holds a budget comparison."""
    return any(isinstance(node, ast.Compare) and _is_budget(node) for node in ast.walk(expression))


def _own(scope: ast.AST) -> list[ast.AST]:
    """Every node of a scope, a nested function's node included but not what is inside it."""
    nodes: list[ast.AST] = []
    pending = list(ast.iter_child_nodes(scope))
    while pending:
        node = pending.pop()
        nodes.append(node)
        if not isinstance(node, _FUNCTIONS):
            pending.extend(ast.iter_child_nodes(node))
    return nodes


def _names(target: ast.expr) -> frozenset[str]:
    """The names a target binds: a name, an attribute chain on a name, or those inside a tuple, list or starred target."""
    if isinstance(target, (ast.Name, ast.Attribute)):
        return frozenset({_dotted(target)} - {""})
    if isinstance(target, (ast.Tuple, ast.List)):
        return frozenset(name for element in target.elts for name in _names(element))
    if isinstance(target, ast.Starred):
        return _names(target.value)
    return frozenset()


def _bindings(nodes: list[ast.AST]) -> list[tuple[frozenset[str], ast.expr]]:
    """Every assignment, `for` target and `with` target of a scope, as the names it binds and the value bound to them."""
    bindings: list[tuple[frozenset[str], ast.expr]] = []
    for node in nodes:
        if isinstance(node, ast.Assign):
            bindings.append((frozenset(name for target in node.targets for name in _names(target)), node.value))
        elif isinstance(node, (ast.AnnAssign, ast.AugAssign, ast.NamedExpr)) and node.value is not None:
            bindings.append((_names(node.target), node.value))
        elif isinstance(node, (ast.For, ast.AsyncFor)):
            bindings.append((_names(node.target), node.iter))
        elif isinstance(node, (ast.With, ast.AsyncWith)):
            bindings.extend((_names(item.optional_vars), item.context_expr)
                            for item in node.items if item.optional_vars is not None)
    return bindings


def _taint(bindings: list[tuple[frozenset[str], ast.expr]], clocks: dict[str, str],
           tainted: frozenset[str]) -> frozenset[str]:
    """The tainted names, grown by every binding whose value is clocked until no new name is added."""
    grown = tainted.union(*(names for names, value in bindings if _clocked(value, clocks, tainted)))
    return tainted if grown == tainted else _taint(bindings, clocks, grown)


def _offences(nodes: list[ast.AST], clocks: dict[str, str], tainted: frozenset[str]) -> Iterator[tuple[int, str]]:
    """Every offence among a scope's own nodes, as its line and message."""
    for node in nodes:
        if isinstance(node, ast.Assert) and _clocked(node.test, clocks, tainted):
            yield node.lineno, _READS
        elif isinstance(node, ast.Assert) and _budgeted(node.test):
            yield node.lineno, _BUDGET
        elif isinstance(node, ast.While) and _clocked(node.test, clocks, tainted):
            yield node.lineno, _LOOP


def _rebound(function: ast.FunctionDef | ast.AsyncFunctionDef, bindings: list[tuple[frozenset[str], ast.expr]]) -> frozenset[str]:
    """The plain names a function takes as a parameter or binds as a local."""
    arguments = function.args
    parameters = [*arguments.posonlyargs, *arguments.args, *arguments.kwonlyargs, arguments.vararg, arguments.kwarg]
    return frozenset(argument.arg for argument in parameters if argument is not None) | frozenset(
        name for names, _ in bindings for name in names if "." not in name)


def _scope_offences(scope: ast.AST, clocks: dict[str, str], inherited: frozenset[str],
                    exempt: list[ast.AST]) -> Iterator[tuple[int, str]]:
    """Every offence of a scope and of the functions nested in it, those in `exempt` and inside them left out."""
    nodes = _own(scope)
    bindings = _bindings(nodes)
    shadowed = _rebound(scope, bindings) if isinstance(scope, _FUNCTIONS) else frozenset()
    tainted = _taint(bindings, clocks, frozenset(name for name in inherited if name.split(".")[0] not in shadowed))
    yield from _offences(nodes, clocks, tainted)
    for node in nodes:
        if isinstance(node, _FUNCTIONS) and not any(node is helper for helper in exempt):
            yield from _scope_offences(node, clocks, tainted, exempt)


def _file_offences(key: str, source: str) -> Iterator[tuple[int, str]]:
    """Every offence of one scanned file, the top-level `wait_until` of the helper file left out."""
    tree = ast.parse(source)
    exempt: list[ast.AST] = [node for node in tree.body if isinstance(node, _FUNCTIONS) and node.name == HELPER
                             and key == HELPER_FILE]
    return _scope_offences(tree, _clocks(tree), frozenset(), exempt)


def _problems(files: dict[str, str]) -> list[str]:
    """Every offence of the scanned files, as sorted, distinct report lines `<key>:<line>: <message>`."""
    found = {(key, line, message) for key, source in files.items() for line, message in _file_offences(key, source)}
    return [f"{key}:{line}: {message}" for key, line, message in sorted(found)]


def _scanned() -> dict[str, str]:
    """Every `*.py` file under `tests/` but `tests/scenario/`, keyed by its path from the repository root."""
    paths = ((path.relative_to(PROJECT).as_posix(), path) for path in (PROJECT / "tests").rglob("*.py"))
    return {key: path.read_text() for key, path in paths if not key.startswith(FROZEN)}


def test_no_test_asserts_on_the_wall_clock():
    problems = _problems(_scanned())
    assert problems == [], "\n".join(problems)


_T = "tests/t.py"
_W = HELPER_FILE
_LOOP_BODY = (
    "    deadline = time.monotonic() + 5\n"
    "    while time.monotonic() < deadline:\n"
    "        assert time.monotonic() < deadline\n"
)
_ENQUEUED = (
    "import time\n"
    "\n"
    "\n"
    "def _wait_enqueued(store, count):\n"
    "    deadline = time.monotonic() + TIMEOUT\n"
    "    while store.waiting < count:\n"
    "        assert time.monotonic() < deadline, f\"{count} job(s) were never enqueued\"\n"
    "        time.sleep(0.001)\n"
)


@pytest.mark.parametrize("files, problems", [
    pytest.param({_T: "import time\n\ndef test_a(start):\n    assert time.monotonic() - start < 1.0\n"},
                 [f"{_T}:4: {_READS}"],
                 id="an assert on a monotonic difference is reported as reading the wall clock"),
    pytest.param({_T: "import time\n\ndef test_a():\n    start = time.perf_counter()\n"
                      "    assert time.perf_counter() - start < 2\n"},
                 [f"{_T}:5: {_READS}"],
                 id="an assert on a perf counter difference is reported as reading the wall clock"),
    pytest.param({_T: "import time\n\ndef test_a(start):\n    elapsed = time.time() - start\n    assert elapsed < 0.5\n"},
                 [f"{_T}:5: {_READS}"],
                 id="an elapsed name from the clock under a literal budget is reported once as reading the wall clock"),
    pytest.param({_T: "def test_a(elapsed):\n    assert elapsed < 0.5\n"},
                 [f"{_T}:2: {_BUDGET}"],
                 id="an elapsed parameter under a literal budget is reported as a literal budget"),
    pytest.param({_T: "def test_a(run):\n    assert run.duration <= 2\n"},
                 [f"{_T}:2: {_BUDGET}"],
                 id="a duration attribute under a literal budget is reported as a literal budget"),
    pytest.param({_T: "def test_a(poll_seconds):\n    assert 0 < poll_seconds < 1\n"},
                 [f"{_T}:2: {_BUDGET}"],
                 id="a seconds name inside a chained comparison is reported as a literal budget"),
    pytest.param({_T: "def test_a(timeout_seconds):\n    assert -1 > timeout_seconds\n"},
                 [f"{_T}:2: {_BUDGET}"],
                 id="a seconds name under a negative literal is reported as a literal budget"),
    pytest.param({_T: "def test_a(run):\n    assert run.duration > 0\n"},
                 [],
                 id="a duration over a literal floor is not a budget"),
    pytest.param({_T: "def test_a(settings):\n    assert settings.poll_seconds >= 1\n"},
                 [],
                 id="a seconds name at or over a literal floor is not a budget"),
    pytest.param({_T: "import time\n\nclass TestA:\n    def test_a(self):\n        self.start = time.monotonic()\n"
                      "        assert self.start > 0\n"},
                 [f"{_T}:6: {_READS}"],
                 id="a clock stored on an attribute and asserted through it is reported"),
    pytest.param({_T: "import time\n\ndef test_a():\n    for stamp in [time.monotonic()]:\n        assert stamp > 0\n"},
                 [f"{_T}:5: {_READS}"],
                 id="a clock bound by a for target and asserted is reported"),
    pytest.param({_T: "import time\n\ndef test_a(lock):\n    with lock(time.monotonic()) as stamp:\n"
                      "        assert stamp > 0\n"},
                 [f"{_T}:5: {_READS}"],
                 id="a clock bound by a with target and asserted is reported"),
    pytest.param({_T: "import time\n\ndef test_a():\n    deadline = time.monotonic() + 5\n\n"
                      "    def check(deadline):\n        assert deadline.is_set()\n"},
                 [],
                 id="a nested parameter that shadows a tainted name is not reported"),
    pytest.param({_T: "import time\n\ndef test_a(event):\n    deadline = time.monotonic() + 5\n\n"
                      "    def check():\n        deadline = event\n        assert deadline.is_set()\n"},
                 [],
                 id="a nested local that shadows a tainted name is not reported"),
    pytest.param({_T: "from datetime import UTC, datetime\n\ndef test_a():\n    before = datetime.now(UTC)\n"
                      "    assert (datetime.now(UTC) - before).total_seconds() < 1\n"},
                 [f"{_T}:5: {_READS}"],
                 id="an assert on a datetime now difference is reported as reading the wall clock"),
    pytest.param({_T: "import datetime as dt\n\ndef test_a(t):\n    assert dt.datetime.now() > t\n"},
                 [f"{_T}:4: {_READS}"],
                 id="now through an aliased datetime module is reported as reading the wall clock"),
    pytest.param({_T: "from time import monotonic as clock\n\ndef test_a(deadline):\n    assert clock() < deadline\n"},
                 [f"{_T}:4: {_READS}"],
                 id="an aliased monotonic function is reported as reading the wall clock"),
    pytest.param({_T: "import time as t\n\ndef test_a(deadline):\n    while t.monotonic() < deadline:\n        pass\n"},
                 [f"{_T}:4: {_LOOP}"],
                 id="a loop on an aliased time module is reported as a deadline loop"),
    pytest.param({_T: _ENQUEUED},
                 [f"{_T}:7: {_READS}"],
                 id="the enqueued wait of today is reported once at its assert as reading the wall clock"),
    pytest.param({_T: "import time\n\ndef test_a():\n" + _LOOP_BODY},
                 [f"{_T}:5: {_LOOP}", f"{_T}:6: {_READS}"],
                 id="a deadline loop in a test is reported as a deadline loop"),
    pytest.param({_W: "import time\n\ndef wait_until():\n" + _LOOP_BODY},
                 [],
                 id="the loop inside wait_until of the helper file is not reported"),
    pytest.param({_W: "import time\n\ndef wait_for():\n" + _LOOP_BODY},
                 [f"{_W}:5: {_LOOP}", f"{_W}:6: {_READS}"],
                 id="the loop inside another function of the helper file is reported"),
    pytest.param({_T: "import time\n\ndef wait_until():\n" + _LOOP_BODY},
                 [f"{_T}:5: {_LOOP}", f"{_T}:6: {_READS}"],
                 id="the loop inside a wait_until of another file is reported"),
    pytest.param({_T: "import time\n\ndef test_a():\n    start = time.monotonic()\n\n    def check():\n"
                      "        assert start > 0\n"},
                 [f"{_T}:7: {_READS}"],
                 id="a name tainted in a test and asserted in a nested function is reported"),
    pytest.param({_T: "import time\n\ndef test_a():\n    start = time.monotonic()\n\ndef test_b(start):\n"
                      "    assert start.wait(TIMEOUT)\n"},
                 [],
                 id="a name tainted in one test is not reported when asserted in another"),
    pytest.param({_T: "def test_a(attempt):\n    assert attempt.duration == 4.5\n"},
                 [],
                 id="an equality on a duration is not reported"),
    pytest.param({_T: "def test_a():\n    assert LEASE_STALE_SECONDS == 30\n"},
                 [],
                 id="an equality on a seconds constant is not reported"),
    pytest.param({_T: "import pytest\n\ndef test_a(error):\n    assert error.elapsed == pytest.approx(12.075)\n"},
                 [],
                 id="an approximate equality on an elapsed value is not reported"),
    pytest.param({_T: "import time\n\ndef test_a(clock):\n    assert clock.monotonic() == 12.0\n"},
                 [],
                 id="a monotonic read on a fake clock object is not reported"),
    pytest.param({_T: "import time\n\ndef test_a():\n    time.tzset()\n    assert time.sleep(0) is None\n"},
                 [],
                 id="tzset and sleep are not reported"),
    pytest.param({_T: "def test_a(elapsed):\n    assert elapsed < BUDGET\n"},
                 [],
                 id="an elapsed name under a named constant is not reported"),
    pytest.param({_T: "import time\n\nSNIPPET = \"assert time.monotonic() < 1\"\n"},
                 [],
                 id="code inside a string literal is not reported"),
    pytest.param({_T: "def test_a(ready_seconds):\n    assert ready_seconds > True\n"},
                 [],
                 id="a seconds name against a bool is not reported"),
    pytest.param({_T: "def test_a():\n    import time\n    assert time.monotonic() > 0\n"},
                 [f"{_T}:3: {_READS}"],
                 id="a clock read through a function-level import is reported"),
    pytest.param({"tests/b.py": "def test_a(elapsed):\n    assert elapsed < 1\n    assert elapsed < 2\n",
                  "tests/a.py": "def test_a(elapsed):\n    assert elapsed < 1\n\n\n\n\n\n\n\n    assert elapsed < 2\n"},
                 [f"tests/a.py:2: {_BUDGET}", f"tests/a.py:10: {_BUDGET}",
                  f"tests/b.py:2: {_BUDGET}", f"tests/b.py:3: {_BUDGET}"],
                 id="offences of two files come back sorted by file and by line as a number"),
])
def test_the_wall_clock_reader_reports_each_budget_and_each_wait_outside_the_helper(files, problems):
    assert _problems(files) == problems
