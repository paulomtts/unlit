"""The verdicts over a check step's report: whether it is clean, and the gate that stops on anything but clean."""

from collections.abc import Mapping


def check_is_clean(check: object) -> bool:
    """``True`` exactly when ``check`` is a mapping whose ``clean`` is ``True`` itself."""
    return isinstance(check, Mapping) and check.get("clean") is True


def no_findings_gate(result: object) -> dict[str, str] | None:
    """``None`` when the report is clean, else a verdict blocked on ``check`` carrying the report's detail."""
    if check_is_clean(result):
        return None
    if not isinstance(result, Mapping):
        return {
            "blocked": "check",
            "detail": "the check step returned no report mapping, so nothing established that the checker found nothing",
        }
    detail = result.get("detail")
    if isinstance(detail, str) and detail.strip():
        return {"blocked": "check", "detail": detail}
    return {"blocked": "check", "detail": "the check was not clean and reported no detail"}
