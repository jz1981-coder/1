"""Engine-owned multi-round mechanism evidence state transition.

This module aggregates only Engine-adjudicated prediction outcomes. It never
creates physical predictions, assigns probabilities, or declares a root cause.
A mechanism can be marked falsified only under an explicit Engine-authored
necessary-condition policy covering every required prediction.
"""
from __future__ import annotations

import copy
import hashlib
import json
from typing import Any

from engine_runtime.physical_model_validator import validate_engine_physical_models


def _text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _prediction_index(packet: dict[str, Any]) -> dict[str, str]:
    predictions = packet.get("mechanism_predictions")
    if not isinstance(predictions, list) or not predictions:
        raise ValueError("Engine mechanism_predictions are required")
    result: dict[str, str] = {}
    for row in predictions:
        if not isinstance(row, dict) or not _text(row.get("prediction_id")) or not _text(row.get("mechanism_id")):
            raise ValueError("each Engine prediction needs prediction_id and mechanism_id")
        pid, mid = row["prediction_id"], row["mechanism_id"]
        if pid in result:
            raise ValueError("duplicate Engine prediction_id")
        result[pid] = mid
    return result


def _policies(packet: dict[str, Any], prediction_to_mechanism: dict[str, str]) -> dict[str, tuple[str, ...]]:
    raw = packet.get("mechanism_falsification_policies", [])
    if not isinstance(raw, list):
        raise ValueError("mechanism_falsification_policies must be a list")
    policies: dict[str, tuple[str, ...]] = {}
    for row in raw:
        if not isinstance(row, dict) or not _text(row.get("mechanism_id")):
            raise ValueError("falsification policy requires mechanism_id")
        mid = row["mechanism_id"]
        if mid in policies:
            raise ValueError("duplicate mechanism falsification policy")
        if row.get("rule") != "all_required_predictions_contradicted":
            raise ValueError("unsupported mechanism falsification rule")
        required = row.get("required_prediction_ids")
        if not isinstance(required, list) or not required or len(set(required)) != len(required):
            raise ValueError("falsification policy requires unique prediction IDs")
        if any(prediction_to_mechanism.get(pid) != mid for pid in required):
            raise ValueError("falsification policy prediction does not belong to its mechanism")
        policies[mid] = tuple(required)
    return policies



