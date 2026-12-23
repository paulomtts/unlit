from unlit.modules.planning.application.logic.reach import blockers_of
from unlit.modules.planning.domain.proposal import CardDraft, Proposal
from unlit.modules.planning.domain.published import Finding


def overlap_findings(proposal: Proposal) -> list[Finding]:
    """Rule `OVERLAP`: one finding for every pair of stories with no `blocked_by` path between them, either way, and
    every file a subtask of each names.

    The finding's path is the file's first entry in the later story (`cards[i].files[j]`, its first subtask in file
    order that names the file); its message names both stories and the file and ends `add a blocked_by edge between
    the stories or merge them`. Findings come by later story, then earlier story, then entry, each in file order. No
    path is exempt. It never raises.
    """
    reach = blockers_of(proposal)
    stories = proposal.stories
    entries = [_first_entries(proposal, story) for story in stories]
    findings: list[Finding] = []
    for place, later in enumerate(stories):
        for earlier, named in zip(stories[:place], entries[:place]):
            if not _joined(reach, earlier, later):
                findings.extend(
                    Finding("OVERLAP", path, _message(earlier, later, file)) for file, path in entries[place].items() if file in named
                )
    return findings


def _first_entries(proposal: Proposal, story: CardDraft) -> dict[str, str]:
    entries: dict[str, str] = {}
    for subtask in proposal.children(story.key):
        for place, file in enumerate(subtask.files):
            entries.setdefault(file, f"{subtask.path}.files[{place}]")
    return entries


def _joined(reach: dict[str, frozenset[str]], earlier: CardDraft, later: CardDraft) -> bool:
    return earlier.key in reach.get(later.key, frozenset()) or later.key in reach.get(earlier.key, frozenset())


def _message(earlier: CardDraft, later: CardDraft, file: str) -> str:
    return (
        f'stories "{earlier.key}" and "{later.key}" both name {file} with no blocked_by path between them; '
        "add a blocked_by edge between the stories or merge them"
    )
