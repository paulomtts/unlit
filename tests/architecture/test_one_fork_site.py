"""Guard: in `unlit/`, only the infra fork client names a fork-family function or `setsid`."""

import ast
from pathlib import Path

import pytest

PACKAGE = Path(__file__).parents[2] / "unlit"
NAMES = frozenset({"fork", "forkpty", "setsid"})


def _names_fork(tree: ast.AST) -> bool:
    return any(
        (isinstance(node, ast.Attribute) and node.attr in NAMES)
        or (isinstance(node, ast.alias) and bool(NAMES & {node.name, node.asname}))
        for node in ast.walk(tree)
    )


def test_only_the_infra_fork_client_names_a_fork_function_or_setsid():
    sites = {
        path.relative_to(PACKAGE).as_posix()
        for path in PACKAGE.rglob("*.py")
        if _names_fork(ast.parse(path.read_text(encoding="utf-8")))
    }
    assert sites == {"infra/process_fork.py"}


@pytest.mark.parametrize("source", [
    "import os\nos.forkpty()\n",
    "import os\nos.fork()\n",
    "from os import forkpty\n",
    "from os import fork as split\n",
    "import os\nos.setsid()\n",
])
def test_any_fork_family_name_is_reported(source):
    assert _names_fork(ast.parse(source))


def test_other_names_are_not_reported():
    assert not _names_fork(ast.parse("import os\nos.getpid()\nforklift = 1\n"))
