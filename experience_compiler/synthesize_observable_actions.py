"""Compile minimal Engine observable predictions into candidate measurements.

Engine owns physical predictions; Knife derives a measurement proposal from shared
observable metadata. No instrument, test point, safety approval, or evidence verdict
is invented. Numeric ranges are widened by stated uncertainty before discrimination.
"""
from __future__ import annotations

import math
import re
from typing import Any


IDENTITY_FIELDS = (
    "prediction_axis_id", "measurand", "unit", "target_boundary", "operating_window",
    "collection_mode", "safe_constraints",
)


def _err(message: str) -> dict[str, Any]:
    return {"status": "error", "errors": [message]}


def synthesize_observable_actions(
    mechanisms: list[str], predictions: list[dict[str, Any]]
) -> dict[str, Any]:
    if (not isinstance(mechanisms, list) or not mechanisms
            or any(not isinstance(mid, str) or not mid.strip() for mid in mechanisms)
            or len(mechanisms) != len(set(mechanisms))):
        return _err("mechanisms must be a non-empty unique list of Engine-owned string IDs")
    if not isinstance(predictions, list):
        return _err("predictions must be a list")
    allowed = set(mechanisms)
    seen_prediction_ids: set[str] = set()
    groups: dict[str, list[tuple[dict[str, Any], dict[str, Any]]]] = {}
    for index, prediction in enumerate(predictions):
        if not isinstance(prediction, dict):
            return _err(f"predictions[{index}] must be an object")
        pid, mid = prediction.get("prediction_id"), prediction.get("mechanism_id")
        if not isinstance(pid, str) or not pid.strip() or not isinstance(mid, str) or mid not in allowed:
            return _err(f"predictions[{index}] requires a valid prediction_id and Engine mechanism_id")
        if pid in seen_prediction_ids:
            return _err(f"duplicate Engine prediction_id: {pid}")
        seen_prediction_ids.add(pid)
        observables = prediction.get("observables", [])
        if not isinstance(observables, list):
            return _err(f"prediction {pid}.observables must be a list")
        for oi, obs in enumerate(observables):
            if not isinstance(obs, dict):
                return _err(f"prediction {pid}.observables[{oi}] must be an object")
            key = obs.get("observable_id")
            if not isinstance(key, str) or not key.strip():
                return _err(f"prediction {pid} observable_id is required")
            for field in IDENTITY_FIELDS:
                value = obs.get(field)
                if not isinstance(value, str) or not value.strip():
                    return _err(f"prediction {pid} observable {field} must be non-empty text")
            if obs.get("collection_mode") not in ("retrospective_records", "passive_observation", "instrumented_measurement"):
                return _err(f"prediction {pid} collection_mode must be retrospective_records, passive_observation or instrumented_measurement")
            sources = obs.get("measurement_sources")
            if not isinstance(sources, list) or not sources or any(not isinstance(s, str) or not s.strip() for s in sources):
                return _err(f"prediction {pid} measurement_sources must be a non-empty list of approved source descriptions")
            signature = obs.get("expected_range")
            categorical = obs.get("expected_signatures")
            if signature is not None and categorical is not None:
                return _err(f"prediction {pid} must use either expected_range or expected_signatures, not both")
            if categorical is not None:
                if (not isinstance(categorical, list) or not categorical
                        or any(not isinstance(value, str) or not value.strip() for value in categorical)
                        or len(categorical) != len(set(categorical))):
                    return _err(f"prediction {pid} expected_signatures must be a unique non-empty list of categorical outcomes")
            else:
                if (not isinstance(signature, dict)
                        or not isinstance(signature.get("lower"), (int, float))
                        or isinstance(signature.get("lower"), bool)
                        or not isinstance(signature.get("upper"), (int, float))
                        or isinstance(signature.get("upper"), bool)
                        or not math.isfinite(signature["lower"])
                        or not math.isfinite(signature["upper"])
                        or signature["lower"] > signature["upper"]):
                    return _err(f"prediction {pid} expected_range requires numeric lower <= upper")
                uncertainty = obs.get("uncertainty")
                if (not isinstance(uncertainty, (int, float)) or isinstance(uncertainty, bool)
                        or not math.isfinite(uncertainty) or uncertainty < 0):
                    return _err(f"prediction {pid} uncertainty must be a non-negative numeric value")
            blind = obs.get("blind_spots")
            if not isinstance(blind, str) or not blind.strip():
                return _err(f"prediction {pid} blind_spots must be described")
            groups.setdefault(key, []).append((prediction, obs))

    actions, skipped = [], []
    generated_ids: set[str] = set()
    for key, entries in groups.items():
        mids = [p["mechanism_id"] for p, _ in entries]
        if len(set(mids)) < 2:
            skipped.append({"observable_id": key, "reason": "not shared across at least two Engine mechanisms"})
            continue
        if len(mids) != len(set(mids)):
            return _err(f"observable {key} has multiple predictions from one mechanism")
        first = entries[0][1]
        for _, obs in entries[1:]:
            conflicts = [field for field in IDENTITY_FIELDS if obs[field] != first[field]]
            if obs["measurement_sources"] != first["measurement_sources"]:
                conflicts.append("measurement_sources")
            if conflicts:
                return _err(f"observable {key} has incompatible measurement context: {conflicts}")

        categorical_mode = "expected_signatures" in first
        if any(("expected_signatures" in obs) != categorical_mode for _, obs in entries):
            return _err(f"observable {key} mixes numeric and categorical prediction signatures")
        if categorical_mode:
            signature_sets = [
                (prediction, obs, set(obs["expected_signatures"]))
                for prediction, obs in entries
            ]
            unique_sets = {tuple(sorted(values)) for _, _, values in signature_sets}
            if len(unique_sets) == 1:
                skipped.append({"observable_id": key, "reason": "categorical signatures are identical across mechanisms"})
                continue
            all_signatures = sorted(set().union(*(values for _, _, values in signature_sets)))
            safe_key = re.sub(r"[^A-Za-z0-9_-]+", "-", key).strip("-")
            if not safe_key:
                return _err(f"observable_id {key} cannot form a stable action ID")
            action_id = f"OBS-{safe_key}"
            if action_id in generated_ids:
                return _err("observable IDs collide after action ID normalization")
            generated_ids.add(action_id)
            branches = []
            for signature in all_signatures:
                branches.append({
                    "outcome": signature,
                    "next_path": "Return the exact categorical observation, source, time and operating window to Engine",
                    "mechanism_effects": [
                        {"mechanism_id": p["mechanism_id"],
                         "interpretation": "consistent" if signature in values else "inconsistent"}
                        for p, _, values in signature_sets
                    ],
                })
            branches.append({
                "outcome": "unlisted_or_unobservable_signature",
                "outcome_type": "model_miss",
                "next_path": "Preserve raw observation and context; Engine reviews model coverage",
                "mechanism_effects": [
                    {"mechanism_id": p["mechanism_id"], "interpretation": "unresolved"}
                    for p, _, _ in signature_sets
                ],
            })
            pids = sorted(p["prediction_id"] for p, _, _ in signature_sets)
            actions.append({
                "action_id": action_id,
                "origin": "engine_observable",
                "safety_status": "unknown",
                "purpose": f"Discriminate Engine mechanisms using categorical observable {first['measurand']}",
                "goal": (
                    f"Reconstruct {first['measurand']} from existing records and operator account; no machine run or fault reproduction"
                    if first["collection_mode"] == "retrospective_records"
                    else f"Observe {first['measurand']} in the Engine-predicted operating window"
                ),
                "target_boundary": first["target_boundary"],
                "state_window": first["operating_window"],
                "measure": f"{first['measurand']} [{first['unit']}]",
                "instrument_or_source": "; ".join(first["measurement_sources"]),
                "measurement_method": (
                    "Retrospective review of existing records and structured operator account; no machine operation or fault reproduction"
                    if first["collection_mode"] == "retrospective_records"
                    else "Knife-derived proposal: use only a site-approved observation or measurement method; exact method and access point require site review"
                ),
                "feasibility": "Unverified; site review required",
                "cost": "Unknown; site review required",
                "blind_spots": "; ".join(sorted({obs["blind_spots"] for _, obs in entries})),
                "recovery": "No circuit/process change is implied; site review must define restoration before execution",
                "decision_basis": "Engine categorical prediction sets differ for the same measurand, boundary, prediction axis and operating window",
                "atomic": True,
                "relevant_mechanism_ids": sorted(mids),
                "covered_prediction_ids": pids,
                "prediction_matrix": branches,
                "observable_synthesis_provenance": {
                    "owner": "Knife",
                    "engine_observable_id": key,
                    "source_prediction_ids": pids,
                    "signature_sets": [
                        {"mechanism_id": p["mechanism_id"], "expected_signatures": sorted(values)}
                        for p, _, values in signature_sets
                    ],
                    "note": "Categorical outcomes are Engine-owned prediction sets; no safety, measurement suitability, or evidence verdict is asserted."
                },
            })
            continue

        expanded = []
        for prediction, obs in entries:
            lo = float(obs["expected_range"]["lower"]) - float(obs["uncertainty"])
            hi = float(obs["expected_range"]["upper"]) + float(obs["uncertainty"])
            expanded.append((prediction, obs, lo, hi))
        # If uncertainty-expanded ranges touch or overlap, the measurement cannot
        # reliably separate those mechanisms; do not generate a false discriminator.
        for i, left in enumerate(expanded):
            for right in expanded[i + 1:]:
                if max(left[2], right[2]) <= min(left[3], right[3]):
                    skipped.append({"observable_id": key, "reason": "uncertainty-expanded mechanism signatures overlap"})
                    break
            else:
                continue
            break
        else:
            safe_key = re.sub(r"[^A-Za-z0-9_-]+", "-", key).strip("-")
            if not safe_key:
                return _err(f"observable_id {key} cannot form a stable action ID")
            action_id = f"OBS-{safe_key}"
            if action_id in generated_ids:
                return _err("observable IDs collide after action ID normalization")
            generated_ids.add(action_id)
            branches = []
            for prediction, obs, lo, hi in expanded:
                branches.append({
                    "outcome": f"reading_in_{prediction['mechanism_id']}_expected_range",
                    "next_path": "Return raw value, unit, time and operating window to Engine for interpretation",
                    "mechanism_effects": [
                        {"mechanism_id": p["mechanism_id"],
                         "interpretation": "consistent" if p["mechanism_id"] == prediction["mechanism_id"] else "inconsistent"}
                        for p, _ in entries
                    ],
                })
            branches.append({
                "outcome": "reading_outside_all_predicted_ranges",
                "outcome_type": "model_miss",
                "next_path": "Preserve raw reading and operating context; Engine reviews model coverage",
                "mechanism_effects": [
                    {"mechanism_id": p["mechanism_id"], "interpretation": "unresolved"}
                    for p, _ in entries
                ],
            })
            pids = sorted(p["prediction_id"] for p, _ in entries)
            actions.append({
                "action_id": action_id,
                "origin": "engine_observable",
                "safety_status": "unknown",
                "purpose": f"Discriminate Engine mechanisms using shared observable {first['measurand']}",
                "goal": f"Measure {first['measurand']} ({first['unit']}) in the Engine-predicted operating window",
                "target_boundary": first["target_boundary"],
                "state_window": first["operating_window"],
                "measure": f"{first['measurand']} [{first['unit']}]",
                "instrument_or_source": "; ".join(first["measurement_sources"]),
                "measurement_method": "Knife-derived proposal: use only a site-approved, appropriately rated method/source; exact method and access point require site review",
                "feasibility": "Unverified; site review required",
                "cost": "Unknown; site review required",
                "blind_spots": "; ".join(sorted({obs["blind_spots"] for _, obs in entries})),
                "recovery": "No circuit/process change is implied; site review must define restoration before execution",
                "decision_basis": "Disjoint uncertainty-expanded Engine prediction ranges for the same measurand, boundary and operating window",
                "atomic": True,
                "relevant_mechanism_ids": sorted(mids),
                "covered_prediction_ids": pids,
                "prediction_matrix": branches,
                "observable_synthesis_provenance": {
                    "owner": "Knife",
                    "engine_observable_id": key,
                    "source_prediction_ids": pids,
                    "range_basis": [
                        {"mechanism_id": p["mechanism_id"], "lower": lo, "upper": hi}
                        for p, _, lo, hi in expanded
                    ],
                    "note": "Derived from Engine observables; no instrument suitability, safety, or evidence verdict is asserted."
                },
            })
    return {"status": "synthesized", "actions": actions, "action_count": len(actions),
            "skipped_non_discriminating": skipped,
            "authority_notice": "Proposals only; exact test point, instrument suitability, safety, feasibility and authorization require site review."}
