from unlit.modules.board.application.services.card_service import CardService
from unlit.modules.board.application.services.comment_service import CommentService
from unlit.modules.board.application.services.document_service import DocumentService
from unlit.modules.board.application.services.import_service import ImportService
from unlit.modules.board.application.services.issue_service import IssueService
from unlit.modules.board.application.services.ref_service import RefService
from unlit.modules.board.application.services.snapshot_service import SnapshotService
from unlit.modules.board.application.services.tag_service import TagService
from unlit.modules.board.contract import (
    Abroad,
    Absent,
    AddCard,
    AddCardResult,
    AddComment,
    AddCommentResult,
    AddDocument,
    AddDocumentResult,
    Added,
    AddRef,
    AddRefResult,
    AddTags,
    AddTagsResult,
    Alien,
    Ambiguous,
    Amended,
    Anonymous,
    Blank,
    BlockCard,
    BlockCardResult,
    Blocked,
    Catalogued,
    Closed,
    CloseIssue,
    CloseIssueResult,
    Commented,
    Corrupt,
    Cyclic,
    DeleteCard,
    DeleteCardResult,
    DeleteComment,
    DeleteCommentResult,
    Deleted,
    Derived,
    Displayed,
    Diverged,
    DocumentDetail,
    Elsewhere,
    Erased,
    Escaped,
    ExportBoard,
    ExportBoardResult,
    Exported,
    Filed,
    Foreign,
    Grown,
    Held,
    ImportBoard,
    ImportBoardResult,
    Imported,
    Inconsistent,
    Invalid,
    IssueDetail,
    Labels,
    ListCards,
    ListCardsResult,
    ListComments,
    ListCommentsResult,
    ListDocuments,
    ListDocumentsResult,
    Listed,
    ListIssues,
    ListIssuesResult,
    ListTags,
    ListTagsResult,
    Looped,
    Malformed,
    Missing,
    Mute,
    NextCards,
    NextCardsResult,
    Nowhere,
    Occupied,
    Opened,
    OpenIssue,
    OpenIssueResult,
    Outside,
    Overseas,
    Owned,
    Parental,
    Plain,
    Ready,
    Referenced,
    Reflexive,
    RemoveRef,
    RemoveRefResult,
    RemoveTags,
    RemoveTagsResult,
    Reopened,
    ReopenIssue,
    ReopenIssueResult,
    Repeated,
    Restored,
    RestoreDocument,
    RestoreDocumentResult,
    Revised,
    Rootless,
    ShowCard,
    ShowCardResult,
    Shown,
    ShowTree,
    ShowTreeResult,
    Sourceless,
    Tagged,
    Taken,
    Tally,
    Thread,
    Tracked,
    Unbacked,
    UnblockCard,
    UnblockCardResult,
    Unblocked,
    Unfit,
    Unheard,
    Unknown,
    Unreadable,
    Unreasoned,
    Unreferenced,
    Untaggable,
    Untagged,
    Untracked,
    UpdateCard,
    UpdateCardResult,
    Updated,
    UpdateDocument,
    UpdateDocumentResult,
    UpdateIssue,
    UpdateIssueResult,
    Viewed,
)
from unlit.modules.board.domain.errors import (
    BlockCycle,
    CardHasChildren,
    CardInOtherProject,
    CardNotFound,
    CommentInOtherProject,
    CommentNotFound,
    CommentTaken,
    ContentLost,
    DocumentInOtherProject,
    DocumentNotFound,
    DuplicatePath,
    DuplicateStem,
    EmptyComment,
    EntityInOtherProject,
    EntityNotFound,
    EntityTaken,
    InvalidTag,
    IssueInOtherProject,
    IssueNotFound,
    NoAuthor,
    NoCurrentProject,
    NotCommentable,
    NotMarkdown,
    NotTaggable,
    ParentCycle,
    PathOutsideProject,
    ProjectNotEmpty,
    RestoreConflict,
    RootHeld,
    RootsMissing,
    SelfReference,
    SnapshotInconsistent,
    SnapshotMalformed,
    SnapshotUnreadable,
    SourceNotFound,
    StatusIsDerived,
    UnfitBlocker,
    UnknownBlocker,
    UnknownCloseReason,
    UnknownIssueStatus,
    UnknownStatus,
)


