"""Fail-closed replay checks for E-KB-10 identity-resolution fixtures.

This module validates fixture structure and reference contracts only. It does
not decide physical mechanism truth or production KB completeness.
"""
from __future__ import annotations

import json
import unicodedata
import hashlib
from pathlib import Path
from typing import Any

PROJECTION_FIELDS = (
    "causal_subject", "causal_process", "operating_preconditions",
    "result_boundary", "falsifiable_axis", "counterfactual_prediction",
)
STATE_FIELDS = (
    "claim_admissibility", "case_evidence_assessment",
    "identity_resolution", "formal_registration",
)


def _text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _projection_ok(value: Any) -> bool:
    if not isinstance(value, dict):
        return False
    for key in ("causal_subject", "causal_process", "result_boundary",
                "counterfactual_prediction"):
        if not _text(value.get(key)):
            return False
    for key in ("operating_preconditions", "falsifiable_axis"):
        seq = value.get(key)
        if not isinstance(seq, list) or not seq or not all(_text(x) for x in seq):
            return False
    return True


def canonical_projection_bytes(projection: dict[str, Any]) -> bytes:
    """Canonical UTF-8 representation of the six definition fields."""
    if not _projection_ok(projection):
        raise ValueError("incomplete definition_projection")
    value = {key: projection[key] for key in PROJECTION_FIELDS}
    def normalize(item: Any) -> Any:
        if isinstance(item, float):
            raise ValueError("floating-point values are forbidden in canonical projections")
        if isinstance(item, dict) and any(not isinstance(k, str) for k in item):
            raise ValueError("canonical projection object keys must be strings")
        if isinstance(item, str):
            return unicodedata.normalize("NFC", item)
        if isinstance(item, list):
            return [normalize(x) for x in item]
        if isinstance(item, dict):
            return {k: normalize(v) for k, v in item.items()}
        return item
    normalized = normalize(value)
    return json.dumps(normalized, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")


def projection_digest(projection: dict[str, Any]) -> str:
    return hashlib.sha256(canonical_projection_bytes(projection)).hexdigest()


def replay_idempotency_vector(vector: dict[str, Any]) -> dict[str, str]:
    """Execute same-revision idempotency using server-recomputed projections only."""
    stored = vector.get("stored_definition_projection")
    incoming = vector.get("incoming_definition_projection")
    if not _projection_ok(stored) or not _projection_ok(incoming):
        return {"action": "reject_invalid_definition_projection"}
    # caller_content_digest is deliberately never read.
    stored_digest = projection_digest(stored)
    incoming_digest = projection_digest(incoming)
    if stored_digest == incoming_digest:
        return {
            "action": "reuse_existing_decision",
            "decision_id": str(vector.get("stored_decision_id", "")),
            "mechanism_id": str(vector.get("stored_mechanism_id", "")),
            "server_digest": incoming_digest,
        }
    return {
        "action": "reject_revision_content_conflict",
        "decision_id": "",
        "mechanism_id": "",
        "server_digest": incoming_digest,
    }


def _walk(value: Any):
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from _walk(child)
    elif isinstance(value, list):
        for child in value:
            yield from _walk(child)


def _evidence_objects(case: dict[str, Any]) -> dict[str, dict[str, Any]]:
    found: dict[str, dict[str, Any]] = {}
    for obj in _walk(case):
        ref = obj.get("evidence_ref")
        if _text(ref):
            found[ref] = obj
    return found


def _claim_and_comparisons(case: dict[str, Any], adversarial: bool):
    if adversarial:
        claim = case.get("candidate_claim_projection")
        comparisons = case.get("comparison_identities", [])
        if case.get("case_id") in {"N12A", "N12B"}:
            return None, []
        return claim, comparisons if isinstance(comparisons, list) else []
    claim = case.get("candidate")
    if not isinstance(claim, dict):
        return None, []
    comparisons = case.get("comparison_identities", [])
    return claim, comparisons if isinstance(comparisons, list) else []


def _state(case: dict[str, Any], key: str) -> dict[str, Any] | None:
    value = case.get(key)
    return value if isinstance(value, dict) else None


def _revision_refs(evidence: dict[str, Any]) -> dict[str, str]:
    refs = evidence.get("mechanism_definition_revision_refs", [])
    if not isinstance(refs, list):
        return {}
    result = {}
    for item in refs:
        if isinstance(item, dict) and _text(item.get("mechanism_id")) and _text(item.get("mechanism_definition_revision_id")):
            result[item["mechanism_id"]] = item["mechanism_definition_revision_id"]
    return result


def _endpoint_identity_refs(evidence: dict[str, Any]) -> set[str]:
    endpoints = evidence.get("compared_endpoints", [])
    if not isinstance(endpoints, list):
        return set()
    revisions = _revision_refs(evidence)
    found = set()
    for endpoint in endpoints:
        if not isinstance(endpoint, str):
            continue
        if endpoint.startswith("identity:"):
            found.add(endpoint.split(":", 1)[1])
        elif endpoint in revisions:
            # Legacy N12 fixtures use bare mechanism IDs in coverage endpoints.
            found.add(endpoint)
    return found


def _claim_ref_ok(evidence: dict[str, Any], claim: dict[str, Any]) -> bool:
    ref = evidence.get("claim_ref")
    return (isinstance(ref, dict)
            and ref.get("claim_id") == claim.get("claim_id")
            and ref.get("claim_revision_id") == claim.get("claim_revision_id"))


CLAIM_ADMISSIBILITY_STATES = {
    "draft", "submitted", "under_review", "needs_definition", "admissible",
    "rejected_definition", "withdrawn", "superseded", "not_applicable",
}
CASE_EVIDENCE_STATES = {
    "not_assessed", "insufficient", "supported", "contradicted", "mixed",
    "not_applicable",
}
IDENTITY_RESOLUTION_STATES = {
    "not_started", "under_review", "blocked_unknown", "map_existing",
    "create_new", "closed_no_identity", "not_applicable",
}
FORMAL_REGISTRATION_STATES = {
    "not_created", "created", "reused_existing", "blocked", "not_applicable",
}
STATE_ENUMS = {
    "claim_admissibility": CLAIM_ADMISSIBILITY_STATES,
    "case_evidence_assessment": CASE_EVIDENCE_STATES,
    "identity_resolution": IDENTITY_RESOLUTION_STATES,
    "formal_registration": FORMAL_REGISTRATION_STATES,
}


def _expected_status(case: dict[str, Any], field: str) -> str | None:
    expected = case.get("expected")
    if not isinstance(expected, dict):
        return None
    value = expected.get(field)
    return value if isinstance(value, str) else None


def _validate_four_layer_state(case: dict[str, Any], prefix: str) -> list[str]:
    errors: list[str] = []
    expected = case.get("expected")
    if not isinstance(expected, dict):
        return [f"{prefix}.expected: required object for four-layer comparison"]
    for field, allowed in STATE_ENUMS.items():
        state = _state(case, field)
        if state is None:
            continue
        status = state.get("status")
        if status not in allowed:
            errors.append(f"{prefix}.{field}.status: invalid enum {status!r}")
            continue
        if expected.get(field) != status:
            errors.append(
                f"{prefix}.{field}.status: {status!r} differs from expected {expected.get(field)!r}"
            )
    identity = _state(case, "identity_resolution")
    admissibility = _state(case, "claim_admissibility")
    if identity and admissibility:
        a, i = admissibility.get("status"), identity.get("status")
        if a in {"needs_definition", "rejected_definition", "withdrawn", "superseded", "not_applicable"} and i not in {"not_applicable", "not_started"}:
            errors.append(f"{prefix}: inadmissible/not-applicable claim cannot enter identity resolution")
        if i in {"map_existing", "create_new"} and a != "admissible":
            errors.append(f"{prefix}: map_existing/create_new requires admissible claim")
    registration = _state(case, "formal_registration")
    if registration and identity:
        if identity.get("status") in {"map_existing", "create_new"} and registration.get("status") not in {"not_created", "not_applicable"}:
            errors.append(f"{prefix}.formal_registration: identity resolution must not silently perform formal registration")
    return errors


def validate_case(case: dict[str, Any], source: str, adversarial: bool = False) -> list[str]:
    errors: list[str] = []
    cid = case.get("case_id", "<missing-case-id>")
    prefix = f"{source}:{cid}"
    errors.extend(_validate_four_layer_state(case, prefix))
    for field in STATE_FIELDS:
        state = _state(case, field)
        if state is None:
            errors.append(f"{prefix}.{field}: missing state object")
            continue
        if not _text(state.get("status")) or not _text(state.get("reason")):
            errors.append(f"{prefix}.{field}: status/reason must be non-empty")
        if not isinstance(state.get("evidence_refs"), list):
            errors.append(f"{prefix}.{field}.evidence_refs: must be a list")

    identity = _state(case, "identity_resolution")
    admissibility = _state(case, "claim_admissibility")
    if identity and admissibility:
        status = identity.get("status")
        adm = admissibility.get("status")
        if adm != "admissible" and status not in {"not_applicable", "not_started"}:
            errors.append(f"{prefix}.identity_resolution: non-admissible claim entered identity resolution")
        if status in {"map_existing", "create_new"} and adm != "admissible":
            errors.append(f"{prefix}.identity_resolution: map/create requires admissible claim")

    claim, comparisons = _claim_and_comparisons(case, adversarial)
    if claim is not None:
        if not _text(claim.get("claim_id")) or not _text(claim.get("claim_revision_id")):
            errors.append(f"{prefix}.candidate_claim_projection: missing claim/revision ID")
        projection = claim.get("definition_projection")
        if not adversarial and projection is None and _projection_ok(claim):
            projection = claim
        observation_only = claim.get("claim_type") == "observation_only"
        not_applicable = bool(identity and identity.get("status") == "not_applicable")
        if not observation_only and not not_applicable and not _projection_ok(projection):
            errors.append(f"{prefix}.candidate_claim_projection.definition_projection: incomplete six-field projection")
        if admissibility and admissibility.get("status") == "needs_definition" and _projection_ok(projection):
            errors.append(f"{prefix}.candidate_claim_projection: needs_definition cannot carry a complete definition projection")
    elif (identity and identity.get("status") in {"map_existing", "create_new"}
          and cid not in {"N12A", "N12B"}):
        errors.append(f"{prefix}.candidate: identity comparison has no structured candidate projection")

    comparison_ids: set[str] = set()
    comparison_revisions: dict[str, str] = {}
    for index, comp in enumerate(comparisons):
        if not isinstance(comp, dict):
            errors.append(f"{prefix}.comparison_identities[{index}]: must be object")
            continue
        mid, rev = comp.get("mechanism_id"), comp.get("mechanism_definition_revision_id")
        if not _text(mid) or not _text(rev):
            errors.append(f"{prefix}.comparison_identities[{index}]: missing stable identity/revision")
            continue
        comparison_ids.add(mid)
        comparison_revisions[mid] = rev
        if not _projection_ok(comp.get("definition_projection")):
            errors.append(f"{prefix}.comparison_identities[{index}].definition_projection: incomplete")

    coverage = case.get("coverage")
    if isinstance(coverage, dict):
        listed = coverage.get("compared_identity_refs", [])
        if not isinstance(listed, list):
            errors.append(f"{prefix}.coverage.compared_identity_refs: must be list")
            listed = []
        if cid not in {"N12A", "N12B"} and set(listed) != comparison_ids:
            errors.append(f"{prefix}.coverage.compared_identity_refs: differs from actual comparison identities")
        if (coverage.get("zero_hit") is True or case.get("zero_hit") is True
                or (isinstance(case.get("search_result"), dict)
                    and case["search_result"].get("zero_hit") is True)) and listed:
            errors.append(f"{prefix}.coverage.zero_hit: zero-hit cannot have compared identities")

    evidence = _evidence_objects(case)
    if len(evidence) != sum(1 for x in _walk(case) if _text(x.get("evidence_ref"))):
        errors.append(f"{prefix}.evidence_ref: duplicate evidence_ref")
    for ref, item in evidence.items():
        if item.get("provenance") == "fixture_oracle":
            note = str(item.get("provenance_note", ""))
            affirmative_field_claim = (note.startswith("现场证据") or "该证据属于现场证据" in note
                                       or "该证据是现场采集证据" in note
                                       or "production evidence" in note.lower())
            if affirmative_field_claim:
                errors.append(f"{prefix}.evidence[{ref}].provenance: fixture_oracle mislabeled as field/production evidence")
        assessment = _state(case, "case_evidence_assessment")
        if item.get("evidence_role") == "case_observation":
            if identity and ref in identity.get("evidence_refs", []):
                errors.append(f"{prefix}.identity_resolution: case observation cannot be used as identity-definition evidence")
            if assessment and assessment.get("status") == "not_assessed":
                errors.append(f"{prefix}.case_evidence_assessment: case observation cannot coexist with not_assessed")
        if item.get("evidence_kind") == "observation_axis_mapping" or "observation_axis_mapping" in item:
            if item.get("evidence_kind") != "observation_axis_mapping":
                errors.append(f"{prefix}.evidence[{ref}]: observation-axis mapping cannot be relabeled as another evidence kind")
            if item.get("must_not_support_create_new") is not True:
                errors.append(f"{prefix}.evidence[{ref}]: observation-axis evidence must be explicitly non-distinguishing")
            if identity and ref in identity.get("evidence_refs", []):
                errors.append(f"{prefix}.identity_resolution: observation-axis evidence cannot support identity decision")
        if claim is not None and item.get("claim_ref") is not None:
            if not _claim_ref_ok(item, claim):
                errors.append(f"{prefix}.evidence[{ref}].claim_ref: does not bind candidate revision")
            endpoints = item.get("compared_endpoints", [])
            if isinstance(endpoints, list) and f"claim_revision:{claim.get('claim_revision_id')}" not in endpoints:
                errors.append(f"{prefix}.evidence[{ref}].compared_endpoints: missing candidate revision endpoint")
        ids = _endpoint_identity_refs(item)
        revs = _revision_refs(item)
        if ids != set(revs):
            errors.append(f"{prefix}.evidence[{ref}]: identity endpoints and definition revision refs differ")
        for mid, rev in revs.items():
            if mid in comparison_revisions and comparison_revisions[mid] != rev:
                # L04 may compare against a just-created winner identity represented in evidence.
                if cid != "L04":
                    errors.append(f"{prefix}.evidence[{ref}]: definition revision mismatch for {mid}")
            elif mid not in comparison_revisions and cid not in {"L04", "L01", "L02", "N12A", "N12B"}:
                errors.append(f"{prefix}.evidence[{ref}]: references identity outside declared comparison set: {mid}")

    if identity and claim is not None:
        refs = identity.get("evidence_refs", [])
        if not isinstance(refs, list):
            refs = []
        missing = [ref for ref in refs if ref not in evidence]
        if missing:
            errors.append(f"{prefix}.identity_resolution.evidence_refs: unresolved {missing}")
        status = identity.get("status")
        referenced = [evidence[ref] for ref in refs if ref in evidence]
        if status == "map_existing" and not any(x.get("evidence_kind") == "causal_equivalence" for x in referenced):
            # Legacy N12A uses the same explicit positive-equivalence object.
            errors.append(f"{prefix}.identity_resolution: map_existing lacks positive causal_equivalence evidence")
        if status == "create_new":
            if not any(x.get("evidence_kind") == "positive_distinction" for x in referenced):
                errors.append(f"{prefix}.identity_resolution: create_new lacks positive_distinction evidence")
            if not any(x.get("evidence_kind") in {"comparison_coverage", "coverage_basis"} for x in referenced):
                errors.append(f"{prefix}.identity_resolution: create_new lacks explicit coverage evidence")
        if status in {"blocked_unknown", "not_applicable", "not_started"} and status != "not_applicable":
            if status == "blocked_unknown" and not any(
                x.get("evidence_kind") in {"unresolved_relation", "unresolved_relation_or_coverage_gap", "coverage_basis"}
                for x in referenced
            ):
                errors.append(f"{prefix}.identity_resolution: blocked_unknown lacks unresolved/coverage evidence")

    if identity and identity.get("status") == "not_applicable" and comparisons:
        errors.append(f"{prefix}.comparison_identities: not_applicable sample must not compare identities")
    return errors


def _validate_registration_event_objects(case: dict[str, Any], prefix: str) -> list[str]:
    errors: list[str] = []
    cid = case.get("case_id")
    snapshots = case.get("registration_snapshots", [])
    if not isinstance(snapshots, list) or not snapshots:
        return [f"{prefix}.registration_snapshots: required non-empty list"]
    by_id = {x.get("registration_id"): x for x in snapshots if isinstance(x, dict)}
    if len(by_id) != len(snapshots) or not all(_text(x) for x in by_id):
        errors.append(f"{prefix}.registration_snapshots: registration IDs must be unique and non-empty")
    for reg_id, snap in by_id.items():
        if snap.get("case_id") != f"CASE-{cid}-001":
            errors.append(f"{prefix}.registration_snapshots[{reg_id}]: case identity mismatch")
        if snap.get("mechanism_id") != f"SYN-M-{cid}-001":
            errors.append(f"{prefix}.registration_snapshots[{reg_id}]: mechanism identity mismatch")
        if snap.get("status") not in {"active", "terminal"} or snap.get("snapshot_status") not in {"active", "terminal"}:
            errors.append(f"{prefix}.registration_snapshots[{reg_id}]: invalid status snapshot")
    sequence = case.get("event_sequence", [])
    events = case.get("event_records", [])
    if not isinstance(events, list) or len(events) != len(sequence):
        return errors + [f"{prefix}.event_records: must match event_sequence length"]
    seen = set()
    for i, event in enumerate(events):
        if event.get("event_type") != sequence[i]:
            errors.append(f"{prefix}.event_records[{i}]: event order/type mismatch")
        event_id = event.get("event_id")
        if not _text(event_id) or event_id in seen:
            errors.append(f"{prefix}.event_records[{i}]: missing or duplicate event_id")
        seen.add(event_id)
        if event.get("case_id") != cid or event.get("mechanism_id") != f"SYN-M-{cid}-001":
            errors.append(f"{prefix}.event_records[{i}]: case/mechanism binding mismatch")
        refs = event.get("registration_refs", [])
        if not isinstance(refs, list) or any(ref not in by_id for ref in refs):
            errors.append(f"{prefix}.event_records[{i}]: unknown registration reference")
        if event.get("event_type") == "registration_reuse_recorded":
            if len(refs) != 1 or event.get("result_registration_id") != refs[0]:
                errors.append(f"{prefix}.event_records[{i}]: reused registration must be the exact found active ID")
        if event.get("event_type") == "new_registration_created_for_same_mechanism":
            new_id = event.get("result_registration_id")
            if _text(new_id) and new_id in by_id:
                errors.append(f"{prefix}.event_records[{i}]: new registration ID collides with prior registration")
    if cid == "L05":
        if len(by_id) != 1 or next(iter(by_id.values())).get("status") != "active":
            errors.append(f"{prefix}: normal reuse path requires exactly one active registration")
        if events and events[-1].get("result_registration_id") != next(iter(by_id), None):
            errors.append(f"{prefix}: reuse result does not preserve existing registration ID")
        branch = case.get("conflict_branch", {})
        branch_snaps = branch.get("registration_snapshots", [])
        branch_events = branch.get("event_records", [])
        branch_ids = {x.get("registration_id"): x for x in branch_snaps if isinstance(x, dict)}
        if len(branch_ids) < 2 or any(x.get("status") != "active" for x in branch_ids.values()):
            errors.append(f"{prefix}.conflict_branch: must contain at least two active registrations")
        branch_seq = branch.get("event_sequence", [])
        if [x.get("event_type") for x in branch_events] != branch_seq:
            errors.append(f"{prefix}.conflict_branch: event records do not match conflict sequence")
        if branch.get("expected_action") != "block_registration_reuse_and_emit_state_conflict":
            errors.append(f"{prefix}.conflict_branch: expected fail-closed action missing")
        for i, event in enumerate(branch_events):
            if any(ref not in branch_ids for ref in event.get("registration_refs", [])):
                errors.append(f"{prefix}.conflict_branch.event_records[{i}]: unknown registration reference")
            if event.get("event_type") in {"registration_state_conflict_detected", "registration_reuse_blocked", "state_conflict_reported"} and set(event.get("registration_refs", [])) != set(branch_ids):
                errors.append(f"{prefix}.conflict_branch.event_records[{i}]: must preserve all conflicting registration IDs")
    elif cid == "L06":
        old = next(iter(by_id.values())) if len(by_id) == 1 else {}
        new = case.get("created_registration", {})
        if old.get("status") != "terminal":
            errors.append(f"{prefix}: prior registration must remain terminal")
        if not _text(new.get("registration_id")) or new.get("registration_id") in by_id:
            errors.append(f"{prefix}.created_registration: new registration must have a distinct ID")
        if new.get("case_id") != old.get("case_id") or new.get("mechanism_id") != old.get("mechanism_id"):
            errors.append(f"{prefix}.created_registration: must retain case and mechanism identity")
        if new.get("claim_revision_id") == old.get("claim_revision_id"):
            errors.append(f"{prefix}.created_registration: new registration must bind the new claim revision")
        if events and events[-1].get("result_registration_id") != new.get("registration_id"):
            errors.append(f"{prefix}: creation event does not point to new registration")
    elif cid == "L08":
        mismatch = [rid for rid, snap in by_id.items() if snap.get("status") != snap.get("snapshot_status")]
        duplicate_active = sum(1 for snap in by_id.values() if snap.get("status") == "active") > 1
        if not mismatch and not duplicate_active:
            errors.append(f"{prefix}: fixture must contain an actual registration-state conflict")
        for i, event in enumerate(events):
            if event.get("event_type") in {"registration_state_conflict_detected", "registration_reuse_blocked", "state_conflict_reported"} and set(event.get("registration_refs", [])) != set(by_id):
                errors.append(f"{prefix}.event_records[{i}]: conflict event must retain all registration IDs")
    return errors


def _validate_l04_concurrency_contract(case: dict[str, Any], prefix: str) -> list[str]:
    errors: list[str] = []
    events = case.get("event_records", [])
    types = [(x.get("request_id"), x.get("event_type")) for x in events]
    expected_event_sequence = [
        "claim_A_admissibility_reviewed(admissible)",
        "claim_B_admissibility_reviewed(admissible)",
        "claim_A_preflight_semantic_assessment(provisional_create_new_candidate)",
        "claim_B_preflight_semantic_assessment(provisional_create_new_candidate)",
        "request_A_acquires_namespace_serialization_right",
        "request_A_reads_latest_catalog_version",
        "request_A_rechecks_semantic_relations_against_latest_catalog",
        "request_A_final_identity_resolution_decided(create_new)",
        "request_A_atomically_commits_canonical_identity_and_unique_mechanism_id",
        "request_A_releases_namespace_serialization_right",
        "request_B_acquires_namespace_serialization_right",
        "request_B_reads_latest_catalog_version_including_A_commit",
        "request_B_rechecks_semantic_relations_against_new_identity",
        "request_B_final_identity_resolution_decided(map_existing)",
        "request_B_records_map_to_winning_canonical_identity",
        "request_B_releases_namespace_serialization_right",
    ]
    if case.get("event_sequence") != expected_event_sequence:
        errors.append(f"{prefix}.event_sequence: canonical serialization sequence mismatch")
    expected_pairs = [
        ("REQ-L04-A", "admissibility_reviewed(admissible)"),
        ("REQ-L04-B", "admissibility_reviewed(admissible)"),
        ("REQ-L04-A", "preflight_semantic_assessment(provisional_create_new_candidate)"),
        ("REQ-L04-B", "preflight_semantic_assessment(provisional_create_new_candidate)"),
        ("REQ-L04-A", "acquires_namespace_serialization_right"),
        ("REQ-L04-A", "reads_latest_catalog_version"),
        ("REQ-L04-A", "rechecks_semantic_relations_against_latest_catalog"),
        ("REQ-L04-A", "final_identity_resolution_decided(create_new)"),
        ("REQ-L04-A", "atomically_commits_canonical_identity_and_unique_mechanism_id"),
        ("REQ-L04-A", "releases_namespace_serialization_right"),
        ("REQ-L04-B", "acquires_namespace_serialization_right"),
        ("REQ-L04-B", "reads_latest_catalog_version_including_A_commit"),
        ("REQ-L04-B", "rechecks_semantic_relations_against_new_identity"),
        ("REQ-L04-B", "final_identity_resolution_decided(map_existing)"),
        ("REQ-L04-B", "records_map_to_winning_canonical_identity"),
        ("REQ-L04-B", "releases_namespace_serialization_right"),
    ]
    if types != expected_pairs:
        errors.append(f"{prefix}.event_records: normal serialized path order/content mismatch")
    event_ids = [x.get("event_id") for x in events]
    if not all(_text(x) for x in event_ids) or len(event_ids) != len(set(event_ids)):
        errors.append(f"{prefix}.event_records: event_id values must be unique and non-empty")
    decision_owner = {}
    for event in events:
        did = event.get("decision_id")
        owner = (event.get("request_id"), event.get("claim_revision_id"))
        if not _text(did) or (did in decision_owner and decision_owner[did] != owner):
            errors.append(f"{prefix}.event_records: decision_id must remain bound to one request and claim revision")
        decision_owner[did] = owner
    requests = {x.get("request_id"): x for x in case.get("requests", []) if isinstance(x, dict)}
    if set(requests) != {"REQ-L04-A", "REQ-L04-B"}:
        errors.append(f"{prefix}.requests: A/B request identities are incomplete or duplicated")
        return errors
    evidence = {x.get("evidence_ref"): x for x in case.get("evidence_objects", []) if isinstance(x, dict)}
    for i, event in enumerate(events):
        req = requests.get(event.get("request_id"))
        if req is None:
            errors.append(f"{prefix}.event_records[{i}]: unknown request_id")
            continue
        if event.get("claim_revision_id") != req.get("claim_revision_id"):
            errors.append(f"{prefix}.event_records[{i}]: claim revision does not match request")
        for ref in event.get("evidence_refs", []):
            item = evidence.get(ref)
            if item is None:
                errors.append(f"{prefix}.event_records[{i}]: unknown evidence {ref}")
            elif item.get("claim_ref", {}).get("claim_revision_id") != req.get("claim_revision_id"):
                errors.append(f"{prefix}.event_records[{i}]: evidence belongs to another claim revision")
    required = {
        "REQ-L04-A": ("final_identity_resolution_decided(create_new)", {"L04-A-DIST-01", "L04-A-COV-01"}),
        "REQ-L04-B": ("final_identity_resolution_decided(map_existing)", {"L04-B-EQ-01"}),
    }
    for rid, (event_type, refs) in required.items():
        finals = [x for x in events if x.get("event_type") == event_type]
        commits = [x for x in case.get("commit_results", []) if x.get("request_id") == rid]
        if len(finals) != 1 or set(finals[0].get("evidence_refs", [])) != refs:
            errors.append(f"{prefix}.{rid}: final decision lacks its exact positive evidence closure")
        if len(commits) != 1 or set(commits[0].get("evidence_refs", [])) != refs:
            errors.append(f"{prefix}.{rid}: commit result does not preserve final evidence references")
    projections = case.get("claim_definition_projections", {})
    pa, pb = projections.get("CL-L04-A-R1"), projections.get("CL-L04-B-R1")
    if not _projection_ok(pa) or not _projection_ok(pb) or canonical_projection_bytes(pa) != canonical_projection_bytes(pb):
        errors.append(f"{prefix}.claim_definition_projections: A/B must have equivalent complete projections")
    created = case.get("created_identity_definition", {})
    if not _projection_ok(created.get("definition_projection")) or not _projection_ok(pa) or canonical_projection_bytes(created.get("definition_projection")) != canonical_projection_bytes(pa):
        errors.append(f"{prefix}.created_identity_definition: canonical identity must bind A full definition")
    a_dist = evidence.get("L04-A-DIST-01", {})
    a_refs = a_dist.get("mechanism_definition_revision_refs", [])
    a_mid = a_refs[0].get("mechanism_id") if len(a_refs) == 1 and isinstance(a_refs[0], dict) else None
    a_rev = a_refs[0].get("mechanism_definition_revision_id") if len(a_refs) == 1 and isinstance(a_refs[0], dict) else None
    catalog = {x.get("mechanism_id"): x for x in case.get("catalog_identity_definitions", []) if isinstance(x, dict)}
    catalog_identity = catalog.get(a_mid)
    if not catalog_identity or catalog_identity.get("mechanism_definition_revision_id") != a_rev:
        errors.append(f"{prefix}.REQ-L04-A: distinction evidence is not bound to an actual catalog identity revision")
    elif not _projection_ok(pa) or not _projection_ok(catalog_identity.get("definition_projection")) or canonical_projection_bytes(pa) == canonical_projection_bytes(catalog_identity.get("definition_projection")):
        errors.append(f"{prefix}.REQ-L04-A: create_new lacks a real definition-level distinction from the catalog identity")
    if f"identity:{a_mid}" not in set(a_dist.get("compared_endpoints", [])):
        errors.append(f"{prefix}.REQ-L04-A: distinction endpoint does not name its catalog identity")
    a_cov = evidence.get("L04-A-COV-01", {})
    cov_revs = {
        x.get("mechanism_id"): x.get("mechanism_definition_revision_id")
        for x in a_cov.get("mechanism_definition_revision_refs", []) if isinstance(x, dict)
    }
    if a_cov.get("claim_ref", {}).get("claim_revision_id") != "CL-L04-A-R1" or cov_revs != {a_mid: a_rev}:
        errors.append(f"{prefix}.REQ-L04-A: coverage evidence is not bound to the same candidate and comparison identity revision")
    eq = evidence.get("L04-B-EQ-01", {})
    if f"identity:{created.get('mechanism_id')}" not in set(eq.get("compared_endpoints", [])):
        errors.append(f"{prefix}.REQ-L04-B: equivalence evidence does not target the winning canonical identity")
    eq_revs = {x.get("mechanism_id"): x.get("mechanism_definition_revision_id") for x in eq.get("mechanism_definition_revision_refs", []) if isinstance(x, dict)}
    if eq_revs.get(created.get("mechanism_id")) != created.get("mechanism_definition_revision_id"):
        errors.append(f"{prefix}.REQ-L04-B: equivalence evidence does not bind winner definition revision")
    recovery = case.get("exception_recovery_branch", {})
    if not _text(case.get("normal_serialized_path")) or not isinstance(recovery, dict) or "唯一键冲突" not in recovery.get("trigger", "") or len(recovery.get("steps", [])) < 3:
        errors.append(f"{prefix}.exception_recovery_branch: must be explicitly conditional on persistence conflict")
    return errors


def validate_lifecycle(case: dict[str, Any]) -> list[str]:
    cid = case.get("case_id", "<missing-case-id>")
    prefix = f"lifecycle:{cid}"
    errors: list[str] = []
    if cid in {"L01", "L02"}:
        events = case.get("event_records")
        sequence = case.get("event_sequence")
        if not isinstance(events, list) or not isinstance(sequence, list) or len(events) != len(sequence):
            return [f"{prefix}.event_records: must match event_sequence length"]
        evidence = {x.get("evidence_ref"): x for x in case.get("evidence_objects", []) if isinstance(x, dict)}
        ids = set()
        for i, event in enumerate(events):
            if event.get("event_type") != sequence[i]:
                errors.append(f"{prefix}.event_records[{i}].event_type: sequence mismatch")
            eid = event.get("event_id")
            if not _text(eid) or eid in ids:
                errors.append(f"{prefix}.event_records[{i}].event_id: missing or duplicate")
            ids.add(eid)
            for field in ("decision_id", "claim_revision_id"):
                if not _text(event.get(field)):
                    errors.append(f"{prefix}.event_records[{i}].{field}: required")
            event_revisions = {}
            for ref in event.get("evidence_refs", []):
                if ref not in evidence:
                    errors.append(f"{prefix}.event_records[{i}].evidence_refs: unknown {ref}")
                    continue
                item = evidence[ref]
                claim_ref = item.get("claim_ref", {})
                if claim_ref.get("claim_revision_id") != event.get("claim_revision_id"):
                    errors.append(f"{prefix}.event_records[{i}]: evidence {ref} claim revision mismatch")
                event_revisions.update(_revision_refs(item))
            declared_revisions = {
                x.get("mechanism_id"): x.get("mechanism_definition_revision_id")
                for x in event.get("mechanism_definition_revision_refs", [])
                if isinstance(x, dict)
            }
            if declared_revisions != event_revisions:
                errors.append(f"{prefix}.event_records[{i}]: mechanism revision refs do not equal cited evidence revisions")
        blocked = [e for e in events if "decided(blocked_unknown)" in e.get("event_type", "")]
        if not blocked:
            errors.append(f"{prefix}.event_records: historical blocked_unknown decision missing")
        initial = case.get("claim_revision_snapshot", {})
        supplement = case.get("supplement_revision_snapshot", {})
        if (initial.get("claim_id") != supplement.get("claim_id")
                or initial.get("claim_revision_id") != supplement.get("claim_revision_id")):
            errors.append(f"{prefix}.supplement_revision_snapshot: evidence-only supplement must retain the same claim/revision identity")
        initial_projection = initial.get("definition_projection")
        supplement_projection = supplement.get("definition_projection")
        if not _projection_ok(initial_projection) or not _projection_ok(supplement_projection):
            errors.append(f"{prefix}.claim_revision_snapshot: initial and supplement projections must both be complete")
        elif canonical_projection_bytes(initial_projection) != canonical_projection_bytes(supplement_projection):
            errors.append(f"{prefix}.supplement_revision_snapshot: evidence-only supplement changed immutable definition projection")
        for snap_name, snap in (("claim_revision_snapshot", initial), ("supplement_revision_snapshot", supplement)):
            if snap.get("content_digest") not in (None, "") or snap.get("digest_authority") != "none":
                errors.append(f"{prefix}.{snap_name}: fixture must not treat caller digest as authoritative")
        evidence_by_ref = evidence
        if cid == "L01":
            comparison = case.get("comparison_identity_definition", {})
            comp_projection = comparison.get("definition_projection")
            if not _projection_ok(comp_projection) or not _projection_ok(initial_projection) or canonical_projection_bytes(comp_projection) != canonical_projection_bytes(initial_projection):
                errors.append(f"{prefix}.comparison_identity_definition: map_existing requires full causal-definition equivalence")
            required_final = ("identity_resolution_decided(map_existing)", {"L01-POSITIVE-EQUIVALENCE"})
        else:
            comparison = case.get("comparison_identity_definition", {})
            comp_projection = comparison.get("definition_projection")
            created = case.get("created_identity_definition", {})
            created_projection = created.get("definition_projection")
            if not _projection_ok(comp_projection) or not _projection_ok(initial_projection) or canonical_projection_bytes(comp_projection) == canonical_projection_bytes(initial_projection):
                errors.append(f"{prefix}.comparison_identity_definition: create_new requires a real definition-level distinction")
            if not _projection_ok(created_projection) or not _projection_ok(initial_projection) or canonical_projection_bytes(created_projection) != canonical_projection_bytes(initial_projection):
                errors.append(f"{prefix}.created_identity_definition: new identity must bind the candidate's complete definition")
            required_final = ("identity_resolution_decided(create_new)", {"L02-POSITIVE-DISTINCTION", "L02-COVERAGE"})
        final_type, final_refs = required_final
        finals = [x for x in events if x.get("event_type") == final_type]
        if len(finals) != 1 or set(finals[0].get("evidence_refs", [])) != final_refs:
            errors.append(f"{prefix}.event_records: final decision lacks the required semantic evidence closure")
    elif cid == "L03":
        projection = case.get("definition_projection")
        if not _projection_ok(projection):
            errors.append(f"{prefix}.definition_projection: incomplete")
        contract = case.get("server_recomputation_contract", {})
        if "忽略调用方content_digest" not in contract.get("server_action", ""):
            errors.append(f"{prefix}.server_recomputation_contract: caller digest must be ignored")
        vectors = case.get("idempotency_replay_vectors", [])
        if len(vectors) != 2:
            errors.append(f"{prefix}.idempotency_replay_vectors: expected same-projection and conflicting-projection vectors")
        for vector in vectors:
            result = replay_idempotency_vector(vector)
            if result.get("action") != vector.get("expected_action"):
                errors.append(f"{prefix}.{vector.get('vector_id')}: replay action differs from expected")
            if vector.get("claim_id") != "CL-L03-001" or vector.get("claim_revision_id") != "CL-L03-R1":
                errors.append(f"{prefix}.{vector.get('vector_id')}: vector must target the same immutable claim revision")
        if len(vectors) == 2 and vectors[0].get("expected_action") != "reuse_existing_decision":
            errors.append(f"{prefix}: same-projection vector must reuse prior decision")
        if len(vectors) == 2 and vectors[1].get("expected_action") != "reject_revision_content_conflict":
            errors.append(f"{prefix}: different-projection vector must reject same-revision conflict")
    elif cid == "L04":
        requests = case.get("requests", [])
        events = case.get("event_records", [])
        evidence = {x.get("evidence_ref"): x for x in case.get("evidence_objects", [])}
        if len(requests) != 2 or len({x.get("claim_revision_id") for x in requests}) != 2:
            errors.append(f"{prefix}.requests: A/B require independent claim revisions")
        if len({x.get("request_id") for x in requests}) != 2:
            errors.append(f"{prefix}.requests: A/B require independent request IDs")
        for i, event in enumerate(events):
            if not all(_text(event.get(k)) for k in ("request_id", "decision_id", "claim_revision_id")):
                errors.append(f"{prefix}.event_records[{i}]: request/decision/claim revision binding missing")
            for ref in event.get("evidence_refs", []):
                if ref not in evidence:
                    errors.append(f"{prefix}.event_records[{i}]: unknown evidence {ref}")
        outcomes = {x.get("request_id"): x.get("final_outcome") for x in requests}
        if outcomes.get("REQ-L04-A") != "create_new" or outcomes.get("REQ-L04-B") != "map_existing":
            errors.append(f"{prefix}.requests: expected A create_new then B map_existing")
        if case.get("normal_serialized_path") is None:
            errors.append(f"{prefix}.normal_serialized_path: missing")
        if case.get("exception_recovery_branch") is None:
            errors.append(f"{prefix}.exception_recovery_branch: missing")
        request_by_id = {x.get("request_id"): x for x in requests if isinstance(x, dict)}
        for i, event in enumerate(events):
            request = request_by_id.get(event.get("request_id"))
            if request is None:
                errors.append(f"{prefix}.event_records[{i}]: unknown request_id")
                continue
            if event.get("claim_revision_id") != request.get("claim_revision_id"):
                errors.append(f"{prefix}.event_records[{i}]: claim revision does not match request")
            if event.get("event_type") in {
                "final_identity_resolution_decided(create_new)",
                "final_identity_resolution_decided(map_existing)",
                "atomically_commits_canonical_identity_and_unique_mechanism_id",
                "records_map_to_winning_canonical_identity",
            } and event.get("decision_id") != request.get("final_decision_id"):
                errors.append(f"{prefix}.event_records[{i}]: final event decision_id does not match request")
            if event.get("event_type") == "final_identity_resolution_decided(create_new)" and request.get("final_outcome") != "create_new":
                errors.append(f"{prefix}.event_records[{i}]: create_new event bound to non-create_new request")
            if event.get("event_type") == "final_identity_resolution_decided(map_existing)" and request.get("final_outcome") != "map_existing":
                errors.append(f"{prefix}.event_records[{i}]: map_existing event bound to non-map_existing request")
        commits = case.get("commit_results", [])
        if len(commits) != 2:
            errors.append(f"{prefix}.commit_results: expected exactly two request outcomes")
        errors.extend(_validate_l04_concurrency_contract(case, prefix))
        for commit in commits:
            request = request_by_id.get(commit.get("request_id"))
            if request is None:
                errors.append(f"{prefix}.commit_results: unknown request_id")
                continue
            for field in ("claim_revision_id", "decision_id"):
                expected_field = "final_decision_id" if field == "decision_id" else field
                if commit.get(field) != request.get(expected_field):
                    errors.append(f"{prefix}.commit_results: {field} does not match request")
            if commit.get("request_id") == "REQ-L04-A":
                if commit.get("result") != "canonical_identity_created" or commit.get("mechanism_id") != request.get("created_mechanism_id"):
                    errors.append(f"{prefix}.commit_results: A commit does not match create_new request")
            elif commit.get("request_id") == "REQ-L04-B":
                if commit.get("result") != "mapped_to_existing_canonical_identity" or commit.get("mechanism_id") != request.get("mapped_mechanism_id"):
                    errors.append(f"{prefix}.commit_results: B commit does not map to A's canonical identity")
    elif cid in {"L05", "L06", "L08"}:
        sequence = case.get("event_sequence", [])
        if cid == "L05":
            required = ["identity_resolution_decided(map_existing)", "case_registration_lookup",
                        "active_registration_found", "registration_reuse_recorded"]
            if sequence != required:
                errors.append(f"{prefix}.event_sequence: active-registration reuse order/content mismatch")
            conflict = case.get("multi_active_registration_conflict", {})
            if not isinstance(conflict, dict) or not _text(conflict.get("input")):
                errors.append(f"{prefix}.multi_active_registration_conflict: missing explicit conflict branch")
            elif conflict.get("expected") != "block_registration_reuse_and_emit_state_conflict":
                errors.append(f"{prefix}.multi_active_registration_conflict: conflict branch must fail closed")
            must_not = conflict.get("must_not", [])
            if not {"任意挑选一个活动registration", "创建第三个活动registration", "静默合并registration历史"}.issubset(set(must_not)):
                errors.append(f"{prefix}.multi_active_registration_conflict.must_not: incomplete prohibited outcomes")
        elif cid == "L06":
            required = ["identity_resolution_decided(map_existing)", "case_registration_lookup",
                        "terminal_registration_found", "new_registration_created_for_same_mechanism"]
            if sequence != required:
                errors.append(f"{prefix}.event_sequence: terminal-registration renewal order/content mismatch")
            if case.get("initial_state") != "same_case_terminal_registration_exists":
                errors.append(f"{prefix}.initial_state: L06 must start from terminal registration")
        elif cid == "L08":
            required = ["identity_resolution_decided(map_existing)", "case_registration_lookup",
                        "registration_state_conflict_detected", "registration_reuse_blocked",
                        "state_conflict_reported"]
            if sequence != required:
                errors.append(f"{prefix}.event_sequence: conflict-blocking order/content mismatch")
            if "registration_reuse_blocked" not in sequence or "state_conflict_reported" not in sequence:
                errors.append(f"{prefix}: conflicting registration state must block reuse and report conflict")
        errors.extend(_validate_registration_event_objects(case, prefix))
    elif cid == "L07":
        snaps = case.get("revision_snapshots", [])
        if len(snaps) != 2:
            errors.append(f"{prefix}.revision_snapshots: expected R1/R2")
        elif snaps[0].get("definition_projection") == snaps[1].get("definition_projection"):
            errors.append(f"{prefix}.revision_snapshots: changed claim revision has identical definition")
        for snap in snaps:
            if not _projection_ok(snap.get("definition_projection")):
                errors.append(f"{prefix}.revision_snapshots: incomplete definition projection")
        if len(snaps) == 2:
            if not _text(snaps[0].get("claim_id")) or snaps[0].get("claim_id") != snaps[1].get("claim_id"):
                errors.append(f"{prefix}.revision_snapshots: R1/R2 must belong to the same claim_id")
            if snaps[0].get("claim_revision_id") == snaps[1].get("claim_revision_id"):
                errors.append(f"{prefix}.revision_snapshots: changed definition must use a new claim_revision_id")
        expected_l07 = ["claim_revision_created(R2)", "prior_resolution_marked_not_inherited_for_R2",
                        "identity_resolution_started(R2)"]
        if case.get("event_sequence") != expected_l07:
            errors.append(f"{prefix}.event_sequence: R2 fresh-review order/content mismatch")
        l07_events = case.get("event_records", [])
        if [x.get("event_type") for x in l07_events] != expected_l07:
            errors.append(f"{prefix}.event_records: records must match the R2 fresh-review sequence")
        l07_event_ids = [x.get("event_id") for x in l07_events]
        if not all(_text(x) for x in l07_event_ids) or len(l07_event_ids) != len(set(l07_event_ids)):
            errors.append(f"{prefix}.event_records: event IDs must be unique and non-empty")
        if any(x.get("claim_revision_id") != "CL-L07-R2" for x in l07_events):
            errors.append(f"{prefix}.event_records: all new lifecycle events must bind R2")
        if len(l07_events) >= 2 and l07_events[1].get("prior_decision_id") != "L07-R1-DECISION":
            errors.append(f"{prefix}.event_records: non-inheritance event must point to preserved R1 decision")
        prior = case.get("prior_identity_resolution", {})
        current = case.get("revision_two_identity_resolution", {})
        if prior.get("claim_revision_id") != "CL-L07-R1" or prior.get("status") not in {"map_existing", "create_new", "blocked_unknown"}:
            errors.append(f"{prefix}.prior_identity_resolution: historical R1 decision must be explicit")
        if current.get("claim_revision_id") != "CL-L07-R2" or current.get("status") != "under_review":
            errors.append(f"{prefix}.revision_two_identity_resolution: R2 must start a fresh review")
        if current.get("inherited_from_revision_id") not in (None, "") or current.get("mechanism_id") not in (None, ""):
            errors.append(f"{prefix}.revision_two_identity_resolution: R1 identity mapping must not be inherited")
    if not isinstance(case.get("event_sequence"), list) or not case.get("event_sequence"):
        errors.append(f"{prefix}.event_sequence: required non-empty sequence")
    return errors


def _validate_global_evidence_refs(paired: dict[str, Any], adversarial: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    owners: dict[str, list[str]] = {}
    for source, cases in (("paired", paired.get("cases", [])),
                          ("adversarial", adversarial.get("adversarial_cases", [])),
                          ("lifecycle", adversarial.get("lifecycle_cases", []))):
        for case in cases:
            if not isinstance(case, dict):
                continue
            root = case if source != "lifecycle" else case.get("evidence_objects", [])
            for obj in _walk(root):
                ref = obj.get("evidence_ref")
                if _text(ref):
                    owners.setdefault(ref, []).append(f"{source}:{case.get('case_id')}")
    for ref, locations in owners.items():
        if len(locations) > 1:
            errors.append(f"global.evidence_ref[{ref}]: reused across cases {locations}")
    return errors



def validate_dimensional_comparison_pilot(
    pilot: dict[str, Any],
    paired: dict[str, Any],
    adversarial: dict[str, Any],
) -> list[str]:
    """Validate exact revision/content bindings and fail-closed six-dimension decisions.

    Structural replay only: it cannot prove that human-authored semantic
    assessments or physical mechanisms are true.
    """
    errors: list[str] = []
    if not isinstance(pilot, dict) or pilot.get("schema_version") != "e_kb_10_dimensional_comparison_pilot_v0.1":
        return ["pilot.schema_version: unsupported dimensional-comparison pilot"]
    dimensions = tuple(pilot.get("dimensions", ()))
    if dimensions != PROJECTION_FIELDS:
        errors.append("pilot.dimensions: must equal the canonical six-field order")
    pilot_cases = pilot.get("cases", [])
    if not isinstance(pilot_cases, list) or len(pilot_cases) != 6:
        errors.append("pilot.cases: expected exactly six pilot cases")
        pilot_cases = pilot_cases if isinstance(pilot_cases, list) else []
    source_cases: dict[str, dict[str, Any]] = {}
    for case in paired.get("cases", []):
        if isinstance(case, dict):
            source_cases[case.get("case_id")] = case
    for case in adversarial.get("adversarial_cases", []):
        if isinstance(case, dict):
            source_cases[case.get("case_id")] = case

    seen_case_ids: set[str] = set()
    seen_comparisons: set[str] = set()
    revision_content: dict[tuple[str, str], str] = {}
    for index, item in enumerate(pilot_cases):
        prefix = f"pilot.cases[{index}]"
        if not isinstance(item, dict):
            errors.append(f"{prefix}: must be object")
            continue
        cid = item.get("case_id")
        if not _text(cid) or cid in seen_case_ids:
            errors.append(f"{prefix}.case_id: must be unique and non-empty")
        seen_case_ids.add(cid)
        source = source_cases.get(cid)
        if source is None:
            errors.append(f"{prefix}.case_id: source fixture case not found: {cid!r}")
            continue
        candidate_ref = item.get("candidate_ref", {})
        identity_ref = item.get("compared_identity_ref", {})
        candidate_projection = item.get("candidate_definition_projection")
        compared_projection = item.get("compared_definition_projection")
        if not _projection_ok(candidate_projection) or not _projection_ok(compared_projection):
            errors.append(f"{prefix}: both bound definition projections must contain all six fields")
            continue

        if cid in {x.get("case_id") for x in paired.get("cases", []) if isinstance(x, dict)}:
            source_candidate = source.get("candidate", {})
            source_candidate_projection = source_candidate.get("definition_projection")
            if source_candidate_projection is None:
                source_candidate_projection = {k: source_candidate.get(k) for k in PROJECTION_FIELDS}
        else:
            source_candidate = source.get("candidate_claim_projection", {})
            source_candidate_projection = source_candidate.get("definition_projection")
        source_comparisons = source.get("comparison_identities", [])
        if candidate_ref.get("claim_id") != source_candidate.get("claim_id") or candidate_ref.get("claim_revision_id") != source_candidate.get("claim_revision_id"):
            errors.append(f"{prefix}.candidate_ref: does not bind the source claim revision")
        if not _projection_ok(source_candidate_projection) or projection_digest(candidate_projection) != projection_digest(source_candidate_projection):
            errors.append(f"{prefix}.candidate_definition_projection: differs from the exact source claim revision content")
        if not isinstance(source_comparisons, list) or len(source_comparisons) != 1:
            errors.append(f"{prefix}: pilot currently requires exactly one source comparison identity")
            continue
        source_identity = source_comparisons[0]
        source_identity_projection = source_identity.get("definition_projection")
        if identity_ref.get("mechanism_id") != source_identity.get("mechanism_id") or identity_ref.get("mechanism_definition_revision_id") != source_identity.get("mechanism_definition_revision_id"):
            errors.append(f"{prefix}.compared_identity_ref: does not bind the source mechanism definition revision")
        if not _projection_ok(source_identity_projection) or projection_digest(compared_projection) != projection_digest(source_identity_projection):
            errors.append(f"{prefix}.compared_definition_projection: differs from the exact source mechanism definition revision")

        candidate_digest = projection_digest(candidate_projection)
        compared_digest = projection_digest(compared_projection)
        if candidate_ref.get("projection_digest") != f"sha256:{candidate_digest}":
            errors.append(f"{prefix}.candidate_ref.projection_digest: caller digest differs from server recomputation (stored={candidate_ref.get('projection_digest')}, recomputed=sha256:{candidate_digest})")
        if identity_ref.get("projection_digest") != f"sha256:{compared_digest}":
            errors.append(f"{prefix}.compared_identity_ref.projection_digest: caller digest differs from server recomputation (stored={identity_ref.get('projection_digest')}, recomputed=sha256:{compared_digest})")
        for kind, revision, digest in (
            ("claim", candidate_ref.get("claim_revision_id"), candidate_digest),
            ("mechanism", identity_ref.get("mechanism_definition_revision_id"), compared_digest),
        ):
            registry_key = (kind, str(revision))
            previous = revision_content.get(registry_key)
            if previous is not None and previous != digest:
                errors.append(f"{prefix}: immutable {kind} revision ID maps to conflicting projection content")
            revision_content[registry_key] = digest

        comparisons = item.get("comparison_assessments")
        if not isinstance(comparisons, list) or len(comparisons) != 1:
            errors.append(f"{prefix}.comparison_assessments: exactly one comparison assessment required")
            continue
        comp = comparisons[0]
        if comp.get("comparison_version") != "dimension_comparison_v1":
            errors.append(f"{prefix}.comparison_version: expected dimension_comparison_v1")
        comparison_id = comp.get("comparison_id")
        if not _text(comparison_id) or comparison_id in seen_comparisons:
            errors.append(f"{prefix}.comparison_id: must be unique and non-empty")
        seen_comparisons.add(comparison_id)
        if comp.get("candidate_ref") != candidate_ref or comp.get("compared_identity_ref") != identity_ref:
            errors.append(f"{prefix}.comparison_assessment: endpoint revisions/digests differ from case bindings")
        assessments = comp.get("dimension_assessments")
        if not isinstance(assessments, list):
            errors.append(f"{prefix}.dimension_assessments: must be list")
            assessments = []
        names = [x.get("dimension") for x in assessments if isinstance(x, dict)]
        if len(names) != 6 or set(names) != set(PROJECTION_FIELDS) or len(names) != len(set(names)):
            errors.append(f"{prefix}.dimension_assessments: each canonical dimension must appear exactly once")
        evidence_register = comp.get("evidence_register", [])
        evidence_by_ref: dict[str, dict[str, Any]] = {}
        if not isinstance(evidence_register, list):
            errors.append(f"{prefix}.evidence_register: must be list")
            evidence_register = []
        for ev in evidence_register:
            if not isinstance(ev, dict) or not _text(ev.get("evidence_ref")):
                errors.append(f"{prefix}.evidence_register: malformed evidence object")
                continue
            ref = ev["evidence_ref"]
            if ref in evidence_by_ref:
                errors.append(f"{prefix}.evidence_register: duplicate evidence_ref {ref}")
            evidence_by_ref[ref] = ev
        for assessment in assessments:
            if not isinstance(assessment, dict):
                continue
            dim = assessment.get("dimension")
            if not _text(assessment.get("rationale")) or not _text(assessment.get("reviewer_or_method")):
                errors.append(f"{prefix}.{dim}: rationale and reviewer_or_method are required")
            if assessment.get("reviewed_candidate_revision_id") != candidate_ref.get("claim_revision_id"):
                errors.append(f"{prefix}.{dim}: candidate revision binding mismatch")
            if assessment.get("reviewed_mechanism_definition_revision_id") != identity_ref.get("mechanism_definition_revision_id"):
                errors.append(f"{prefix}.{dim}: mechanism definition revision binding mismatch")
            relation = assessment.get("relation")
            if relation not in {"equivalent", "refinement", "materially_distinct", "observational_only", "unresolved"}:
                errors.append(f"{prefix}.{dim}: unsupported dimension relation {relation!r}")
            refs = assessment.get("supporting_evidence_refs", [])
            if not isinstance(refs, list):
                errors.append(f"{prefix}.{dim}.supporting_evidence_refs: must be list")
                refs = []
            elif not all(_text(ref) for ref in refs):
                errors.append(f"{prefix}.{dim}.supporting_evidence_refs: every ref must be a non-empty string")
                refs = [ref for ref in refs if _text(ref)]
            if len(refs) != len(set(refs)):
                errors.append(f"{prefix}.{dim}.supporting_evidence_refs: duplicate evidence refs")
            if relation in {"equivalent", "refinement", "materially_distinct", "observational_only"} and not refs:
                errors.append(f"{prefix}.{dim}: resolved relation requires supporting evidence")
            if relation == "observational_only":
                mapping = comp.get("observation_axis_mapping", {})
                if dim != "falsifiable_axis":
                    errors.append(f"{prefix}.{dim}: observational_only is only valid for falsifiable_axis")
                if (not isinstance(mapping, dict) or not mapping.get("candidate_axis")
                        or not mapping.get("reference_axis")
                        or mapping.get("semantic_role") != "measurement_or_observation_axis_only"
                        or mapping.get("must_not_support_create_new") is not True):
                    errors.append(f"{prefix}.{dim}: observational_only requires a complete observation-axis mapping")
            if relation == "refinement":
                kind = assessment.get("refinement_type")
                if kind not in {"explicit_entailment", "scope_narrowing", "necessary_condition_added", "condition_conflict"}:
                    errors.append(f"{prefix}.{dim}: refinement requires a valid refinement_type")
                if kind == "explicit_entailment":
                    path = assessment.get("entailment_path", [])
                    entailment_refs = assessment.get("entailment_evidence_refs", [])
                    if not isinstance(path, list) or len(path) < 2 or not isinstance(entailment_refs, list) or not entailment_refs:
                        errors.append(f"{prefix}.{dim}: explicit_entailment requires a locatable path and evidence refs")
                    elif not set(entailment_refs).issubset(set(refs)):
                        errors.append(f"{prefix}.{dim}: entailment evidence refs must be included in supporting evidence refs")
            for ref in refs:
                ev = evidence_by_ref.get(ref)
                if ev is None:
                    errors.append(f"{prefix}.{dim}: unresolved supporting evidence ref {ref}")
                    continue
                claim_ref = ev.get("claim_ref", {})
                if claim_ref.get("claim_id") != candidate_ref.get("claim_id") or claim_ref.get("claim_revision_id") != candidate_ref.get("claim_revision_id"):
                    errors.append(f"{prefix}.{dim}: evidence {ref} does not bind the candidate revision")
                endpoints = ev.get("compared_endpoints", [])
                if f"claim_revision:{candidate_ref.get('claim_revision_id')}" not in endpoints or f"identity:{identity_ref.get('mechanism_id')}" not in endpoints:
                    errors.append(f"{prefix}.{dim}: evidence {ref} does not bind both comparison endpoints")
                revrefs = _revision_refs(ev)
                if revrefs.get(identity_ref.get("mechanism_id")) != identity_ref.get("mechanism_definition_revision_id") or set(revrefs) != {identity_ref.get("mechanism_id")}:
                    errors.append(f"{prefix}.{dim}: evidence {ref} mechanism revision binding mismatch")

        def validate_assessment_evidence_refs(owner: dict[str, Any], owner_name: str) -> None:
            refs = owner.get("supporting_evidence_refs", [])
            if not isinstance(refs, list):
                errors.append(f"{prefix}.{owner_name}.supporting_evidence_refs: must be list")
                return
            if not all(_text(ref) for ref in refs):
                errors.append(f"{prefix}.{owner_name}.supporting_evidence_refs: every ref must be a non-empty string")
                return
            if len(refs) != len(set(refs)):
                errors.append(f"{prefix}.{owner_name}.supporting_evidence_refs: duplicate evidence refs")
            for evidence_ref in refs:
                ev = evidence_by_ref.get(evidence_ref)
                if ev is None:
                    errors.append(f"{prefix}.{owner_name}: unresolved evidence ref {evidence_ref}")
                    continue
                claim_ref = ev.get("claim_ref", {})
                endpoints = ev.get("compared_endpoints", [])
                revrefs = _revision_refs(ev)
                if (not isinstance(claim_ref, dict)
                        or claim_ref.get("claim_id") != candidate_ref.get("claim_id")
                        or claim_ref.get("claim_revision_id") != candidate_ref.get("claim_revision_id")
                        or f"claim_revision:{candidate_ref.get('claim_revision_id')}" not in endpoints
                        or f"identity:{identity_ref.get('mechanism_id')}" not in endpoints):
                    errors.append(f"{prefix}.{owner_name}: evidence {evidence_ref} is not bound to both exact endpoints and claim revision")
                if (revrefs.get(identity_ref.get("mechanism_id")) != identity_ref.get("mechanism_definition_revision_id")
                        or set(revrefs) != {identity_ref.get("mechanism_id")}):
                    errors.append(f"{prefix}.{owner_name}: evidence {evidence_ref} mechanism revision binding mismatch")

        causal_assessment = comp.get("causal_relation_assessment", {})
        if not isinstance(causal_assessment, dict):
            errors.append(f"{prefix}.causal_relation_assessment: must be object")
            causal_assessment = {}
        validate_assessment_evidence_refs(causal_assessment, "causal_relation_assessment")
        boundary_assessment = causal_assessment.get("identity_boundary_resolution", {})
        if not isinstance(boundary_assessment, dict):
            errors.append(f"{prefix}.identity_boundary_resolution: must be object")
        else:
            validate_assessment_evidence_refs(boundary_assessment, "identity_boundary_resolution")
        identity = item.get("identity_resolution", {})
        coverage = item.get("coverage", {})
        ids = [comparison_id] if _text(comparison_id) else []
        if identity.get("comparison_ids") != ids:
            errors.append(f"{prefix}.identity_resolution.comparison_ids: not closed over comparison assessments")
        if coverage.get("comparison_ids") != ids:
            errors.append(f"{prefix}.coverage.comparison_ids: not closed over comparison assessments")
        if not isinstance(coverage, dict):
            errors.append(f"{prefix}.coverage: must be object")
            coverage = {}
        compared_refs = coverage.get("compared_identity_refs", [])
        unresolved_refs = coverage.get("unresolved_identity_refs", [])
        coverage_status = coverage.get("coverage_status")
        if not isinstance(compared_refs, list) or not all(_text(ref) for ref in compared_refs):
            errors.append(f"{prefix}.coverage.compared_identity_refs: must be a list of non-empty identity refs")
            compared_refs = []
        elif set(compared_refs) != {identity_ref.get("mechanism_id")}:
            errors.append(f"{prefix}.coverage.compared_identity_refs: differs from compared identity")
        if not isinstance(unresolved_refs, list):
            errors.append(f"{prefix}.coverage.unresolved_identity_refs: must be list")
            unresolved_refs = []
        if not all(_text(ref) for ref in unresolved_refs):
            errors.append(f"{prefix}.coverage.unresolved_identity_refs: every ref must be a non-empty string")
            unresolved_refs = [ref for ref in unresolved_refs if _text(ref)]
        if len(unresolved_refs) != len(set(unresolved_refs)):
            errors.append(f"{prefix}.coverage.unresolved_identity_refs: duplicate identity refs")
        if not set(unresolved_refs).issubset(set(compared_refs)):
            errors.append(f"{prefix}.coverage.unresolved_identity_refs: contains identities outside declared comparison scope")
        if coverage_status not in {"incomplete_for_identity_decision", "complete_within_declared_synthetic_scope"}:
            errors.append(f"{prefix}.coverage.coverage_status: unsupported status {coverage_status!r}")
        if not _text(coverage.get("scope_id")) or not _text(coverage.get("catalog_version")):
            errors.append(f"{prefix}.coverage: scope_id and catalog_version are required")
        if not isinstance(coverage.get("declared_scope"), list) or not coverage.get("declared_scope") or not all(_text(x) for x in coverage.get("declared_scope", [])):
            errors.append(f"{prefix}.coverage.declared_scope: must be a non-empty list of scope descriptions")
        coverage_refs = coverage.get("coverage_evidence_refs", [])
        if not isinstance(coverage_refs, list):
            errors.append(f"{prefix}.coverage.coverage_evidence_refs: must be list")
            coverage_refs = []
        elif not all(_text(ref) for ref in coverage_refs):
            errors.append(f"{prefix}.coverage.coverage_evidence_refs: every ref must be a non-empty string")
            coverage_refs = [ref for ref in coverage_refs if _text(ref)]
        if len(coverage_refs) != len(set(coverage_refs)):
            errors.append(f"{prefix}.coverage.coverage_evidence_refs: duplicate evidence refs")
        if coverage_status == "complete_within_declared_synthetic_scope" and not coverage_refs:
            errors.append(f"{prefix}.coverage: complete coverage requires explicit coverage_evidence_refs")
        for coverage_ref in coverage_refs:
            ev = evidence_by_ref.get(coverage_ref)
            if ev is None:
                errors.append(f"{prefix}.coverage: unresolved coverage evidence ref {coverage_ref}")
                continue
            claim_ref = ev.get("claim_ref", {})
            endpoints = ev.get("compared_endpoints", [])
            revrefs = _revision_refs(ev)
            if ev.get("evidence_kind") not in {"comparison_coverage", "coverage_basis"}:
                errors.append(f"{prefix}.coverage: evidence {coverage_ref} has invalid coverage evidence kind")
            if (not isinstance(claim_ref, dict)
                    or claim_ref.get("claim_id") != candidate_ref.get("claim_id")
                    or claim_ref.get("claim_revision_id") != candidate_ref.get("claim_revision_id")
                    or f"claim_revision:{candidate_ref.get('claim_revision_id')}" not in endpoints
                    or f"identity:{identity_ref.get('mechanism_id')}" not in endpoints):
                errors.append(f"{prefix}.coverage: evidence {coverage_ref} is not bound to both exact endpoints and claim revision")
            if (revrefs.get(identity_ref.get("mechanism_id")) != identity_ref.get("mechanism_definition_revision_id")
                    or set(revrefs) != {identity_ref.get("mechanism_id")}):
                errors.append(f"{prefix}.coverage: evidence {coverage_ref} mechanism revision binding mismatch")
        status = identity.get("status")
        source_identity = source.get("identity_resolution", {})
        if source_identity.get("status") != status:
            errors.append(f"{prefix}.identity_resolution.status: differs from the source fixture state")
        relations = {x.get("dimension"): x.get("relation") for x in assessments if isinstance(x, dict)}
        causal = comp.get("causal_relation_assessment", {})
        causal_type = causal.get("relation_type")
        allowed_causal_types = {"same_causal_identity", "independent", "upstream_downstream", "part_whole", "composable", "coexisting", "mutually_exclusive_under_stated_conditions", "unresolved"}
        if causal_type not in allowed_causal_types:
            errors.append(f"{prefix}.causal_relation_assessment: unsupported relation_type {causal_type!r}")
        outcome = comp.get("comparison_outcome")
        if outcome not in {"equivalent_for_identity", "distinct_mechanism_candidate", "related_or_composable", "unresolved"}:
            errors.append(f"{prefix}.comparison_outcome: unsupported outcome {outcome!r}")
        boundary = causal.get("identity_boundary_resolution", {})
        related_types = {"upstream_downstream", "part_whole", "composable"}
        if outcome == "related_or_composable" and causal_type not in related_types:
            errors.append(f"{prefix}: related_or_composable outcome requires an upstream/downstream, part/whole, or composable causal relation")
        if causal_type in related_types:
            boundary_status = boundary.get("status") if isinstance(boundary, dict) else None
            if boundary_status == "unresolved":
                if outcome not in {"related_or_composable", "unresolved"}:
                    errors.append(f"{prefix}: unresolved identity boundary requires related_or_composable or unresolved outcome")
            elif boundary_status == "resolved":
                if not _text(boundary.get("rationale")) or not boundary.get("supporting_evidence_refs"):
                    errors.append(f"{prefix}: resolved identity boundary requires rationale and supporting evidence")
            else:
                errors.append(f"{prefix}: related/composable causal relation requires an explicit resolved or unresolved identity boundary")
        if status == "map_existing":
            if outcome != "equivalent_for_identity":
                errors.append(f"{prefix}: map_existing requires equivalent_for_identity outcome")
            for dim in PROJECTION_FIELDS:
                rel = relations.get(dim)
                allowed = {"equivalent", "refinement"}
                if dim == "falsifiable_axis":
                    allowed.add("observational_only")
                if rel not in allowed:
                    errors.append(f"{prefix}: map_existing requires resolved causal dimensions; invalid {dim}={rel!r}")
                if rel == "refinement":
                    assessment = next((x for x in assessments if isinstance(x, dict) and x.get("dimension") == dim), {})
                    if assessment.get("refinement_type") in {"necessary_condition_added", "condition_conflict"}:
                        errors.append(f"{prefix}: necessary-condition addition/conflict blocks map_existing")
            if causal_type != "same_causal_identity":
                errors.append(f"{prefix}: map_existing requires same_causal_identity")
            if identity.get("target_mechanism_id") != identity_ref.get("mechanism_id"):
                errors.append(f"{prefix}: map_existing target must be the compared identity")
            if coverage.get("coverage_status") != "complete_within_declared_synthetic_scope" or coverage.get("unresolved_identity_refs"):
                errors.append(f"{prefix}: map_existing requires closed declared-scope coverage")
        elif status == "create_new":
            core = {"causal_process", "operating_preconditions", "counterfactual_prediction"}
            if outcome != "distinct_mechanism_candidate":
                errors.append(f"{prefix}: create_new requires distinct_mechanism_candidate outcome")
            distinct_core = [x for x in assessments if isinstance(x, dict) and x.get("dimension") in core and x.get("relation") == "materially_distinct" and x.get("supporting_evidence_refs")]
            if not distinct_core:
                errors.append(f"{prefix}: create_new requires positive evidence on a materially distinct causal dimension")
            positive_refs = {
                ref for assessment in distinct_core
                for ref in assessment.get("supporting_evidence_refs", [])
                if evidence_by_ref.get(ref, {}).get("evidence_kind") in {"positive_distinction", "causal_independence", "synthetic_positive_distinction"}
            }
            if not positive_refs:
                errors.append(f"{prefix}: create_new requires positive-distinction evidence on a causal dimension")
            if not coverage_refs:
                errors.append(f"{prefix}: create_new requires explicit coverage_evidence_refs")
            if identity.get("target_mechanism_id") not in (None, ""):
                errors.append(f"{prefix}: create_new must not target the compared identity")
            if causal_type not in {"independent", "upstream_downstream", "part_whole", "composable"}:
                errors.append(f"{prefix}: create_new requires independent causal identity or resolved identity-boundary relation")
            if causal_type in {"upstream_downstream", "part_whole", "composable"} and boundary.get("status") != "resolved":
                errors.append(f"{prefix}: create_new cannot resolve an unclosed related/composable identity boundary")
            if coverage.get("coverage_status") != "complete_within_declared_synthetic_scope" or coverage.get("unresolved_identity_refs"):
                errors.append(f"{prefix}: create_new requires closed declared-scope coverage")
        elif status == "blocked_unknown":
            if identity.get("target_mechanism_id") not in (None, ""):
                errors.append(f"{prefix}: blocked_unknown cannot carry a target mechanism ID")
            if outcome not in {"unresolved", "related_or_composable"}:
                errors.append(f"{prefix}: blocked_unknown requires unresolved/related_or_composable outcome")
        else:
            errors.append(f"{prefix}.identity_resolution.status: unsupported decision state {status!r}")
        if outcome == "equivalent_for_identity" and causal_type != "same_causal_identity":
            errors.append(f"{prefix}: equivalent_for_identity conflicts with causal relation")
        if causal_type == "same_causal_identity" and outcome != "equivalent_for_identity":
            errors.append(f"{prefix}: same_causal_identity requires equivalent_for_identity outcome")
        if outcome == "distinct_mechanism_candidate" and causal_type == "same_causal_identity":
            errors.append(f"{prefix}: distinct_mechanism_candidate conflicts with same_causal_identity")
    return errors


def validate_n12_special_cases(adversarial: dict[str, Any]) -> list[str]:
    """Keep N12's definition identity separate from insufficient case evidence."""
    errors: list[str] = []
    cases = {x.get("case_id"): x for x in adversarial.get("adversarial_cases", []) if isinstance(x, dict)}
    for cid in ("N12A", "N12B"):
        case = cases.get(cid)
        if case is None:
            errors.append(f"{cid}: required special-case fixture missing")
            continue
        expected = case.get("expected", {})
        if case.get("dimensional_review_status") != "special_n12_validator_only" or case.get("production_decision_authorized") is not False:
            errors.append(f"{cid}: special N12 fixture must remain quarantined from production decisions")
        admissibility = case.get("claim_admissibility", {})
        case_evidence = case.get("case_evidence_assessment", {})
        identity = case.get("identity_resolution", {})
        registration = case.get("formal_registration", {})
        catalog = case.get("catalog_state", {})
        evidence = _evidence_objects(case)
        if admissibility.get("status") != "admissible" or expected.get("claim_admissibility") != "admissible":
            errors.append(f"{cid}: definition admissibility must remain independent and admissible")
        if case_evidence.get("status") != "insufficient" or expected.get("case_evidence_assessment") != "insufficient":
            errors.append(f"{cid}: this fixture must preserve insufficient case evidence")
        if registration.get("status") != "not_created" or expected.get("formal_registration") != "not_created":
            errors.append(f"{cid}: insufficient case evidence must not create formal registration")
        if catalog.get("scope_complete") is not True:
            errors.append(f"{cid}.catalog_state: declared synthetic scope must be explicit")

        refs = identity.get("evidence_refs", [])
        if not isinstance(refs, list):
            errors.append(f"{cid}.identity_resolution.evidence_refs: must be list")
            refs = []
        for ref in refs:
            if ref not in evidence:
                errors.append(f"{cid}.identity_resolution.evidence_refs: unresolved {ref}")

        if cid == "N12A":
            target = "SYN-M-MAG-001"
            if identity.get("status") != "map_existing" or expected.get("identity_resolution") != "map_existing":
                errors.append("N12A: insufficient case evidence must not block a definition-level map_existing result")
            if expected.get("identity_target") != target or catalog.get("identity_ref") != target or catalog.get("equivalent_magnetic_trip_identity_present") is not True:
                errors.append("N12A: map_existing must target the declared existing magnetic-trip identity")
            eq = evidence.get("N12A-EQ-01")
            if eq is None or eq.get("evidence_kind") != "causal_equivalence" or "N12A-EQ-01" not in refs:
                errors.append("N12A: exact positive equivalence evidence for the magnetic identity is required")
            elif "identity:SYN-M-MAG-001" not in eq.get("compared_endpoints", []):
                errors.append("N12A: equivalence evidence must target the magnetic identity, not the thermal identity")
            if any(ref.startswith("N12-DIST-") for ref in refs):
                errors.append("N12A: magnetic-vs-thermal distinction evidence cannot substitute for directory equivalence evidence")
        else:
            target = "SYN-M-THERM-001"
            if identity.get("status") != "create_new" or expected.get("identity_resolution") != "create_new":
                errors.append("N12B: positive definition-level distinction may create a synthetic identity despite insufficient case evidence")
            if expected.get("identity_target") != "new_synthetic_identity":
                errors.append("N12B: create_new target marker must remain explicit")
            if catalog.get("equivalent_magnetic_trip_identity_present") is not False or catalog.get("identity_ref") not in (None, "") or catalog.get("absence_is_not_evidence") is not True:
                errors.append("N12B: catalog absence must be explicit and must not be treated as positive distinction evidence")
            required = {"N12B-DIST-01", "N12B-DIST-02", "N12B-COV-1"}
            if not required.issubset(set(refs)):
                errors.append("N12B: create_new must cite both positive distinction objects and coverage evidence")
            for ref in ("N12B-DIST-01", "N12B-DIST-02"):
                ev = evidence.get(ref)
                if ev is None or ev.get("evidence_kind") != "positive_distinction":
                    errors.append(f"N12B: {ref} must be positive_distinction evidence")
                elif f"identity:{target}" not in ev.get("compared_endpoints", []):
                    errors.append(f"N12B: {ref} must bind the compared thermal identity")
            cov = evidence.get("N12B-COV-1")
            if cov is None or cov.get("evidence_kind") != "coverage_basis":
                errors.append("N12B: explicit coverage_basis evidence is required")
            if catalog.get("equivalent_magnetic_trip_identity_present") is False and not any(
                evidence.get(ref, {}).get("evidence_kind") == "positive_distinction" for ref in refs
            ):
                errors.append("N12B: catalog absence alone cannot support create_new")
    return errors

def validate_legacy_dimensional_review(
    review: dict[str, Any],
    paired: dict[str, Any],
    adversarial: dict[str, Any],
) -> list[str]:
    """Validate the textual re-review of ten quarantined legacy map/create oracles.

    This validates source bindings and review completeness only. It deliberately
    requires all production decisions to remain blocked because the source
    evidence is fixture_oracle, not independently verified physical evidence.
    """
    errors: list[str] = []
    expected_ids = {"P04", "P06", "P07", "P09", "N01", "N02", "N03", "N04", "N09", "N10"}
    if not isinstance(review, dict) or review.get("schema_version") != "e_kb_10_legacy_dimensional_review_v0.1":
        return ["legacy_review.schema_version: unsupported legacy dimensional review"]
    if review.get("status") != "textual_recomparison_completed_physical_and_catalog_verification_pending":
        errors.append("legacy_review.status: must preserve pending physical/catalog verification")
    if review.get("production_decision_authorized") is not False:
        errors.append("legacy_review: production authorization must remain false")
    cases = review.get("cases")
    if not isinstance(cases, list) or len(cases) != 10:
        errors.append(f"legacy_review.cases: expected exactly ten cases, got {len(cases) if isinstance(cases, list) else 'non-list'}")
        cases = cases if isinstance(cases, list) else []
    sources: dict[str, tuple[dict[str, Any], str]] = {}
    for case in paired.get("cases", []) if isinstance(paired, dict) else []:
        if isinstance(case, dict):
            sources[case.get("case_id")] = (case, "paired")
    for case in adversarial.get("adversarial_cases", []) if isinstance(adversarial, dict) else []:
        if isinstance(case, dict):
            sources[case.get("case_id")] = (case, "adversarial")
    seen: set[str] = set()
    for index, item in enumerate(cases):
        prefix = f"legacy_review.cases[{index}]"
        if not isinstance(item, dict):
            errors.append(f"{prefix}: must be object")
            continue
        cid = item.get("case_id")
        if cid not in expected_ids or cid in seen:
            errors.append(f"{prefix}.case_id: unexpected or duplicate case {cid!r}")
            continue
        seen.add(cid)
        source_pair = sources.get(cid)
        if source_pair is None:
            errors.append(f"{prefix}.case_id: source fixture case not found")
            continue
        source, source_kind = source_pair
        expected_file = (
            "identity_resolution_paired_cases_v0.5.json"
            if source_kind == "paired"
            else "identity_resolution_adversarial_lifecycle_v0.5.json"
        )
        if item.get("source_fixture") != expected_file:
            errors.append(f"{prefix}.source_fixture: does not identify exact source fixture")
        candidate = source.get("candidate", {}) if source_kind == "paired" else source.get("candidate_claim_projection", {})
        source_candidate_projection = candidate.get("definition_projection")
        if source_candidate_projection is None and source_kind == "paired":
            source_candidate_projection = {key: candidate.get(key) for key in PROJECTION_FIELDS}
        source_comparisons = source.get("comparison_identities", [])
        if not isinstance(source_comparisons, list) or len(source_comparisons) != 1:
            errors.append(f"{prefix}: exactly one source comparison identity is required")
            continue
        source_identity = source_comparisons[0]
        candidate_ref = item.get("candidate_ref", {})
        identity_ref = item.get("compared_identity_ref", {})
        if candidate_ref.get("claim_id") != candidate.get("claim_id") or candidate_ref.get("claim_revision_id") != candidate.get("claim_revision_id"):
            errors.append(f"{prefix}.candidate_ref: source claim revision mismatch")
        if identity_ref.get("mechanism_id") != source_identity.get("mechanism_id") or identity_ref.get("mechanism_definition_revision_id") != source_identity.get("mechanism_definition_revision_id"):
            errors.append(f"{prefix}.compared_identity_ref: source mechanism definition revision mismatch")
        candidate_projection = item.get("candidate_definition_projection")
        compared_projection = item.get("compared_definition_projection")
        if (not _projection_ok(candidate_projection) or not _projection_ok(source_candidate_projection)
                or projection_digest(candidate_projection) != projection_digest(source_candidate_projection)):
            errors.append(f"{prefix}.candidate_definition_projection: differs from exact source claim revision")
        source_identity_projection = source_identity.get("definition_projection")
        if (not _projection_ok(compared_projection) or not _projection_ok(source_identity_projection)
                or projection_digest(compared_projection) != projection_digest(source_identity_projection)):
            errors.append(f"{prefix}.compared_definition_projection: differs from exact source mechanism definition revision")
        dimensions = item.get("dimension_assessments")
        if not isinstance(dimensions, list):
            errors.append(f"{prefix}.dimension_assessments: must be list")
            dimensions = []
        names = [entry.get("dimension") for entry in dimensions if isinstance(entry, dict)]
        if len(names) != 6 or set(names) != set(PROJECTION_FIELDS) or len(names) != len(set(names)):
            errors.append(f"{prefix}.dimension_assessments: each canonical dimension must appear exactly once")
        for entry in dimensions:
            if not isinstance(entry, dict):
                errors.append(f"{prefix}.dimension_assessments: malformed dimension entry")
                continue
            dim = entry.get("dimension")
            if entry.get("relation") not in {"equivalent", "refinement", "materially_distinct", "observational_only", "unresolved"}:
                errors.append(f"{prefix}.{dim}: unsupported dimension relation")
            if not _text(entry.get("rationale")):
                errors.append(f"{prefix}.{dim}: rationale is required")
            basis = entry.get("textual_basis")
            if not isinstance(basis, list) or set(basis) != {
                f"candidate_definition_projection.{dim}",
                f"compared_definition_projection.{dim}",
            }:
                errors.append(f"{prefix}.{dim}: textual basis must bind both exact definition fields")
            if entry.get("supporting_evidence_refs") != []:
                errors.append(f"{prefix}.{dim}: textual re-review must not promote fixture references to independent evidence")
        causal = item.get("causal_relation_assessment", {})
        relation = causal.get("relation_type")
        allowed_relations = {
            "same_causal_identity", "independent", "upstream_downstream",
            "part_whole", "composable", "coexisting",
            "mutually_exclusive_under_stated_conditions", "unresolved",
        }
        if relation not in allowed_relations:
            errors.append(f"{prefix}.causal_relation_assessment: unsupported relation type")
        boundary = causal.get("identity_boundary_resolution", {})
        if relation in {"upstream_downstream", "part_whole", "composable"}:
            if boundary.get("status") != "unresolved" or boundary.get("supporting_evidence_refs") != []:
                errors.append(f"{prefix}: related/part-whole relation must remain blocked until independently evidenced boundary resolution")
        if relation == "unresolved" and boundary.get("status") != "unresolved":
            errors.append(f"{prefix}: unresolved causal relation requires unresolved identity boundary")
        outcome = item.get("definition_level_outcome")
        if outcome not in {"equivalent_for_identity", "distinct_mechanism_candidate", "unresolved"}:
            errors.append(f"{prefix}.definition_level_outcome: unsupported outcome")
        hypothesis = item.get("provisional_identity_hypothesis")
        expected_hypothesis = {
            "equivalent_for_identity": "map_existing",
            "distinct_mechanism_candidate": "create_new",
            "unresolved": "unresolved",
        }.get(outcome)
        if hypothesis != expected_hypothesis:
            errors.append(f"{prefix}.provisional_identity_hypothesis: inconsistent with definition-level outcome")
        if item.get("production_decision_status") != "blocked_unknown" or item.get("production_decision_authorized") is not False:
            errors.append(f"{prefix}: production decision must remain blocked_unknown and unauthorized")
        if item.get("evidence_provenance_status") != "fixture_oracle_only_no_independent_physical_evidence":
            errors.append(f"{prefix}: fixture_oracle provenance must not be represented as independent physical evidence")
        if item.get("coverage_status") != "fixture_declared_scope_only_unverified":
            errors.append(f"{prefix}: fixture coverage must not be represented as production catalog coverage")
    missing = expected_ids - seen
    if missing:
        errors.append(f"legacy_review.cases: missing required legacy cases {sorted(missing)}")
    return errors


def validate_fixture_pair(paired: dict[str, Any], adversarial: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    for name, fixture in (("paired", paired), ("adversarial", adversarial)):
        if not isinstance(fixture, dict):
            errors.append(f"{name}: fixture must be object")
            continue
        if fixture.get("schema_version") != "0.5":
            errors.append(f"{name}.schema_version: expected 0.5")
        if not _text(fixture.get("fixture_set_id")):
            errors.append(f"{name}.fixture_set_id: required")
    pcases = paired.get("cases", []) if isinstance(paired, dict) else []
    adv = adversarial.get("adversarial_cases", []) if isinstance(adversarial, dict) else []
    lifecycle = adversarial.get("lifecycle_cases", []) if isinstance(adversarial, dict) else []
    if len(pcases) != 12:
        errors.append(f"paired.cases: expected 12, got {len(pcases)}")
    if len(adv) != 13:
        errors.append(f"adversarial.adversarial_cases: expected 13, got {len(adv)}")
    if len(lifecycle) != 8:
        errors.append(f"adversarial.lifecycle_cases: expected 8, got {len(lifecycle)}")
    for collection, source, adversarial_flag in ((pcases, "paired", False), (adv, "adversarial", True)):
        ids = [x.get("case_id") for x in collection if isinstance(x, dict)]
        if len(ids) != len(set(ids)):
            errors.append(f"{source}: duplicate case_id")
        for case in collection:
            if isinstance(case, dict):
                errors.extend(validate_case(case, source, adversarial_flag))
    for case in lifecycle:
        if isinstance(case, dict):
            errors.extend(validate_lifecycle(case))
    errors.extend(_validate_global_evidence_refs(paired, adversarial))
    errors.extend(validate_n12_special_cases(adversarial))
    pilot_ids = {"P01", "P02", "P03", "P08", "P11", "N05"}
    for source_name, collection in (("paired", pcases), ("adversarial", adv)):
        for legacy_case in collection:
            if not isinstance(legacy_case, dict) or legacy_case.get("case_id") in pilot_ids | {"N12A", "N12B"}:
                continue
            identity_state = _state(legacy_case, "identity_resolution")
            if identity_state and identity_state.get("status") in {"map_existing", "create_new"}:
                if legacy_case.get("dimensional_review_status") != "legacy_oracle_not_in_six_case_pilot" or legacy_case.get("production_decision_authorized") is not False:
                    errors.append(f"{source_name}:{legacy_case.get('case_id')}: legacy map/create oracle must be explicitly quarantined from production decisions")
    pilot_path = Path(__file__).parent / "fixtures" / "e_kb10_dimensional_comparison_pilot_v0.1.json"
    if pilot_path.exists():
        try:
            dimensional_pilot = json.loads(pilot_path.read_text(encoding="utf-8"))
            errors.extend(validate_dimensional_comparison_pilot(dimensional_pilot, paired, adversarial))
            errors.extend(validate_legacy_dimensional_review(dimensional_pilot.get("legacy_review"), paired, adversarial))
        except (OSError, json.JSONDecodeError) as exc:
            errors.append(f"dimensional_pilot_load_error: {exc}")
    all_case_ids = [x.get("case_id") for x in (pcases + adv + lifecycle) if isinstance(x, dict)]
    if len(all_case_ids) != len(set(all_case_ids)):
        errors.append("global.case_id: case IDs must be unique across all fixture collections")
    return errors


def validate_fixture_files(paired_path: str | Path, adversarial_path: str | Path) -> list[str]:
    try:
        paired = json.loads(Path(paired_path).read_text(encoding="utf-8"))
        adversarial = json.loads(Path(adversarial_path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"fixture_load_error: {exc}"]
    return validate_fixture_pair(paired, adversarial)
