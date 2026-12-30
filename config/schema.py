"""B2 configuration schema validator (Python 3.12 stdlib only, zero external deps).

Every constant entry in config JSON files must contain:
- value: approved non-null value, OR null only when status starts with "PENDING"
         and allow_pending=True
- reason: non-empty plain-English explanation of why this constant exists
- source: non-empty source reference (decision ID, blueprint section, or citation)
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class ConfigValidationError(ValueError):
    """Raised when a configuration file violates the B2 schema."""


def _is_nonempty_str(val: Any) -> bool:
    return isinstance(val, str) and bool(val.strip())


def validate_config_dict(
    data: dict[str, Any],
    *,
    allow_pending: bool = True,
    source_name: str = "<config>",
) -> list[str]:
    """Validate a parsed configuration document.

    Returns a list of validation error strings (empty when valid).
    """
    errors: list[str] = []
    if not isinstance(data, dict):
        return [f"{source_name}: top-level document must be a JSON object"]

    constants = data.get("constants")
    if not isinstance(constants, dict) or not constants:
        return [f"{source_name}: missing or empty 'constants' object"]

    for key, entry in constants.items():
        prefix = f"{source_name}: constants.{key}"
        if not isinstance(entry, dict):
            errors.append(f"{prefix}: entry must be an object with value, reason, source")
            continue

        if "value" not in entry:
            errors.append(f"{prefix}: missing required field 'value'")

        reason = entry.get("reason")
        if not _is_nonempty_str(reason):
            errors.append(f"{prefix}: missing or empty required field 'reason'")

        source = entry.get("source")
        if not _is_nonempty_str(source):
            errors.append(f"{prefix}: missing or empty required field 'source'")

        value = entry.get("value")
        status = entry.get("status", "")
        is_pending = isinstance(status, str) and status.strip().upper().startswith("PENDING")

        if value is None:
            if not (allow_pending and is_pending):
                errors.append(
                    f"{prefix}: 'value' is null without an allowed PENDING status"
                )
        elif isinstance(value, str) and not value.strip():
            errors.append(f"{prefix}: string 'value' must not be empty")

    return errors


def validate_config_file(path: Path, *, allow_pending: bool = True) -> dict[str, Any]:
    """Load and validate a config JSON file, raising ConfigValidationError on failure."""
    raw = json.loads(path.read_text(encoding="utf-8"))
    errors = validate_config_dict(raw, allow_pending=allow_pending, source_name=path.name)
    if errors:
        raise ConfigValidationError("\n".join(errors))
    return raw
