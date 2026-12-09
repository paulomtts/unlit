from collections.abc import Mapping


def prompt_path_problem(value: object) -> str | None:
    """What is wrong with `value` as the path of a step's prompt, judged by its form alone: `must be a path` when it
    is not a string or is blank, `must be a relative path with no '..' part` when it starts with `/` or a part of it
    split on `/` is `..`; `None` when it is a path of that form."""
    if not isinstance(value, str) or not value.strip():
        return "must be a path"
    if value.startswith("/") or ".." in value.split("/"):
        return "must be a relative path with no '..' part"
    return None


def prompt_keys(document: Mapping[str, object]) -> tuple[tuple[str, str, str], ...]:
    """For a document `read_profile` accepts, `(flow, "workflow.<flow>.step.<step>.prompt", path)` for every step
    table that has a `prompt`, flows in the document's order and the steps of each in its order; `()` when there is
    no `workflow` table or no prompt."""
    workflow = document.get("workflow", {})
    return tuple(
        (flow, f"workflow.{flow}.step.{step}.prompt", table["prompt"])
        for flow, written in workflow.items()
        for step, table in written.get("step", {}).items()
        if "prompt" in table
    )
