from unlit.modules.planning.application.logic.reach import blockers_of
from unlit.modules.planning.domain.proposal import CardDraft, Proposal
from unlit.modules.planning.domain.published import Finding


def docs_after_code_findings(proposal: Proposal) -> list[Finding]:
    """Rule `DOCS-AFTER-CODE`: one finding for every entry of a `docs` subtask's `files` and every subtask of another
    kind that names the same file and that the `docs` subtask does not follow.

    A `docs` subtask follows another subtask when that one is earlier in its chain (same parent, reached over
    `blocked_by`) or sits in a story the `docs` subtask's story reaches over `blocked_by`. The finding's path is the
    `docs` subtask's entry (`cards[i].files[j]`); its message names the subtask it must follow. Two `docs` subtasks are
    never judged against each other. Findings come by `docs` subtask, then entry, then the other subtask, each in file
    order. It never raises.
    """
    reach = blockers_of(proposal)
    subtasks = proposal.subtasks
    code = [card for card in subtasks if card.kind != "docs"]
    findings: list[Finding] = []
    for docs in (card for card in subtasks if card.kind == "docs"):
        for place, file in enumerate(docs.files):
            findings.extend(
                Finding("DOCS-AFTER-CODE", f"{docs.path}.files[{place}]", _message(docs, file, card))
                for card in code
                if file in card.files and not _follows(reach, docs, card)
            )
    return findings


def _follows(reach: dict[str, frozenset[str]], docs: CardDraft, code: CardDraft) -> bool:
    earlier_in_chain = code.parent == docs.parent and code.key in reach.get(docs.key, frozenset())
    return earlier_in_chain or code.parent in reach.get(docs.parent or "", frozenset())


def _message(docs: CardDraft, file: str, code: CardDraft) -> str:
    return f'docs card "{docs.key}" names {file}, which "{code.key}" also names, and does not follow it; it must follow "{code.key}"'
