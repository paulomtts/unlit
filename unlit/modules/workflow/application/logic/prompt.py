"""Resolving a phase's declared inputs through a fixed table, and rendering its prompt text."""

import json
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

from unlit.modules.workflow.domain.errors import AnswerMissing, EngineError
from unlit.modules.workflow.domain.gate_verdict import RESERVED_CONTEXT_KEYS
from unlit.modules.workflow.domain.prompt import REPO_DOC_LINES, REPO_DOC_NAMES, PromptPhase, RenderedPrompt, RepoDocuments

_MISSING = object()

FEEDBACK_TITLE = "Feedback from review"
"""First line of the `feedback` section's body."""


@dataclass(frozen=True)
class _Entry:
    resolve: Callable[[str, str, Mapping[str, Any]], str | None]
    producer: str | None = None


def _present(phase: str, name: str, context: Mapping[str, Any], key: str) -> Any:
    value = context.get(key, _MISSING)
    if value is _MISSING:
        raise EngineError(
            f"is declared as an input, but nothing in the context supplies it "
            f"(it reads the context key {key!r}; the context has: "
            f"{', '.join(sorted(context)) or 'nothing'})",
            phase=phase,
            parameter=name,
        )
    return value


def _required(phase: str, name: str, context: Mapping[str, Any], key: str) -> Any:
    value = _present(phase, name, context, key)
    if value is None:
        raise EngineError(
            f"is declared as an input, but its context key {key!r} was never populated",
            phase=phase,
            parameter=name,
        )
    return value


def _verbatim(key: str) -> _Entry:
    def resolve(phase: str, name: str, context: Mapping[str, Any]) -> str:
        return str(_required(phase, name, context, key))

    return _Entry(resolve)


def _phase_field(phase_key: str, field: str) -> _Entry:
    def resolve(phase: str, name: str, context: Mapping[str, Any]) -> str:
        result = _required(phase, name, context, phase_key)
        if not isinstance(result, Mapping):
            raise EngineError(
                f"is declared as an input, but the {phase_key!r} entry in the "
                f"context is a {type(result).__name__}, not a mapping, so it can "
                f"supply no {field!r}",
                phase=phase,
                parameter=name,
            )
        value = result.get(field)
        if value is None or not str(value).strip():
            raise EngineError(
                f"is declared as an input, but the {phase_key!r} result supplied "
                f"no {field!r} (that result carries: "
                f"{', '.join(sorted(str(key) for key in result)) or 'nothing'})",
                phase=phase,
                parameter=name,
            )
        return str(value)

    return _Entry(resolve, producer=phase_key)


def _inline_json(key: str, *, allow_empty: bool = False) -> _Entry:
    def resolve(phase: str, name: str, context: Mapping[str, Any]) -> str:
        value = _present(phase, name, context, key) if allow_empty else _required(phase, name, context, key)
        return json.dumps(_jsonable(value), indent=2, ensure_ascii=False, default=str)

    return _Entry(resolve)


def _jsonable(value: Any) -> Any:
    dump = getattr(value, "model_dump", None)
    return dump(mode="json") if callable(dump) else value


def _repo_docs(phase: str, name: str, context: Mapping[str, Any]) -> str:
    found: RepoDocuments = _required(phase, name, context, "repo_documents")
    blocks = []
    for document in found.documents:
        if document.error is not None:
            raise EngineError(f"{document.path} exists but cannot be read: {document.error}", phase=phase, parameter=name)
        lines = (document.text or "").splitlines()
        head = "\n".join(lines[:REPO_DOC_LINES])
        if len(lines) <= REPO_DOC_LINES:
            blocks.append(f"path: {document.path}\n{len(lines)} line(s), shown in full:\n{head}")
        else:
            blocks.append(
                f"path: {document.path}\nfirst {REPO_DOC_LINES} of {len(lines)} lines "
                f"({len(lines) - REPO_DOC_LINES} more, open the file for the rest):\n{head}"
            )
    if not blocks:
        return f"no {' or '.join(REPO_DOC_NAMES)} at {found.root}"
    return "\n\n".join(blocks)


def _feedback(phase: str, name: str, context: Mapping[str, Any]) -> str | None:
    items = context.get("feedback")
    if not items:
        return None
    lines = [FEEDBACK_TITLE]
    for item in items:
        if not isinstance(item, Mapping) or "from" not in item or "detail" not in item:
            raise EngineError(
                f"is declared as an input, but a feedback item is not a mapping "
                f"carrying 'from' and 'detail': {item!r}",
                phase=phase,
                parameter=name,
            )
        lines.append(f"- {item['from']}: {item['detail']}")
    return "\n".join(lines)