def _append_engine_action_outcomes(
    new_packet: dict[str, Any],
    evaluation: dict[str, Any],
    ledger_event: dict[str, Any],
) -> None:
    """Publish only Engine-adjudicated, quality-valid prediction branches for Knife replanning."""
    payload = ledger_event.get("payload") if isinstance(ledger_event, dict) else None
    if not isinstance(payload, dict):
        return
    action_id = payload.get("action_id")
    case_id = payload.get("case_id")
    run_id = payload.get("run_id")
    if not all(_text(value) for value in (action_id, case_id, run_id)):
        return
    observations = payload.get("observations")
    if not isinstance(observations, list):
        return
    observation_by_id = {
        row.get("observation_id"): row for row in observations
        if isinstance(row, dict) and _text(row.get("observation_id"))
    }
    facts = new_packet.get("engine_fact_registry", [])
    outcomes = new_packet.get("engine_action_outcome_registry", [])
    if not isinstance(facts, list) or not isinstance(outcomes, list):
        raise ValueError("Engine fact/outcome registries must be lists")
    existing_fact_ids = {row.get("fact_id") for row in facts if isinstance(row, dict)}
    existing_outcome_keys = {
        (row.get("case_id"), row.get("run_id"), row.get("action_id"),
         row.get("outcome_id"), row.get("result_fact_id"))
        for row in outcomes if isinstance(row, dict)
    }
    for result in evaluation.get("results", []):
        if not isinstance(result, dict):
            continue
        observation_id = result.get("matched_observation_id")
        observation = observation_by_id.get(observation_id)
        # A physical observation may be retained as observed only when the Engine
        # evaluator has independently accepted its measurement quality. A branch
        # unlock additionally requires exactly one Engine-authored outcome match.
        if (not isinstance(observation, dict)
                or result.get("measurement_validity") != "valid"):
            continue
        prediction_id = result.get("prediction_id")
        if not _text(prediction_id):
            continue
        seed = json.dumps(
            [ledger_event.get("event_id"), observation_id, prediction_id],
            ensure_ascii=False, separators=(",", ":"),
        )
        fact_id = "EF-" + hashlib.sha256(seed.encode("utf-8")).hexdigest()[:24]
        if fact_id not in existing_fact_ids:
            facts.append({
                "fact_id": fact_id,
                "epistemic_status": "observed",
                "case_id": case_id,
                "run_id": run_id,
                "action_result_id": payload.get("action_result_id"),
                "action_id": action_id,
                "ledger_event_id": ledger_event.get("event_id"),
                "ledger_sequence": ledger_event.get("sequence"),
                "observation_id": observation_id,
                "prediction_id": prediction_id,
                "measurement_validity": "valid",
                "source_authority": "Engine_prediction_adjudicator",
            })
            existing_fact_ids.add(fact_id)
        outcome_id = result.get("matched_outcome_id")
        if (not _text(outcome_id)
                or result.get("prediction_result") not in ("supports", "contradicts")):
            continue
        key = (case_id, run_id, action_id, outcome_id, fact_id)
        if key in existing_outcome_keys:
            continue
        outcomes.append({
            "case_id": case_id,
            "run_id": run_id,
            "action_id": action_id,
            "outcome_id": outcome_id,
            "result_fact_id": fact_id,
            "prediction_id": prediction_id,
            "mechanism_id": result.get("mechanism_id"),
            "assessment": result.get("prediction_result"),
            "epistemic_status": "observed",
            "ledger_event_id": ledger_event.get("event_id"),
            "ledger_sequence": ledger_event.get("sequence"),
            "source_authority": "Engine_prediction_adjudicator",
        })
        existing_outcome_keys.add(key)
    new_packet["engine_fact_registry"] = facts
    new_packet["engine_action_outcome_registry"] = outcomes


