from datetime import datetime


def iso(value: datetime | None) -> str | None:
    """The column encoding of a timestamp: ISO-8601 text; `None` stays `None`."""
    return None if value is None else value.isoformat()
