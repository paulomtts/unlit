from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

import pytest

from unlit.infra.files import LocalFiles
from unlit.modules.runstore.adapters.local_run_tree import LocalRunTree
from unlit.modules.runstore.domain.store_layout import StoreLayout

NOW = datetime(2026, 10, 7, 9, 0, tzinfo=UTC)
RUN = "run-abc"
CARD = "abc123"
SPREAD = [("implement", 1), ("implement", 2), ("implement", 3),
          ("review", 1), ("review", 2), ("review", 3), ("review", 4), ("review", 5)]
SPREAD_LISTING = sorted(f"{phase}.{attempt}" for phase, attempt in SPREAD)
VERIFY_THREE = [("verify", 1), ("verify", 2), ("verify", 3), ("implement", 1)]


def _tree(data: Path) -> LocalRunTree:
    return LocalRunTree(StoreLayout(data), LocalFiles())


def _card(data: Path) -> Path:
    return data / "runs" / RUN / CARD


def _state(path: Path) -> object:
    if path.is_file():
        return path.read_text()
    if path.is_dir():
        return sorted(str(entry.relative_to(path)) for entry in path.rglob("*"))
    return None


def _build(tree: LocalRunTree, attempts: list[tuple[str, int]]) -> None:
    for phase, attempt in attempts:
        tree.attempt_dir(RUN, CARD, phase, attempt)


def _place(card: Path, names: list[str]) -> None:
    for name in names:
        card.mkdir(parents=True, exist_ok=True)
        (card / name).write_text("x")


def test_run_dir_creates_the_run_folder_under_the_data_folder(tmp_path: Path):
    data = tmp_path / "data"
    existed = data.exists()
    path = _tree(data).run_dir(RUN)
    assert (existed, path, path.is_dir()) == (False, data / "runs" / RUN, True)


def test_run_dir_is_idempotent_and_keeps_what_is_inside(tmp_path: Path):
    tree = _tree(tmp_path / "data")
    first = tree.run_dir(RUN)
    (first / "kept.txt").write_text("x")
    second = tree.run_dir(RUN)
    assert (second, _state(second)) == (first, ["kept.txt"])


@pytest.mark.parametrize("blocker, create", [
    pytest.param("data", lambda tree: tree.run_dir(RUN), id="a run folder cannot be made in a data folder that is a file"),
    pytest.param("data", lambda tree: tree.default_backup_path(NOW),
                 id="the backups folder cannot be made in a data folder that is a file"),
    pytest.param("data", lambda tree: tree.attempt_dir(RUN, CARD, "implement", 1),
                 id="an attempt folder cannot be made in a data folder that is a file"),
    pytest.param("data/runs/run-abc/abc123", lambda tree: tree.attempt_dir(RUN, CARD, "implement", 1),
                 id="an attempt folder cannot be made in a card folder that is a file"),
])
def test_a_file_where_a_folder_must_be_raises_oserror(tmp_path: Path, blocker: str, create: Callable[[LocalRunTree], object]):
    file = tmp_path / blocker
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text("x")
    with pytest.raises(NotADirectoryError):
        create(_tree(tmp_path / "data"))
    assert _state(file) == "x"


def test_make_creates_the_folder_and_its_parents_and_keeps_what_is_inside(tmp_path: Path):
    data = tmp_path / "data"
    tree = _tree(data)
    folder = data / "runs" / RUN
    tree.make(folder)
    (folder / "kept.txt").write_text("x")
    tree.make(folder)
    assert (folder.is_dir(), _state(folder)) == (True, ["kept.txt"])


@pytest.mark.parametrize("blocker, error", [
    pytest.param("data/boards", FileExistsError, id="a file at the folder's own place"),
    pytest.param("data", NotADirectoryError, id="a file at a parent's place"),
])
def test_make_raises_when_a_file_is_in_the_way(tmp_path: Path, blocker: str, error: type[OSError]):
    file = tmp_path / blocker
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text("x")
    with pytest.raises(error):
        _tree(tmp_path / "data").make(tmp_path / "data" / "boards")
    assert _state(file) == "x"


def test_attempt_dir_creates_the_attempt_folder_the_layout_names(tmp_path: Path):
    data = tmp_path / "data"
    path = _tree(data).attempt_dir(RUN, CARD, "implement", 2)
    assert (path, path.is_dir()) == (StoreLayout(data).attempt_path(RUN, CARD, "implement", 2), True)


def test_the_run_tree_stays_under_the_data_folder(tmp_path: Path):
    data, worktree = tmp_path / "data", tmp_path / "worktree"
    worktree.mkdir()
    tree = _tree(data)
    paths = [tree.run_dir(RUN), tree.attempt_dir(RUN, CARD, "implement", 1)]
    assert ([path.is_relative_to(data) for path in paths], [path.is_relative_to(worktree) for path in paths],
            _state(worktree)) == ([True, True], [False, False], [])


