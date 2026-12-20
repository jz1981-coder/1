"""Structural validator for the synthetic E-KB-10 v0.2 fixture.

This module validates record shape, revision bindings, identity-local references,
and fail-closed outcome gates. It does NOT infer natural-language entailment,
physical causation, or the truth of reviewer assertions.
"""
from __future__ import annotations

import json
import hashlib
import unicodedata
import re
import sys
from pathlib import Path
from typing import Any

DIMENSIONS = {
    "causal_subject", "causal_process", "operating_preconditions",
    "result_boundary", "falsifiable_axis", "counterfactual_prediction",
}
CRITICAL_DISTINCT = {
    "causal_subject", "causal_process", "operating_preconditions",
    "counterfactual_prediction",
}
DIGEST_RE = re.compile(r"^[a-f0-9]{64}$")


def _normalize(value):
    if isinstance(value, str): return unicodedata.normalize("NFC", value)
    if value is None or isinstance(value, (bool, int)): return value
    if isinstance(value, float): raise ValueError("floats are forbidden")
    if isinstance(value, list): return [_normalize(x) for x in value]
    if isinstance(value, dict):
        out = {}
        for k, v in value.items():
            if not isinstance(k, str): raise ValueError("object keys must be strings")
            nk = unicodedata.normalize("NFC", k)
            if nk in out: raise ValueError("duplicate keys after NFC normalization")
            out[nk] = _normalize(v)
        return out
    raise ValueError(f"unsupported value type: {type(value).__name__}")


