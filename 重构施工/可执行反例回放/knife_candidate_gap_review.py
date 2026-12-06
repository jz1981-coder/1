"""Knife-owned candidate coverage challenge; never creates formal candidates."""
from __future__ import annotations
from typing import Any

class KnifeCandidateGapError(ValueError):
    pass

def review_candidate_coverage(*, candidate_snapshot_ref: str, state_packet_ref: str,
                              candidate_refs: list[str], symptom_facts: list[dict[str, Any]],
                              assessments: list[dict[str, Any]],
                              candidate_prediction_refs: dict[str, list[str]],
                              allowed_basis_refs: list[str] | None = None) -> dict[str, Any]:
    if not isinstance(candidate_snapshot_ref, str) or not candidate_snapshot_ref.strip() or not isinstance(state_packet_ref, str) or not state_packet_ref.strip():
        raise KnifeCandidateGapError("candidate_snapshot_ref and state_packet_ref required")
    if not isinstance(candidate_refs, list) or not candidate_refs or any(
        not isinstance(x, str) or not x.strip() for x in candidate_refs
    ) or len(candidate_refs) != len(set(candidate_refs)):
        raise KnifeCandidateGapError("candidate_refs must be non-empty unique references")
    if not isinstance(symptom_facts, list) or not symptom_facts:
        raise KnifeCandidateGapError("Engine symptom_facts must be explicit and non-empty")
    facts = {}
    for fact in symptom_facts:
        if not isinstance(fact, dict):
            raise KnifeCandidateGapError("symptom fact must be an object")
        fid = fact.get("fact_id")
        if not isinstance(fid, str) or not fid.strip() or fid in facts:
            raise KnifeCandidateGapError("symptom fact IDs must be unique and non-empty")
        if not all(isinstance(fact.get(k), str) and fact[k].strip()
                   for k in ("description", "source_ref")):
            raise KnifeCandidateGapError(f"{fid}: description and source_ref required")
        if fact.get("materiality") not in ("critical", "normal"):
            raise KnifeCandidateGapError(f"{fid}: materiality must be critical or normal")
        facts[fid] = fact
    if not isinstance(candidate_prediction_refs, dict) or set(candidate_prediction_refs) != set(candidate_refs):
        raise KnifeCandidateGapError("candidate_prediction_refs must map every current candidate row")
    normalized_prediction_refs = {}
    for candidate_ref, prediction_refs in candidate_prediction_refs.items():
        if (not isinstance(prediction_refs, list) or not prediction_refs
                or len(prediction_refs) != len(set(prediction_refs))
                or any(not isinstance(x, str) or not x.strip() for x in prediction_refs)):
            raise KnifeCandidateGapError(f"{candidate_ref}: candidate prediction references must be non-empty and unique")
        normalized_prediction_refs[candidate_ref] = set(prediction_refs)
    if not isinstance(assessments, list):
        raise KnifeCandidateGapError("coverage assessments must be an explicit list")
    by_fact = {}
    forbidden = {"new_candidate", "proposed_new_mechanism", "candidate_state",
                 "registration_transition", "death_decision", "kill_decision"}
    for row in assessments:
        if not isinstance(row, dict):
            raise KnifeCandidateGapError("coverage assessment must be an object")
        if forbidden.intersection(row):
            raise KnifeCandidateGapError("Knife coverage review cannot create candidates or mutate Engine state")
        fid = row.get("fact_id")
        if fid not in facts or fid in by_fact:
            raise KnifeCandidateGapError("coverage assessment fact_id missing, unknown, or duplicated")
        status = row.get("coverage_status")
        if status not in ("covered", "partial", "unexplained", "unknown"):
            raise KnifeCandidateGapError(f"{fid}: invalid coverage_status")
        refs = row.get("candidate_refs")
        if not isinstance(refs, list) or len(refs) != len(set(refs)) or any(x not in candidate_refs for x in refs):
            raise KnifeCandidateGapError(f"{fid}: candidate_refs must resolve to current candidate rows")
        bases = row.get("basis_refs")
        if not isinstance(bases, list) or not bases or len(bases) != len(set(bases)) or any(not isinstance(x, str) or not x.strip() for x in bases):
            raise KnifeCandidateGapError(f"{fid}: basis_refs must be non-empty unique references")
        if allowed_basis_refs is not None and not set(bases).issubset(set(allowed_basis_refs)):
            raise KnifeCandidateGapError(f"{fid}: basis_refs contain references not present in the Engine/Knife context")
        if not isinstance(row.get("reason"), str) or not row["reason"].strip():
            raise KnifeCandidateGapError(f"{fid}: reason required")
        request = row.get("engine_review_request")
        prediction_basis = set(bases).intersection(
            {pid for values in normalized_prediction_refs.values() for pid in values}
        )
        if status == "covered":
            if not refs or request not in (None, ""):
                raise KnifeCandidateGapError(f"{fid}: covered fact requires candidate refs and no gap request")
            for candidate_ref in refs:
                if not prediction_basis.intersection(normalized_prediction_refs[candidate_ref]):
                    raise KnifeCandidateGapError(
                        f"{fid}: covered fact must cite at least one validated Knife prediction for candidate {candidate_ref}"
                    )
            cited_candidate_refs = {
                candidate_ref for candidate_ref, prediction_refs in normalized_prediction_refs.items()
                if prediction_basis.intersection(prediction_refs)
            }
            if not cited_candidate_refs.issubset(set(refs)):
                raise KnifeCandidateGapError(f"{fid}: basis_refs cite predictions from candidates not listed for this fact")
        elif not isinstance(request, str) or not request.strip():
            raise KnifeCandidateGapError(f"{fid}: partial/unexplained/unknown fact requires Engine review request")
        by_fact[fid] = dict(row)
    missing = sorted(set(facts) - set(by_fact))
    if missing:
        raise KnifeCandidateGapError(f"coverage review omitted symptom facts: {missing}")
    gaps = [
        {"fact_id": fid, "description": facts[fid]["description"],
         "coverage_status": row["coverage_status"],
         "candidate_refs": row["candidate_refs"],
         "engine_review_request": row.get("engine_review_request")}
        for fid, row in by_fact.items() if row["coverage_status"] != "covered"
    ]
    return {
        "candidate_snapshot_ref": candidate_snapshot_ref,
        "state_packet_ref": state_packet_ref,
        "fact_count": len(facts),
        "covered_fact_count": sum(1 for x in by_fact.values() if x["coverage_status"] == "covered"),
        "coverage_gaps": gaps,
        "review_status": "candidate_coverage_sufficient" if not gaps else "engine_review_required",
        "authority": "Knife",
        "formal_candidate_created": False,
        "formal_candidate_state_mutated": False,
        "limitations": [
            "Knife reports coverage gaps but cannot create or register a new Engine candidate",
            "coverage assessment is a structured Knife interpretation, not a physical evidence adjudication",
        ],
    }
