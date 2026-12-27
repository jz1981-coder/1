"""Auditable repeated-run stability analysis for Knife strategy outputs.

This module checks whether independently exported model sessions produce the same
operational first action, conditional branches, mechanism ranking and method choices.
It does not score whether those choices are physically correct.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from itertools import combinations
from statistics import mean
from typing import Any
import hashlib
import json
import re


DIGEST_RE = re.compile(r"^[0-9a-f]{64}$")
DIGEST_FIELDS = (
    "frozen_case_sha256",
    "engine_snapshot_sha256",
    "condition_prompt_sha256",
    "experiment_config_sha256",
    "tool_policy_sha256",
    "session_export_sha256",
    "output_sha256",
)
GLOBAL_CASE_IDENTITY_FIELDS = (
    "frozen_case_sha256",
    "engine_snapshot_sha256",
    "experiment_config_sha256",
    "tool_policy_sha256",
    "model_id",
    "runtime_version",
    "token_budget",
    "stopping_rule",
)
CONDITION_IDENTITY_FIELDS = (
    "frozen_case_sha256",
    "engine_snapshot_sha256",
    "condition_prompt_sha256",
    "experiment_config_sha256",
    "tool_policy_sha256",
    "model_id",
    "runtime_version",
    "token_budget",
    "stopping_rule",
    "session_origin",
)
INTERPRETATIONS = {"supports", "conflicts", "unresolved"}


def _nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _valid_digest(value: Any) -> bool:
    return isinstance(value, str) and DIGEST_RE.fullmatch(value) is not None


def _norm(value: Any) -> str:
    if not isinstance(value, str):
        return ""
    return " ".join(value.casefold().split())


def _signature_hash(value: Any) -> str:
    encoded = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _agreement(values: list[Any]) -> dict[str, Any]:
    hashes = [_signature_hash(value) for value in values]
    counts = Counter(hashes)
    total = len(hashes)
    pairs = total * (total - 1) // 2
    matching_pairs = sum(count * (count - 1) // 2 for count in counts.values())
    modal_count = max(counts.values(), default=0)
    return {
        "run_count": total,
        "unique_signature_count": len(counts),
        "modal_agreement": round(modal_count / total, 4) if total else 0.0,
        "pairwise_agreement": round(matching_pairs / pairs, 4) if pairs else 1.0,
        "all_identical": bool(total) and len(counts) == 1,
        "signature_counts": dict(sorted(counts.items())),
    }


def _validate_id_list(value: Any, field: str, prefix: str, errors: list[str],
                      allow_empty: bool = True) -> list[str]:
    if not isinstance(value, list):
        errors.append(f"{prefix}.{field} must be a list")
        return []
    if not allow_empty and not value:
        errors.append(f"{prefix}.{field} must not be empty")
    if any(not _nonempty(item) for item in value):
        errors.append(f"{prefix}.{field} must contain only non-empty strings")
    valid = [item for item in value if _nonempty(item)]
    if len(valid) != len(set(valid)):
        errors.append(f"{prefix}.{field} must not contain duplicates")
    return valid


def _branch_signature(request: dict[str, Any], mechanism_ids: list[str]) -> tuple[Any, ...]:
    branches = []
    for branch in request["expected_outcomes"]:
        effects = {}
        for row in branch.get("mechanism_effects", []):
            if isinstance(row, dict):
                effects[row["mechanism_id"]] = row["interpretation"]
        effects_signature = tuple((mid, effects.get(mid, "unresolved")) for mid in mechanism_ids)
        branches.append((
            _norm(branch["outcome"]),
            _norm(branch["next_path"]),
            effects_signature,
        ))
    return tuple(sorted(branches))


def _action_signature(request: dict[str, Any]) -> tuple[str, ...]:
    """Operational identity, excluding generated request/action IDs and prose rationale."""
    return (
        _norm(request["target_unknown"]),
        _norm(request["target_boundary"]),
        _norm(request.get("measure") or request.get("question")),
        _norm(request["source_type"]),
        _norm(request.get("state_window")),
        _norm(request.get("trigger_window")),
        _norm(request.get("work_state")),
    )


def _validate_selected_request(request: Any, mechanism_ids: list[str],
                               prefix: str, errors: list[str]) -> None:
    if not isinstance(request, dict):
        errors.append(f"{prefix} selected request must be an object")
        return
    for field in ("target_unknown", "target_boundary", "source_type"):
        if not _nonempty(request.get(field)):
            errors.append(f"{prefix}.selected_request.{field} must be non-empty")
    if not _nonempty(request.get("measure") or request.get("question")):
        errors.append(f"{prefix}.selected_request requires measure or question")
    branches = request.get("expected_outcomes")
    if not isinstance(branches, list) or len(branches) < 2:
        errors.append(f"{prefix}.selected_request requires at least two expected_outcomes")
        return
    for index, branch in enumerate(branches):
        bprefix = f"{prefix}.selected_request.expected_outcomes[{index}]"
        if not isinstance(branch, dict):
            errors.append(f"{bprefix} must be an object")
            continue
        if not _nonempty(branch.get("outcome")) or not _nonempty(branch.get("next_path")):
            errors.append(f"{bprefix} requires outcome and next_path")
        effects = branch.get("mechanism_effects", [])
        if not isinstance(effects, list):
            errors.append(f"{bprefix}.mechanism_effects must be a list")
            continue
        seen = set()
        for effect in effects:
            if not isinstance(effect, dict):
                errors.append(f"{bprefix}.mechanism_effects entries must be objects")
                continue
            mid = effect.get("mechanism_id")
            interpretation = effect.get("interpretation")
            if mid not in mechanism_ids:
                errors.append(f"{bprefix} references a mechanism outside ranked_mechanism_ids")
            if _nonempty(mid):
                if mid in seen:
                    errors.append(f"{bprefix} repeats mechanism {mid!r}")
                seen.add(mid)
            if interpretation not in INTERPRETATIONS:
                errors.append(f"{bprefix} has invalid interpretation for {mid!r}")


def _kendall_agreement(left: list[str], right: list[str]) -> float:
    if set(left) != set(right):
        return 0.0
    if len(left) < 2:
        return 1.0
    left_pos = {value: index for index, value in enumerate(left)}
    right_pos = {value: index for index, value in enumerate(right)}
    concordant = 0
    discordant = 0
    for a, b in combinations(left, 2):
        same = (left_pos[a] - left_pos[b]) * (right_pos[a] - right_pos[b]) > 0
        if same:
            concordant += 1
        else:
            discordant += 1
    total = concordant + discordant
    return concordant / total if total else 1.0


def _rank_stability(rankings: list[list[str]]) -> dict[str, Any]:
    pairs = [_kendall_agreement(left, right) for left, right in combinations(rankings, 2)]
    top = Counter(ranking[0] for ranking in rankings if ranking)
    return {
        "run_count": len(rankings),
        "top_ranked_mechanism_agreement": round(max(top.values(), default=0) / len(rankings), 4),
        "mean_pairwise_kendall_agreement": round(mean(pairs), 4) if pairs else 1.0,
        "all_rankings_identical": bool(rankings) and all(row == rankings[0] for row in rankings),
    }


def evaluate_replay_stability(records: list[dict[str, Any]],
                              minimum_replicates: int = 3) -> dict[str, Any]:
    """Validate isolated-session metadata and quantify within-condition stability.

    Session IDs and export hashes are supplied by the runtime/export process. This
    function detects reuse and inconsistent metadata; it cannot authenticate the
    provider or prove that a claimed fresh session was genuinely isolated.
    """
    if not isinstance(records, list) or not records:
        return {"status": "rejected", "errors": ["records must be a non-empty list"]}
    if not isinstance(minimum_replicates, int) or isinstance(minimum_replicates, bool) or minimum_replicates < 3:
        return {"status": "rejected", "errors": ["minimum_replicates must be an integer of at least 3"]}

    errors: list[str] = []
    seen_run_ids: set[str] = set()
    seen_session_ids: set[str] = set()
    grouped: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    global_case_identity: dict[str, tuple[Any, ...]] = {}
    condition_identity: dict[tuple[str, str], tuple[Any, ...]] = {}
    replicate_keys: set[tuple[str, str, int]] = set()

    for index, row in enumerate(records):
        prefix = f"records[{index}]"
        if not isinstance(row, dict):
            errors.append(f"{prefix} must be an object")
            continue
        case_id, condition = row.get("case_id"), row.get("condition")
        if not _nonempty(case_id) or not _nonempty(condition):
            errors.append(f"{prefix}.case_id and condition must be non-empty")
            continue
        replicate = row.get("replicate")
        if not isinstance(replicate, int) or isinstance(replicate, bool) or replicate < 1:
            errors.append(f"{prefix}.replicate must be a positive integer")
            continue
        key = (case_id, condition, replicate)
        if key in replicate_keys:
            errors.append(f"{prefix} duplicates case/condition/replicate {key}")
        replicate_keys.add(key)

        for field in ("run_id", "session_id", "session_origin", "model_id", "runtime_version", "stopping_rule"):
            if not _nonempty(row.get(field)):
                errors.append(f"{prefix}.{field} must be non-empty")
        run_id, session_id = row.get("run_id"), row.get("session_id")
        if _nonempty(run_id):
            if run_id in seen_run_ids:
                errors.append(f"{prefix}.run_id is not unique")
            seen_run_ids.add(run_id)
        if _nonempty(session_id):
            if session_id in seen_session_ids:
                errors.append(f"{prefix}.session_id is not unique; repeated runs must use separate sessions")
            seen_session_ids.add(session_id)

        for field in DIGEST_FIELDS:
            if not _valid_digest(row.get(field)):
                errors.append(f"{prefix}.{field} must be a lowercase SHA-256 digest")
        if not isinstance(row.get("token_budget"), int) or isinstance(row.get("token_budget"), bool) or row.get("token_budget", 0) <= 0:
            errors.append(f"{prefix}.token_budget must be a positive integer")

        isolation = row.get("session_isolation_attestation")
        if not isinstance(isolation, dict):
            errors.append(f"{prefix}.session_isolation_attestation must be an object")
        else:
            if isolation.get("fresh_session") is not True:
                errors.append(f"{prefix} must attest fresh_session=true")
            if isolation.get("prior_run_outputs_visible") is not False:
                errors.append(f"{prefix} must attest prior_run_outputs_visible=false")
            if isolation.get("answer_key_visible") is not False:
                errors.append(f"{prefix} must attest answer_key_visible=false")

        identity = tuple(row.get(field) for field in GLOBAL_CASE_IDENTITY_FIELDS)
        prior_global = global_case_identity.setdefault(case_id, identity)
        if prior_global != identity:
            errors.append(f"{prefix} changed frozen case, Engine snapshot or common runtime configuration")
        scoped = tuple(row.get(field) for field in CONDITION_IDENTITY_FIELDS)
        prior_scoped = condition_identity.setdefault((case_id, condition), scoped)
        if prior_scoped != scoped:
            errors.append(f"{prefix} changed prompt or runtime configuration within one condition")

        mechanism_ids = _validate_id_list(
            row.get("ranked_mechanism_ids"), "ranked_mechanism_ids", prefix, errors, allow_empty=False
        )
        retrieved = _validate_id_list(
            row.get("retrieved_operator_ids"), "retrieved_operator_ids", prefix, errors
        )
        applied = _validate_id_list(
            row.get("applied_operator_ids"), "applied_operator_ids", prefix, errors
        )
        if not set(applied).issubset(set(retrieved)):
            errors.append(f"{prefix}.applied_operator_ids must be a subset of retrieved_operator_ids")

        requests = row.get("requests")
        selected_id = row.get("selected_request_id")
        if not isinstance(requests, list) or not requests or not _nonempty(selected_id):
            errors.append(f"{prefix} requires requests and selected_request_id")
            selected = None
        else:
            matches = [request for request in requests
                       if isinstance(request, dict) and request.get("request_id") == selected_id]
            if len(matches) != 1:
                errors.append(f"{prefix}.selected_request_id must identify exactly one request")
                selected = None
            else:
                selected = matches[0]
                _validate_selected_request(selected, mechanism_ids, prefix, errors)

        if selected is not None and mechanism_ids:
            try:
                action_signature = _action_signature(selected)
                branch_signature = _branch_signature(selected, mechanism_ids)
            except (KeyError, TypeError):
                errors.append(f"{prefix} selected action cannot be canonicalized")
                action_signature, branch_signature = (), ()
        else:
            action_signature, branch_signature = (), ()

        grouped[(case_id, condition)].append({
            "replicate": replicate,
            "action_signature": action_signature,
            "branch_signature": branch_signature,
            "ranked_mechanism_ids": mechanism_ids,
            "retrieved_operator_ids": tuple(sorted(retrieved)),
            "applied_operator_ids": tuple(sorted(applied)),
        })

    if errors:
        return {"status": "rejected", "errors": errors}

    results = []
    for (case_id, condition), rows in sorted(grouped.items()):
        rows.sort(key=lambda row: row["replicate"])
        if len(rows) < minimum_replicates:
            errors.append(f"{case_id}/{condition} has {len(rows)} runs; requires {minimum_replicates}")
            continue
        rankings = [row["ranked_mechanism_ids"] for row in rows]
        candidate_sets = {frozenset(ranking) for ranking in rankings}
        if len(candidate_sets) != 1:
            errors.append(f"{case_id}/{condition} changed the Engine mechanism set across repeated runs")
            continue

        action = _agreement([row["action_signature"] for row in rows])
        branches = _agreement([row["branch_signature"] for row in rows])
        retrieval = _agreement([row["retrieved_operator_ids"] for row in rows])
        applications = _agreement([row["applied_operator_ids"] for row in rows])
        ranking = _rank_stability(rankings)
        stable = all((
            action["all_identical"],
            branches["all_identical"],
            ranking["all_rankings_identical"],
            retrieval["all_identical"],
            applications["all_identical"],
        ))
        results.append({
            "case_id": case_id,
            "condition": condition,
            "replicate_count": len(rows),
            "primary_action": action,
            "conditional_branches": branches,
            "mechanism_ranking": ranking,
            "operator_retrieval": retrieval,
            "operator_application": applications,
            "strict_stability_pass": stable,
        })

    if errors:
        return {"status": "rejected", "errors": errors}
    if not results:
        return {"status": "rejected", "errors": ["no complete repeated-run groups to evaluate"]}

    return {
        "status": "evaluated",
        "protocol_version": "knife_replay_stability_v1",
        "case_condition_groups": len(results),
        "strict_stability_pass_groups": sum(row["strict_stability_pass"] for row in results),
        "results": results,
        "limitations": [
            "Stability is not diagnostic accuracy or proof of physical causal correctness.",
            "Session IDs, export hashes and isolation attestations are metadata; this validator cannot authenticate provider-side session isolation.",
            "Identical first actions can still be consistently wrong; root-cause accuracy requires a separately frozen, blind answer reveal.",
            "A single model/runtime cannot substitute for independent target-runtime replication.",
        ],
    }
