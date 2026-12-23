from unlit.modules.planning.domain.proposal import Proposal
from unlit.modules.planning.domain.published import Finding


def coverage_findings(proposal: Proposal) -> list[Finding]:
    """Rule `COVERAGE`: one finding for every place in `requirements` whose id no subtask names in `spec_refs`, and one
    for every entry of a subtask's `spec_refs` that is not in `requirements`.

    An uncovered id's path is its place (`requirements[i]`), its message `requirement "<id>" is named by no subtask in
    spec_refs`. An unlisted ref's path is its entry (`cards[i].spec_refs[j]`), its message `subtask "<key>" names
    "<ref>" in spec_refs, which is not in requirements`. Ids are compared as exact strings; `spec_refs` on a card that
    is not a subtask neither covers an id nor is reported. Every uncovered id comes first, by place; then every
    unlisted ref, by subtask in file order, then entry. It never raises.
    """
    subtasks = proposal.subtasks
    named = {ref for card in subtasks for ref in card.spec_refs}
    listed = set(proposal.requirements)
    uncovered = [
        Finding("COVERAGE", f"requirements[{place}]", f'requirement "{each}" is named by no subtask in spec_refs')
        for place, each in enumerate(proposal.requirements)
        if each not in named
    ]
    unlisted = [
        Finding(
            "COVERAGE",
            f"{card.path}.spec_refs[{place}]",
            f'subtask "{card.key}" names "{ref}" in spec_refs, which is not in requirements',
        )
        for card in subtasks
        for place, ref in enumerate(card.spec_refs)
        if ref not in listed
    ]
    return uncovered + unlisted
