"""Read a checker's findings document, and turn its findings into rows, a brief and a check report."""

import json
from collections.abc import Iterable, Mapping, Sequence

FINDINGS_SHOWN = 20
FINDING_KEYS = ("message", "file", "line", "rule", "fix", "hint")


def _json_type(value: object) -> str:
    """The JSON name of a parsed value's type."""
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, dict):
        return "object"
    if isinstance(value, list):
        return "array"
    if isinstance(value, str):
        return "string"
    return "number"


def _described(value: object) -> str:
    """The value's JSON type with its article: ``an object``, ``a string``, or ``null`` alone."""
    kind = _json_type(value)
    if kind == "null":
        return "null"
    article = "an" if kind in ("object", "array") else "a"
    return f"{article} {kind}"


def _text(position: int, entry: Mapping[str, object], key: str) -> str | None:
    """The entry's optional string under ``key``, ``None`` when absent or null."""
    value = entry.get(key)
    if value is None or isinstance(value, str):
        return value
    raise ValueError(f'finding {position}: "{key}" is {_described(value)}, not a string')


def _line(position: int, entry: Mapping[str, object]) -> int | None:
    """The entry's optional line, an integer of 1 or more, ``None`` when absent or null."""
    value = entry.get("line")
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f'finding {position}: "line" is {_described(value)}, not an integer')
    if value < 1:
        raise ValueError(f'finding {position}: "line" is {value}, not 1 or more')
    return value


def _message(position: int, entry: Mapping[str, object]) -> str:
    """The entry's required message, a string that is not blank."""
    value = entry.get("message")
    if value is None:
        raise ValueError(f'finding {position} has no "message"')
    if not isinstance(value, str):
        raise ValueError(f'finding {position}: "message" is {_described(value)}, not a string')
    if not value.strip():
        raise ValueError(f'finding {position}: "message" is blank')
    return value


def _row(position: int, entry: object) -> dict[str, object]:
    """One finding as a row of the six finding keys, checked in the order they are listed."""
    if not isinstance(entry, dict):
        raise ValueError(f"finding {position} is {_described(entry)}, not an object")
    return {
        "message": _message(position, entry),
        "file": _text(position, entry, "file"),
        "line": _line(position, entry),
        "rule": _text(position, entry, "rule"),
        "fix": _text(position, entry, "fix"),
        "hint": _text(position, entry, "hint"),
    }


def read_findings(stdout: str) -> list[dict[str, object]]:
    """The findings of a findings document, one row of ``FINDING_KEYS`` per entry in order.

    Raises ``ValueError`` whose message is the reason ``stdout`` is not a findings document.
    """
    if not stdout.strip():
        raise ValueError("the output is empty")
    try:
        document = json.loads(stdout)
    except (ValueError, RecursionError) as error:
        raise ValueError(f"the output is not JSON: {error}") from None
    if not isinstance(document, dict):
        raise ValueError(f"the output is {_described(document)}, not an object")
    if "findings" not in document:
        raise ValueError('it has no "findings" key')
    findings = document["findings"]
    if not isinstance(findings, list):
        raise ValueError(f'"findings" is {_described(findings)}, not a list')
    return [_row(position, entry) for position, entry in enumerate(findings, start=1)]


def finding_rows(command: str, findings: Iterable[Mapping[str, object]]) -> list[dict[str, object]]:
    """One new row per finding, in order: ``command`` first, then ``FINDING_KEYS``, ``None`` for a key it lacks."""
    return [{"command": command, **{key: finding.get(key) for key in FINDING_KEYS}} for finding in findings]


def _given(value: object) -> bool:
    """Whether ``value`` is neither ``None`` nor blank."""
    return value is not None and str(value).strip() != ""


def _brief_line(row: Mapping[str, object]) -> str:
    """One row as a line of the brief: location, message, rule, fix."""
    file, line = row.get("file"), row.get("line")
    location = ""
    if _given(file):
        location = f"{file}:{line}: " if _given(line) else f"{file}: "
    text = f"- {location}{row.get('message')}"
    rule, fix = row.get("rule"), row.get("fix")
    if _given(rule):
        text += f" [{rule}]"
    if _given(fix):
        text += f" Fix: {fix}"
    return text


def findings_brief(rows: Sequence[Mapping[str, object]], where: str | None = None) -> str:
    """The brief of ``rows``: a count, the first ``FINDINGS_SHOWN`` rows, how many more, and the folder that holds all."""
    lines = [f"{len(rows)} finding(s) from the check:"]
    lines.extend(_brief_line(row) for row in rows[:FINDINGS_SHOWN])
    if len(rows) > FINDINGS_SHOWN:
        lines.append(f"... and {len(rows) - FINDINGS_SHOWN} more.")
    if where is not None and where.strip():
        lines.append(f"All of them: {where.rstrip('/')}/findings.json")
    return "\n".join(lines)


def check_report(
    rows: Sequence[Mapping[str, object]],
    protected: Mapping[str, str],
    where: str | None = None,
) -> dict[str, object]:
    """A new report of ``clean``, ``count``, ``findings``, ``detail``, ``protected``: clean exactly when ``rows`` is empty,
    the brief as detail otherwise."""
    clean = len(rows) == 0
    return {
        "clean": clean,
        "count": len(rows),
        "findings": list(rows),
        "detail": "" if clean else findings_brief(rows, where),
        "protected": dict(protected),
    }
