"""The codec between engine values and the JSON-only context pool."""

import json
import sys
from collections.abc import Mapping
from datetime import datetime
from pathlib import Path, PurePath
from typing import Any

from pydantic import BaseModel

from unlit.modules.workflow.domain.errors import EngineError
from unlit.modules.workflow.domain.prompt import RepoDocument, RepoDocuments

SUBTASK = "subtask"
"""The id of the pool item that holds the subtask's fixed context."""
SKIPPED = "skipped"
"""The id of the pool item that holds the phases skipped so far."""


class ContextCodec:
    """Turns engine values into JSON values and back."""

    @staticmethod
    def encode(value: Any) -> Any:
        """`value` as JSON values.

        A pydantic model becomes `{"$model": "<module>:<qualname>", "data": <its JSON dump by field name>}`, a path
        `{"$path": <str>}`, a `RepoDocuments` `{"$repo_documents": {"root": <str>, "documents": [<document>]}}` and a
        `RepoDocument` `{"$repo_document": {"path": <str>, "text": <str or null>, "error": <str or null>}}`, a datetime
        `{"$dt": <isoformat>}`, a mapping a dict with every key `str(key)`, a list or a tuple a list, each item encoded;
        anything else is returned unchanged.
        """
        if isinstance(value, BaseModel):
            cls = type(value)
            return {"$model": f"{cls.__module__}:{cls.__qualname__}", "data": value.model_dump(mode="json")}
        if isinstance(value, RepoDocuments):
            return {"$repo_documents": {
                "root": str(value.root), "documents": [ContextCodec.encode(item) for item in value.documents]
            }}
        if isinstance(value, RepoDocument):
            return {"$repo_document": {"path": str(value.path), "text": value.text, "error": value.error}}
        if isinstance(value, PurePath):
            return {"$path": str(value)}
        if isinstance(value, datetime):
            return {"$dt": value.isoformat()}
        if isinstance(value, Mapping):
            return {str(key): ContextCodec.encode(item) for key, item in value.items()}
        if isinstance(value, list | tuple):
            return [ContextCodec.encode(item) for item in value]
        return value

    @staticmethod
    def decode(value: Any) -> Any:
        """The inverse of `encode` over JSON values: each tag back to its model, `RepoDocuments`, `RepoDocument`,
        `Path` or `datetime`, recursively.

        A model's `data` is validated in JSON mode, and data that does not validate raises pydantic's
        `ValidationError`. A `$model` tag that names no pydantic model of a loaded module raises `EngineError`, whose
        `reason` holds the tag.
        """
        if isinstance(value, dict):
            if "$model" in value:
                return ContextCodec.model(value["$model"]).model_validate_json(json.dumps(value["data"]))
            if "$repo_documents" in value:
                body = value["$repo_documents"]
                return RepoDocuments(Path(body["root"]), tuple(ContextCodec.decode(item) for item in body["documents"]))
            if "$repo_document" in value:
                body = value["$repo_document"]
                return RepoDocument(Path(body["path"]), body["text"], body["error"])
            if "$path" in value:
                return Path(value["$path"])
            if "$dt" in value:
                return datetime.fromisoformat(value["$dt"])
            return {key: ContextCodec.decode(item) for key, item in value.items()}
        if isinstance(value, list):
            return [ContextCodec.decode(item) for item in value]
        return value

    @staticmethod
    def model(tag: Any) -> type[BaseModel]:
        """The pydantic model class `tag` names as `<module>:<qualname>`, looked up in the modules already loaded.

        Raises `EngineError`, whose `reason` holds the tag, when the tag is not such a string, its module is not loaded,
        a part of its qualname is missing, or what it names is not a `BaseModel` subclass.
        """
        halves = tag.split(":") if isinstance(tag, str) else []
        if len(halves) != 2 or not all(halves):
            raise EngineError(f"the model tag {tag!r} is not of the form <module>:<qualname>")
        module, qualname = halves
        found: Any = sys.modules.get(module)
        if found is None:
            raise EngineError(f"the model tag {tag!r} names a module that is not loaded")
        for part in qualname.split("."):
            if not hasattr(found, part):
                raise EngineError(f"the model tag {tag!r} names nothing its module holds")
            found = getattr(found, part)
        if not (isinstance(found, type) and issubclass(found, BaseModel)):
            raise EngineError(f"the model tag {tag!r} names no pydantic model")
        return found
