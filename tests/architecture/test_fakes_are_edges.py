"""Guard: every `Fake*` class in `tests/fakes/` is an edge, a bundle of edges only, or is listed as still to remove, and an integration test
mocks by `spec=` only the edge `Reexec` or a port listed as still to move."""

import ast
from pathlib import Path

import pytest

PROJECT = Path(__file__).parents[2]
FAKES = PROJECT / "tests" / "fakes"
APPLICATION_TESTS = "tests/modules/*/application/**/*.py"

EDGES = (
    "FakeClock",
    "FakeIdSource",
    "FakeSleeper",
    "FakePolls",
    "FakeGitPort",
    "FakeCommandRunner",
    "FakeProcessLauncher",
    "FakeProbeRunner",
    "FakeDetacher",
    "FakeProcesses",
)

BUNDLES = ("FakeEdges",)

LEGACY_RUNS = (
    "FakeSubtaskWalker",
    "FakeWorkflowSteps",
    "FakeRunSettings",
    "FakeGraphRunner",
    "FakeSubtaskDriver",
    "FakeRunRecords",
    "FakeOutboxRecords",
    "FakeRunsBoard",
    "FakeRunDetacher",
    "FakeIsolationProbe",
)

LEGACY_WORKFLOW = (
    "FakeAgentLauncher",
    "FakeRecordedRuns",
    "FakeRepositoryLock",
    "FakeSubtaskEngine",
    "FakeStopCheck",
    "FakeFiles",
    "FakeDispatchFiles",
    "FakeSuiteLogs",
    "FakeScratch",
    "FakeRepoDocReader",
    "FakeRoleFiles",
)

LEGACY_SHARED = ("FakeBoardPort",)

LEGACY_HARNESS = (
    "FakeRunFolders",
    "FakeLogTail",
    "FakeProjectLocks",
)

LEGACY_BOARD = (
    "FakeCurrentProject",
    "FakeCardRepo",
    "FakeCommentRepo",
    "FakeDocumentRepo",
    "FakeIssueRepo",
    "FakeRefRepo",
    "FakeTagRepo",
    "FakeBoardLoader",
    "FakeDocumentBackups",
    "FakeSourceFiles",
    "FakeSnapshotFile",
)

LEGACY_PROJECTS = (
    "FakeProjectRepo",
    "FakeDataFolder",
)

LEGACY_PROFILE = ("FakeProfileFile",)

LEGACY_RUNSTORE = (
    "FakeStatusReader",
    "FakeRunsReader",
    "FakeEventsReader",
    "FakeLogsReader",
    "FakeWatchReader",
    "FakeControlRequests",
    "FakeRunHolds",
    "FakeRunReads",
    "FakeBackups",
    "FakeAttemptFiles",
    "FakeRepoFolders",
)

EDGE_MOCKS = ("Reexec",)

LEGACY_MOCKS = (
    "CheckpointJournal",
    "DetachFiles",
    "DocumentBackups",
    "PhaseJournal",
    "RunJournal",
    "StepJournal",
    "StoreFolders",
)

_LEGACY_TUPLES = (
    LEGACY_RUNS,
    LEGACY_WORKFLOW,
    LEGACY_SHARED,
    LEGACY_HARNESS,
    LEGACY_BOARD,
    LEGACY_PROJECTS,
    LEGACY_PROFILE,
    LEGACY_RUNSTORE,
)


def _top_level_fakes(tree: ast.Module) -> set[str]:
    """The names of the module's top-level `class` statements that start with `Fake`."""
    return {node.name for node in tree.body if isinstance(node, ast.ClassDef) and node.name.startswith("Fake")}


def _field_types(tree: ast.Module, name: str) -> set[str]:
    """The source text of every annotation of a field declared in the body of the top-level class `name`."""
    return {
        ast.unparse(statement.annotation)
        for node in tree.body
        if isinstance(node, ast.ClassDef) and node.name == name
        for statement in node.body
        if isinstance(statement, ast.AnnAssign)
    }


def _is_mock(function: ast.expr) -> bool:
    """Whether a callee is the name `Mock` or an attribute named `Mock` (`mock.Mock`, `unittest.mock.Mock`)."""
    return (isinstance(function, ast.Name) and function.id == "Mock") or (
        isinstance(function, ast.Attribute) and function.attr == "Mock")