def canonical_json_bytes(value):
    return json.dumps(_normalize(value), ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def sha256_hex(value):
    return hashlib.sha256(canonical_json_bytes(value)).hexdigest()


def validate_fixture(data: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if data.get("contract_version") != "e-kb-10-dimensional-comparison-v0.2":
        errors.append("contract_version must be e-kb-10-dimensional-comparison-v0.2")
    if data.get("fixture_status") != "synthetic_design_fixture":
        errors.append("fixture_status must be synthetic_design_fixture")
    if data.get("digest_mode") != "sha256_canonical_json_v1":
        errors.append("digest_mode must be sha256_canonical_json_v1")
    if data.get("event_chain_version") != "sha256_event_chain_v1":
        errors.append("event_chain_version must be sha256_event_chain_v1")
    cases = data.get("cases")
    if not isinstance(cases, list) or not cases:
        return errors + ["cases must be a non-empty array"]

    seen_case_ids: set[str] = set()
    seen_comparison_ids: set[str] = set()
    seen_event_ids: set[str] = set()
    previous_event_hash = '0' * 64
    for index, case in enumerate(cases):
        where = f"cases[{index}]"
        case_id = case.get("case_id")
        if not isinstance(case_id, str) or not case_id:
            errors.append(f"{where}: missing case_id")
            continue
        if case_id in seen_case_ids:
            errors.append(f"{where}: duplicate case_id {case_id}")
        seen_case_ids.add(case_id)

        comparison_id = case.get("comparison_id")
        if not isinstance(comparison_id, str) or not comparison_id:
            errors.append(f"{where}: missing comparison_id")
        elif comparison_id in seen_comparison_ids:
            errors.append(f"{where}: duplicate comparison_id {comparison_id}")
        seen_comparison_ids.add(comparison_id)

        candidate = case.get("candidate", {})
        compared = case.get("compared_mechanism", {})
        candidate_rev = candidate.get("claim_revision_id")
        mechanism_rev = compared.get("definition_revision_id")
        for label, obj, rev_key in (
            ("candidate", candidate, "claim_revision_id"),
            ("compared_mechanism", compared, "definition_revision_id"),
        ):
            digest = obj.get("projection_digest", "")
            if not isinstance(digest, str) or not DIGEST_RE.fullmatch(digest):
                errors.append(f"{where}: {label} projection_digest must be 64 lowercase hex characters")
            try:
                if digest != sha256_hex(obj.get("definition_projection")):
                    errors.append(f"{where}: {label} projection_digest does not match canonical projection SHA-256")
            except (TypeError, ValueError) as exc:
                errors.append(f"{where}: {label} projection canonicalization failed: {exc}")

        event = case.get("comparison_event", {})
        event_bindings = {
            "event_id": case_id + "-EVT1",
            "event_type": "identity_comparison_recorded",
            "owner_identity_id": compared.get("mechanism_id"),
            "comparison_id": comparison_id,
            "candidate_claim_id": candidate.get("claim_id"),
            "candidate_claim_revision_id": candidate_rev,
            "candidate_projection_digest": candidate.get("projection_digest"),
            "candidate_projection_snapshot": candidate.get("definition_projection"),
            "compared_mechanism_id": compared.get("mechanism_id"),
            "compared_mechanism_definition_revision_id": mechanism_rev,
            "compared_projection_digest": compared.get("projection_digest"),
            "compared_projection_snapshot": compared.get("definition_projection"),
            "event_status": "synthetic_untrusted_event_fixture",
        }
        for field, expected in event_bindings.items():
            if event.get(field) != expected:
                errors.append(f"{where}: comparison event binding mismatch for {field}")
        event_id = event.get("event_id")
        if event_id in seen_event_ids: errors.append(f"{where}: duplicate event_id {event_id}")
        seen_event_ids.add(event_id)
        if event.get("sequence") != index + 1: errors.append(f"{where}: event sequence mismatch")
        if event.get("previous_event_hash") != previous_event_hash: errors.append(f"{where}: previous_event_hash does not link to prior event")
        event_payload = dict(event)
        supplied_hash = event_payload.pop("event_hash", None)
        try:
            actual_hash = sha256_hex(event_payload)
            if supplied_hash != actual_hash: errors.append(f"{where}: event_hash does not match canonical event payload SHA-256")
            previous_event_hash = actual_hash
        except (TypeError, ValueError) as exc:
            errors.append(f"{where}: event canonicalization failed: {exc}")

        subject = case.get("subject_assessment", {})
        if subject.get("reviewed_candidate_revision_id") != candidate_rev:
            errors.append(f"{where}: subject assessment candidate revision is stale")
        if subject.get("reviewed_mechanism_definition_revision_id") != mechanism_rev:
            errors.append(f"{where}: subject assessment mechanism revision is stale")

        dims = case.get("dimension_assessments", [])
        names = [d.get("dimension") for d in dims if isinstance(d, dict)]
        if len(dims) != 6 or set(names) != DIMENSIONS or len(names) != len(set(names)):
            errors.append(f"{where}: dimension_assessments must contain each of six dimensions exactly once")
        for d in dims:
            if not isinstance(d, dict):
                errors.append(f"{where}: dimension assessment must be an object")
                continue
            if d.get("reviewed_candidate_revision_id") != candidate_rev:
                errors.append(f"{where}: dimension {d.get('dimension')} candidate revision is stale")
            if d.get("reviewed_mechanism_definition_revision_id") != mechanism_rev:
                errors.append(f"{where}: dimension {d.get('dimension')} mechanism revision is stale")
            if d.get("relation") == "refinement":
                kind = d.get("refinement_type")
                if not kind:
                    errors.append(f"{where}: refinement requires refinement_type")
                if kind == "explicit_entailment":
                    if len(d.get("entailment_path", [])) < 2 or not d.get("entailment_evidence_refs"):
                        errors.append(f"{where}: explicit_entailment requires path and evidence refs")

        coverage = case.get("coverage", {})
        if coverage.get("comparison_ids") != [comparison_id]:
            errors.append(f"{where}: coverage comparison_ids must exactly identify this comparison")
        if coverage.get("compared_mechanism_ids") != [compared.get("mechanism_id")]:
            errors.append(f"{where}: coverage compared_mechanism_ids must exactly identify this compared mechanism")

        # Evidence references are namespaced per synthetic case to prevent accidental cross-case reuse.
        all_refs: list[str] = []
        all_refs.extend(subject.get("supporting_evidence_refs", []))
        all_refs.extend(case.get("causal_relation_assessment", {}).get("supporting_evidence_refs", []))
        for d in dims:
            if isinstance(d, dict):
                all_refs.extend(d.get("supporting_evidence_refs", []))
                all_refs.extend(d.get("entailment_evidence_refs", []))
        cf = case.get("counterfactual_prediction_assessment", {})
        for key in ("candidate_prediction", "compared_mechanism_prediction"):
            all_refs.extend(cf.get(key, {}).get("supporting_evidence_refs", []))
        for ref in all_refs:
            if not isinstance(ref, str) or not ref.startswith(case_id + "-"):
                errors.append(f"{where}: evidence ref {ref!r} is not local to {case_id}")

        outcome = case.get("comparison_outcome")
        causal_relation = case.get("causal_relation_assessment", {}).get("relation_type")
        subject_relation = subject.get("subject_relation")
        relations = [d.get("relation") for d in dims if isinstance(d, dict)]

        if outcome == "equivalent_for_identity":
            if causal_relation != "same_causal_identity":
                errors.append(f"{where}: equivalent outcome requires same_causal_identity relation")
            if subject_relation == "unresolved" or "unresolved" in relations or "materially_distinct" in relations:
                errors.append(f"{where}: unresolved/materially distinct assessment blocks equivalence")
            if candidate.get("definition_projection") == compared.get("definition_projection"):
                # Identical projections do not prove equivalence, but cannot support a distinct identity claim.
                pass
        elif outcome == "distinct_mechanism_candidate":
            if causal_relation == "same_causal_identity":
                errors.append(f"{where}: distinct outcome conflicts with same_causal_identity")
            if not any(d.get("dimension") in CRITICAL_DISTINCT and d.get("relation") == "materially_distinct" for d in dims if isinstance(d, dict)):
                errors.append(f"{where}: distinct outcome requires a material distinction on a causal dimension")
            if candidate.get("definition_projection") == compared.get("definition_projection"):
                errors.append(f"{where}: identical structured definition projections cannot retain distinct outcome")
        elif outcome == "related_or_composable":
            if causal_relation not in {"upstream_downstream", "part_whole", "composable", "coexisting"}:
                errors.append(f"{where}: related/composable outcome requires a related causal relation")
        elif outcome == "unresolved":
            pass
        else:
            errors.append(f"{where}: unknown comparison_outcome {outcome!r}")

        if causal_relation in {"upstream_downstream", "part_whole", "composable"} and outcome not in {"related_or_composable", "unresolved"}:
            errors.append(f"{where}: related causal identities must not map/create directly")
        if subject_relation == "unresolved" and outcome != "unresolved":
            errors.append(f"{where}: unresolved subject relation must fail closed")
        if any(d.get("refinement_type") in {"necessary_condition_added", "condition_conflict"} for d in dims if isinstance(d, dict)) and outcome == "equivalent_for_identity":
            errors.append(f"{where}: necessary condition addition/conflict cannot be equivalent_for_identity")

    if data.get('event_chain_head') != previous_event_hash:
        errors.append('event_chain_head does not match final event hash')
    return errors


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: python validate_v0_2.py FIXTURE.json", file=sys.stderr)
        return 2
    data = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    errors = validate_fixture(data)
    if errors:
        print("\n".join(f"ERROR: {e}" for e in errors))
        return 1
    print(f"STRUCTURE_OK: {len(data['cases'])} synthetic cases")
    print("NOTE: no natural-language entailment, physical mechanism, or field truth was validated")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
