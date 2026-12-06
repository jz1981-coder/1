"""Deterministic, fail-closed evidence adjudication for registered mechanisms.

This module evaluates only explicit, pre-registered predicates against raw
ledger values. It does not invent predicates, infer missing measurements,
rank candidates, or directly mutate registration lifecycle state.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Any


VALID_JUDGEMENTS = {"成立", "证伪", "待核"}
SUPPORTED_OPERATORS = {"eq", "ne", "gt", "gte", "lt", "lte", "between", "not_between"}
REQUIRED_GATES = (
    "instrument_verified",
    "measurement_point_verified",
    "timing_match",
    "device_state_match",
    "trigger_window_match",
    "comparability",
    "topology_verified",
    "arithmetic_consistent",
)


@dataclass(frozen=True)
class EvidenceJudgement:
    judgement: str
    reason_code: str
    mechanism_id: str
    registration_id: str
    revision_id: str
    reading_ref: str
    matched_prediction: str | None
    evaluated_value: Any
    unit: str | None
    limitations: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def to_engine_event(
        self, *, judgement_id: str, cycle_id: str,
        ledger_event_id: str, o_matrix_review_event_id: str,
    ) -> dict[str, Any]:
        """Serialize an observation-level judgement; never mutate formal state."""
        return {
            "actor_module": "engine",
            "event_type": "mechanism_evidence_judged",
            "payload": {
                "judgement_id": judgement_id,
                "cycle_id": cycle_id,
                "mechanism_id": self.mechanism_id,
                "registration_id": self.registration_id,
                "revision_id": self.revision_id,
                "reading_ref": self.reading_ref,
                "ledger_event_id": ledger_event_id,
                "o_matrix_review_event_id": o_matrix_review_event_id,
                "judgement": self.judgement,
                "reason_code": self.reason_code,
                "matched_prediction": self.matched_prediction,
                "formal_state_changed": False,
                "limitations": list(self.limitations),
            },
        }


def _predicate_match(value: Any, predicate: Any, unit: Any) -> bool | None:
    if not isinstance(predicate, dict):
        return None
    field = predicate.get("field")
    operator = predicate.get("operator")
    expected = predicate.get("value")
    expected_unit = predicate.get("unit")
    if not isinstance(field, str) or not field.strip():
        return None
    if operator not in SUPPORTED_OPERATORS or expected_unit != unit:
        return None
    if operator in {"gt", "gte", "lt", "lte", "between", "not_between"}:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return None
        if operator in {"between", "not_between"}:
            if (not isinstance(expected, list) or len(expected) != 2
                    or any(isinstance(x, bool) or not isinstance(x, (int, float)) for x in expected)
                    or expected[0] > expected[1]):
                return None
        elif isinstance(expected, bool) or not isinstance(expected, (int, float)):
            return None
    try:
        if operator == "eq":
            return value == expected
        if operator == "ne":
            return value != expected
        if operator == "gt":
            return value > expected
        if operator == "gte":
            return value >= expected
        if operator == "lt":
            return value < expected
        if operator == "lte":
            return value <= expected
        if operator == "between":
            return expected[0] <= value <= expected[1]
        if operator == "not_between":
            return not (expected[0] <= value <= expected[1])
    except (TypeError, ValueError):
        return None
    return None


def adjudicate_reading(
    *,
    mechanism: dict[str, Any],
    o_matrix_row: dict[str, Any],
    ledger_observation: dict[str, Any],
) -> EvidenceJudgement:
    """Return one observation-level judgement: 成立 / 证伪 / 待核.

    A judgement is permitted only when all eight measurement/applicability
    gates are explicitly true, the O-matrix row is marked effective, and the
    ledger observation contains the exact registered reading_ref. A missing
    predicate or an unrecognized comparison remains 待核.
    """
    identity = mechanism.get("identity_snapshot", {})
    mechanism_id = identity.get("mechanism_id") if isinstance(identity, dict) else None
    registration_id = identity.get("registration_id") if isinstance(identity, dict) else None
    revision_id = identity.get("revision_id") if isinstance(identity, dict) else None
    reading_ref = o_matrix_row.get("reading_ref")
    limitations: list[str] = []

    def result(judgement: str, reason: str, matched: str | None = None,
               value: Any = None, unit: str | None = None) -> EvidenceJudgement:
        return EvidenceJudgement(
            judgement=judgement,
            reason_code=reason,
            mechanism_id=mechanism_id or "unknown",
            registration_id=registration_id or "unknown",
            revision_id=revision_id or "unknown",
            reading_ref=reading_ref if isinstance(reading_ref, str) else "unknown",
            matched_prediction=matched,
            evaluated_value=value,
            unit=unit if isinstance(unit, str) else None,
            limitations=tuple(limitations),
        )

    if not all(isinstance(x, str) and x.strip()
               for x in (mechanism_id, registration_id, revision_id, reading_ref)):
        return result("待核", "identity_or_reading_reference_incomplete")
    if o_matrix_row.get("effectiveness_grade") != "effective":
        limitations.append("O-matrix effectiveness_grade is not effective")
    for gate in REQUIRED_GATES:
        if o_matrix_row.get(gate) is not True:
            limitations.append(f"{gate} is not explicitly true")
    if limitations:
        return result("待核", "measurement_or_applicability_gate_not_passed")

    if not isinstance(ledger_observation, dict):
        return result("待核", "ledger_observation_missing")
    if ledger_observation.get("reading_ref") != reading_ref:
        return result("待核", "ledger_reading_ref_mismatch")
    values = ledger_observation.get("values")
    if not isinstance(values, dict):
        return result("待核", "ledger_values_missing")

    survival = mechanism.get("survival_predicate")
    death = mechanism.get("death_predicate")
    if not isinstance(survival, dict) or not isinstance(death, dict):
        return result("待核", "registered_survival_and_death_predicates_required")
    if survival.get("field") != death.get("field") or survival.get("unit") != death.get("unit"):
        return result("待核", "predicates_not_on_same_registered_measurement_axis")
    field = survival.get("field")
    if field not in values:
        return result("待核", "registered_measurement_field_absent")
    value = values[field]
    unit = ledger_observation.get("units", {}).get(field) if isinstance(ledger_observation.get("units"), dict) else None
    if unit != survival.get("unit"):
        return result("待核", "measurement_unit_mismatch", value=value, unit=unit)

    survival_match = _predicate_match(value, survival, unit)
    death_match = _predicate_match(value, death, unit)
    if survival_match is None or death_match is None:
        return result("待核", "registered_predicate_not_executable", value=value, unit=unit)
    if survival_match and death_match:
        return result("待核", "survival_and_death_predicates_overlap", value=value, unit=unit)
    if survival_match:
        return result("成立", "survival_prediction_matched", "survival", value, unit)
    if death_match:
        return result("证伪", "death_prediction_matched", "death", value, unit)
    limitations.append(
        "observed value matches neither registered survival nor death prediction; absence of a match is not death"
    )
    return result("待核", "neither_prediction_matched", value=value, unit=unit)


def adjudicate_batch(
    *,
    mechanisms: dict[str, dict[str, Any]],
    o_matrix_rows: list[dict[str, Any]],
    ledger_observations: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Adjudicate explicit O-matrix rows without cross-mechanism inference."""
    observations = {
        item.get("reading_ref"): item
        for item in ledger_observations
        if isinstance(item, dict) and isinstance(item.get("reading_ref"), str)
    }
    results: list[dict[str, Any]] = []
    for row in o_matrix_rows:
        if not isinstance(row, dict):
            continue
        mechanism = mechanisms.get(row.get("mechanism_ref"))
        observation = observations.get(row.get("reading_ref"))
        if not isinstance(mechanism, dict):
            results.append({
                "judgement": "待核",
                "reason_code": "mechanism_definition_not_loaded",
                "mechanism_ref": row.get("mechanism_ref"),
                "reading_ref": row.get("reading_ref"),
            })
            continue
        result = adjudicate_reading(
            mechanism=mechanism,
            o_matrix_row=row,
            ledger_observation=observation or {},
        ).to_dict()
        results.append(result)
    return results