@pytest.mark.parametrize("built, phase, count, listing", [
    pytest.param([], "implement", 0, None, id="a missing card has no attempt and its folder is not made"),
    pytest.param([("review", 1)], "implement", 0, ["review.1"], id="another phase's attempt is not counted"),
    pytest.param(SPREAD, "implement", 3, SPREAD_LISTING, id="three implement attempts count three and no fourth is made"),
    pytest.param(SPREAD, "review", 5, SPREAD_LISTING, id="five review attempts beside three implement ones count five"),
    pytest.param([("implement", 1), ("implement", 3)], "implement", 1, ["implement.1", "implement.3"],
                 id="the count stops at the first gap"),
])
def test_highest_attempt(tmp_path: Path, built, phase, count, listing):
    data = tmp_path / "data"
    tree = _tree(data)
    _build(tree, built)
    assert (tree.highest_attempt(RUN, CARD, phase), _state(_card(data)), (data / "runs" / RUN).is_dir()) == (count, listing, bool(built))


def test_highest_attempt_does_not_count_a_plain_file_in_an_attempts_place(tmp_path: Path):
    data = tmp_path / "data"
    tree = _tree(data)
    tree.attempt_dir(RUN, CARD, "implement", 1)
    _place(_card(data), ["implement.2"])
    assert (tree.highest_attempt(RUN, CARD, "implement"), tree.recorded_attempts(RUN, CARD, "implement")) == (1, [1])
    (_card(data) / "implement.1").rmdir()
    (_card(data) / "implement.1").write_text("x")
    assert tree.highest_attempt(RUN, CARD, "implement") == 0


@pytest.mark.parametrize("built, plain, phase, expected", [
    pytest.param([], [], "verify", [], id="a missing run has no attempts and nothing is made"),
    pytest.param(VERIFY_THREE, [], "verify", [1, 2, 3], id="the contiguous attempts of the phase are listed and nothing is made"),
    pytest.param(VERIFY_THREE, [], "review", [], id="a phase with no attempt folder has none and nothing is made"),
    pytest.param([("verify", 1), ("verify", 3)], [], "verify", [1], id="the list stops at the first gap"),
    pytest.param([], ["verify.1"], "verify", [], id="a plain file in an attempt's place is not an attempt"),
])
def test_recorded_attempts(tmp_path: Path, built, plain, phase, expected):
    data = tmp_path / "data"
    tree = _tree(data)
    _build(tree, built)
    _place(_card(data), plain)
    before = _state(data)
    assert (tree.recorded_attempts(RUN, CARD, phase), _state(data)) == (expected, before)


def test_list_run_ids_lists_only_folders_sorted(tmp_path: Path):
    data = tmp_path / "data"
    tree = _tree(data)
    tree.run_dir("run-b")
    tree.run_dir("run-a")
    (data / "runs" / "stray.txt").write_text("x")
    before = _state(data / "runs")
    assert (tree.list_run_ids(), _state(data / "runs")) == (["run-a", "run-b"], before)


@pytest.mark.parametrize("make", [
    pytest.param(lambda data: data.mkdir(), id="a data folder without runs lists no run and gets no runs folder"),
    pytest.param(lambda data: data.write_text("x"), id="a data folder that is a file lists no run and stays a file"),
])
def test_list_run_ids_is_empty_and_creates_nothing(tmp_path: Path, make: Callable[[Path], object]):
    data = tmp_path / "data"
    make(data)
    before = _state(data)
    assert (_tree(data).list_run_ids(), _state(data)) == ([], before)


@pytest.mark.parametrize("make", [
    pytest.param(lambda data: None, id="a missing data folder is not made by reading the tree"),
    pytest.param(lambda data: data.write_text("x"), id="a data folder that is a file stays a file when the tree is read"),
])
def test_reading_the_tree_creates_no_data_folder(tmp_path: Path, make: Callable[[Path], object]):
    data = tmp_path / "data"
    make(data)
    before = _state(data)
    tree = _tree(data)
    assert (tree.recorded_attempts(RUN, CARD, "implement"), tree.highest_attempt(RUN, CARD, "implement"),
            tree.list_run_ids(), _state(data)) == ([], 0, [], before)


def test_the_layout_names_paths_without_creating_anything(tmp_path: Path):
    data = tmp_path / "data"
    layout = StoreLayout(data)
    named = [layout.db_path, layout.runs_path, layout.run_path(RUN), layout.attempt_path(RUN, CARD, "implement", 1),
             layout.backup_path(NOW)]
    assert ([path.is_relative_to(data) for path in named], data.exists()) == ([True] * 5, False)


def test_default_backup_path_creates_backups_but_not_the_file(tmp_path: Path):
    data = tmp_path / "data"
    path = _tree(data).default_backup_path(NOW)
    assert (path, (data / "backups").is_dir(), path.exists()) == (data / "backups" / "unlit-20261007T090000Z.db", True, False)
