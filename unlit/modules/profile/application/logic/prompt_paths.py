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


_Flows = tuple[tuple[str, Mapping[str, object]], ...]


def with_prompt_texts(flows: _Flows, texts: Mapping[str, str]) -> _Flows:
    """`flows` in the same order, where every step table whose key `workflow.<flow>.step.<step>.prompt` is in `texts`
    holds its `prompt` as `{"path": <the string it held>, "text": texts[<that key>]}`. Such a step table, the `step`
    table holding it and the flow holding that are new dicts with the same keys in the same order; every other flow
    and step table is the very object given. Nothing given is changed."""
    return tuple((name, _with_texts(name, flow, texts)) for name, flow in flows)


def _with_texts(name: str, flow: Mapping[str, object], texts: Mapping[str, str]) -> Mapping[str, object]:
    steps = flow.get("step")
    if not isinstance(steps, Mapping):
        return flow
    keys = {step: f"workflow.{name}.step.{step}.prompt" for step in steps}
    if not any(key in texts for key in keys.values()):
        return flow
    loaded = {
        step: _with_text(table, texts[keys[step]]) if keys[step] in texts else table for step, table in steps.items()
    }
    return {**flow, "step": loaded}


def _with_text(table: Mapping[str, object], text: str) -> dict[str, object]:
    return {**table, "prompt": {"path": table["prompt"], "text": text}}
