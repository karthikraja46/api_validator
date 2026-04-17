"""
Schema validation using jsonschema — validates API responses against JSON Schema files.
"""

import json
import jsonschema
from typing import List, Dict, Any


_schema_cache: Dict[str, dict] = {}


def load_schema(path: str) -> dict:
    if path not in _schema_cache:
        with open(path) as f:
            _schema_cache[path] = json.load(f)
    return _schema_cache[path]


def validate_schema(data: Any, schema_path: str) -> List[str]:
    """
    Validates `data` against the JSON Schema at `schema_path`.
    Returns a list of error messages (empty = valid).
    """
    schema = load_schema(schema_path)
    validator = jsonschema.Draft7Validator(schema)
    errors = sorted(validator.iter_errors(data), key=lambda e: list(e.path))
    return [f"{'.'.join(str(p) for p in e.path) or 'root'}: {e.message}" for e in errors]


def assert_schema(data: Any, schema_path: str):
    """Raises AssertionError with details if schema validation fails."""
    errors = validate_schema(data, schema_path)
    assert not errors, "Schema validation failed:\n" + "\n".join(f"  - {e}" for e in errors)
