"""Guard: in `unlit/`, only the infra exec client names an exec-family or `posix_spawn` function."""

import ast
from pathlib import Path

import pytest

PACKAGE = Path(__file__).parents[2] / "unlit"
NAMES = frozenset({
    "execl", "execle", "execlp", "execlpe", "execv", "execve", "execvp", "execvpe", "posix_spawn", "posix_spawnp",
})


def _names_exec(tree: ast.AST) -> bool:
    return any(
        (isinstance(node, ast.Attribute) and node.attr in NAMES)
        or (isinstance(node, ast.alias) and bool(NAMES & {node.name, node.asname}))
        for node in ast.walk(tree)
    )


def test_only_the_infra_exec_client_names_an_exec_function():
    sites = {
        path.relative_to(PACKAGE).as_posix()
        for path in PACKAGE.rglob("*.py")
        if _names_exec(ast.parse(path.read_text(encoding="utf-8")))
    }
    assert sites == {"infra/process_exec.py"}


@pytest.mark.parametrize("source", [
    "import os\nos.execvp('x', ['x'])\n",
    "import os\nos.execl('/bin/x', 'x')\n",
    "from os import execvpe\n",
    "from os import execv as replace\n",
    "import os\nos.posix_spawn('/bin/x', ['x'], {})\n",
    "from os import posix_spawnp\n",
])
def test_any_exec_family_name_is_reported(source):
    assert _names_exec(ast.parse(source))


@pytest.mark.parametrize("source", [
    "cursor.execute('select 1')\n",
    "import os\nos.getpid()\n",
])
def test_other_names_are_not_reported(source):
    assert not _names_exec(ast.parse(source))
