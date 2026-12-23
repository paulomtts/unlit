import json
import re
from collections.abc import Callable

from unlit.modules.planning.domain.errors import ProposalMalformed
from unlit.modules.planning.domain.proposal import KINDS, CardDraft, Proposal
from unlit.modules.planning.domain.published import ProposalProblem

_FORM = re.compile(r"[a-z][a-z0-9-]{0,39}")

type _Check = Callable[[object, str], list[ProposalProblem]]


def read_proposal(text: str) -> Proposal:
    """The proposal that `text`, the content of a proposal file, holds.

    Raises `ProposalMalformed` with every problem found, each with the path of its field, when the text is not JSON,
    not an object, or has an unknown key, a missing key, a value of the wrong type or of the wrong form. It raises
    nothing else for any text. Lists become tuples, a card's `index` is its place in `cards`, an absent subtask field
    takes the `CardDraft` default, and strings are kept as written.
    """
    document = _parse(text)
    problems = _object_problems(document, "", _TOP, {})
    if problems:
        raise ProposalMalformed(tuple(problems))
    return Proposal(slug=document["slug"], spec=document["spec"], requirements=tuple(document["requirements"]),
                    cards=tuple(_draft(index, card) for index, card in enumerate(document["cards"])))


def _parse(text: str) -> dict:
    try:
        document = json.loads(text, parse_constant=_refuse_constant)
    except RecursionError:
        raise ProposalMalformed((ProposalProblem("$", "not JSON: nested too deeply"),)) from None
    except ValueError as error:
        raise ProposalMalformed((ProposalProblem("$", f"not JSON: {error}"),)) from None
    if not isinstance(document, dict):
        raise ProposalMalformed((ProposalProblem("$", "must be an object"),))
    return document


def _refuse_constant(token: str) -> object:
    raise ValueError(f"{token} is not a JSON value")


def _draft(index: int, card: dict) -> CardDraft:
    return CardDraft(index=index, key=card["key"], title=card["title"], description=card["description"],
                     parent=card["parent"], blocked_by=tuple(card["blocked_by"]), files=tuple(card.get("files", ())),
                     est_lines=card.get("est_lines"), kind=card.get("kind"), spec_refs=tuple(card.get("spec_refs", ())))


def _object_problems(source: dict, prefix: str, required: dict[str, _Check],
                     optional: dict[str, _Check]) -> list[ProposalProblem]:
    found = [ProposalProblem(_at(prefix, key), "unknown key") for key in source if key not in required | optional]
    found += [ProposalProblem(_at(prefix, key), "missing") for key in required if key not in source]
    for name, check in (required | optional).items():
        if name in source:
            found += check(source[name], _at(prefix, name))
    return found


def _at(prefix: str, name: str) -> str:
    return f"{prefix}.{name}" if prefix else name


def _a_string(value: object, path: str) -> list[ProposalProblem]:
    return [] if isinstance(value, str) else [ProposalProblem(path, "must be a string")]


def _a_key(value: object, path: str) -> list[ProposalProblem]:
    if not isinstance(value, str):
        return _a_string(value, path)
    return [] if _FORM.fullmatch(value) else [ProposalProblem(path, "must match [a-z][a-z0-9-]{0,39}")]


def _a_title(value: object, path: str) -> list[ProposalProblem]:
    if not isinstance(value, str):
        return _a_string(value, path)
    return [] if value.strip() else [ProposalProblem(path, "must not be blank")]


def _a_parent(value: object, path: str) -> list[ProposalProblem]:
    return [] if value is None or isinstance(value, str) else [ProposalProblem(path, "must be a string or null")]


def _a_kind(value: object, path: str) -> list[ProposalProblem]:
    if not isinstance(value, str):
        return _a_string(value, path)
    return [] if value in KINDS else [ProposalProblem(path, f"must be one of {', '.join(KINDS)}")]


def _a_count(value: object, path: str) -> list[ProposalProblem]:
    if isinstance(value, bool) or not isinstance(value, int):
        return [ProposalProblem(path, "must be an integer")]
    return [] if value >= 0 else [ProposalProblem(path, "must not be negative")]


def _strings(value: object, path: str) -> list[ProposalProblem]:
    if not isinstance(value, list):
        return [ProposalProblem(path, "must be a list")]
    return [ProposalProblem(f"{path}[{place}]", "must be a string")
            for place, each in enumerate(value) if not isinstance(each, str)]


def _cards(value: object, path: str) -> list[ProposalProblem]:
    if not isinstance(value, list):
        return [ProposalProblem(path, "must be a list")]
    found: list[ProposalProblem] = []
    for index, card in enumerate(value):
        where = f"{path}[{index}]"
        found += (_object_problems(card, where, _CARD, _SUBTASK) if isinstance(card, dict)
                  else [ProposalProblem(where, "must be an object")])
    return found


_TOP: dict[str, _Check] = {"slug": _a_key, "spec": _a_string, "requirements": _strings, "cards": _cards}
_CARD: dict[str, _Check] = {"key": _a_key, "title": _a_title, "description": _a_string, "parent": _a_parent,
                            "blocked_by": _strings}
_SUBTASK: dict[str, _Check] = {"files": _strings, "est_lines": _a_count, "kind": _a_kind, "spec_refs": _strings}
