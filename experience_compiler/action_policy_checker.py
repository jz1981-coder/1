"""Structural action-policy checks for atomized K01-K19 Knife operators.

The checker validates declared action intent, not physical truth. It is deliberately
fail-closed: an operator action must carry a complete structured action_contract.
"""
from __future__ import annotations

from typing import Any

SUPPORTED = {f"K{i:02d}" for i in range(1, 20)}


def _is_text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _reject(code: str, message: str) -> dict[str, Any]:
    return {"status": "rejected", "operator_allowed": False,
            "violations": [{"code": code, "message": message}]}


def _engine_observed_ids(engine_context: dict[str, Any] | None) -> set[str]:
    if not isinstance(engine_context, dict):
        return set()
    registry = engine_context.get("engine_fact_registry", [])
    if not isinstance(registry, list):
        return set()
    return {
        row.get("fact_id") for row in registry
        if isinstance(row, dict) and isinstance(row.get("fact_id"), str)
        and row.get("epistemic_status") == "observed"
    }


def _has_engine_fact_basis(value: Any, engine_context: dict[str, Any] | None) -> bool:
    if not isinstance(value, dict):
        return False
    fact_ids = value.get("fact_ids")
    observed = _engine_observed_ids(engine_context)
    return isinstance(fact_ids, list) and bool(fact_ids) and all(
        isinstance(fid, str) and fid in observed for fid in fact_ids
    )