def transition_mechanism_evidence(
    packet: dict[str, Any], evaluation: dict[str, Any], ledger_event: dict[str, Any]
) -> dict[str, Any]:
    """Return a copied packet with cumulative mechanism and candidate assessments."""
    if not isinstance(packet, dict) or packet.get("owner") != "Engine":
        raise ValueError("an Engine-owned state packet is required")
    if not isinstance(evaluation, dict) or evaluation.get("status") != "evaluated":
        raise ValueError("a successful Engine prediction evaluation is required")
    event_id = ledger_event.get("event_id") if isinstance(ledger_event, dict) else None
    sequence = ledger_event.get("sequence") if isinstance(ledger_event, dict) else None
    if not _text(event_id) or not isinstance(sequence, int) or isinstance(sequence, bool) or sequence < 1:
        raise ValueError("verified ledger event identity is required")

    prediction_to_mechanism = _prediction_index(packet)
    policies = _policies(packet, prediction_to_mechanism)
    physical_validation = validate_engine_physical_models(packet)
    results = evaluation.get("results")
    if not isinstance(results, list):
        raise ValueError("prediction evaluation results must be a list")
    normalized = []
    seen = set()
    for result in results:
        if not isinstance(result, dict):
            raise ValueError("prediction evaluation result must be an object")
        pid = result.get("prediction_id")
        if pid not in prediction_to_mechanism or pid in seen:
            raise ValueError("prediction result is unknown or duplicated")
        seen.add(pid)
        if result.get("mechanism_id") != prediction_to_mechanism[pid]:
            raise ValueError("prediction result mechanism identity mismatch")
        validity = result.get("measurement_validity")
        outcome = result.get("prediction_result")
        if validity == "valid" and outcome in ("supports", "contradicts"):
            assessed = outcome
        else:
            assessed = "unresolved"
        normalized.append({
            "prediction_id": pid,
            "mechanism_id": prediction_to_mechanism[pid],
            "assessment": assessed,
            "measurement_validity": validity,
            "matched_observation_id": result.get("matched_observation_id"),
            "reason": result.get("reason"),
        })

    new_packet = copy.deepcopy(packet)
    prior_events = new_packet.get("mechanism_evidence_events", [])
    if not isinstance(prior_events, list):
        raise ValueError("mechanism_evidence_events must be a list")
    if any(isinstance(row, dict) and row.get("ledger_event_id") == event_id for row in prior_events):
        raise ValueError("mechanism evidence event was already applied")
    prior_events.append({
        "ledger_event_id": event_id,
        "ledger_sequence": sequence,
        "prediction_assessments": normalized,
    })
    new_packet["mechanism_evidence_events"] = prior_events
    _append_engine_action_outcomes(new_packet, evaluation, ledger_event)

    assessments = {}
    all_mechanisms = sorted(set(prediction_to_mechanism.values()))
    for mid in all_mechanisms:
        per_prediction = {}
        for pid, owner in prediction_to_mechanism.items():
            if owner != mid:
                continue
            counts = {"supports": 0, "contradicts": 0, "unresolved": 0}
            evidence_refs = []
            for event in prior_events:
                for item in event.get("prediction_assessments", []):
                    if item.get("prediction_id") == pid:
                        counts[item["assessment"]] += 1
                        evidence_refs.append({
                            "ledger_event_id": event.get("ledger_event_id"),
                            "ledger_sequence": event.get("ledger_sequence"),
                            "assessment": item["assessment"],
                            "observation_id": item.get("matched_observation_id"),
                        })
            per_prediction[pid] = {"counts": counts, "evidence_refs": evidence_refs}

        total_supports = sum(v["counts"]["supports"] for v in per_prediction.values())
        total_contradicts = sum(v["counts"]["contradicts"] for v in per_prediction.values())
        total_unresolved = sum(v["counts"]["unresolved"] for v in per_prediction.values())
        required = policies.get(mid, ())
        falsified = physical_validation["status"] == "validated" and bool(required) and all(
            per_prediction[pid]["counts"]["contradicts"] > 0
            and per_prediction[pid]["counts"]["supports"] == 0
            for pid in required
        )
        if falsified:
            status = "falsified_under_engine_policy"
        elif total_supports and total_contradicts:
            status = "conflicting_evidence"
        elif total_supports:
            status = "evidence_consistent"
        else:
            status = "unresolved"
        assessments[mid] = {
            "mechanism_id": mid,
            "status": status,
            "counts": {
                "supports": total_supports,
                "contradicts": total_contradicts,
                "unresolved": total_unresolved,
            },
            "prediction_assessments": per_prediction,
            "falsification_policy_applied": bool(required) and physical_validation["status"] == "validated",
            "required_prediction_ids": list(required),
        }

    new_packet["mechanism_assessments"] = assessments
    candidate_assessments = {}
    views = new_packet.get("candidate_views", {})
    rows = views.get("rows", []) if isinstance(views, dict) else []
    if isinstance(rows, list):
        for row in rows:
            if not isinstance(row, dict) or not _text(row.get("view_row_id")):
                continue
            mechanism_ids = row.get("mechanism_ids")
            if not isinstance(mechanism_ids, list) or not mechanism_ids:
                candidate_assessments[row["view_row_id"]] = "not_assessed_no_explicit_mechanism_mapping"
                continue
            known = [assessments[mid]["status"] for mid in mechanism_ids if mid in assessments]
            if len(known) != len(mechanism_ids):
                status = "not_assessed_incomplete_mechanism_mapping"
            elif all(value == "falsified_under_engine_policy" for value in known):
                status = "incompatible_under_engine_policy"
            elif any(value == "evidence_consistent" for value in known):
                status = "has_evidence_consistent_mechanism"
            elif any(value == "conflicting_evidence" for value in known):
                status = "conflicting_evidence"
            else:
                status = "unresolved"
            candidate_assessments[row["view_row_id"]] = status
    new_packet["candidate_assessments"] = candidate_assessments
    new_packet["physical_model_validation"] = physical_validation
    new_packet["candidate_compatibility"] = ("not_assessed_no_falsification_policy" if not policies else ("assessed_with_explicit_mechanism_policies" if physical_validation["status"] == "validated" else "not_assessed_physical_model_validation_blocked"))
    new_packet["root_cause_status"] = "not_established"
    return new_packet
