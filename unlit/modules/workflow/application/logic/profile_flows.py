"""A repository profile's flows as the profile names them: the flow a run uses unless it names another, the keys of a
refused flow's problems, and the flows an unknown name is told of."""

from collections.abc import Iterable, Mapping

from unlit.modules.workflow.domain.declaration import DeclarationProblem

BUILT_IN_FLOW = "task"
"""The flow a run uses unless it names another; a profile has it even when it does not write it."""


def profile_problems(flow: str, problems: Iterable[DeclarationProblem]) -> tuple[DeclarationProblem, ...]:
    """`problems` of the flow `flow`, in order, each keyed as the profile names it: `workflow.<flow>.<key>`, or
    `workflow.<flow>` for the key `""`; each message as it is."""
    prefix = f"workflow.{flow}"
    return tuple(DeclarationProblem(f"{prefix}.{each.key}" if each.key else prefix, each.message) for each in problems)


def unknown_flow(name: str, flows: Mapping[str, object]) -> tuple[str, ...] | None:
    """`None` when `name` is a flow of a profile whose flows are `flows`: one of them, or `BUILT_IN_FLOW`; else the
    names of `flows`, sorted."""
    if name in flows or name == BUILT_IN_FLOW:
        return None
    return tuple(sorted(flows))
