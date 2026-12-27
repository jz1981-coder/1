"""Experimental Knife runtime entry: assemble a complete, unselected action pool.

This is an integration adapter, not a production runtime. It accepts an Engine-owned
state packet plus already-generated physical-model/existing-evidence actions and
already-reviewed experience mappings. It compiles experience actions BEFORE any
action comparison or first-action selection.

It never creates/changes Engine candidates, chooses an action, settles evidence,
or authorizes field work.
"""
from __future__ import annotations

import argparse
import copy
import json
import math
from pathlib import Path
from typing import Any

from compile_experience_action import compile_experience_actions
from experience_atom_runtime import compile_experience_atoms
from experience_atom_library import compile_static_atom_applications, prepare_experience_atom_candidates
from synthesize_engine_actions import synthesize_engine_prediction_actions
from synthesize_observable_actions import synthesize_observable_actions
from knife_reasoning_kernel import evaluate_strategy
from knife_executor_contract import build_protocol_required_check_catalog, build_functional_element_role_catalog
from action_policy_checker import check_operator_action
from prediction_identity import prediction_identity_digest


ALLOWED_BASE_ORIGINS = {"physical_model", "existing_evidence", "natural_comparator", "engine_prediction", "engine_observable"}



def _validate_candidate_views(
    packet: dict[str, Any], mechanisms: list[str], identity_by_mechanism: dict[str, dict[str, str]]
) -> tuple[dict[str, Any] | None, list[str]]:
    views = packet.get("candidate_views")
    if not isinstance(views, dict):
        return None, ["candidate_views must be an Engine-owned object"]
    snapshot_id = views.get("snapshot_id")
    rows = views.get("rows")
    count = views.get("candidate_count")
    sigma = views.get("sigma")
    if not isinstance(snapshot_id, str) or not snapshot_id.strip():
        return None, ["candidate_views.snapshot_id must be non-empty"]
    if not isinstance(rows, list) or not rows or len(rows) > 5:
        return None, ["candidate_views.rows must be a non-empty list with at most 5 rows"]
    if not isinstance(count, int) or isinstance(count, bool) or count != len(rows):
        return None, ["candidate_views.candidate_count must equal the actual row count"]
    if not isinstance(sigma, (int, float)) or isinstance(sigma, bool) or not math.isfinite(sigma):
        return None, ["candidate_views.sigma must be a finite numeric value"]

    seen_rows, seen_row_numbers = set(), set()
    score_total = 0.0
    mechanism_set = set(mechanisms)
    for index, row in enumerate(rows):
        if not isinstance(row, dict):
            return None, [f"candidate_views.rows[{index}] must be an object"]
        view_row_id, row_no = row.get("view_row_id"), row.get("row_no")
        if not isinstance(view_row_id, str) or not view_row_id.strip() or view_row_id in seen_rows:
            return None, [f"candidate_views.rows[{index}].view_row_id must be unique non-empty text"]
        if not isinstance(row_no, int) or isinstance(row_no, bool) or row_no < 1 or row_no in seen_row_numbers:
            return None, [f"candidate_views.rows[{index}].row_no must be a unique positive integer"]
        seen_rows.add(view_row_id)
        seen_row_numbers.add(row_no)
        for field in ("row_status", "explanation_claim"):
            if not isinstance(row.get(field), str) or not row[field].strip():
                return None, [f"candidate_views.rows[{index}].{field} must be non-empty text"]
        score = row.get("confidence_value")
        if (not isinstance(score, (int, float)) or isinstance(score, bool)
                or not math.isfinite(score) or score < 0 or score > 1):
            return None, [f"candidate_views.rows[{index}].confidence_value must be finite and between 0 and 1"]
        if row.get("score_owner") != "candidate_hypothesis":
            return None, [f"candidate_views.rows[{index}].score_owner must be candidate_hypothesis"]
        basis = row.get("score_basis_refs")
        if not isinstance(basis, list) or not basis or any(not isinstance(x, str) or not x.strip() for x in basis):
            return None, [f"candidate_views.rows[{index}].score_basis_refs must be a non-empty list"]
        if row.get("score_inherited") is not False:
            return None, [f"candidate_views.rows[{index}].score_inherited must be false"]
        score_total += float(score)

        composition = row.get("composition_type")
        members = row.get("member_registrations")
        if composition not in ("single_mechanism", "jointly_required"):
            return None, [f"candidate_views.rows[{index}].composition_type is invalid"]
        if not isinstance(members, list) or not members:
            return None, [f"candidate_views.rows[{index}].member_registrations must be a non-empty list"]
        member_ids = []
        for member_index, member in enumerate(members):
            if not isinstance(member, dict):
                return None, [f"candidate_views.rows[{index}].member_registrations[{member_index}] must be an object"]
            mid = member.get("mechanism_id")
            if not isinstance(mid, str) or mid not in mechanism_set or mid in member_ids:
                return None, [f"candidate_views.rows[{index}] has invalid or duplicate member mechanism_id"]
            expected = identity_by_mechanism.get(mid)
            if (member.get("registration_id") != expected["registration_id"]
                    or member.get("revision_id") != expected["revision_id"]):
                return None, [f"candidate_views.rows[{index}] member identity does not match Engine snapshot"]
            member_ids.append(mid)
        if composition == "single_mechanism":
            if len(members) != 1:
                return None, [f"candidate_views.rows[{index}] single_mechanism must have exactly one member"]
        else:
            if len(members) < 2:
                return None, [f"candidate_views.rows[{index}] jointly_required must have at least two members"]
            joint = row.get("joint_explanation")
            required_true = (
                "full_symptom_coverage", "every_member_necessary", "independently_falsifiable",
                "alternatives_separated", "not_multisite_same_mechanism",
            )
            if not isinstance(joint, dict) or joint.get("joint_relation") != "AND":
                return None, [f"candidate_views.rows[{index}] jointly_required needs joint_relation AND"]
            if any(joint.get(field) is not True for field in required_true):
                return None, [f"candidate_views.rows[{index}] jointly_required lacks D1 qualification flags"]
            links = joint.get("causal_links")
            if not isinstance(links, list) or not links:
                return None, [f"candidate_views.rows[{index}] jointly_required needs causal_links"]
            adjacency = {mid: set() for mid in member_ids}
            for link in links:
                if (not isinstance(link, dict)
                        or link.get("from_mechanism_id") not in member_ids
                        or link.get("to_mechanism_id") not in member_ids
                        or link.get("from_mechanism_id") == link.get("to_mechanism_id")
                        or not isinstance(link.get("causal_basis_ref"), str)
                        or not link["causal_basis_ref"].strip()):
                    return None, [f"candidate_views.rows[{index}] has an invalid causal link"]
                adjacency[link["from_mechanism_id"]].add(link["to_mechanism_id"])
                adjacency[link["to_mechanism_id"]].add(link["from_mechanism_id"])
            reached, frontier = {member_ids[0]}, [member_ids[0]]
            while frontier:
                current = frontier.pop()
                for neighbor in adjacency[current] - reached:
                    reached.add(neighbor)
                    frontier.append(neighbor)
            if reached != set(member_ids):
                return None, [f"candidate_views.rows[{index}] causal_links do not connect every jointly-required member"]
            for member in members:
                for field in ("causal_role", "necessity_basis_ref", "falsification_axis_ref"):
                    if not isinstance(member.get(field), str) or not member[field].strip():
                        return None, [f"candidate_views.rows[{index}] jointly_required member lacks {field}"]
    if not math.isclose(float(sigma), score_total, rel_tol=0, abs_tol=1e-9):
        return None, ["candidate_views.sigma does not equal the sum of current main candidate row scores"]
    if "candidate_ids" in packet:
        ids = packet.get("candidate_ids")
        if not isinstance(ids, list) or ids != [row["view_row_id"] for row in rows]:
            return None, ["candidate_ids, when supplied, must match candidate_views row IDs in order"]
    return copy.deepcopy(views), []


