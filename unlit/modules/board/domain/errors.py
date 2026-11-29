from unlit.modules.board.domain.published import Owner, ProjectRecord, Replacement


class NoCurrentProject(Exception):
    def __init__(self, start: str) -> None:
        super().__init__(start)
        self.start = start


class CardNotFound(Exception):
    def __init__(self, card_id: str) -> None:
        super().__init__(card_id)
        self.card_id = card_id


class CardInOtherProject(Exception):
    def __init__(self, card_id: str, owner: Owner) -> None:
        super().__init__(card_id, owner)
        self.card_id = card_id
        self.owner = owner


class StatusIsDerived(Exception):
    def __init__(self) -> None:
        super().__init__()


class UnknownStatus(Exception):
    def __init__(self, status: str) -> None:
        super().__init__(status)
        self.status = status


class ParentCycle(Exception):
    def __init__(self, card_id: str, parent_id: str) -> None:
        super().__init__(card_id, parent_id)
        self.card_id = card_id
        self.parent_id = parent_id


class CardHasChildren(Exception):
    def __init__(self, card_id: str) -> None:
        super().__init__(card_id)
        self.card_id = card_id


class UnknownBlocker(Exception):
    def __init__(self, blocker_id: str) -> None:
        super().__init__(blocker_id)
        self.blocker_id = blocker_id


class UnfitBlocker(Exception):
    def __init__(self, blocker_id: str, kind: str) -> None:
        super().__init__(blocker_id, kind)
        self.blocker_id = blocker_id
        self.kind = kind


class BlockCycle(Exception):
    def __init__(self, card_id: str, blocker_id: str) -> None:
        super().__init__(card_id, blocker_id)
        self.card_id = card_id
        self.blocker_id = blocker_id


class UnknownIssueStatus(Exception):
    def __init__(self, status: str) -> None:
        super().__init__(status)
        self.status = status


class IssueNotFound(Exception):
    def __init__(self, issue_id: str) -> None:
        super().__init__(issue_id)
        self.issue_id = issue_id


class IssueInOtherProject(Exception):
    def __init__(self, issue_id: str, owner: Owner) -> None:
        super().__init__(issue_id, owner)
        self.issue_id = issue_id
        self.owner = owner


class UnknownCloseReason(Exception):
    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


class NoAuthor(Exception):
    def __init__(self) -> None:
        super().__init__()


class EntityNotFound(Exception):
    def __init__(self, entity_id: str) -> None:
        super().__init__(entity_id)
        self.entity_id = entity_id


class EntityInOtherProject(Exception):
    def __init__(self, entity_id: str, kind: str, owner: Owner) -> None:
        super().__init__(entity_id, kind, owner)
        self.entity_id = entity_id
        self.kind = kind
        self.owner = owner


class NotCommentable(Exception):
    def __init__(self, kind: str) -> None:
        super().__init__(kind)
        self.kind = kind


class EmptyComment(Exception):
    def __init__(self) -> None:
        super().__init__()


class CommentNotFound(Exception):
    def __init__(self, comment_id: str) -> None:
        super().__init__(comment_id)
        self.comment_id = comment_id


class CommentInOtherProject(Exception):
    def __init__(self, comment_id: str, owner: Owner) -> None:
        super().__init__(comment_id, owner)
        self.comment_id = comment_id
        self.owner = owner


class PathOutsideProject(Exception):
    def __init__(self, path: str, root: str) -> None:
        super().__init__(path, root)
        self.path = path
        self.root = root


class NotMarkdown(Exception):
    def __init__(self, path: str) -> None:
        super().__init__(path)
        self.path = path


class SourceNotFound(Exception):
    def __init__(self, path: str) -> None:
        super().__init__(path)
        self.path = path


class DuplicatePath(Exception):
    def __init__(self, source_path: str, document_id: str) -> None:
        super().__init__(source_path, document_id)
        self.source_path = source_path
        self.document_id = document_id


class DuplicateStem(Exception):
    def __init__(self, stem: str, source_path: str) -> None:
        super().__init__(stem, source_path)
        self.stem = stem
        self.source_path = source_path


class DocumentInOtherProject(Exception):
    def __init__(self, document_id: str, owner: Owner) -> None:
        super().__init__(document_id, owner)
        self.document_id = document_id
        self.owner = owner


class DocumentNotFound(Exception):
    def __init__(self, document_id: str) -> None:
        super().__init__(document_id)
        self.document_id = document_id


class ContentLost(Exception):
    def __init__(self, document_id: str) -> None:
        super().__init__(document_id)
        self.document_id = document_id


class RestoreConflict(Exception):
    def __init__(self, source_path: str) -> None:
        super().__init__(source_path)
        self.source_path = source_path


class NotTaggable(Exception):
    def __init__(self, kind: str) -> None:
        super().__init__(kind)
        self.kind = kind


class InvalidTag(Exception):
    def __init__(self, tag: str) -> None:
        super().__init__(tag)
        self.tag = tag


class SelfReference(Exception):
    def __init__(self, entity_id: str) -> None:
        super().__init__(entity_id)
        self.entity_id = entity_id


class SnapshotUnreadable(Exception):
    def __init__(self, path: str, reason: str) -> None:
        super().__init__(path, reason)
        self.path = path
        self.reason = reason


class SnapshotMalformed(Exception):
    def __init__(self, detail: str) -> None:
        super().__init__(detail)
        self.detail = detail


class SnapshotInconsistent(Exception):
    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


class EntityTaken(Exception):
    def __init__(self, entity_id: str, owner: Owner) -> None:
        super().__init__(entity_id, owner)
        self.entity_id = entity_id
        self.owner = owner


class CommentTaken(Exception):
    def __init__(self, comment_id: str, owner: Owner | None) -> None:
        super().__init__(comment_id, owner)
        self.comment_id = comment_id
        self.owner = owner


class ProjectNotEmpty(Exception):
    def __init__(self, replacements: tuple[Replacement, ...]) -> None:
        super().__init__(replacements)
        self.replacements = replacements


class RootHeld(Exception):
    def __init__(self, recorded: ProjectRecord, holder: ProjectRecord) -> None:
        super().__init__(recorded, holder)
        self.recorded = recorded
        self.holder = holder


class RootsMissing(Exception):
    def __init__(self, projects: tuple[ProjectRecord, ...]) -> None:
        super().__init__(projects)
        self.projects = projects