def _spec_name(value: ast.expr) -> str:
    """The last name of a `spec=` value that is a name or an attribute, else the value's source text."""
    if isinstance(value, ast.Name):
        return value.id
    if isinstance(value, ast.Attribute):
        return value.attr
    return ast.unparse(value)


def _mock_specs(tree: ast.AST) -> set[str]:
    """The spec of every `Mock(spec=...)` call in the tree, by `_spec_name`."""
    return {
        _spec_name(keyword.value)
        for node in ast.walk(tree)
        if isinstance(node, ast.Call) and _is_mock(node.func)
        for keyword in node.keywords
        if keyword.arg == "spec"
    }


def legacy() -> set[str]:
    """Every fake listed as still to remove, across the `LEGACY_*` tuples."""
    return {name for names in _LEGACY_TUPLES for name in names}


def fake_classes() -> set[str]:
    """Every top-level `Fake*` class of the files directly in `tests/fakes/`."""
    return {name for path in FAKES.glob("*.py") for name in _top_level_fakes(ast.parse(path.read_text(encoding="utf-8")))}


def mocked_specs() -> set[str]:
    """Every spec mocked by `Mock(spec=...)` in `tests/modules/*/application/`, at any depth."""
    return {spec for path in PROJECT.glob(APPLICATION_TESTS) for spec in _mock_specs(ast.parse(path.read_text(encoding="utf-8")))}


def test_every_fake_is_an_edge_or_is_listed_as_still_to_remove():
    assert fake_classes() == set(EDGES) | legacy() | set(BUNDLES)


def test_no_fake_is_listed_twice():
    listed = [name for names in (EDGES, BUNDLES, *_LEGACY_TUPLES) for name in names]
    assert [name for name in listed if listed.count(name) > 1] == []


def test_an_integration_test_mocks_only_an_edge_or_a_port_listed_as_still_to_move():
    assert mocked_specs() - set(EDGE_MOCKS) - set(LEGACY_MOCKS) == set()


def test_every_mock_listed_as_still_to_move_is_still_mocked():
    assert set(LEGACY_MOCKS) - mocked_specs() == set()


@pytest.mark.parametrize("source, found", [
    pytest.param("class FakeX:\n    pass\n", {"FakeX"}, id="a top-level fake class"),
    pytest.param("class StoredCard:\n    pass\n", set(), id="a top-level class not named Fake"),
    pytest.param("def make():\n    class FakeY:\n        pass\n", set(), id="a fake class nested in a function"),
    pytest.param("class FakeZ:\n    class FakeInner:\n        pass\n", {"FakeZ"}, id="a fake class nested in a class"),
])
def test_a_top_level_fake_class_is_found(source, found):
    assert _top_level_fakes(ast.parse(source)) == found


@pytest.mark.parametrize("source, found", [
    pytest.param("Mock(spec=Reexec)\n", {"Reexec"}, id="a name"),
    pytest.param("Mock(spec=ports.Reexec)\n", {"Reexec"}, id="an attribute"),
    pytest.param("mock.Mock(spec=RunJournal)\n", {"RunJournal"}, id="Mock through its module"),
    pytest.param("Mock(spec=\"Reexec\")\n", {"'Reexec'"}, id="a string, by its source text"),
    pytest.param("Mock()\n", set(), id="no spec"),
    pytest.param("Other(spec=X)\n", set(), id="not Mock"),
])
def test_a_mock_spec_is_found_by_its_last_name(source, found):
    assert _mock_specs(ast.parse(source)) == found


def test_the_edge_bundle_holds_only_edges():
    allowed = set(EDGES) | {"GitPort", "Mock"}
    for name in BUNDLES:
        types = {kind for path in FAKES.glob("*.py") for kind in _field_types(ast.parse(path.read_text(encoding="utf-8")), name)}
        assert types and types <= allowed, (name, types - allowed)


@pytest.mark.parametrize("source, found", [
    pytest.param("class FakeB:\n    a: FakeClock\n    b: Mock\n", {"FakeClock", "Mock"}, id="the field types of the class"),
    pytest.param("class FakeB:\n    a: FakeCardRepo\n", {"FakeCardRepo"}, id="a fake of unlit's own code is found"),
    pytest.param("class FakeB:\n    def edges(self) -> Edges:\n        x: int = 1\n", set(), id="a method's locals are no fields"),
    pytest.param("class Other:\n    a: FakeClock\n", set(), id="another class"),
])
def test_a_bundles_field_types_are_found(source, found):
    assert _field_types(ast.parse(source), "FakeB") == found
