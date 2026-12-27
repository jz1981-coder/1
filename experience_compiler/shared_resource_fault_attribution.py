"""Evidence-gated attribution for alarms on shared physical resources.

An alarm label is not proof that the named axis owns the fault. This module
only recognizes shared-resource scope from case/run-bound, source-backed,
observed membership evidence. Missing members never imply exclusivity.
"""
from __future__ import annotations

from typing import Any

_ALLOWED_EVIDENCE = {"field_trace", "axis_assignment_check", "drive_mapping_check"}
_VERIFIED_LEVELS = {"field_trace", "axis_assignment_check", "drive_mapping_check"}


def assess_shared_resource_scope(
    *,
    case_id: str,
    run_id: str,
    alarm_display_member: str,
    resource_membership_records: Any,
    source_artifacts: Any,
    observed_fact_ids: Any,
    current_source_revisions: Any = None,
) -> dict[str, Any]:
    errors: list[str] = []
    if not all(isinstance(x, str) and x.strip()
               for x in (case_id, run_id, alarm_display_member)):
        return {"status": "blocked", "errors": ["case_id, run_id and alarm_display_member are required"]}
    artifacts = {
        row.get("artifact_id"): row for row in source_artifacts
        if isinstance(row, dict) and isinstance(row.get("artifact_id"), str)
    } if isinstance(source_artifacts, list) else {}
    facts = set(x for x in observed_fact_ids if isinstance(x, str)) if isinstance(observed_fact_ids, list) else set()
    revisions = current_source_revisions if isinstance(current_source_revisions, dict) else {}
    records = resource_membership_records if isinstance(resource_membership_records, list) else []
    verified: dict[str, dict[str, Any]] = {}
    rejected: list[dict[str, str]] = []

    for index, row in enumerate(records):
        prefix = f"resource_membership_records[{index}]"
        if not isinstance(row, dict):
            errors.append(f"{prefix} must be an object")
            continue
        required = ("record_id", "case_id", "run_id", "resource_id", "member_id",
                    "source_artifact_id", "source_revision", "source_locator",
                    "evidence_type", "observed_fact_id")
        missing = [field for field in required
                   if not isinstance(row.get(field), str) or not row[field].strip()]
        if missing:
            rejected.append({"record": str(index), "reason": "missing " + ", ".join(missing)})
            continue
        if row["case_id"] != case_id or row["run_id"] != run_id:
            rejected.append({"record": row["record_id"], "reason": "case/run mismatch"})
            continue
        if row.get("epistemic_status") != "observed" or row["observed_fact_id"] not in facts:
            rejected.append({"record": row["record_id"], "reason": "membership is not bound to an Engine-observed fact"})
            continue
        if row["evidence_type"] not in _ALLOWED_EVIDENCE:
            rejected.append({"record": row["record_id"], "reason": "evidence type is not accepted for resource membership"})
            continue
        artifact = artifacts.get(row["source_artifact_id"])
        if not isinstance(artifact, dict) or artifact.get("revision") != row["source_revision"]:
            rejected.append({"record": row["record_id"], "reason": "source artifact/revision is not verified"})
            continue
        if artifact.get("case_id") not in (None, case_id) or artifact.get("run_id") not in (None, run_id):
            rejected.append({"record": row["record_id"], "reason": "source artifact case/run mismatch"})
            continue
        if revisions.get(row["source_artifact_id"], row["source_revision"]) != row["source_revision"]:
            rejected.append({"record": row["record_id"], "reason": "stale source revision"})
            continue
        if row["resource_id"] not in verified:
            verified[row["resource_id"]] = {"members": set(), "record_ids": [], "evidence_fact_ids": []}
        bucket = verified[row["resource_id"]]
        bucket["members"].add(row["member_id"])
        bucket["record_ids"].append(row["record_id"])
        bucket["evidence_fact_ids"].append(row["observed_fact_id"])

    matching = []
    for resource_id, bucket in verified.items():
        members = sorted(bucket["members"])
        if alarm_display_member not in bucket["members"]:
            continue
        matching.append({
            "resource_id": resource_id,
            "members": members,
            "record_ids": bucket["record_ids"],
            "evidence_fact_ids": bucket["evidence_fact_ids"],
            "shared": len(members) > 1,
        })

    shared = [row for row in matching if row["shared"]]
    if shared:
        return {
            "status": "shared_resource_scope_verified",
            "case_id": case_id,
            "run_id": run_id,
            "alarm_display_member": alarm_display_member,
            "fault_owner": "unresolved_within_shared_resource",
            "shared_resources": shared,
            "rejected_records": rejected,
            "errors": errors,
            "notice": "The alarm display member is one user of a shared resource; this does not identify which member caused the fault.",
        }
    if matching:
        return {
            "status": "membership_only_not_exclusive",
            "case_id": case_id,
            "run_id": run_id,
            "alarm_display_member": alarm_display_member,
            "resources": matching,
            "fault_owner": "unresolved",
            "rejected_records": rejected,
            "errors": errors,
            "notice": "A single observed member record does not prove the resource is exclusive; absent members are not inferred.",
        }
    return {
        "status": "scope_unverified",
        "case_id": case_id,
        "run_id": run_id,
        "alarm_display_member": alarm_display_member,
        "fault_owner": "unresolved",
        "shared_resources": [],
        "rejected_records": rejected,
        "errors": errors,
        "notice": "An alarm label alone cannot establish fault ownership or shared-resource topology.",
    }
