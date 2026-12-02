RUN_PROJECTS = (
    """CREATE TABLE projects (
    id INTEGER PRIMARY KEY,
    repo_dir TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL
)""",
)