def assemble_action_pool(packet: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(packet, dict):
        return {"status": "error", "errors": ["packet must be an object"]}

    required = ("owner", "case_id", "run_id", "state_version", "state_sequence",
                "engine_mechanism_ids", "candidate_views", "mechanism_identity_snapshots", "mechanism_predictions", "experiences", "actions", "strategy_reasoning")
    missing = [key for key in required if key not in packet]
    if missing:
        return {"status": "error", "errors": [f"missing required fields: {missing}"]}

    if packet.get("owner") != "Engine":
        return {"status": "error", "errors": ["owner must be Engine"]}
    for field in ("state_version", "state_sequence"):
        value = packet.get(field)
        if not isinstance(value, int) or isinstance(value, bool) or value < 1:
            return {"status": "error", "errors": [f"{field} must be a positive Engine-issued integer"]}

    mechanisms = packet["engine_mechanism_ids"]
    predictions = packet["mechanism_predictions"]
    experiences = packet["experiences"]
    base_actions = packet["actions"]
    if (not isinstance(mechanisms, list)
            or any(not isinstance(x, str) or not x.strip() for x in mechanisms)
            or len(mechanisms) != len(set(mechanisms))):
        return {"status": "error", "errors": ["engine_mechanism_ids must be a unique list of non-empty Engine IDs"]}
    identity_rows = packet["mechanism_identity_snapshots"]
    if not isinstance(identity_rows, list):
        return {"status": "error", "errors": ["mechanism_identity_snapshots must be a list"]}
    identity_by_mechanism = {}
    for index, row in enumerate(identity_rows):
        if not isinstance(row, dict):
            return {"status": "error", "errors": [f"mechanism_identity_snapshots[{index}] must be an object"]}
        mid, registration_id, revision_id = row.get("mechanism_id"), row.get("registration_id"), row.get("revision_id")
        if (not isinstance(mid, str) or mid not in set(mechanisms)
                or not isinstance(registration_id, str) or not registration_id.strip()
                or not isinstance(revision_id, str) or not revision_id.strip()):
            return {"status": "error", "errors": [f"mechanism_identity_snapshots[{index}] requires Engine mechanism_id, registration_id and revision_id"]}
        if mid in identity_by_mechanism:
            return {"status": "error", "errors": [f"duplicate identity snapshot for mechanism_id: {mid}"]}
        identity_by_mechanism[mid] = {"mechanism_id": mid, "registration_id": registration_id, "revision_id": revision_id}
    if set(identity_by_mechanism) != set(mechanisms):
        return {"status": "error", "errors": ["identity snapshots must cover every Engine mechanism exactly once"]}
    candidate_views, candidate_view_errors = _validate_candidate_views(packet, mechanisms, identity_by_mechanism)
    if candidate_view_errors:
        return {"status": "error", "errors": candidate_view_errors}
    if not isinstance(predictions, list) or not predictions:
        return {"status": "error", "errors": ["mechanism_predictions must be a non-empty list"]}
    if not isinstance(experiences, list) or not isinstance(base_actions, list):
        return {"status": "error", "errors": ["experiences and actions must be lists"]}

    strategy_packet = copy.deepcopy(packet["strategy_reasoning"])
    if not isinstance(strategy_packet, dict):
        return {"status": "error", "errors": ["strategy_reasoning must be an object"]}
    # Candidate identities come from the current Engine snapshot.
    strategy_packet["engine_mechanism_ids"] = list(mechanisms)
    if "engine_fact_registry" in packet:
        strategy_packet["engine_fact_registry"] = copy.deepcopy(packet["engine_fact_registry"])
    # Mechanisms without a prediction in a proposed information request remain
    # explicitly unresolved; the strategy layer may not invent a contrary effect.
    for request in strategy_packet.get("information_requests", []):
        if not isinstance(request, dict):
            continue
        for outcome in request.get("expected_outcomes", []):
            if not isinstance(outcome, dict):
                continue
            effects = outcome.get("mechanism_effects")
            if not isinstance(effects, list):
                continue
            effect_by_id = {item.get("mechanism_id"): item for item in effects if isinstance(item, dict)}
            extra_ids = set(effect_by_id) - set(mechanisms)
            if extra_ids:
                return {"status": "strategy_rejected", "errors": [
                    f"strategy request references mechanisms outside current Engine snapshot: {sorted(extra_ids)}"
                ]}
            for mid in mechanisms:
                if mid not in effect_by_id:
                    effects.append({"mechanism_id": mid, "interpretation": "unresolved"})
    if packet.get("selected_action_id") not in (None, ""):
        return {"status": "error", "errors": [
            "selection must occur after experience compilation; selected_action_id must be absent or null"
        ]}

    mechanism_set = set(mechanisms)
    prediction_ids = []
    prediction_mechanism = {}
    for i, item in enumerate(predictions):
        if not isinstance(item, dict) or not isinstance(item.get("prediction_id"), str) or not item["prediction_id"].strip():
            return {"status": "error", "errors": [f"mechanism_predictions[{i}] requires an Engine prediction_id"]}
        mechanism_id = item.get("mechanism_id")
        if not isinstance(mechanism_id, str) or mechanism_id not in mechanism_set:
            return {"status": "error", "errors": [f"mechanism_predictions[{i}] must bind to an Engine-owned mechanism_id"]}
        registration_id, revision_id = item.get("registration_id"), item.get("revision_id")
        identity = identity_by_mechanism.get(mechanism_id)
        if registration_id != identity["registration_id"] or revision_id != identity["revision_id"]:
            return {"status": "error", "errors": [f"mechanism_predictions[{i}] identity snapshot does not match current Engine state"]}
        falsifiability_fields = (
            "prediction_axis_id", "mechanism_preconditions", "physical_variable", "trigger_window", "work_state",
            "survival_prediction", "death_prediction",
        )
        missing_prediction_fields = [
            field for field in falsifiability_fields
            if not isinstance(item.get(field), str) or not item[field].strip()
        ]
        if missing_prediction_fields:
            return {"status": "error", "errors": [
                f"mechanism_predictions[{i}] lacks its own falsifiable axis and survival/death predictions: {missing_prediction_fields}"
            ]}
        observables = item.get("observables", [])
        if not isinstance(observables, list):
            return {"status": "error", "errors": [f"mechanism_predictions[{i}].observables must be a list"]}
        for observable_index, observable in enumerate(observables):
            if (not isinstance(observable, dict)
                    or observable.get("prediction_axis_id") != item["prediction_axis_id"]):
                return {"status": "error", "errors": [
                    f"mechanism_predictions[{i}].observables[{observable_index}] must bind to its Engine prediction_axis_id"
                ]}
        prediction_ids.append(item["prediction_id"])
        prediction_mechanism[item["prediction_id"]] = mechanism_id
    if len(prediction_ids) != len(set(prediction_ids)):
        return {"status": "error", "errors": ["Engine prediction_id values must be unique"]}
    mechanisms_without_predictions = sorted(mechanism_set - set(prediction_mechanism.values()))
    if mechanisms_without_predictions:
        return {"status": "coverage_error", "errors": [
            f"Engine mechanism table entries lack their own falsifiable prediction: {mechanisms_without_predictions}"
        ]}

    # A model-authored positive/negative mechanism interpretation must cite the
    # exact Engine prediction it is interpreting. This is referential integrity,
    # not a claim that the natural-language measurement/outcome is semantically
    # aligned; that still requires an independent physical-reasoning review.
    prediction_by_id = {item["prediction_id"]: item for item in predictions}
    for request_index, request in enumerate(strategy_packet.get("information_requests", [])):
        if not isinstance(request, dict):
            continue
        # Case-bound experience requests are separately bound to compiled
        # experience actions and audited by their application/provenance path.
        if request.get("experience_atom_id") is not None or request.get("strategy_operator_id") is not None:
            continue
        for outcome_index, outcome in enumerate(request.get("expected_outcomes", [])):
            if not isinstance(outcome, dict):
                continue
            effects = outcome.get("mechanism_effects", [])
            if not isinstance(effects, list):
                continue
            seen_effect_mechanisms = set()
            for effect_index, effect in enumerate(effects):
                if not isinstance(effect, dict):
                    continue
                mid = effect.get("mechanism_id")
                if mid in seen_effect_mechanisms:
                    return {"status": "strategy_rejected", "errors": [
                        f"strategy request {request.get('request_id')} outcome[{outcome_index}] duplicates mechanism effect {mid}"
                    ]}
                seen_effect_mechanisms.add(mid)
                interpretation = effect.get("interpretation")
                prediction_id = effect.get("prediction_id")
                if interpretation == "unresolved":
                    if prediction_id is not None:
                        cited = prediction_by_id.get(prediction_id)
                        if not cited or cited["mechanism_id"] != mid:
                            return {"status": "strategy_rejected", "errors": [
                                f"strategy request {request.get('request_id')} cites an invalid or foreign Engine prediction for {mid}"
                            ]}
                    continue
                cited = prediction_by_id.get(prediction_id)
                if not isinstance(prediction_id, str) or cited is None:
                    return {"status": "strategy_rejected", "errors": [
                        f"strategy request {request.get('request_id')} outcome[{outcome_index}] {interpretation} for {mid} requires an exact Engine prediction_id"
                    ]}
                if cited["mechanism_id"] != mid:
                    return {"status": "strategy_rejected", "errors": [
                        f"strategy request {request.get('request_id')} prediction {prediction_id} belongs to {cited['mechanism_id']}, not {mid}"
                    ]}
    synthesis = synthesize_engine_prediction_actions(mechanisms, predictions)
    if synthesis.get("status") != "synthesized":
        return {"status": "error", "errors": synthesis.get("errors", ["Engine action synthesis failed"])}
    observable_synthesis = synthesize_observable_actions(mechanisms, predictions)
    if observable_synthesis.get("status") != "synthesized":
        return {"status": "error", "errors": observable_synthesis.get("errors", ["observable synthesis failed"])}
    synthesized_actions = synthesis["actions"] + observable_synthesis["actions"]
    synthesized_action_ids = {item["action_id"] for item in synthesized_actions}
    observable_action_by_prediction_set = {
        frozenset(item.get("covered_prediction_ids", [])): item
        for item in observable_synthesis["actions"]
    }
    base_actions = base_actions + synthesized_actions

    seen_action_ids = set()
    for i, action in enumerate(base_actions):
        if not isinstance(action, dict):
            return {"status": "error", "errors": [f"actions[{i}] must be an object"]}
        action_id = action.get("action_id")
        if not isinstance(action_id, str) or not action_id.strip():
            return {"status": "error", "errors": [f"actions[{i}] requires action_id"]}
        if action_id in seen_action_ids:
            return {"status": "error", "errors": [f"duplicate action_id: {action_id}"]}
        seen_action_ids.add(action_id)
        if action.get("origin") not in ALLOWED_BASE_ORIGINS:
            return {"status": "error", "errors": [
                f"actions[{i}].origin must be one of {sorted(ALLOWED_BASE_ORIGINS)}"
            ]}
        if action.get("safety_status") not in ("pass", "blocked", "unknown"):
            return {"status": "error", "errors": [f"actions[{i}].safety_status is invalid"]}
        required_action_fields = (
            "purpose", "goal", "target_boundary", "state_window", "measure",
            "instrument_or_source", "feasibility", "cost", "blind_spots",
            "recovery", "decision_basis", "relevant_mechanism_ids",
            "covered_prediction_ids", "prediction_matrix",
        )
        if action_id not in synthesized_action_ids:
            required_action_fields = required_action_fields + ("trigger_window", "work_state", "prediction_alignment")
        missing_action_fields = [field for field in required_action_fields if field not in action]
        if missing_action_fields:
            return {"status": "error", "errors": [
                f"actions[{i}] missing comparable-action fields: {missing_action_fields}"
            ]}
        if action.get("atomic") is not True:
            return {"status": "error", "errors": [f"actions[{i}].atomic must be true"]}
        relevant = action.get("relevant_mechanism_ids")
        covered = action.get("covered_prediction_ids")
        matrix = action.get("prediction_matrix")
        if not isinstance(relevant, list) or not relevant or not set(relevant).issubset(set(mechanisms)):
            return {"status": "error", "errors": [f"actions[{i}].relevant_mechanism_ids must reference Engine mechanisms"]}
        if not isinstance(covered, list) or not covered or not set(covered).issubset(set(prediction_ids)):
            return {"status": "error", "errors": [f"actions[{i}].covered_prediction_ids must reference Engine predictions"]}
        mismatched = sorted(pid for pid in covered if prediction_mechanism[pid] not in set(relevant))
        if mismatched:
            return {"status": "error", "errors": [
                f"actions[{i}] covers predictions owned by mechanisms absent from relevant_mechanism_ids: {mismatched}"
            ]}
        if action_id not in synthesized_action_ids:
            # An action must expose the exact Engine prediction conditions it will
            # observe. These checks enforce structured correspondence, not semantic
            # understanding of arbitrary prose.
            alignment = action.get("prediction_alignment")
            if not isinstance(alignment, list):
                return {"status": "error", "errors": [f"actions[{i}].prediction_alignment must be a list"]}
            alignment_by_id = {}
            for alignment_index, item in enumerate(alignment):
                if not isinstance(item, dict):
                    return {"status": "error", "errors": [f"actions[{i}].prediction_alignment[{alignment_index}] must be an object"]}
                pid = item.get("prediction_id")
                if not isinstance(pid, str) or pid not in covered or pid in alignment_by_id:
                    return {"status": "error", "errors": [f"actions[{i}].prediction_alignment has an unknown, uncovered, or duplicate prediction_id"]}
                prediction = prediction_by_id[pid]
                expected = {
                    "physical_variable": prediction["physical_variable"],
                    "trigger_window": prediction["trigger_window"],
                    "work_state": prediction["work_state"],
                }
                for field, value in expected.items():
                    if item.get(field) != value:
                        return {"status": "error", "errors": [
                            f"actions[{i}].prediction_alignment for {pid} does not match Engine {field}"
                        ]}
                observable_id = item.get("observable_id")
                observables = prediction.get("observables", [])
                observable = next(
                    (obs for obs in observables if isinstance(obs, dict)
                     and obs.get("observable_id") == observable_id),
                    None,
                ) if isinstance(observables, list) else None
                if not isinstance(observable_id, str) or observable is None:
                    return {"status": "error", "errors": [
                        f"actions[{i}].prediction_alignment for {pid} must cite an observable owned by that Engine prediction"
                    ]}
                if observable.get("prediction_axis_id") != prediction["prediction_axis_id"]:
                    return {"status": "error", "errors": [
                        f"actions[{i}] observable {observable_id} is not bound to prediction axis for {pid}"
                    ]}
                for field in ("measurand", "target_boundary", "operating_window", "collection_mode"):
                    if not isinstance(observable.get(field), str) or not observable[field].strip():
                        return {"status": "error", "errors": [
                            f"actions[{i}] Engine observable {observable_id} lacks {field}"
                        ]}
                if observable["measurand"] != prediction["physical_variable"]:
                    return {"status": "error", "errors": [
                        f"actions[{i}] Engine observable {observable_id} measurand does not match prediction physical_variable"
                    ]}
                alignment_by_id[pid] = {**item, "_observable": observable}
            if set(alignment_by_id) != set(covered):
                return {"status": "error", "errors": [f"actions[{i}].prediction_alignment must cover every covered_prediction_id exactly once"]}
            aligned_observables = [item["_observable"] for item in alignment_by_id.values()]
            for action_field, observable_field in (
                ("measure", "measurand"), ("target_boundary", "target_boundary"),
                ("state_window", "operating_window"),
            ):
                values = {obs[observable_field] for obs in aligned_observables}
                if len(values) != 1 or action.get(action_field) not in values:
                    return {"status": "error", "errors": [
                        f"actions[{i}].{action_field} does not match the shared Engine observable {observable_field}"
                    ]}
            if action.get("trigger_window") not in {item["trigger_window"] for item in alignment_by_id.values()}:
                return {"status": "error", "errors": [f"actions[{i}].trigger_window does not match any aligned Engine trigger_window"]}
            if action.get("work_state") not in {item["work_state"] for item in alignment_by_id.values()}:
                return {"status": "error", "errors": [f"actions[{i}].work_state does not match any aligned Engine work_state"]}
        if not isinstance(matrix, list) or len(matrix) < 2:
            return {"status": "error", "errors": [f"actions[{i}].prediction_matrix must contain at least two result branches"]}
        for branch_index, branch in enumerate(matrix):
            if not isinstance(branch, dict):
                return {"status": "error", "errors": [f"actions[{i}].prediction_matrix[{branch_index}] must be an object"]}
            if action_id not in synthesized_action_ids:
                branch_effects = branch.get("mechanism_effects")
                if not isinstance(branch_effects, list):
                    return {"status": "error", "errors": [f"actions[{i}].prediction_matrix[{branch_index}].mechanism_effects must be a list"]}
                branch_effect_ids = set()
                for effect_index, effect in enumerate(branch_effects):
                    if not isinstance(effect, dict):
                        return {"status": "error", "errors": [f"actions[{i}].prediction_matrix[{branch_index}].mechanism_effects[{effect_index}] must be an object"]}
                    mid = effect.get("mechanism_id")
                    interpretation = effect.get("interpretation")
                    if mid not in relevant or mid in branch_effect_ids:
                        return {"status": "error", "errors": [f"actions[{i}].prediction_matrix[{branch_index}] has an unknown or duplicate mechanism effect"]}
                    branch_effect_ids.add(mid)
                    if interpretation not in ("supports", "conflicts", "unresolved"):
                        return {"status": "error", "errors": [f"actions[{i}].prediction_matrix[{branch_index}] has an invalid mechanism interpretation"]}
                    prediction_id = effect.get("prediction_id")
                    if interpretation != "unresolved" and not isinstance(prediction_id, str):
                        return {"status": "error", "errors": [f"actions[{i}].prediction_matrix[{branch_index}] {interpretation} for {mid} requires an Engine prediction_id"]}
                    if prediction_id is not None:
                        cited = prediction_by_id.get(prediction_id)
                        if (not cited or cited["mechanism_id"] != mid
                                or prediction_id not in covered):
                            return {"status": "error", "errors": [f"actions[{i}].prediction_matrix[{branch_index}] cites an invalid, foreign, or uncovered Engine prediction for {mid}"]}
                if branch_effect_ids != set(relevant):
                    return {"status": "error", "errors": [f"actions[{i}].prediction_matrix[{branch_index}] must interpret every relevant mechanism exactly once"]}
            if not isinstance(branch, dict) or not isinstance(branch.get("outcome"), str) or not branch["outcome"].strip() or not isinstance(branch.get("next_path"), str) or not branch["next_path"].strip():
                return {"status": "error", "errors": [f"actions[{i}].prediction_matrix[{branch_index}] requires outcome and next_path"]}
            effects = branch.get("mechanism_effects")
            effect_ids = {effect.get("mechanism_id") for effect in effects if isinstance(effect, dict)} if isinstance(effects, list) else set()
            if not set(relevant).issubset(effect_ids):
                return {"status": "error", "errors": [f"actions[{i}].prediction_matrix[{branch_index}] must interpret every relevant Engine mechanism"]}

        if action_id not in synthesized_action_ids and len(relevant) > 1:
            claimed_effects = [
                effect for branch in matrix for effect in branch.get("mechanism_effects", [])
                if isinstance(effect, dict) and effect.get("interpretation") in ("supports", "conflicts")
            ]
            if claimed_effects:
                observable_ids = {
                    item.get("observable_id") for item in alignment_by_id.values()
                }
                if len(observable_ids) != 1:
                    return {"status": "error", "errors": [
                        f"actions[{i}] cannot claim cross-mechanism discrimination across different Engine observable_id values"
                    ]}
                canonical = observable_action_by_prediction_set.get(frozenset(covered))
                if canonical is None:
                    return {"status": "error", "errors": [
                        f"actions[{i}] claims cross-mechanism effects without a non-overlapping Engine observable discriminator"
                    ]}
                def effect_profile(branch):
                    by_mid = {
                        item.get("mechanism_id"): item.get("interpretation")
                        for item in branch.get("mechanism_effects", []) if isinstance(item, dict)
                    }
                    return tuple(by_mid.get(mid, "unresolved") for mid in sorted(relevant))
                canonical_profiles = {}
                for canonical_branch in canonical.get("prediction_matrix", []):
                    profile = tuple(
                        {"consistent": "supports", "inconsistent": "conflicts"}.get(
                            item.get("interpretation"), item.get("interpretation")
                        )
                        for item in sorted(
                            canonical_branch.get("mechanism_effects", []),
                            key=lambda row: row.get("mechanism_id", ""),
                        )
                    )
                    canonical_profiles[canonical_branch.get("outcome")] = profile
                model_outcomes = {branch.get("outcome") for branch in matrix}
                if model_outcomes != set(canonical_profiles):
                    return {"status": "error", "errors": [
                        f"actions[{i}].prediction_matrix outcomes must exactly match Engine-derived observable outcomes"
                    ]}
                for branch in matrix:
                    if effect_profile(branch) != canonical_profiles.get(branch.get("outcome")):
                        return {"status": "error", "errors": [
                            f"actions[{i}].prediction_matrix effect profile is not supported by the Engine observable signature for outcome {branch.get('outcome')}"
                        ]}

    # Freeze the complete Engine prediction revision set before receipt matching.
    prediction_identity_refs = {
        item["prediction_id"]: {
            "prediction_id": item["prediction_id"],
            "mechanism_id": item["mechanism_id"],
            "registration_id": item["registration_id"],
            "revision_id": item["revision_id"],
        }
        for item in predictions
    }
    complete_prediction_refs = list(prediction_identity_refs.values())
    try:
        expected_prediction_digest = prediction_identity_digest(complete_prediction_refs)
    except ValueError as exc:
        return {"status": "error", "errors": [str(exc)]}

    # Bind the Engine receipt to the exact prediction revision set as well as
    # case/run/state/candidate snapshot. A state-only receipt is insufficient.
    receipts = packet.get("action_plan_receipts", [])
    if not isinstance(receipts, list):
        return {"status": "error", "errors": ["action_plan_receipts must be a list when present"]}
    matching_receipts = []
    for receipt_index, receipt in enumerate(receipts):
        if not isinstance(receipt, dict):
            return {"status": "error", "errors": [f"action_plan_receipts[{receipt_index}] must be an Engine-issued receipt object"]}
        receipt_id = receipt.get("action_plan_receipt_id")
        if not isinstance(receipt_id, str) or not receipt_id.strip():
            return {"status": "error", "errors": [f"action_plan_receipts[{receipt_index}].action_plan_receipt_id is required"]}
        if receipt.get("owner") != "Engine":
            return {"status": "error", "errors": [f"action_plan_receipts[{receipt_index}] must be Engine-owned"]}
        identity = (
            receipt.get("case_id") == packet.get("case_id")
            and receipt.get("run_id") == packet.get("run_id")
            and receipt.get("state_version") == packet.get("state_version")
            and receipt.get("state_sequence") == packet.get("state_sequence")
            and receipt.get("candidate_view_snapshot_id") == candidate_views["snapshot_id"]
        )
        if identity and receipt.get("prediction_identity_digest") != expected_prediction_digest:
            return {"status": "error", "errors": [
                "Engine action-plan receipt does not bind the exact current prediction identity revision set"
            ]}
        if identity:
            matching_receipts.append(receipt)
    if len(matching_receipts) > 1:
        return {"status": "error", "errors": ["multiple Engine action-plan receipts match this exact state; plan binding is ambiguous"]}
    assembled = copy.deepcopy(packet)
    if matching_receipts:
        assembled["action_plan_receipt_id"] = matching_receipts[0]["action_plan_receipt_id"]
    # Freeze the exact Engine state identity used to generate this action pool.
    assembled["engine_state_version"] = packet["state_version"]
    assembled["engine_state_sequence"] = packet["state_sequence"]
    assembled["candidate_views"] = candidate_views
    assembled["candidate_ids"] = [row["view_row_id"] for row in candidate_views["rows"]]
    assembled["engine_mechanism_identity_snapshots"] = [
        identity_by_mechanism[mid] for mid in mechanisms
    ]
    assembled["prediction_identity_digest"] = expected_prediction_digest
    generated = []
    atom_audit = []
    atom_operator_retrieval = []
    atom_operator_retrieval_audit = []
    static_catalog = packet.get("experience_atom_catalog")
    case_applications = packet.get("experience_atom_applications")
    experience_atoms = packet.get("experience_atoms", [])
    if static_catalog is not None or case_applications is not None:
        if experience_atoms:
            return {"status": "experience_atom_error", "errors": [
                "use either separated experience_atom_catalog/applications or legacy experience_atoms, not both"
            ]}
        atom_context = packet.get("experience_case_context")
        if (not isinstance(atom_context, dict)
                or atom_context.get("owner") != "Engine"
                or atom_context.get("snapshot_id") != candidate_views["snapshot_id"]):
            return {"status": "experience_atom_error", "errors": [
                "experience_case_context must reference the exact current Engine candidate snapshot"
            ]}
        if case_applications is None:
            candidate_result = prepare_experience_atom_candidates(static_catalog, atom_context)
            if candidate_result.get("status") == "error":
                return {"status": "experience_atom_error", "errors": candidate_result.get("errors", [])}
            return {
                "status": candidate_result["status"],
                "experience_atom_candidates": candidate_result,
                "candidate_snapshot_id": candidate_views["snapshot_id"],
                "action_generation": "none_stage_1_retrieval_only",
                "engine_authority_notice": "No action or Engine state change has been generated; Knife must build a separate case application from the retrieved operator and source atoms.",
            }
        atom_result = compile_static_atom_applications(
            static_catalog, case_applications, atom_context, mechanisms, prediction_ids
        )
        if atom_result.get("status") != "compiled":
            return {"status": "experience_atom_error", "errors": atom_result.get("errors", [])}
        generated.extend(atom_result.get("actions", []))
        atom_audit = atom_result.get("audit", [])
        atom_operator_retrieval = atom_result.get("operator_retrieval", {}).get("candidates", [])
        atom_operator_retrieval_audit = atom_result.get("operator_retrieval", {}).get("audit", [])
    elif experience_atoms:
        atom_context = packet.get("experience_case_context")
        if (not isinstance(atom_context, dict)
                or atom_context.get("owner") != "Engine"
                or atom_context.get("snapshot_id") != candidate_views["snapshot_id"]):
            return {"status": "experience_atom_error", "errors": [
                "experience_case_context must reference the exact current Engine candidate snapshot"
            ]}
        atom_result = compile_experience_atoms(
            experience_atoms, atom_context, mechanisms, prediction_ids
        )
        if atom_result.get("status") != "compiled":
            return {"status": "experience_atom_error", "errors": atom_result.get("errors", [])}
        generated.extend(atom_result.get("actions", []))
        atom_audit = atom_result.get("audit", [])
    for index, experience in enumerate(experiences):
        if not isinstance(experience, dict):
            return {"status": "error", "errors": [f"experiences[{index}] must be an object"]}
        if experience.get("trigger_match") != "match" or experience.get("mapping_status") != "pass":
            continue
        result = compile_experience_actions(experience, mechanisms, prediction_ids)
        if result.get("status") != "compiled":
            return {"status": "error", "errors": result.get("errors", [result.get("reason", "experience compilation failed")])}
        generated.extend(result["actions"])

    # Enforce atomized operator constraints on the compiled action itself, before
    # strategy evaluation can rank or expose it. The contract is copied from the
    # case-bound operator application, never accepted from a free-standing request.
    for action_index, action in enumerate(base_actions + generated):
        operator_id = action.get("strategy_operator_id")
        if operator_id is None:
            # Legacy experience atoms predate the K01-K19 operator catalog and are
            # not falsely assigned an operator. Only explicitly operator-bound
            # actions enter this atomized policy enforcement path.
            continue
        contract = action.get("action_policy_contract")
        policy_result = check_operator_action(
            operator_id, contract, packet.get("experience_case_context")
        )
        if not policy_result.get("operator_allowed"):
            return {"status": "action_policy_rejected", "errors": [
                f"action_pool[{action_index}] operator {operator_id} failed action policy: "
                f"{policy_result.get('violations', policy_result.get('errors', []))}"
            ]}
        action["action_policy_check"] = {
            "status": policy_result["status"],
            "operator_id": operator_id,
            "checked_before_strategy_ranking": True,
        }

    # Strategy evaluation must happen after case-bound experience retrieval/compilation.
    # Otherwise the kernel cannot validate that an experience request uses an operator
    # actually retrieved for this exact Engine snapshot.
    if static_catalog is not None:
        strategy_packet["experience_atom_operator_retrieval"] = copy.deepcopy(atom_operator_retrieval)
        strategy_packet["experience_atom_operator_retrieval_audit"] = copy.deepcopy(atom_operator_retrieval_audit)
        strategy_packet["engine_snapshot_id"] = candidate_views["snapshot_id"]
        strategy_packet["experience_atom_snapshot_id"] = candidate_views["snapshot_id"]

    generated_by_id = {item["action_id"]: item for item in generated}
    method_derived_requests = [
        request for request in strategy_packet.get("information_requests", [])
        if isinstance(request, dict) and (
            request.get("experience_atom_id") is not None
            or request.get("strategy_operator_id") is not None
            or bool(request.get("method_provenance"))
        )
    ]
    if method_derived_requests and strategy_packet.get("strategy_protocol_version") != "method_execution_v2":
        return {"status": "strategy_rejected", "errors": [
            "case-bound experience/method actions require strategy_protocol_version=method_execution_v2; legacy strategy packets cannot bypass the method execution and physical backtrace audit"
        ]}
    for request in strategy_packet.get("information_requests", []):
        if not isinstance(request, dict):
            continue
        provenance = request.get("method_provenance", [])
        is_method_derived = isinstance(provenance, list) and bool(provenance)
        if (request.get("experience_atom_id") is None
                and request.get("strategy_operator_id") is None
                and not is_method_derived):
            continue
        action = generated_by_id.get(request.get("action_id"))
        if not isinstance(action, dict):
            return {"status": "strategy_rejected", "errors": [
                f"experience strategy request action_id is not a compiled case-bound experience action: {request.get('action_id')!r}"
            ]}
        if (request.get("experience_atom_id") is not None
                and request.get("experience_atom_id") != action.get("experience_atom_id")):
            return {"status": "strategy_rejected", "errors": [
                f"experience strategy request atom does not match its compiled action: {request.get('action_id')}"
            ]}
        if (request.get("strategy_operator_id") is not None
                and request.get("strategy_operator_id") != action.get("strategy_operator_id")):
            return {"status": "strategy_rejected", "errors": [
                f"experience strategy request operator does not match its compiled action: {request.get('action_id')}"
            ]}
        if request.get("operator_application") is not None and request.get("operator_application") != action.get("operator_application"):
            return {"status": "strategy_rejected", "errors": [
                f"experience strategy request application does not match its compiled action: {request.get('action_id')}"
            ]}
        for source in provenance:
            if (not isinstance(source, dict)
                    or source.get("source_atom_id") != action.get("experience_atom_id")
                    or source.get("operator_id") != action.get("strategy_operator_id")):
                return {"status": "strategy_rejected", "errors": [
                    f"method provenance does not match compiled atom/operator action: {request.get('action_id')}"
                ]}

    if strategy_packet.get("strategy_protocol_version") == "method_execution_v2":
        strategy_packet["protocol_required_checks"] = build_protocol_required_check_catalog()
        strategy_packet["functional_element_roles"] = build_functional_element_role_catalog()

    strategy_result = evaluate_strategy(strategy_packet)
    if strategy_result.get("status") == "rejected":
        # Legacy non-experience packets may be assembled as an unselected pool,
        # but they cannot be ranked or selected. Method-derived packets were
        # rejected above unless they carry the audited v2 trace.
        if (strategy_packet.get("strategy_protocol_version") != "method_execution_v2"
                and not method_derived_requests):
            strategy_result = {
                "status": "blocked",
                "reason": "Legacy packet may be assembled for downstream comparison only; method execution and physical backtrace audits are mandatory before any Knife action selection.",
                "errors": strategy_result.get("errors", []),
                "selection_gate": {
                    "status": "blocked",
                    "method_execution_audited": False,
                    "physical_backtrace_audited": False,
                    "gate_version": "method_physical_selection_gate_v1",
                },
            }
        else:
            return {"status": "strategy_rejected", "errors": strategy_result.get("errors", [])}

    generated_ids = [item["action_id"] for item in generated]
    if len(generated_ids) != len(set(generated_ids)):
        return {"status": "error", "errors": ["generated experience action IDs are not unique"]}
    collisions = seen_action_ids.intersection(generated_ids)
    if collisions:
        return {"status": "error", "errors": [f"generated action ID collision: {sorted(collisions)}"]}

    assembled["actions"] = base_actions + generated
    assembled["experience_atom_audit"] = atom_audit
    assembled["experience_atom_operator_retrieval"] = atom_operator_retrieval
    assembled["engine_snapshot_id"] = candidate_views["snapshot_id"]
    assembled["experience_atom_snapshot_id"] = candidate_views["snapshot_id"] if atom_operator_retrieval else None
    if strategy_result.get("status") == "selected":
        pool_ids = {action.get("action_id") for action in assembled["actions"] if isinstance(action, dict)}
        unknown_action_ids = sorted(set(strategy_result.get("ranked_action_ids", [])) - pool_ids)
        if unknown_action_ids:
            return {"status": "strategy_rejected", "errors": [
                f"strategy information requests reference actions absent from the action pool: {unknown_action_ids}"
            ]}
    assembled["strategy_evaluation"] = strategy_result
    # Bind every planned action to immutable Engine identities at planning time.
    # This is a snapshot only; it does not mutate or settle Engine state.
    for action in assembled["actions"]:
        relevant_ids = action["relevant_mechanism_ids"]
        covered_ids = action["covered_prediction_ids"]
        action["mechanism_refs"] = [
            identity_by_mechanism[mid] for mid in relevant_ids
        ]
        action["prediction_refs"] = [
            prediction_identity_refs[pid] for pid in covered_ids
        ]
    covered = {
        prediction_id
        for action in assembled["actions"]
        for prediction_id in action.get("covered_prediction_ids", [])
        if isinstance(prediction_id, str)
    }
    uncovered = sorted(set(prediction_ids) - covered)
    if uncovered:
        return {"status": "coverage_error", "errors": [
            f"Engine predictions have no candidate action coverage: {uncovered}"
        ], "generated_action_ids": generated_ids}

    origins = {}
    for action in assembled["actions"]:
        origin = action["origin"]
        origins[origin] = origins.get(origin, 0) + 1

    return {
        "status": "assembled",
        "plan": assembled,
        "generated_action_ids": generated_ids,
        "engine_synthesized_action_ids": [item["action_id"] for item in synthesis["actions"]],
        "engine_synthesis_skipped": synthesis["skipped_non_discriminating"],
        "engine_observable_action_ids": [item["action_id"] for item in observable_synthesis["actions"]],
        "engine_observable_skipped": observable_synthesis["skipped_non_discriminating"],
        "action_count": len(assembled["actions"]),
        "action_origin_counts": origins,
        "selection_state": "BLOCKED_PENDING_METHOD_AND_PHYSICAL_AUDIT" if strategy_result.get("status") == "blocked" else "NOT_SELECTED",
        "identity_binding": "mechanism_id + registration_id + revision_id frozen on every action",
        "required_next_stage": [
            "target-site safety and authorization gate",
            "common candidate-set comparison across physical-model, existing-evidence, natural-comparator and experience actions",
            "dominance analysis and result-branch/divergence review",
            "counterfactual omitted-action challenge",
            "select at most one atomic first action, or report no safe discriminating action",
        ],
        "authority_notice": (
            "Experimental assembly only. Engine owns candidate identity/state and evidence settlement. "
            "This adapter does not rank, select, authorize, or declare a root cause."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Assemble an unselected Knife action pool.")
    parser.add_argument("input", help="Engine state packet JSON")
    parser.add_argument("-o", "--output", help="Output JSON; defaults to stdout")
    args = parser.parse_args()
    try:
        packet = json.loads(Path(args.input).read_text(encoding="utf-8"))
        result = assemble_action_pool(packet)
    except Exception as exc:
        result = {"status": "error", "errors": [f"could not process input: {exc}"]}
    rendered = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output:
        Path(args.output).write_text(rendered + "\\n", encoding="utf-8")
    else:
        print(rendered)
    return 0 if result.get("status") == "assembled" else 1


if __name__ == "__main__":
    raise SystemExit(main())