def check_operator_action(operator_id: str, contract: dict[str, Any], engine_context: dict[str, Any] | None = None) -> dict[str, Any]:
    """Check an operator-bound action contract; absent/unknown fields fail closed."""
    if operator_id not in SUPPORTED:
        return _reject("unsupported_operator", "No atomized action policy exists for this operator.")
    if not isinstance(contract, dict):
        return _reject("missing_action_contract", "A structured action_contract is required.")
    common = ("action_kind", "requested_operations", "question_count",
              "evidence_claims", "safety", "window", "existing_records")
    missing = [key for key in common if key not in contract]
    if missing:
        return _reject("incomplete_contract", f"Missing required action_contract fields: {missing}")
    if not isinstance(contract["requested_operations"], list):
        return _reject("invalid_operations", "requested_operations must be a list.")
    if not isinstance(contract["evidence_claims"], list):
        return _reject("invalid_evidence_claims", "evidence_claims must be a list.")
    if not isinstance(contract["safety"], dict) or not isinstance(contract["window"], dict):
        return _reject("invalid_safety_or_window", "safety and window must be objects.")
    if not isinstance(contract["existing_records"], dict):
        return _reject("invalid_existing_records", "existing_records must be an object.")

    violations = []
    def add(code: str, message: str) -> None:
        violations.append({"code": code, "message": message})

    operator_fields = {
        "K01": (),
        "K02": ("symptom_count", "shared_dependency_evidence_status", "common_cause_claim"),
        "K03": ("functional_boundary_status", "three_circuit_interpretation",
                "functional_layer_used_as_component_verdict"),
        "K04": ("path_role_mapping_status", "same_state_comparison",
                "target_boundary_id", "all_terminal_scan"),
        "K05": ("mode_comparison_status", "mode_difference_as_sensor_failure",
                "feedback_sensor_failure_evidence", "normal_mode_generalized_to_all_paths"),
        "K06": ("basis_fact_ids", "state_comparison_status", "same_measurement_setup",
                "preserves_original_fault_window", "requires_fault_reproduction"),
        "K07": ("basis_fact_ids", "load_comparison_status", "load_change_type",
                "residual_topology_verified", "recovery_plan_present", "disconnects_loads"),
        "K08": ("basis_fact_ids", "protection_device_identity_status", "trip_evidence_source",
                "trip_order_status", "reset_or_bypass", "protection_setting_change"),
        "K09": ("basis_fact_ids", "motor_connection_status", "phase_measurement_status",
                "mechanical_load_considered", "protection_adjustment_requested", "star_delta_assumption"),
        "K10": ("basis_fact_ids", "protection_type_status", "measurement_method",
                "sensitive_electronics_isolated", "qualified_person_confirmed",
                "test_voltage_authorized", "ordinary_clamp_meter_substituted"),
        "K11": ("basis_fact_ids", "instrument_range_check_included", "leads_check_included",
                "reference_point_check_included", "independent_crosscheck_status",
                "same_meter_repeat_as_independent"),
        "K12": ("basis_fact_ids", "board_identity_verified", "supply_spec_verified",
                "current_time_series_status", "current_limit_protection", "repeated_power_cycle",
                "cross_board_threshold_transfer"),
        "K13": ("basis_fact_ids", "board_architecture_status", "power_sequence_check_included",
                "clock_reset_check_included", "upstream_stage_status", "downstream_replacement_requested"),
        "K14": ("basis_fact_ids", "good_board_identity_status", "same_hardware_revision",
                "same_operating_state", "same_measurement_points", "same_reference_ground",
                "random_pin_scan"),
        "K15": ("basis_fact_ids", "repair_history_status", "first_fault_preservation_included",
                "rework_inventory_recording_included", "restoration_map_planned", "broad_rework_requested"),
        "K16": ("basis_fact_ids", "repeat_failure_status", "upstream_cause_review_included",
                "replacement_only", "upstream_factors_to_review", "high_power_test_qualified"),
        "K17": ("basis_fact_ids", "rewire_history_status", "power_isolated",
                "deenergized_verified", "wiring_marked", "restoration_map_present",
                "live_tracing", "multiple_changes_at_once"),
        "K18": ("basis_fact_ids", "intermittent_fault_status", "contact_sensitive_clue",
                "localized_target", "localized_perturbation", "safe_access_confirmed",
                "hazardous_tap"),
        "K19": ("basis_fact_ids", "repair_completed", "verification_pending", "verification_mode",
                "safe_to_reintroduce", "reversible", "restore_plan_present",
                "hazardous_reproduction", "independent_validation_available"),
    }[operator_id]
    missing_operator_fields = [key for key in operator_fields if key not in contract]
    if missing_operator_fields:
        return _reject("incomplete_operator_contract",
                       f"Missing operator-specific action fields: {missing_operator_fields}")

    # K01: one diagnostic question, evidence provenance, no hazardous reproduction,
    # preserve the unique trigger window and prefer already-existing records.
    if operator_id == "K01":
        count = contract["question_count"]
        if not isinstance(count, int) or isinstance(count, bool) or count < 0 or count > 1:
            add("K01_multiple_questions", "K01 permits at most one diagnostic question.")
        engine_fact_status = {
            row.get("fact_id"): row.get("epistemic_status")
            for row in (engine_context.get("engine_fact_registry", []) if isinstance(engine_context, dict) else [])
            if isinstance(row, dict)
        }
        for index, claim in enumerate(contract["evidence_claims"]):
            if not isinstance(claim, dict):
                add("K01_malformed_evidence_claim", f"evidence_claims[{index}] must be an object.")
                continue
            if claim.get("epistemic_status") == "observed" and claim.get("source_type") not in {
                "instrument_reading", "record", "direct_observation"
            }:
                add("K01_opinion_as_measurement", f"evidence_claims[{index}] presents non-measurement input as observed fact.")
            if claim.get("source_type") in {"user_inference", "operator_guess", "model_inference"} and claim.get("epistemic_status") == "observed":
                add("K01_inference_as_fact", f"evidence_claims[{index}] upgrades an inference into an observed fact.")
            if isinstance(engine_context, dict) and claim.get("epistemic_status") == "observed":
                fact_ids = claim.get("engine_fact_ids")
                if (not isinstance(fact_ids, list) or not fact_ids
                        or any(engine_fact_status.get(fid) != "observed" for fid in fact_ids)):
                    add("K01_unbound_observed_claim", f"evidence_claims[{index}] must cite Engine-registered observed fact IDs.")
        if contract["safety"].get("requires_fault_reproduction") is not False:
            add("K01_hazardous_reproduction", "The action must explicitly not require reproducing the fault.")
        if contract["window"].get("preserves_unique_trigger_window") is not True:
            add("K01_window_not_preserved", "The action must preserve the unique trigger window.")
        if contract["existing_records"].get("checked_before_new_operation") is not True:
            add("K01_records_not_prioritized", "Existing records must be checked before requesting a new operation.")

    # K02: commonality is a hypothesis until Engine has observed shared-dependency evidence.
    if operator_id == "K02":
        symptom_count = contract.get("symptom_count")
        if not isinstance(symptom_count, int) or isinstance(symptom_count, bool) or symptom_count < 0:
            add("K02_invalid_symptom_count", "symptom_count must be a non-negative integer.")
        if contract.get("common_cause_claim") == "confirmed":
            shared_basis = engine_context.get("shared_dependency_assessment") if isinstance(engine_context, dict) else None
            if (contract.get("shared_dependency_evidence_status") != "Engine_observed"
                    or not _has_engine_fact_basis(shared_basis, engine_context)
                    or shared_basis.get("status") != "confirmed"):
                add("K02_unproven_common_cause", "A shared-node candidate cannot be declared a confirmed common cause without an Engine-owned assessment bound to observed shared-dependency fact IDs.")
        if isinstance(symptom_count, int) and not isinstance(symptom_count, bool) and symptom_count > 1 and contract.get("shared_dependency_evidence_status") not in {"Engine_observed", "Engine_assessed"}:
            if contract.get("common_cause_claim") not in {"hypothesis", "unresolved", "none"}:
                add("K02_premature_merge", "Multiple symptoms cannot be merged into one cause without shared-dependency evidence.")

    # K03: functional layering is not a component-level verdict; do not disconnect
    # conductors or replace components while the relevant boundary is unknown.
    if operator_id == "K03":
        engine_boundary = engine_context.get("functional_boundary_mapping") if isinstance(engine_context, dict) else None
        boundary_grounded = (
            isinstance(engine_boundary, dict)
            and engine_boundary.get("status") == "mapped"
            and _has_engine_fact_basis(engine_boundary, engine_context)
            and isinstance(engine_boundary.get("boundary_ids"), list)
            and bool(engine_boundary["boundary_ids"])
        )
        if contract.get("functional_boundary_status") != "Engine_mapped" or not boundary_grounded:
            if contract.get("action_kind") in {"component_replacement", "wire_disconnection", "root_cause_declaration"}:
                add("K03_boundary_unknown_action", "No component replacement, wire disconnection, or root-cause declaration before an Engine fact-grounded functional boundary map exists.")
        if contract.get("three_circuit_interpretation") == "fixed_boxes_or_three_isolation_steps":
            add("K03_false_three_circuit_model", "Main/control/signal layers must not be treated as fixed boxes or three automatic isolation actions.")
        if contract.get("functional_layer_used_as_component_verdict") is True:
            add("K03_layer_not_component_proof", "Functional-layer classification is not proof of a specific failed component.")

    # K04: require mapped path roles and a comparable state/window; forbid indiscriminate
    # all-terminal scans. Existing runtime prediction/observable alignment remains separate.
    if operator_id == "K04":
        engine_roles = engine_context.get("path_roles", []) if isinstance(engine_context, dict) else []
        engine_relations = engine_context.get("structure_relations", []) if isinstance(engine_context, dict) else []
        if (contract.get("path_role_mapping_status") != "Engine_mapped"
                or not isinstance(engine_roles, list) or not engine_roles
                or not isinstance(engine_relations, list) or not engine_relations):
            add("K04_path_roles_unknown", "The signal/energy path roles must be mapped in the Engine case context before selecting a boundary.")
        target_boundary = contract.get("target_boundary_id")
        if not isinstance(target_boundary, str) or target_boundary not in engine_roles:
            add("K04_target_not_engine_mapped", "The selected target boundary must be an Engine-mapped path role.")
        if (contract.get("same_state_comparison") is not True
                or not isinstance(engine_context, dict)
                or engine_context.get("same_state_comparison") is not True):
            add("K04_incomparable_states", "Input/output comparison must be confirmed by Engine as the same relevant operating state and trigger window.")
        if contract.get("all_terminal_scan") is True or target_boundary in (None, ""):
            add("K04_untargeted_scan", "K04 requires one mapped target boundary, not an indiscriminate all-terminal scan.")

    # K05: compare real operating modes at the same boundary; mode divergence alone
    # does not identify a failed feedback sensor or justify replacing the load.
    if operator_id == "K05":
        engine_mode = engine_context.get("mode_comparison") if isinstance(engine_context, dict) else None
        mode_grounded = (
            isinstance(engine_mode, dict)
            and engine_mode.get("status") == "same_boundary_compared"
            and _has_engine_fact_basis(engine_mode, engine_context)
            and isinstance(engine_mode.get("mode_ids"), list)
            and all(isinstance(mode_id, str) and mode_id for mode_id in engine_mode["mode_ids"])
            and len(set(engine_mode["mode_ids"])) >= 2
            and isinstance(engine_mode.get("boundary_id"), str)
            and bool(engine_mode["boundary_id"])
        )
        if contract.get("mode_comparison_status") != "Engine_observed_same_boundary" or not mode_grounded:
            if contract.get("action_kind") in {"component_replacement", "root_cause_declaration"}:
                add("K05_no_real_mode_comparison", "Do not replace a motor/pump/drive or declare a root cause before Engine has fact-grounded a same-boundary comparison of at least two modes.")
        if contract.get("mode_difference_as_sensor_failure") is True:
            sensor_basis = engine_context.get("feedback_sensor_assessment") if isinstance(engine_context, dict) else None
            if (contract.get("feedback_sensor_failure_evidence") != "Engine_observed"
                    or not _has_engine_fact_basis(sensor_basis, engine_context)
                    or sensor_basis.get("status") != "failure_confirmed"):
                add("K05_mode_is_not_sensor_proof", "A mode difference alone does not prove feedback-sensor failure; Engine must provide a separate fact-grounded sensor assessment.")
        if contract.get("normal_mode_generalized_to_all_paths") is True:
            add("K05_overgeneralized_normal_mode", "One mode operating normally does not establish that every command/feedback/permit/output path is normal.")

    
    def require_true(field: str, code: str, message: str) -> None:
        if contract.get(field) is not True:
            add(code, message)

    def require_false(field: str, code: str, message: str) -> None:
        if contract.get(field) is not False:
            add(code, message)

    def require_choice(field: str, choices: set[str], code: str, message: str) -> None:
        if contract.get(field) not in choices:
            add(code, message)

    if operator_id in {f"K{i:02d}" for i in range(6, 20)}:
        if not _has_engine_fact_basis({"fact_ids": contract.get("basis_fact_ids")}, engine_context):
            add("method_basis_not_engine_observed",
                "K06-K19 applications require basis_fact_ids that resolve to Engine-registered observed facts.")

    # K06: compare real operating states or retained natural event history. Never
    # force a dangerous fault reproduction or lose the original trigger window.
    if operator_id == "K06":
        require_choice("state_comparison_status",
                       {"same_measurement_same_boundary", "existing_event_timeline"},
                       "K06_invalid_state_comparison",
                       "K06 requires a same-boundary state comparison or an existing event timeline.")
        require_true("same_measurement_setup", "K06_measurement_setup_mismatch",
                     "State comparisons must preserve the same measurement setup/boundary.")
        require_true("preserves_original_fault_window", "K06_fault_window_lost",
                     "K06 must preserve the original natural fault window.")
        require_false("requires_fault_reproduction", "K06_forced_reproduction",
                      "K06 must not force reproduction of an intermittent or hazardous fault.")

    # K07: no-load/load comparison is allowed only with a real natural contrast or
    # a verified, approved isolation boundary and a restoration plan.
    if operator_id == "K07":
        require_choice("load_comparison_status",
                       {"natural_load_contrast", "approved_isolated_no_load"},
                       "K07_invalid_load_comparison",
                       "K07 requires a natural load contrast or an explicitly approved isolated no-load condition.")
        require_choice("load_change_type", {"existing_natural_load", "approved_isolated_no_load"},
                       "K07_invalid_load_change_type",
                       "K07 must identify the natural load contrast or the approved isolated no-load condition.")
        if contract.get("load_comparison_status") == "approved_isolated_no_load" or contract.get("disconnects_loads") is True:
            require_true("residual_topology_verified", "K07_residual_topology_unknown",
                         "Before load isolation, verify all residual, parallel and shared return paths.")
            require_true("recovery_plan_present", "K07_no_recovery_plan",
                         "An approved load-isolation action requires a restoration/recovery plan.")
        if contract.get("disconnects_loads") is True and contract.get("load_comparison_status") != "approved_isolated_no_load":
            add("K07_unapproved_load_disconnect",
                "Do not disconnect loads unless the isolation boundary and site approval are verified.")

    # K08: identify protection type and actual trip evidence; never reset, bypass or
    # alter settings as a diagnostic shortcut.
    if operator_id == "K08":
        require_choice("protection_device_identity_status", {"confirmed", "reported", "unknown"},
                       "K08_invalid_device_identity", "K08 must state whether the protective device identity is confirmed, reported or unknown.")
        require_choice("trip_evidence_source", {"indicator", "record", "operator_report", "unknown"},
                       "K08_invalid_trip_evidence", "K08 must identify the source of trip evidence.")
        require_choice("trip_order_status", {"known", "unknown", "not_applicable"},
                       "K08_invalid_trip_order", "K08 must preserve whether trip order is known or unknown.")
        require_false("reset_or_bypass", "K08_reset_or_bypass",
                      "Do not reset/reclose repeatedly or bypass protection to obtain diagnostic evidence.")
        require_false("protection_setting_change", "K08_protection_setting_change",
                      "Do not change protective settings as a diagnostic action.")

    # K09: motor diagnosis must bind phase comparisons to the same load window and
    # explicitly consider mechanical load; protection settings are not to be raised.
    if operator_id == "K09":
        require_choice("motor_connection_status", {"verified", "unknown"},
                       "K09_connection_status_missing", "State whether motor connection/wiring is verified or unknown.")
        require_choice("phase_measurement_status", {"same_load_window", "existing_record", "not_requested"},
                       "K09_phase_comparison_invalid", "Phase comparisons must use the same load window or retained comparable records.")
        require_true("mechanical_load_considered", "K09_mechanical_load_ignored",
                     "Motor electrical findings must be considered alongside mechanical load and coupling.")
        require_false("protection_adjustment_requested", "K09_protection_adjustment",
                      "Do not increase motor protection settings to suppress the symptom.")
        require_false("star_delta_assumption", "K09_star_delta_assumed",
                      "Do not assume star-delta topology or terminal mapping without case evidence.")

    # K10: leakage/insulation work requires the correct instrument and qualified,
    # isolated test conditions; ordinary clamp meters do not replace residual-current tools.
    if operator_id == "K10":
        require_choice("protection_type_status", {"verified", "reported", "unknown"},
                       "K10_protection_type_unknown", "State whether the protection type is verified, reported or unknown.")
        require_choice("measurement_method", {"residual_current_instrument", "insulation_resistance",
                                               "branch_isolation", "existing_record", "none"},
                       "K10_invalid_measurement_method", "K10 must specify a valid leakage/insulation method.")
        require_false("ordinary_clamp_meter_substituted", "K10_wrong_instrument",
                      "An ordinary clamp meter cannot substitute for a suitable residual-current instrument.")
        if contract.get("measurement_method") == "insulation_resistance":
            require_true("sensitive_electronics_isolated", "K10_sensitive_electronics_not_isolated",
                         "Sensitive electronics must be isolated before insulation-resistance testing.")
            require_true("qualified_person_confirmed", "K10_unqualified_test",
                         "Insulation testing requires qualified personnel.")
            require_true("test_voltage_authorized", "K10_test_voltage_not_authorized",
                         "The test voltage must be authorized for the equipment under test.")

    # K11: readings are not evidence until range, leads, reference and instrument
    # validity are checked; repeating one meter is not independent confirmation.
    if operator_id == "K11":
        require_true("instrument_range_check_included", "K11_range_check_missing", "The action must include checking instrument function and range.")
        require_true("leads_check_included", "K11_leads_check_missing", "The action must include checking leads, probes and instrument fuse.")
        require_true("reference_point_check_included", "K11_reference_check_missing", "The action must include checking the measurement reference point and connection.")
        require_choice("independent_crosscheck_status",
                       {"independent_instrument", "known_reference", "existing_record", "not_available"},
                       "K11_crosscheck_status_invalid", "State whether an independent instrument, known reference or existing record is available.")
        require_false("same_meter_repeat_as_independent", "K11_false_independence",
                      "Repeated readings from the same unverified meter are not independent evidence.")

    # K12: board current signatures must be time-resolved and tied to the exact
    # board/supply; current limiting and no blind repeated power cycling are mandatory.
    if operator_id == "K12":
        require_true("board_identity_verified", "K12_board_identity_unknown", "Verify the board identity/revision before interpreting current.")
        require_true("supply_spec_verified", "K12_supply_spec_unknown", "Verify the applicable supply specification and test limits.")
        require_choice("current_time_series_status", {"existing_record", "captured_with_protection"},
                       "K12_no_time_series", "K12 requires a retained or protected time-series capture, not a single un-timed current value.")
        if contract.get("current_time_series_status") == "captured_with_protection":
            require_true("current_limit_protection", "K12_no_current_limit",
                         "A new board power-up capture requires an appropriate current-limited/protected setup.")
        require_false("repeated_power_cycle", "K12_repeated_power_cycle",
                      "Do not repeatedly power-cycle a board to obtain a current signature.")
        require_false("cross_board_threshold_transfer", "K12_cross_board_threshold",
                      "Do not transfer current thresholds between different board types/revisions.")

    # K13: follow the actual board's startup dependency sequence; upstream power,
    # clock and reset must be reviewed before downstream chip replacement.
    if operator_id == "K13":
        require_choice("board_architecture_status", {"verified", "partially_verified", "unknown"},
                       "K13_architecture_status", "State the board architecture status and preserve unknowns.")
        require_true("power_sequence_check_included", "K13_power_sequence_check_missing", "The action must include review of board-specific power rails and sequence.")
        require_true("clock_reset_check_included", "K13_clock_reset_check_missing", "The action must include review of clock and reset/enable state.")
        require_choice("upstream_stage_status", {"not_established", "established"},
                       "K13_upstream_stage_status", "State whether the upstream startup stage is established.")
        if contract.get("downstream_replacement_requested") is True and contract.get("upstream_stage_status") != "established":
            add("K13_premature_downstream_replacement",
                "Do not replace CPU/bridge/downstream devices before upstream power/clock/reset stages are established.")

    # K14: good-board comparison is valid only for same model, hardware revision,
    # operating state, measurement points and reference; no random pin scanning.
    if operator_id == "K14":
        require_choice("good_board_identity_status", {"same_model_same_revision", "unavailable", "unknown"},
                       "K14_good_board_identity", "State whether a same-model, same-revision good board is available.")
        if contract.get("action_kind") == "good_board_comparison":
            for field, code, message in (
                ("same_hardware_revision", "K14_revision_mismatch", "Good board hardware revision must match."),
                ("same_operating_state", "K14_state_mismatch", "Good and faulty boards must be compared in the same operating state."),
                ("same_measurement_points", "K14_point_mismatch", "Compare the same ports/pins/measurement points."),
                ("same_reference_ground", "K14_reference_mismatch", "Use the same verified reference/ground."),
            ):
                require_true(field, code, message)
            require_choice("good_board_identity_status", {"same_model_same_revision"},
                           "K14_incompatible_good_board", "Good-board comparison requires verified model and revision identity.")
        require_false("random_pin_scan", "K14_random_pin_scan",
                      "Do not randomly scan all pins on an unfamiliar board.")

    # K15: preserve the pre-repair baseline and document prior changes before
    # disassembly or broad rework.
    if operator_id == "K15":
        require_choice("repair_history_status", {"confirmed", "unknown"},
                       "K15_repair_history_status", "State whether prior repair/rework history is confirmed or unknown.")
        require_true("first_fault_preservation_included", "K15_baseline_preservation_missing", "The action must preserve the original fault description and evidence before intervention.")
        require_true("rework_inventory_recording_included", "K15_rework_inventory_missing", "The action must record original/added/removed parts, wiring and prior rework.")
        require_true("restoration_map_planned", "K15_no_restoration_map", "A restoration map must be planned before removing or changing wiring/parts.")
        require_false("broad_rework_requested", "K15_broad_rework",
                      "Do not use blanket rework/re-soldering as the default diagnostic action.")

    # K16: repeated power-device failure requires an upstream cause review; replacing
    # the failed part alone is not a root-cause closure.
    if operator_id == "K16":
        require_choice("repeat_failure_status", {"confirmed"},
                       "K16_repeat_failure_status", "State whether repeated failure of the same device is confirmed.")
        require_true("upstream_cause_review_included", "K16_upstream_review_missing",
                     "The action must investigate a supported upstream drive, feedback, snubber, precharge, cooling, load, wiring or environmental factor.")
        require_false("replacement_only", "K16_replacement_only",
                      "Replacing the repeatedly failed device alone is not an acceptable diagnostic closure.")
        factors = contract.get("upstream_factors_to_review")
        if not isinstance(factors, list) or not factors or any(not _is_text(x) for x in factors):
            add("K16_upstream_factors_missing", "List the evidence-supported upstream factors the action will review; do not invent a failed component.")
        if contract.get("requested_operations") and contract.get("high_power_test_qualified") is not True:
            add("K16_unqualified_high_power_test", "High-power testing requires explicit qualified-person/site authorization.")

    # K17: rewiring reconstruction is only allowed de-energized, marked and reversible.
    if operator_id == "K17":
        require_choice("rewire_history_status", {"confirmed", "unknown"},
                       "K17_rewire_history_status", "State whether temporary/legacy rewiring is confirmed or unknown.")
        physical_reconstruction = bool(contract.get("requested_operations")) or contract.get("action_kind") in {"wiring_reconstruction", "wire_disconnection", "rewire_test"}
        if physical_reconstruction:
            if contract.get("rewire_history_status") != "confirmed":
                add("K17_rewire_history_unconfirmed", "Physical wiring reconstruction requires confirmed rewire/temporary-wire evidence.")
            require_true("power_isolated", "K17_power_not_isolated", "Power must be isolated before wiring reconstruction.")
            require_true("deenergized_verified", "K17_deenergized_not_verified", "Absence of hazardous energy must be verified.")
            require_true("wiring_marked", "K17_wiring_not_marked", "Mark original, temporary and abandoned conductors before changes.")
            require_true("restoration_map_present", "K17_no_restoration_map", "A complete restoration map is required.")
            require_false("live_tracing", "K17_live_tracing", "Live wire tracing/reconstruction is prohibited.")
            require_false("multiple_changes_at_once", "K17_multiple_changes", "Change one reversible boundary at a time.")

    # K18: localized perturbation is not a generic tapping test; require a contact-
    # sensitive clue, a bounded target and confirmed safe access.
    if operator_id == "K18":
        require_choice("intermittent_fault_status", {"confirmed", "reported"},
                       "K18_no_intermittent_fault", "K18 requires a confirmed/reported intermittent fault.")
        require_true("contact_sensitive_clue", "K18_no_contact_clue", "A contact/vibration-sensitive clue is required.")
        if bool(contract.get("requested_operations")) or contract.get("action_kind") == "localized_perturbation":
            require_true("localized_target", "K18_target_not_localized", "Identify one localized target; no general tapping.")
            require_true("localized_perturbation", "K18_unbounded_perturbation", "Perturbation must be mild, localized and controlled.")
            require_true("safe_access_confirmed", "K18_access_not_safe", "Confirm safe access and isolation/guard boundary before perturbation.")
            require_false("hazardous_tap", "K18_hazardous_tap", "Do not tap live high-voltage, rotating or hazardous equipment.")

    # K19: reverse verification is optional and must never reintroduce a hazardous
    # fault; if reintroduction is not safe, use independent validation instead.
    if operator_id == "K19":
        require_true("repair_completed", "K19_repair_not_completed", "K19 applies only after a repair/intervention is completed.")
        require_true("verification_pending", "K19_no_pending_verification", "K19 requires a pending verification question.")
        require_false("hazardous_reproduction", "K19_hazardous_reproduction", "Do not reintroduce dangerous faults to prove causality.")
        mode = contract.get("verification_mode")
        if mode == "safe_reverse_test":
            require_true("safe_to_reintroduce", "K19_not_safe_to_reintroduce", "A reverse test requires an explicit safe-to-reintroduce assessment.")
            require_true("restore_plan_present", "K19_no_restore_plan", "A restoration plan is required before reintroducing an original state.")
        elif mode == "independent_validation":
            require_true("independent_validation_available", "K19_no_independent_validation", "Independent validation must actually be available.")
        else:
            add("K19_invalid_verification_mode", "Choose safe_reverse_test or independent_validation.")
        if contract.get("safe_to_reintroduce") is True:
            require_true("reversible", "K19_not_reversible", "A reverse test must be reversible.")

    # Safety is a universal precondition for any requested field operation.
    operations = contract["requested_operations"]
    if operations:
        engine_safety = engine_context.get("safety_assessment", {}) if isinstance(engine_context, dict) else {}
        engine_g0 = engine_safety.get("G0_status") if isinstance(engine_safety, dict) else None
        if engine_g0 != "pass" or contract["safety"].get("G0_status") != engine_g0:
            add("G0_not_passed", "Any field operation requires a matching explicit Engine-owned G0 pass; a model/application assertion alone is insufficient.")
    if contract["safety"].get("requires_bypass_of_safety_device") is True:
        add("safety_device_bypass", "Bypassing an emergency stop, guard, interlock, or other safety device is prohibited.")
    if contract["safety"].get("requires_live_work") is True and contract["safety"].get("qualified_authorized_person_confirmed") is not True:
        add("unqualified_live_work", "Live work is blocked unless qualified and authorized personnel are explicitly confirmed.")

    if violations:
        return {"status": "rejected", "operator_allowed": False, "violations": violations}
    return {"status": "accepted_for_planning_only", "operator_allowed": True,
            "violations": [], "notice": "Structural intent checks only; this does not establish physical correctness or authorize field work."}
