from unlit.modules.planning.application.logic.plan_key import plan_key, trimmed, with_plan_key
from unlit.modules.planning.domain.proposal import CardDraft, Proposal


def card_text(proposal: Proposal, card: CardDraft) -> str:
    """The description the board will hold for `card` of `proposal`, ending with its `Plan-Key` trailer.

    A milestone or a story keeps its description. A subtask's description is followed by a blank line and the lines
    `Kind:`, `Files:` with one path per line after it, `Est-Lines:` and `Spec:` (the proposal's spec, then its
    `spec_refs` in parentheses when it has any). A missing field is written as `str` writes it; it never raises.
    """
    key = plan_key(proposal.slug, card.key)
    if proposal.level(card) != "subtask":
        return with_plan_key(card.description, key)
    refs = ", ".join(str(each) for each in card.spec_refs)
    spec = f"{proposal.spec} ({refs})" if refs else f"{proposal.spec}"
    facts = (f"Kind: {card.kind}", "Files:", *(str(each) for each in card.files), f"Est-Lines: {card.est_lines}",
             f"Spec: {spec}")
    body = trimmed(card.description)
    head = (body, "") if body else ()
    return with_plan_key("\n".join((*head, *facts)), key)
