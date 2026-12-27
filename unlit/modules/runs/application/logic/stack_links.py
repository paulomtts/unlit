from unlit.modules.runs.application.logic.card_status import is_finished
from unlit.modules.runs.domain.census import Census, RecordedWork, StackLink, StoryPlan


def links_to_check(census: Census, recorded: RecordedWork) -> list[StackLink]:
    """One `StackLink` for every finished subtask of `census` that the run whose rows gave `recorded` did not build.

    1. Stories follow `census.stories`, subtasks their story's `subtasks`; the answer keeps that order.
    2. A subtask yields one link when it is `done` or `merged`, in any case, and its id is not a key of
       `recorded.branches`; no other subtask yields one.
    3. `card` is the census's own subtask.
    4. `before` holds every subtask before it in its story, nearest first, finished or not, built or not; `()` for the
       first subtask of a story.
    5. `needed` is True when its next subtask in the story is not finished, or when it is the last subtask of its story
       and the story's id is in `recorded.stories`; otherwise False.

    Ids of `recorded` that the census does not hold are ignored and `recorded.kept` is not read; `[]` when no subtask
    yields a link. Nothing is raised of its own and no argument is changed.
    """
    return [link for story in census.stories for link in _story_links(story, recorded)]


def _story_links(story: StoryPlan, recorded: RecordedWork) -> list[StackLink]:
    subtasks = story.subtasks
    links: list[StackLink] = []
    for index, card in enumerate(subtasks):
        if not is_finished(card.status) or card.id in recorded.branches:
            continue
        if index + 1 < len(subtasks):
            needed = not is_finished(subtasks[index + 1].status)
        else:
            needed = story.id in recorded.stories
        links.append(StackLink(card=card, before=tuple(reversed(subtasks[:index])), needed=needed))
    return links
