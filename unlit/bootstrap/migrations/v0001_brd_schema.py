from unlit.infra.sql.client import Migration
from unlit.infra.sql.tables.blocked_by import BLOCKED_BY
from unlit.infra.sql.tables.cards import CARDS
from unlit.infra.sql.tables.comments import COMMENTS
from unlit.infra.sql.tables.documents import DOCUMENTS
from unlit.infra.sql.tables.entities import ENTITIES
from unlit.infra.sql.tables.issues import ISSUES
from unlit.infra.sql.tables.projects import PROJECTS
from unlit.infra.sql.tables.refs import REFS
from unlit.infra.sql.tables.tags import TAGS

MIGRATION = Migration(1, (*PROJECTS, *ENTITIES, *CARDS, *ISSUES, *DOCUMENTS, *COMMENTS, *TAGS, *BLOCKED_BY, *REFS))
