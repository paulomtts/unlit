"""Guard: in `unlit/`, only the infra fork client names `fork` or `setsid`."""

import ast
from pathlib import Path

PACKAGE = Path(__file__).parents[2] / "unlit"
NAMES = frozenset({"fork", "setsid"})


def _names_fork(tree: ast.AST) -> bool:
    return any(
        (isinstance(node, ast.Attribute) and node.attr in NAMES)
        or (isinstance(node, ast.alias) and bool(NAMES & {node.name, node.asname}))
        for node in ast.walk(tree)
    )


def test_only_the_infra_fork_client_names_fork_or_setsid():
    sites = {
        path.relative_to(PACKAGE).as_posix()
        for path in PACKAGE.rglob("*.py")
        if _names_fork(ast.parse(path.read_text(encoding="utf-8")))
    }
    assert sites == {"infra/process_fork.py"}
