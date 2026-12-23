"""Canonical identity digest for Engine-authored prediction revisions."""
from __future__ import annotations

import hashlib
import json
from typing import Any

IDENTITY_FIELDS = ("prediction_id", "mechanism_id", "registration_id", "revision_id")


def prediction_identity_digest(refs: Any) -> str:
    if not isinstance(refs, list) or not refs:
        raise ValueError("prediction identity refs must be a non-empty list")
    normalized = []
    seen = set()
    for index, ref in enumerate(refs):
        if not isinstance(ref, dict):
            raise ValueError(f"prediction identity ref {index} must be an object")
        row = {}
        for field in IDENTITY_FIELDS:
            value = ref.get(field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"prediction identity ref {index}.{field} must be non-empty text")
            row[field] = value
        if row["prediction_id"] in seen:
            raise ValueError("prediction identity refs contain duplicate prediction_id")
        seen.add(row["prediction_id"])
        normalized.append(row)
    normalized.sort(key=lambda row: row["prediction_id"])
    payload = json.dumps(normalized, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()
