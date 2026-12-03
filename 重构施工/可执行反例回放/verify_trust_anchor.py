"""Verify an Ed25519-signed, out-of-band E-KB-10 chain checkpoint.

The checkpoint must be obtained from a trust domain independent of the mutable
fixture/repository writer. This module verifies a signature; it does not create
or manage private keys.
"""
from __future__ import annotations

import base64
import hashlib
import argparse
import os
from pathlib import Path
import json
import re
import unicodedata
from datetime import datetime
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

CHECKPOINT_SCHEMA = "e-kb-10-trust-checkpoint/v1"
REQUIRED_FIELDS = {
    "schema_version", "key_id", "repository", "branch", "commit_sha",
    "fixture_path", "event_chain_head", "created_at",
}


def _normalize(value: Any) -> Any:
    if isinstance(value, str):
        return unicodedata.normalize("NFC", value)
    if value is None or isinstance(value, (bool, int)):
        return value
    if isinstance(value, float):
        raise ValueError("floats are forbidden in canonical checkpoint JSON")
    if isinstance(value, list):
        return [_normalize(item) for item in value]
    if isinstance(value, dict):
        result = {}
        for key, item in value.items():
            if not isinstance(key, str):
                raise ValueError("checkpoint object keys must be strings")
            normalized_key = unicodedata.normalize("NFC", key)
            if normalized_key in result:
                raise ValueError("duplicate keys after NFC normalization")
            result[normalized_key] = _normalize(item)
        return result
    raise ValueError(f"unsupported checkpoint value: {type(value).__name__}")


def canonical_checkpoint_bytes(checkpoint: dict[str, Any]) -> bytes:
    return json.dumps(
        _normalize(checkpoint), ensure_ascii=False, sort_keys=True,
        separators=(",", ":"), allow_nan=False,
    ).encode("utf-8")


def verify_checkpoint(
    checkpoint: dict[str, Any],
    signature_b64: str,
    trusted_public_key_hex: str,
    *,
    expected_repository: str,
    expected_branch: str,
    expected_commit_sha: str,
    expected_event_chain_head: str,
    expected_fixture_path: str,
) -> None:
    """Raise ValueError on any mismatch; return None only after signature verification."""
    if not isinstance(checkpoint, dict) or set(checkpoint) != REQUIRED_FIELDS:
        raise ValueError("checkpoint fields do not match the v1 contract")
    if checkpoint["schema_version"] != CHECKPOINT_SCHEMA:
        raise ValueError("unsupported checkpoint schema_version")
    if checkpoint["repository"] != expected_repository:
        raise ValueError("checkpoint repository mismatch")
    if checkpoint["branch"] != expected_branch:
        raise ValueError("checkpoint branch mismatch")
    if checkpoint["commit_sha"] != expected_commit_sha:
        raise ValueError("checkpoint commit_sha mismatch")
    if checkpoint["event_chain_head"] != expected_event_chain_head:
        raise ValueError("checkpoint event_chain_head mismatch")
    if checkpoint["fixture_path"] != expected_fixture_path:
        raise ValueError("checkpoint fixture_path mismatch")
    if not re.fullmatch(r"[0-9a-f]{40}", str(checkpoint["commit_sha"])):
        raise ValueError("commit_sha must be a 40-character lowercase Git SHA")
    if not re.fullmatch(r"[0-9a-f]{64}", str(checkpoint["event_chain_head"])):
        raise ValueError("event_chain_head must be a 64-character lowercase SHA-256")
    try:
        datetime.fromisoformat(str(checkpoint["created_at"]).replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("created_at must be an ISO-8601 timestamp") from exc
    try:
        public_bytes = bytes.fromhex(trusted_public_key_hex)
    except ValueError as exc:
        raise ValueError("trusted public key must be hex encoded") from exc
    if len(public_bytes) != 32:
        raise ValueError("Ed25519 public key must be exactly 32 bytes")
    expected_key_id = hashlib.sha256(public_bytes).hexdigest()[:16]
    if checkpoint["key_id"] != expected_key_id:
        raise ValueError("checkpoint key_id does not match pinned public key")
    try:
        signature = base64.b64decode(signature_b64, validate=True)
    except Exception as exc:
        raise ValueError("signature must be valid base64") from exc
    if len(signature) != 64:
        raise ValueError("Ed25519 signature must be exactly 64 bytes")
    try:
        Ed25519PublicKey.from_public_bytes(public_bytes).verify(
            signature, canonical_checkpoint_bytes(checkpoint)
        )
    except InvalidSignature as exc:
        raise ValueError("checkpoint Ed25519 signature verification failed") from exc