class BoardController:
    def __init__(self, service: CardService, issues: IssueService, comments: CommentService, documents: DocumentService,
                 tags: TagService, refs: RefService, snapshots: SnapshotService, imports: ImportService) -> None:
        self._service = service
        self._issues = issues
        self._comments = comments
        self._documents = documents
        self._tags = tags
        self._refs = refs
        self._snapshots = snapshots
        self._imports = imports

    def add(self, cmd: AddCard) -> AddCardResult:
        try:
            detail = self._service.add(cmd.cwd, cmd.title, cmd.description, cmd.parent_id, cmd.blocked_by)
        except NoCurrentProject as error:
            return Outside(error.start)
        except CardNotFound as error:
            return Missing(error.card_id)
        except CardInOtherProject as error:
            return Foreign(error.card_id, error.owner)
        except UnknownBlocker as error:
            return Unknown(error.blocker_id)
        except UnfitBlocker as error:
            return Unfit(error.kind)
        return Added(detail)

    def show(self, cmd: ShowCard) -> ShowCardResult:
        try:
            detail = self._service.show(cmd.cwd, cmd.card_id)
        except NoCurrentProject as error:
            return Outside(error.start)
        except CardNotFound as error:
            return Missing(error.card_id)
        except PathOutsideProject as error:
            return Escaped(error.path, error.root)
        if isinstance(detail, DocumentDetail):
            return Displayed(detail)
        if isinstance(detail, IssueDetail):
            return Viewed(detail)
        return Shown(detail)

    def list_cards(self, cmd: ListCards) -> ListCardsResult:
        try:
            details = self._service.list_cards(cmd.cwd, cmd.status, cmd.parent_id)
        except NoCurrentProject as error:
            return Outside(error.start)
        return Listed(details)

    def update(self, cmd: UpdateCard) -> UpdateCardResult:
        try:
            detail = self._service.update(cmd.cwd, cmd.card_id, cmd.title, cmd.description, cmd.status, cmd.parent_id,
                                          cmd.clear_parent)
        except NoCurrentProject as error:
            return Outside(error.start)
        except CardNotFound as error:
            return Missing(error.card_id)
        except CardInOtherProject as error:
            return Foreign(error.card_id, error.owner)
        except StatusIsDerived:
            return Derived()
        except UnknownStatus as error:
            return Invalid(error.status)
        except ParentCycle as error:
            return Cyclic(error.card_id, error.parent_id)
        return Updated(detail)

    def delete(self, cmd: DeleteCard) -> DeleteCardResult:
        try:
            card_ids = self._service.delete(cmd.cwd, cmd.card_id, cmd.cascade)
        except NoCurrentProject as error:
            return Outside(error.start)
        except CardNotFound as error:
            return Missing(error.card_id)
        except CardInOtherProject as error:
            return Foreign(error.card_id, error.owner)
        except CardHasChildren as error:
            return Parental(error.card_id)
        except IssueInOtherProject as error:
            return Elsewhere(error.issue_id, error.owner)
        except DocumentInOtherProject as error:
            return Abroad(error.document_id, error.owner)
        return Deleted(card_ids)

    def block(self, cmd: BlockCard) -> BlockCardResult:
        try:
            detail = self._service.block(cmd.cwd, cmd.card_id, cmd.blocker_id)
        except NoCurrentProject as error:
            return Outside(error.start)
        except CardNotFound as error:
            return Missing(error.card_id)
        except CardInOtherProject as error:
            return Foreign(error.card_id, error.owner)
        except UnknownBlocker as error:
            return Unknown(error.blocker_id)
        except UnfitBlocker as error:
            return Unfit(error.kind)
        except BlockCycle as error:
            return Looped(error.card_id, error.blocker_id)
        return Blocked(detail)

    def unblock(self, cmd: UnblockCard) -> UnblockCardResult:
        try:
            detail = self._service.unblock(cmd.cwd, cmd.card_id, cmd.blocker_id)
        except NoCurrentProject as error:
            return Outside(error.start)
        except CardNotFound as error:
            return Missing(error.card_id)
        except CardInOtherProject as error:
            return Foreign(error.card_id, error.owner)
        return Unblocked(detail)

    def tree(self, cmd: ShowTree) -> ShowTreeResult:
        try:
            trees = self._service.tree(cmd.cwd, cmd.card_id)
        except NoCurrentProject as error:
            return Outside(error.start)
        except CardNotFound as error:
            return Missing(error.card_id)
        except CardInOtherProject as error:
            return Foreign(error.card_id, error.owner)
        return Grown(trees)

    def next_cards(self, cmd: NextCards) -> NextCardsResult:
        try:
            details = self._service.next_cards(cmd.cwd, cmd.limit, cmd.parent_id)
        except NoCurrentProject as error:
            return Outside(error.start)
        except CardNotFound as error:
            return Missing(error.card_id)
        except CardInOtherProject as error:
            return Foreign(error.card_id, error.owner)
        return Ready(details)

    def open_issue(self, cmd: OpenIssue) -> OpenIssueResult:
        try:
            detail = self._issues.open(cmd.cwd, cmd.title, cmd.body, cmd.blocks, cmd.refs)
        except NoCurrentProject as error:
            return Outside(error.start)
        except EntityNotFound as error:
            return Nowhere(error.entity_id)
        except CardNotFound as error:
            return Missing(error.card_id)
        return Opened(detail)

    def list_issues(self, cmd: ListIssues) -> ListIssuesResult:
        try:
            details = self._issues.list_issues(cmd.cwd, cmd.status)
        except NoCurrentProject as error:
            return Outside(error.start)
        except UnknownIssueStatus as error:
            return Invalid(error.status)
        return Filed(details)

    def update_issue(self, cmd: UpdateIssue) -> UpdateIssueResult:
        try:
            detail = self._issues.update(cmd.cwd, cmd.issue_id, cmd.title, cmd.body)
        except NoCurrentProject as error:
            return Outside(error.start)
        except IssueNotFound as error:
            return Absent(error.issue_id)
        except IssueInOtherProject as error:
            return Elsewhere(error.issue_id, error.owner)
        return Revised(detail)

    def close_issue(self, cmd: CloseIssue) -> CloseIssueResult:
        try:
            detail = self._issues.close(cmd.cwd, cmd.issue_id, cmd.reason)
        except NoCurrentProject as error:
            return Outside(error.start)
        except UnknownCloseReason as error:
            return Unreasoned(error.reason)
        except IssueNotFound as error:
            return Absent(error.issue_id)
        except IssueInOtherProject as error:
            return Elsewhere(error.issue_id, error.owner)
        return Closed(detail)

    def reopen_issue(self, cmd: ReopenIssue) -> ReopenIssueResult:
        try:
            detail = self._issues.reopen(cmd.cwd, cmd.issue_id)
        except NoCurrentProject as error:
            return Outside(error.start)
        except IssueNotFound as error:
            return Absent(error.issue_id)
        except IssueInOtherProject as error:
            return Elsewhere(error.issue_id, error.owner)
        return Reopened(detail)

    def add_comment(self, cmd: AddComment) -> AddCommentResult:
        try:
            comment = self._comments.add(cmd.cwd, cmd.entity_id, cmd.body, cmd.author)
        except NoCurrentProject as error:
            return Outside(error.start)
        except NoAuthor:
            return Anonymous()
        except EntityNotFound as error:
            return Nowhere(error.entity_id)
        except EntityInOtherProject as error:
            return Alien(error.entity_id, error.kind, error.owner)
        except NotCommentable as error:
            return Mute(error.kind)
        except EmptyComment:
            return Blank()
        return Commented(comment)

    def list_comments(self, cmd: ListComments) -> ListCommentsResult:
        try:
            comments, rendered = self._comments.list_comments(cmd.cwd, cmd.entity_id)
        except NoCurrentProject as error:
            return Outside(error.start)
        except EntityNotFound as error:
            return Nowhere(error.entity_id)
        except EntityInOtherProject as error:
            return Alien(error.entity_id, error.kind, error.owner)
        return Thread(comments, rendered)

    def delete_comment(self, cmd: DeleteComment) -> DeleteCommentResult:
        try:
            comment = self._comments.delete(cmd.cwd, cmd.comment_id)
        except NoCurrentProject as error:
            return Outside(error.start)
        except CommentNotFound as error:
            return Unheard(error.comment_id)
        except CommentInOtherProject as error:
            return Overseas(error.comment_id, error.owner)
        return Erased(comment)

    def add_document(self, cmd: AddDocument) -> AddDocumentResult:
        try:
            detail = self._documents.add(cmd.cwd, cmd.path, cmd.title, cmd.tags)
        except NoCurrentProject as error:
            return Outside(error.start)
        except PathOutsideProject as error:
            return Escaped(error.path, error.root)
        except NotMarkdown as error:
            return Plain(error.path)
        except SourceNotFound as error:
            return Sourceless(error.path)
        except DuplicatePath as error:
            return Taken(error.source_path, error.document_id)
        except DuplicateStem as error:
            return Ambiguous(error.stem, error.source_path)
        except InvalidTag as error:
            return Malformed(error.tag)
        return Tracked(detail)

    def list_documents(self, cmd: ListDocuments) -> ListDocumentsResult:
        try:
            details = self._documents.list_documents(cmd.cwd, cmd.missing, cmd.tags)
        except NoCurrentProject as error:
            return Outside(error.start)
        except PathOutsideProject as error:
            return Escaped(error.path, error.root)
        except InvalidTag as error:
            return Malformed(error.tag)
        return Catalogued(details)

    def update_document(self, cmd: UpdateDocument) -> UpdateDocumentResult:
        try:
            detail = self._documents.update(cmd.cwd, cmd.document_id, cmd.path, cmd.title)
        except NoCurrentProject as error:
            return Outside(error.start)
        except DocumentNotFound as error:
            return Untracked(error.document_id)
        except DocumentInOtherProject as error:
            return Abroad(error.document_id, error.owner)
        except PathOutsideProject as error:
            return Escaped(error.path, error.root)
        except NotMarkdown as error:
            return Plain(error.path)
        except SourceNotFound as error:
            return Sourceless(error.path)
        except DuplicatePath as error:
            return Taken(error.source_path, error.document_id)
        except DuplicateStem as error:
            return Ambiguous(error.stem, error.source_path)
        return Amended(detail)

    def restore_document(self, cmd: RestoreDocument) -> RestoreDocumentResult:
        try:
            detail = self._documents.restore(cmd.cwd, cmd.document_id, cmd.force)
        except NoCurrentProject as error:
            return Outside(error.start)
        except DocumentNotFound as error:
            return Untracked(error.document_id)
        except DocumentInOtherProject as error:
            return Abroad(error.document_id, error.owner)
        except ContentLost as error:
            return Unbacked(error.document_id)
        except PathOutsideProject as error:
            return Escaped(error.path, error.root)
        except RestoreConflict as error:
            return Diverged(error.source_path)
        return Restored(detail)

    def add_tags(self, cmd: AddTags) -> AddTagsResult:
        try:
            tags = self._tags.add(cmd.cwd, cmd.entity_id, cmd.tags)
        except NoCurrentProject as error:
            return Outside(error.start)
        except EntityNotFound as error:
            return Nowhere(error.entity_id)
        except EntityInOtherProject as error:
            return Alien(error.entity_id, error.kind, error.owner)
        except NotTaggable as error:
            return Untaggable(error.kind)
        except InvalidTag as error:
            return Malformed(error.tag)
        return Tagged(cmd.entity_id, tags)

    def remove_tags(self, cmd: RemoveTags) -> RemoveTagsResult:
        try:
            tags = self._tags.remove(cmd.cwd, cmd.entity_id, cmd.tags)
        except NoCurrentProject as error:
            return Outside(error.start)
        except EntityNotFound as error:
            return Nowhere(error.entity_id)
        except EntityInOtherProject as error:
            return Alien(error.entity_id, error.kind, error.owner)
        except NotTaggable as error:
            return Untaggable(error.kind)
        except InvalidTag as error:
            return Malformed(error.tag)
        return Untagged(cmd.entity_id, tags)

    def list_tags(self, cmd: ListTags) -> ListTagsResult:
        try:
            if cmd.entity_id is None:
                return Tally(self._tags.counts(cmd.cwd))
            return Labels(cmd.entity_id, self._tags.on(cmd.cwd, cmd.entity_id))
        except NoCurrentProject as error:
            return Outside(error.start)
        except EntityNotFound as error:
            return Nowhere(error.entity_id)
        except EntityInOtherProject as error:
            return Alien(error.entity_id, error.kind, error.owner)

    def add_ref(self, cmd: AddRef) -> AddRefResult:
        try:
            refs = self._refs.add(cmd.cwd, cmd.src_id, cmd.dst_id)
        except NoCurrentProject as error:
            return Outside(error.start)
        except EntityNotFound as error:
            return Nowhere(error.entity_id)
        except EntityInOtherProject as error:
            return Alien(error.entity_id, error.kind, error.owner)
        except SelfReference as error:
            return Reflexive(error.entity_id)
        return Referenced(cmd.src_id, refs)

    def remove_ref(self, cmd: RemoveRef) -> RemoveRefResult:
        try:
            refs = self._refs.remove(cmd.cwd, cmd.src_id, cmd.dst_id)
        except NoCurrentProject as error:
            return Outside(error.start)
        except EntityNotFound as error:
            return Nowhere(error.entity_id)
        except EntityInOtherProject as error:
            return Alien(error.entity_id, error.kind, error.owner)
        return Unreferenced(cmd.src_id, refs)

    def export(self, cmd: ExportBoard) -> ExportBoardResult:
        try:
            snapshots = self._snapshots.export(cmd.cwd, cmd.everything)
        except NoCurrentProject as error:
            return Outside(error.start)
        except PathOutsideProject as error:
            return Escaped(error.path, error.root)
        return Exported(snapshots)

    def load(self, cmd: ImportBoard) -> ImportBoardResult:
        try:
            report = self._imports.load(cmd.cwd, cmd.file, cmd.replace)
        except SnapshotUnreadable as error:
            return Unreadable(error.path, error.reason)
        except SnapshotMalformed as error:
            return Corrupt(error.detail)
        except SnapshotInconsistent as error:
            return Inconsistent(error.reason)
        except EntityTaken as error:
            return Owned(error.entity_id, error.owner)
        except CommentTaken as error:
            return Repeated(error.comment_id, error.owner)
        except ProjectNotEmpty as error:
            return Occupied(error.replacements)
        except RootHeld as error:
            return Held(error.recorded, error.holder)
        except RootsMissing as error:
            return Rootless(error.projects)
        return Imported(report)
