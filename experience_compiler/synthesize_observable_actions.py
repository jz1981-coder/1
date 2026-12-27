"""Compile minimal Engine observable predictions into candidate measurements.

Engine owns physical predictions; Knife derives a measurement proposal from shared
observable metadata. No instrument, test point, safety approval, or evidence verdict
is invented. Numeric ranges are widened by stated uncertainty before discrimination.
"""
from __future__ import annotations

import copy
import math
import re
from typing import Any


IDENTITY_FIELDS = (
    "measurand", "unit", "target_boundary", "operating_window",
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
            if obs.get("prediction_axis_id") != prediction.get("prediction_axis_id"):
                return _err(f"prediction {pid} observable must bind to its own prediction_axis_id")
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
            patterns = obs.get("expected_patterns")
            supplied_modes = sum(value is not None for value in (signature, categorical, patterns))
            if supplied_modes != 1:
                return _err(f"prediction {pid} must provide exactly one of expected_range, expected_signatures or expected_patterns")
            if patterns is not None:
                channels = obs.get("channels")
                if not isinstance(channels, list) or not channels:
                    return _err(f"prediction {pid} expected_patterns requires non-empty channels")
                channel_ids = []
                for channel_index, channel in enumerate(channels):
                    if not isinstance(channel, dict):
                        return _err(f"prediction {pid} channels[{channel_index}] must be an object")
                    for field in ("channel_id", "measurand", "unit", "source"):
                        if not isinstance(channel.get(field), str) or not channel[field].strip():
                            return _err(f"prediction {pid} channels[{channel_index}] requires {field}")
                    channel_ids.append(channel["channel_id"])
                if len(channel_ids) != len(set(channel_ids)):
                    return _err(f"prediction {pid} channel_id values must be unique")
                if (not isinstance(patterns, list) or not patterns):
                    return _err(f"prediction {pid} expected_patterns must be a non-empty list")
                seen_patterns = set()
                for pattern_index, pattern in enumerate(patterns):
                    values = pattern.get("channel_signatures") if isinstance(pattern, dict) else None
                    if (not isinstance(values, dict) or set(values) != set(channel_ids)
                            or any(not isinstance(value, str) or not value.strip() for value in values.values())):
                        return _err(f"prediction {pid} expected_patterns[{pattern_index}] must define every channel with non-empty categorical values")
                    interpretation = pattern.get("interpretation", "consistent")
                    if interpretation not in ("consistent", "inconsistent", "unresolved"):
                        return _err(f"prediction {pid} expected_patterns[{pattern_index}].interpretation is invalid")
                    signature_key = tuple(sorted(values.items()))
                    if signature_key in seen_patterns:
                        return _err(f"prediction {pid} expected_patterns contains duplicate channel patterns")
                    seen_patterns.add(signature_key)
            elif categorical is not None:
                if (not isinstance(categorical, list) or not categorical
                        or any(not isinstance(value, str) or not value.strip() for value in categorical)
                        or len(categorical) != len(set(categorical))):
                    return _err(f"prediction {pid} expected_signatures must be a unique non-empty list of categorical outcomes")
                dimension = obs.get("outcome_dimension")
                partition_basis = obs.get("outcome_partition_basis")
                if not isinstance(partition_basis, str) or not partition_basis.strip():
                    return _err(f"prediction {pid} categorical observable requires an explicit outcome_partition_basis")
                if not isinstance(dimension, str) or not dimension.strip():
                    return _err(f"prediction {pid} categorical observable requires a non-empty outcome_dimension")
                outcome_space = obs.get("outcome_space")
                if (not isinstance(outcome_space, list) or len(outcome_space) < 2
                        or any(not isinstance(value, str) or not value.strip() for value in outcome_space)
                        or len(outcome_space) != len(set(outcome_space))):
                    return _err(f"prediction {pid} categorical observable requires a unique outcome_space with at least two mutually exclusive outcomes")
                if not set(categorical).issubset(set(outcome_space)):
                    return _err(f"prediction {pid} expected_signatures must be members of outcome_space")
                explicit_effects = obs.get("signature_effects")
                if (not isinstance(explicit_effects, dict)
                        or set(explicit_effects) != set(outcome_space)
                        or any(value not in ("consistent", "inconsistent", "unresolved")
                               for value in explicit_effects.values())):
                    return _err(f"prediction {pid} signature_effects must explicitly classify every outcome_space member")
                if set(categorical) != {
                    outcome for outcome, effect in explicit_effects.items() if effect == "consistent"
                }:
                    return _err(f"prediction {pid} expected_signatures must equal the outcomes marked consistent in signature_effects")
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
            if "expected_signatures" in first and (obs.get("outcome_dimension") != first.get("outcome_dimension")
                    or obs.get("outcome_space") != first.get("outcome_space")
                    or obs.get("outcome_partition_basis") != first.get("outcome_partition_basis")):
                conflicts.append("outcome_dimension/outcome_space/partition_basis")
            if conflicts:
                return _err(f"observable {key} has incompatible measurement context: {conflicts}")

        prediction_mode = (
            "expected_patterns" if "expected_patterns" in first
            else "expected_signatures" if "expected_signatures" in first
            else "expected_range"
        )
        if any(prediction_mode not in obs for _, obs in entries):
            return _err(f"observable {key} mixes numeric, categorical and synchronized-pattern prediction modes")
        pattern_mode = prediction_mode == "expected_patterns"
        if pattern_mode:
            for _, obs in entries[1:]:
                if obs.get("channels") != first.get("channels"):
                    return _err(f"observable {key} has incompatible synchronized channel definitions")
            pattern_maps = []
            for prediction, obs in entries:
                effects = {
                    tuple(sorted(pattern["channel_signatures"].items())):
                    pattern.get("interpretation", "consistent")
                    for pattern in obs["expected_patterns"]
                }
                pattern_maps.append((prediction, obs, effects))
            all_patterns = sorted(set().union(*(set(effects) for _, _, effects in pattern_maps)))
            effect_profiles = {
                tuple((pattern, effects.get(pattern, "unresolved")) for pattern in all_patterns)
                for _, _, effects in pattern_maps
            }
            if len(effect_profiles) == 1:
                skipped.append({"observable_id": key, "reason": "synchronized channel effect profiles are identical across mechanisms"})
                continue
            safe_key = re.sub(r"[^A-Za-z0-9_-]+", "-", key).strip("-")
            if not safe_key:
                return _err(f"observable_id {key} cannot form a stable action ID")
            action_id = f"OBS-{safe_key}"
            if action_id in generated_ids:
                return _err("observable IDs collide after action ID normalization")
            generated_ids.add(action_id)
            def render_pattern(values):
                return "; ".join(f"{channel}={value}" for channel, value in values)
            branches = []
            for pattern in all_patterns:
                branches.append({
                    "outcome": render_pattern(pattern),
                    "next_path": "Return the synchronized raw channel values, timestamps and operating context to Engine",
                    "mechanism_effects": [
                        {"mechanism_id": p["mechanism_id"],
                         "interpretation": effects.get(pattern, "unresolved")}
                        for p, _, effects in pattern_maps
                    ],
                })
            branches.append({
                "outcome": "unlisted_synchronized_channel_pattern",
                "outcome_type": "model_miss",
                "next_path": "Preserve all raw channel values and timing; Engine reviews model coverage",
                "mechanism_effects": [
                    {"mechanism_id": p["mechanism_id"], "interpretation": "unresolved"}
                    for p, _, _ in pattern_maps
                ],
            })
            pids = sorted(p["prediction_id"] for p, _, _ in pattern_maps)
            channel_measures = "; ".join(
                f"{channel['channel_id']}: {channel['measurand']} [{channel['unit']}]"
                for channel in first["channels"]
            )
            channel_sources = "; ".join(channel["source"] for channel in first["channels"])
            actions.append({
                "action_id": action_id,
                "origin": "engine_observable",
                "safety_status": "unknown",
                "purpose": f"Discriminate Engine mechanisms using synchronized channel pattern {key}",
                "goal": (
                    f"Reconstruct synchronized channel pattern for {first['measurand']} from existing records; no machine run or fault reproduction"
                    if first["collection_mode"] == "retrospective_records"
                    else f"Capture synchronized channel pattern for {first['measurand']} in the Engine-predicted window"
                ),
                "target_boundary": first["target_boundary"],
                "state_window": first["operating_window"],
                "measure": "Time-synchronized channel capture: " + channel_measures,
                "instrument_or_source": "; ".join(first["measurement_sources"] + [channel_sources]),
                "measurement_method": (
                    "Retrospective review of existing synchronized records and structured operator account; no machine operation or fault reproduction"
                    if first["collection_mode"] == "retrospective_records"
                    else "Knife-derived proposal: capture only through site-approved, time-synchronized sources; exact access and method require site review"
                ),
                "feasibility": "Unverified; site review required",
                "cost": "Unknown; site review required",
                "blind_spots": "; ".join(sorted({obs["blind_spots"] for _, obs in entries})),
                "recovery": "No control output or interlock is to be changed; site review must define safe restoration before execution",
                "decision_basis": "Explicit Engine synchronized-channel effect profiles for the same boundary and operating window; omitted patterns remain unresolved",
                "atomic": True,
                "relevant_mechanism_ids": sorted(mids),
                "covered_prediction_ids": pids,
                "prediction_matrix": branches,
                "observable_synthesis_provenance": {
                    "owner": "Knife",
                    "engine_observable_id": key,
                    "source_prediction_ids": pids,
                    "channels": copy.deepcopy(first["channels"]),
                    "pattern_effects": [
                        {"mechanism_id": p["mechanism_id"],
                         "patterns": [
                             {"channel_signatures": dict(pattern), "interpretation": effect}
                             for pattern, effect in sorted(effects.items())
                         ]}
                        for p, _, effects in pattern_maps
                    ],
                    "note": "Listed patterns default to consistent; omitted patterns default to unresolved. Only explicit Engine effects may mark a pattern inconsistent."
                },
            })
            continue
            all_patterns = sorted(set().union(*(values for _, _, values in pattern_sets)))
            safe_key = re.sub(r"[^A-Za-z0-9_-]+", "-", key).strip("-")
            if not safe_key:
                return _err(f"observable_id {key} cannot form a stable action ID")
            action_id = f"OBS-{safe_key}"
            if action_id in generated_ids:
                return _err("observable IDs collide after action ID normalization")
            generated_ids.add(action_id)
            def render_pattern(values):
                return "; ".join(f"{channel}={value}" for channel, value in values)
            branches = []
            for pattern in all_patterns:
                branches.append({
                    "outcome": render_pattern(pattern),
                    "next_path": "Return the synchronized raw channel values, timestamps and operating context to Engine",
                    "mechanism_effects": [
                        {"mechanism_id": p["mechanism_id"],
                         "interpretation": "consistent" if pattern in values else "inconsistent"}
                        for p, _, values in pattern_sets
                    ],
                })
            branches.append({
                "outcome": "unlisted_synchronized_channel_pattern",
                "outcome_type": "model_miss",
                "next_path": "Preserve all raw channel values and timing; Engine reviews model coverage",
                "mechanism_effects": [
                    {"mechanism_id": p["mechanism_id"], "interpretation": "unresolved"}
                    for p, _, _ in pattern_sets
                ],
            })
            pids = sorted(p["prediction_id"] for p, _, _ in pattern_sets)
            channel_measures = "; ".join(
                f"{channel['channel_id']}: {channel['measurand']} [{channel['unit']}]"
                for channel in first["channels"]
            )
            channel_sources = "; ".join(channel["source"] for channel in first["channels"])
            actions.append({
                "action_id": action_id,
                "origin": "engine_observable",
                "safety_status": "unknown",
                "purpose": f"Discriminate Engine mechanisms using synchronized channel pattern {key}",
                "goal": (
                    f"Reconstruct synchronized channel pattern for {first['measurand']} from existing records; no machine run or fault reproduction"
                    if first["collection_mode"] == "retrospective_records"
                    else f"Capture synchronized channel pattern for {first['measurand']} in the Engine-predicted window"
                ),
                "target_boundary": first["target_boundary"],
                "state_window": first["operating_window"],
                "measure": "Time-synchronized channel capture: " + channel_measures,
                "instrument_or_source": "; ".join(first["measurement_sources"] + [channel_sources]),
                "measurement_method": (
                    "Retrospective review of existing synchronized records and structured operator account; no machine operation or fault reproduction"
                    if first["collection_mode"] == "retrospective_records"
                    else "Knife-derived proposal: capture only through site-approved, time-synchronized sources; exact access and method require site review"
                ),
                "feasibility": "Unverified; site review required",
                "cost": "Unknown; site review required",
                "blind_spots": "; ".join(sorted({obs["blind_spots"] for _, obs in entries})),
                "recovery": "No control output or interlock is to be changed; site review must define safe restoration before execution",
                "decision_basis": "Engine synchronized channel-pattern sets differ for the same event boundary, prediction axis and operating window",
                "atomic": True,
                "relevant_mechanism_ids": sorted(mids),
                "covered_prediction_ids": pids,
                "prediction_matrix": branches,
                "observable_synthesis_provenance": {
                    "owner": "Knife",
                    "engine_observable_id": key,
                    "source_prediction_ids": pids,
                    "channels": copy.deepcopy(first["channels"]),
                    "pattern_sets": [
                        {"mechanism_id": p["mechanism_id"],
                         "expected_patterns": [dict(values) for values in sorted(patterns)]}
                        for p, _, patterns in pattern_sets
                    ],
                    "note": "Knife compiles Engine-owned synchronized channel predictions into one atomic capture proposal; no field safety or authorization is asserted."
                },
            })
            continue

        categorical_mode = prediction_mode == "expected_signatures"
        if categorical_mode:
            outcome_space = list(first["outcome_space"])
            if any(set(obs["signature_effects"]) != set(outcome_space) for _, obs in entries):
                return _err(f"observable {key} does not classify the complete shared outcome_space")
            effect_profiles = {
                tuple((outcome, obs["signature_effects"][outcome]) for outcome in outcome_space)
                for _, obs in entries
            }
            if len(effect_profiles) == 1:
                skipped.append({"observable_id": key, "reason": "categorical effect profiles are identical across mechanisms"})
                continue
            safe_key = re.sub(r"[^A-Za-z0-9_-]+", "-", key).strip("-")
            if not safe_key:
                return _err(f"observable_id {key} cannot form a stable action ID")
            action_id = f"OBS-{safe_key}"
            if action_id in generated_ids:
                return _err("observable IDs collide after action ID normalization")
            generated_ids.add(action_id)
            branches = []
            for outcome in outcome_space:
                branches.append({
                    "outcome": outcome,
                    "next_path": "Return the exact categorical observation, source, time and operating window to Engine",
                    "mechanism_effects": [
                        {"mechanism_id": p["mechanism_id"],
                         "interpretation": obs["signature_effects"][outcome]}
                        for p, obs in entries
                    ],
                })
            branches.append({
                "outcome": "outcome_outside_declared_space_or_unobservable",
                "outcome_type": "model_miss",
                "next_path": "Preserve raw observation and context; Engine reviews outcome-space completeness",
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
                "purpose": f"Compare Engine mechanisms using categorical observable {first['measurand']}",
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
                "decision_basis": "Engine-declared exclusive outcome partition with explicit per-mechanism effect for every outcome; partition rationale requires review",
                "atomic": True,
                "relevant_mechanism_ids": sorted(mids),
                "covered_prediction_ids": pids,
                "prediction_matrix": branches,
                "observable_synthesis_provenance": {
                    "owner": "Knife",
                    "engine_observable_id": key,
                    "source_prediction_ids": pids,
                    "outcome_dimension": first["outcome_dimension"],
                    "outcome_partition_basis": first["outcome_partition_basis"],
                    "outcome_space": outcome_space,
                    "signature_effects": [
                        {"mechanism_id": p["mechanism_id"], "effects": dict(obs["signature_effects"])}
                        for p, obs in entries
                    ],
                    "note": "Engine declares the exclusive outcome partition and its rationale; the compiler checks structural consistency but cannot independently prove physical exclusivity or exhaustiveness. Review the partition basis. Missing/unobservable values remain a model miss."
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
