from unlit.platform.sql.client import Migration
from unlit.platform.sql.tables.projects import PROJECTS

MIGRATION = Migration(1, (*PROJECTS,))
