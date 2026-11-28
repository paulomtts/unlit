from dataclasses import dataclass


@dataclass(frozen=True)
class Project:
    """A registered folder: its fields, in this order, are the keys the commands show."""

    id: str
    name: str
    root_path: str
    created_at: str
