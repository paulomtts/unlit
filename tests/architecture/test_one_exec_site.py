"""Guard: in `unlit/`, only the infra exec client names `execve`."""

import ast
from pathlib import Path

PACKAGE = Path(__file__).parents[2] / "unlit"


def _names_execve(tree: ast.AST) -> bool:
    return any(
        (isinstance(node, ast.Attribute) and node.attr == "execve")
        or (isinstance(node, ast.alias) and "execve" in (node.name, node.asname))
        for node in ast.walk(tree)
    )


def test_only_the_infra_exec_client_names_execve():
    sites = {
        path.relative_to(PACKAGE).as_posix()
        for path in PACKAGE.rglob("*.py")
        if _names_execve(ast.parse(path.read_text(encoding="utf-8")))
    }
    assert sites == {"infra/process_exec.py"}