def _findings(phase: str, name: str, context: Mapping[str, Any]) -> str:
    report = _required(phase, name, context, "check")
    if not isinstance(report, Mapping):
        raise EngineError(
            f"is declared as an input, but the 'check' entry in the context is a "
            f"{type(report).__name__}, not a mapping, so it can supply no 'findings'",
            phase=phase,
            parameter=name,
        )
    found = report.get("findings")
    if not isinstance(found, list):
        raise EngineError(
            f"is declared as an input, but the 'check' result supplied no 'findings' list "
            f"(that result carries: {', '.join(sorted(str(key) for key in report)) or 'nothing'})",
            phase=phase,
            parameter=name,
        )
    return json.dumps(found, indent=2, ensure_ascii=False, default=str)


_TABLE: dict[str, _Entry] = {
    "card": _inline_json("card_details"),
    "parent_story": _inline_json("parent_story_details", allow_empty=True),
    "repo_docs": _Entry(_repo_docs),
    "explore": _inline_json("explore"),
    "verification": _inline_json("commands"),
    "spec_path": _verbatim("spec_path"),
    "plan_path": _verbatim("plan_path"),
    "branch": _verbatim("branch"),
    "base_branch": _verbatim("base"),
    "plan_hash": _phase_field("docs_commit", "plan_hash"),
    "merge_tip": _verbatim("merge_tip"),
    "conflict_files": _inline_json("conflict_files"),
    "feedback": _Entry(_feedback),
    "findings": _Entry(_findings, producer="check"),
    "checks": _inline_json("checks"),
    "protected": _inline_json("protected"),
}

INPUT_NAMES: frozenset[str] = frozenset(_TABLE)
"""Every input name a phase may declare that the table resolves."""

INPUT_PRODUCERS: dict[str, str] = {name: entry.producer for name, entry in _TABLE.items() if entry.producer is not None}
"""Declared input name -> the phase whose result its resolver reads, derived from the table."""


def _resolved(entry: _Entry, phase: str, name: str, context: Mapping[str, Any]) -> str | None:
    """`entry` resolved for the input `name` of `phase`; its `EngineError` as an `AnswerMissing` when `entry` reads a
    producing phase whose result `context` does not hold."""
    try:
        return entry.resolve(phase, name, context)
    except EngineError as error:
        if entry.producer is None or entry.producer in context:
            raise
        raise AnswerMissing(error.reason, phase=error.phase, function=error.function,
                            parameter=error.parameter) from error


def render_prompt(phase: PromptPhase, context: Mapping[str, Any]) -> RenderedPrompt:
    """Resolve each name of `phase.inputs` from `context`, in declared order and once each, and assemble the prompt.

    A name the table carries is resolved by the table, even when `context` also has a key of that name; a context that
    cannot supply it raises `EngineError` naming the phase and the input, an `AnswerMissing` when the input reads the
    result of a producing phase (`INPUT_PRODUCERS`) that `context` does not hold, and a `feedback` input with no items
    gives no section. Any other name that is a key of `context` and not one of `RESERVED_CONTEXT_KEYS` (an earlier
    phase's result) renders that key's value as JSON indented by 2, non-ASCII kept, a model as its JSON dump, a value
    JSON cannot encode as its string; `None`, `{}` and `""` render too. Any other name raises `AnswerMissing`, an
    `EngineError` naming the phase, the input and the table.
    """
    sections: list[tuple[str, str]] = []
    seen: set[str] = set()
    for name in phase.inputs:
        if name in seen:
            continue
        seen.add(name)
        entry = _TABLE.get(name)
        if entry is not None:
            body = _resolved(entry, phase.name, name, context)
        elif name in context and name not in RESERVED_CONTEXT_KEYS:
            body = json.dumps(_jsonable(context[name]), indent=2, ensure_ascii=False, default=str)
        else:
            raise AnswerMissing(
                f"{name!r} is not an input this engine knows how to resolve; the fixed "
                f"§7 table is: {', '.join(sorted(_TABLE))}",
                phase=phase.name,
                parameter=name,
            )
        if body is None:
            continue
        sections.append((name, body))
    head = f"# phase: {phase.name}\n# role: {phase.role}\n"
    text = head + "".join(f"\n## {name}\n{body}\n" for name, body in sections)
    return RenderedPrompt(phase=phase.name, text=text, sections=tuple(sections))
