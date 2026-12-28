"""
Which operations of an agent's tool change data, read from the API definition the
tool was made from.
"""

import json
import logging
from typing import Any

import yaml

logger = logging.getLogger(__name__)

# RFC 9110 "safe" methods: the caller does not ask for any change.
_SAFE_METHODS = {"get", "head", "options", "trace"}
_METHODS = _SAFE_METHODS | {"post", "put", "patch", "delete"}


def parse_api_definition(definition: Any) -> dict[str, Any] | None:
    """An API definition given as an object, or as JSON or YAML text."""
    if isinstance(definition, str):
        try:
            definition = json.loads(definition)
        except ValueError:
            try:
                definition = yaml.safe_load(definition)
            except yaml.YAMLError:
                # No exc_info: the parser quotes the document in its message.
                logger.warning("Could not parse an agent tool's API definition.")
                return None
    return definition if isinstance(definition, dict) else None


def split_openapi_operations(definition: Any) -> tuple[list[str], list[str]]:
    """
    (operations that only read, operations that can change data), by HTTP method.

    A POST that only searches counts as able to change data: the definition does
    not tell them apart. Operations are named by operationId, else "METHOD /path".
    """
    spec = parse_api_definition(definition) or {}
    paths = spec.get("paths")
    read: list[str] = []
    write: list[str] = []
    for path, item in (paths if isinstance(paths, dict) else {}).items():
        for method, operation in (item if isinstance(item, dict) else {}).items():
            if str(method).lower() not in _METHODS:
                continue
            operation_id = (
                operation.get("operationId") if isinstance(operation, dict) else None
            )
            name = str(operation_id or f"{str(method).upper()} {path}")
            (read if str(method).lower() in _SAFE_METHODS else write).append(name)
    return sorted(set(read)), sorted(set(write))


def split_smithy_operations(definition: Any) -> tuple[list[str], list[str]]:
    """
    (operations that only read, operations that can change data) of a Smithy JSON
    model. An operation reads when it carries the `readonly` trait or is bound to a
    safe HTTP method; anything else can change data.
    """
    model = parse_api_definition(definition) or {}
    shapes = model.get("shapes")
    read: list[str] = []
    write: list[str] = []
    for shape_id, shape in (shapes if isinstance(shapes, dict) else {}).items():
        if not isinstance(shape, dict) or shape.get("type") != "operation":
            continue
        traits = shape.get("traits")
        traits = traits if isinstance(traits, dict) else {}
        http = traits.get("smithy.api#http")
        method = http.get("method") if isinstance(http, dict) else None
        reads = "smithy.api#readonly" in traits or str(method).lower() in _SAFE_METHODS
        name = str(shape_id).rsplit("#", 1)[-1]
        (read if reads else write).append(name)
    return sorted(set(read)), sorted(set(write))
