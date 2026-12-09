"""Composing one dispatch's brief, and the standing text every brief of a phase starts with: the role's instructions,
the process-safety rule, the methodology, the repository's instructions, the rendered prompt, the engine notes, the
result contract and the feedback, in that order."""

import json
from pathlib import Path

from unlit.modules.workflow.domain.errors import EngineError
from unlit.modules.workflow.domain.prompt import RenderedPrompt, ResultSchema
from unlit.modules.workflow.domain.roles import RoleBundle

FEEDBACK_HEADING = "## feedback on the previous attempt"
"""Heading of the block that carries feedback on a failed attempt of the same phase."""

METHODOLOGY_HEADING_PREFIX = "## methodology: "
"""Heading that introduces one vendored methodology file, followed by its file name."""

RESULT_HEADING = "## Result contract"
"""Heading of the section that says where the result file goes and what schema it follows."""

INSTRUCTIONS_HEADING = "## Instructions of this repository"
"""Heading of the part that carries the instructions a repository wrote for the step."""

PROCESS_SAFETY_BLOCK = """\
## Process safety

Other processes on this machine are not yours, and some of them are running
you. Never use `pkill -f`, `pkill` by name, `killall`, `kill -1`, or
`kill` with a pattern: a pattern can match the process that dispatched you and
end the whole run. Only signal a PID that you started and recorded yourself.
Stop a stuck test with `timeout` (for example `timeout 300 uv run pytest ...`)
or by the PID you recorded for it."""
"""The rule against broad process kills that every brief carries."""


def standing_text(role: RoleBundle, instructions: str | None, notes: str | None) -> str:
    """What every brief of a phase holds before its rendered prompt, then `notes`, as `compose_brief` joins them.

    The parts are those `compose_brief` starts with (the role's system text, left out when it is only newlines;
    `PROCESS_SAFETY_BLOCK`; one part per methodology file; `INSTRUCTIONS_HEADING` and `instructions` when
    `instructions` is not blank), then `notes` when it is not blank; each stripped of leading and trailing newlines,
    joined by one blank line, ending in one newline. With `notes` `None` or blank, every brief `compose_brief` gives for
    `role` and `instructions` starts with it, directly followed by a newline."""
    parts = _standing_parts(role, instructions)
    if notes is not None and notes.strip():
        parts.append(notes)
    return "\n\n".join(part.strip("\n") for part in parts) + "\n"


def _standing_parts(role: RoleBundle, instructions: str | None) -> list[str]:
    parts: list[str] = [role.system] if role.system.strip("\n") else []
    parts.append(PROCESS_SAFETY_BLOCK)
    for filename, body in role.methodology.items():
        parts.append(METHODOLOGY_HEADING_PREFIX + filename + "\n" + body.strip("\n"))
    if instructions is not None and instructions.strip():
        parts.append(INSTRUCTIONS_HEADING + "\n" + instructions.strip("\n"))
    return parts


def compose_brief(
    role: RoleBundle,
    rendered: RenderedPrompt,
    *,
    result_path: Path | str | None = None,
    result_model: type[ResultSchema] | None = None,
    feedback: str | None = None,
    instructions: str | None = None,
    notes: str | None = None,
) -> str:
    """The whole brief for one dispatch, its parts separated by one blank line and ending in one newline.

    The parts are the role's system text (left out when it is only newlines), `PROCESS_SAFETY_BLOCK`, one part per
    methodology file, `INSTRUCTIONS_HEADING` and `instructions` when `instructions` is not blank, `rendered.text`,
    `notes` (an engine notes section) when it is not blank, the result contract when both `result_path` and
    `result_model` are given, and `feedback` when it is not blank. With `instructions` and `notes` `None` or blank, the
    brief is the one composed without them. Half a contract, or a result path that is not absolute, raises
    `EngineError` naming the rendered phase.
    """
    parts = _standing_parts(role, instructions)
    parts.append(rendered.text)
    if notes is not None and notes.strip():
        parts.append(notes)
    contract = _result_contract(rendered.phase, result_path, result_model)
    if contract is not None:
        parts.append(contract)
    if feedback is not None and feedback.strip():
        parts.append(FEEDBACK_HEADING + "\n" + feedback.strip("\n"))
    return "\n\n".join(part.strip("\n") for part in parts) + "\n"


def _result_contract(phase: str, result_path: Path | str | None, result_model: type[ResultSchema] | None) -> str | None:
    if result_path is None and result_model is None:
        return None
    if result_path is None or result_model is None:
        raise EngineError(
            "a result contract needs both result_path and result_model; got "
            f"result_path={None if result_path is None else str(result_path)!r} and "
            f"result_model={getattr(result_model, '__name__', None)!r}",
            phase=phase,
        )
    path = Path(result_path)
    if not path.is_absolute():
        raise EngineError(
            f"the result path {str(result_path)!r} is not absolute; the brief has to "
            "name one unambiguous location outside the worktree the agent runs in, "
            "and a relative path would resolve inside it",
            phase=phase,
        )
    schema = json.dumps(result_model.model_json_schema(), indent=2, ensure_ascii=False)
    return (
        f"{RESULT_HEADING}\n"
        "When you are done, write your result as valid JSON to exactly this path:\n"
        "\n"
        f"{path}\n"
        "\n"
        "That path is deliberately outside the worktree you are working in. Do not "
        "create the file inside the worktree, and do not write it anywhere else -- "
        "nothing else is read as your result.\n"
        "\n"
        "The JSON must validate against this schema:\n"
        "\n"
        "```json\n"
        f"{schema}\n"
        "```"
    )
