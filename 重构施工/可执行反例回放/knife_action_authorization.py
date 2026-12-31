"""Host-verified action authorization for Knife plans.

A Knife/model-authored safety_gate string is never an authorization.
The host supplies an independent verifier backed by its trusted permit,
identity, competence and hazard-control systems.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Callable

class KnifeAuthorizationError(ValueError):
    pass

Verifier = Callable[[dict[str, Any]], dict[str, Any]]

REQUIRED_AUTH_FIELDS = (
    "authorization_id", "decision", "action_id", "target_identity_snapshot",
    "authorized_stage", "authorized_operation", "asset_state_ref",
    "hazard_review_ref", "competent_person_ref", "issued_at", "expires_at",
    "issuer_ref", "signature_ref",
)

def _text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())

def _timestamp(value: Any) -> datetime | None:
    if not _text(value):
        return None
    try:
        result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return result if result.tzinfo is not None and result.utcoffset() is not None else None

def validate_host_action_authorization(
    *, plan: dict[str, Any], authorization: dict[str, Any] | None,
    verifier: Verifier | None,
) -> dict[str, Any]:
    """Validate scope and require an independent host verifier result.

    The verifier must check the authorization signature and current permit/
    personnel/asset-state records. A boolean supplied by the model is not trusted.
    """
    if not isinstance(plan, dict):
        raise KnifeAuthorizationError("Knife plan object required")
    if not isinstance(authorization, dict):
        raise KnifeAuthorizationError("host action authorization receipt required")
    if not callable(verifier):
        raise KnifeAuthorizationError("trusted host authorization verifier required")

    missing = [key for key in REQUIRED_AUTH_FIELDS if key not in authorization]
    if missing:
        raise KnifeAuthorizationError(f"authorization missing fields: {missing}")
    for key in REQUIRED_AUTH_FIELDS:
        if key == "target_identity_snapshot":
            continue
        if key in ("issued_at", "expires_at"):
            continue
        if not _text(authorization.get(key)):
            raise KnifeAuthorizationError(f"authorization {key} must be non-empty text")

    if authorization.get("decision") != "authorized":
        raise KnifeAuthorizationError("host authorization decision is not authorized")
    if authorization.get("action_id") != plan.get("action_id"):
        raise KnifeAuthorizationError("authorization action_id does not match Knife plan")
    if authorization.get("authorized_stage") != plan.get("stage"):
        raise KnifeAuthorizationError("authorization stage does not match Knife plan")
    if authorization.get("authorized_operation") != plan.get("atomic_operation"):
        raise KnifeAuthorizationError("authorization operation does not match Knife plan")
    if authorization.get("target_identity_snapshot") != plan.get("target_identity_snapshot"):
        raise KnifeAuthorizationError("authorization target identity does not match Knife plan")

    issued = _timestamp(authorization.get("issued_at"))
    expires = _timestamp(authorization.get("expires_at"))
    if issued is None or expires is None or expires <= issued:
        raise KnifeAuthorizationError("authorization timestamps must be valid offset-aware values")
    now = datetime.now(issued.tzinfo)
    if now < issued or now >= expires:
        raise KnifeAuthorizationError("host action authorization is not currently valid")

    try:
        verified = verifier(dict(authorization))
    except Exception as exc:
        raise KnifeAuthorizationError(f"host authorization verification failed: {exc}") from exc
    if not isinstance(verified, dict) or verified.get("verified") is not True:
        raise KnifeAuthorizationError("trusted host verifier did not verify authorization")
    if verified.get("authorization_id") != authorization.get("authorization_id"):
        raise KnifeAuthorizationError("host verifier returned a different authorization identity")
    if verified.get("scope_digest") != authorization.get("scope_digest"):
        raise KnifeAuthorizationError("host verifier scope digest does not match authorization")
    if not _text(authorization.get("scope_digest")):
        raise KnifeAuthorizationError("authorization scope_digest is required")

    return {
        "authorization_status": "host_verified",
        "authorization_id": authorization["authorization_id"],
        "scope_digest": authorization["scope_digest"],
        "issuer_ref": authorization["issuer_ref"],
        "host_verifier_ref": verified.get("verifier_ref", "host_verifier"),
        "verified_at": verified.get("verified_at"),
        "model_safety_claim_ignored": True,
    }
