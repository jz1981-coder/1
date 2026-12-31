"""Ordered host-side Engine build pipeline and Engine -> Knife handoff.

This is an orchestration boundary, not an Engine reasoning model. A host-injected
Engine backend produces exact response bytes; the RuntimeExecutionGateway
captures and validates them. Formal registration is a host action, candidate
view construction is a separate host-owned D1-D7 step, and Knife is injected.
"""
from __future__ import annotations
import copy
import hashlib
import json
from typing import Any, Callable

from execution_completeness import REQUIRED_BUILD_STEPS
from runtime_execution_gateway import RuntimeExecutionGateway, Receipt
from candidate_view_contract import validate_candidate_payload, validate_candidate_view_events


class EngineBuildError(RuntimeError):
    pass


class EngineStageOrderError(EngineBuildError):
    pass


class EngineStageRejected(EngineBuildError):
    def __init__(self, stage_id: str, receipt: Receipt) -> None:
        self.stage_id = stage_id
        self.receipt = receipt
        reason = receipt.body.get("verification", {}).get("reason", "contract not verified")
        super().__init__(f"{stage_id} rejected by host stage contract: {reason}")


class CandidateCapacityConflict(EngineBuildError):
    """D1-D7 main view cannot legally represent the complete generated main pool."""
    def __init__(self, case_id: str, candidate_row_ids: list[str],
                 artifact_ref: str | None = None) -> None:
        self.case_id = case_id
        self.candidate_row_ids = list(candidate_row_ids)
        self.artifact_ref = artifact_ref
        super().__init__(
            f"candidate_capacity_conflict for {case_id}: "
            f"{len(candidate_row_ids)} main candidate rows require full trace preservation"
        )


def _canonical(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


class EngineBuildCoordinator:
    """Enforce the Engine 16-stage build order and the Engine -> Knife handoff."""

    def __init__(self, *, gateway: RuntimeExecutionGateway,
                 engine_stage_backend: Callable[[dict[str, Any]], bytes],
                 host_interface_requirements: dict[str, Any] | None = None) -> None:
        if not isinstance(gateway, RuntimeExecutionGateway):
            raise TypeError("RuntimeExecutionGateway is required")
        if not callable(engine_stage_backend):
            raise TypeError("host-injected engine_stage_backend callable required")
        self.gateway = gateway
        self.engine_stage_backend = engine_stage_backend
        self.host_interface_requirements = copy.deepcopy(host_interface_requirements)
        self._candidate_view_status = "not_committed"
        self._candidate_snapshot_ref: str | None = None
        self._candidate_capacity_conflict: dict[str, Any] | None = None

    @property
    def verified_outputs(self) -> dict[str, dict[str, Any]]:
        return self.gateway._contract_validated_stage_outputs

    @property
    def verified_output_refs(self) -> dict[str, str]:
        return self.gateway._contract_validated_stage_output_refs

    def _prefix_length(self) -> int:
        completed = set(self.verified_outputs)
        n = 0
        for stage_id in REQUIRED_BUILD_STEPS:
            if stage_id not in completed:
                break
            if REQUIRED_BUILD_STEPS.index(stage_id) != n:
                raise EngineBuildError("verified stage set is not a sequential prefix")
            n += 1
        if completed != set(REQUIRED_BUILD_STEPS[:n]):
            raise EngineBuildError("verified stage set contains a missing predecessor")
        return n

    @property
    def next_stage(self) -> str | None:
        n = self._prefix_length()
        return REQUIRED_BUILD_STEPS[n] if n < len(REQUIRED_BUILD_STEPS) else None

    @property
    def build_complete(self) -> bool:
        return self.next_stage is None

    def _require_next(self, stage_id: str) -> None:
        if stage_id != self.next_stage:
            raise EngineStageOrderError(
                f"expected Engine stage {self.next_stage!r}; received {stage_id!r}"
            )

    def _refs(self, stage_id: str, sequence: int) -> tuple[str, str]:
        root = f"host://{self.gateway.run_id}/stage/{sequence:06d}/{stage_id}"
        return root + "/request", root + "/response"

    def run_stage(self, *, stage_id: str, task_input: Any) -> Receipt:
        """Execute one model-owned stage; do not allow the model to register IDs."""
        self._require_next(stage_id)
        if stage_id == "formal_registration":
            raise EngineStageOrderError(
                "formal_registration is a host store action; use register_formal_identities"
            )
        request = {
            "request_version": "engine_stage_request_v0.1",
            "run_id": self.gateway.run_id,
            "stage_id": stage_id,
            "task_input": task_input,
            "prior_contract_outputs": copy.deepcopy(self.verified_outputs),
            "host_contract_output_refs": copy.deepcopy(self.verified_output_refs),
        }
        input_bytes = _canonical(request)
        sequence = self.gateway._sequence + 1
        input_ref, output_ref = self._refs(stage_id, sequence)
        output_bytes = self.engine_stage_backend(request)
        if not isinstance(output_bytes, bytes):
            raise TypeError("Engine stage backend must return exact response bytes")
        receipt = self.gateway.capture_stage(
            stage_id=stage_id, input_bytes=input_bytes, output_bytes=output_bytes,
            input_ref=input_ref, output_ref=output_ref,
            verifier_context={"host_interface_requirements": copy.deepcopy(self.host_interface_requirements)}
            if self.host_interface_requirements is not None else None,
        )
        if receipt.body.get("contract_status") != "verified":
            raise EngineStageRejected(stage_id, receipt)
        return receipt

    def run_build_pipeline(
        self, *, case_id: str, idempotency_key_prefix: str,
        task_input_provider: Callable[[str, dict[str, Any], dict[str, str]], Any],
        candidate_view_builder: Callable[[dict[str, Any], dict[str, Any], str], list[dict[str, Any]]] | None = None,
        candidate_view_idempotency_key: str | None = None,
        capacity_conflict_recorder: Callable[[dict[str, Any], dict[str, Any], str], dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """Drive the complete ordered Engine build; host actions remain host-owned.

        The provider receives deep copies of only the currently verified prefix.
        formal_registration is never sent to the model backend. Candidate-view
        commit is optional and explicit; without it, this method reports the
        build as complete but keeps Knife handoff blocked.
        """
        if not isinstance(case_id, str) or not case_id.strip():
            raise ValueError("host case_id is required")
        if not isinstance(idempotency_key_prefix, str) or not idempotency_key_prefix.strip():
            raise ValueError("host idempotency_key_prefix is required")
        if not callable(task_input_provider):
            raise TypeError("host task_input_provider callable required")
        stage_receipts: list[Receipt] = []
        registration_receipts: list[Receipt] = []
        while self.next_stage is not None:
            stage_id = self.next_stage
            if stage_id == "formal_registration":
                registration_receipts = self.register_formal_identities(
                    case_id=case_id,
                    idempotency_key_prefix=idempotency_key_prefix,
                )
                continue
            task_input = task_input_provider(
                stage_id,
                copy.deepcopy(self.verified_outputs),
                copy.deepcopy(self.verified_output_refs),
            )
            stage_receipts.append(self.run_stage(stage_id=stage_id, task_input=task_input))

        result: dict[str, Any] = {
            "run_id": self.gateway.run_id,
            "build_status": "structural_pipeline_complete",
            "semantic_status": "not_assessed",
            "next_stage": None,
            "model_stage_receipt_ids": [x.body["receipt_id"] for x in stage_receipts],
            "registration_receipt_ids": [
                x.body["receipt_id"] for x in registration_receipts
            ],
            "candidate_view_status": (
                "candidate_view_pending"
                if self._candidate_view_status == "not_committed"
                else self._candidate_view_status
            ),
            "knife_handoff_status": "blocked_until_candidate_view_commit",
            "manifest": self.gateway.build_manifest(),
        }
        if candidate_view_builder is not None:
            if not candidate_view_idempotency_key:
                raise ValueError("candidate_view_idempotency_key required with candidate_view_builder")
            candidate_view = self.commit_candidate_view_snapshot(
                case_id=case_id,
                candidate_view_builder=candidate_view_builder,
                idempotency_key=candidate_view_idempotency_key,
                capacity_conflict_recorder=capacity_conflict_recorder,
            )
            result["candidate_view"] = candidate_view
            result["candidate_view_status"] = candidate_view["candidate_view_status"]
            result["knife_handoff_status"] = (
                "ready_for_host_resolved_handoff"
                if candidate_view["candidate_view_status"] == "ready"
                else "blocked_candidate_capacity_conflict"
            )
        return result

    def register_formal_identities(self, *, case_id: str,
                                   idempotency_key_prefix: str) -> list[Receipt]:
        """Register every same-run E8 map_existing/create_new decision exactly once."""
        self._require_next("formal_registration")
        identity_output = self.verified_outputs.get("identity_resolution")
        identity_ref = self.verified_output_refs.get("identity_resolution")
        if not isinstance(identity_output, dict) or not isinstance(identity_ref, str):
            raise EngineBuildError("same-run verified identity_resolution is required")
        decisions = identity_output.get("decisions")
        if not isinstance(decisions, list):
            raise EngineBuildError("identity_resolution decisions must be explicit")
        eligible: list[str] = []
        for item in decisions:
            if not isinstance(item, dict):
                raise EngineBuildError("identity_resolution contains a malformed decision")
            if item.get("status") in ("map_existing", "create_new"):
                claim_id = item.get("claim_id")
                if not isinstance(claim_id, str) or not claim_id.strip() or claim_id in eligible:
                    raise EngineBuildError("registrable claim IDs must be non-empty and unique")
                eligible.append(claim_id)

        if not eligible:
            request = {"case_id": case_id, "identity_resolution_output_ref": identity_ref,
                       "registrable_claim_ids": []}
            output = {"stage_id": "formal_registration",
                      "identity_resolution_output_ref": identity_ref,
                      "registrations": [],
                      "empty_reason": "all same-run identity decisions are blocked or no claims were produced"}
            input_bytes = _canonical(request)
            sequence = self.gateway._sequence + 1
            input_ref, output_ref = self._refs("formal_registration", sequence)
            receipt = self.gateway.capture_stage(
                stage_id="formal_registration", input_bytes=input_bytes,
                output_bytes=_canonical(output), input_ref=input_ref, output_ref=output_ref,
            )
            if receipt.body.get("contract_status") != "verified":
                raise EngineStageRejected("formal_registration", receipt)
            return [receipt]

        receipts: list[Receipt] = []
        for index, claim_id in enumerate(eligible, 1):
            receipts.append(self.gateway.register_formal_identity(
                case_id=case_id,
                claim_id=claim_id,
                idempotency_key=f"{idempotency_key_prefix}:{claim_id}",
                input_ref=f"host://{self.gateway.run_id}/formal-registration/{index:04d}/request",
            ))
        if receipts[-1].body.get("contract_status") != "verified":
            raise EngineStageRejected("formal_registration", receipts[-1])
        return receipts

    def commit_candidate_view_snapshot(
        self, *, case_id: str,
        candidate_view_builder: Callable[[dict[str, Any], dict[str, Any], str], list[dict[str, Any]]],
        idempotency_key: str,
        capacity_conflict_recorder: Callable[[dict[str, Any], dict[str, Any], str], dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """Commit D1-D7, or block explicitly on candidate_capacity_conflict.

        D1-D7 main views are capped at five rows. If a complete, legal view
        cannot represent the main G1-G8 pool, the host must persist the entire
        pool plus state updates in its immutable artifact store. No row is
        silently truncated or forced into a jointly_required aggregate.
        """
        if not self.build_complete:
            raise EngineBuildError(f"candidate view blocked; next Engine stage is {self.next_stage}")
        if self._candidate_view_status != "not_committed":
            raise EngineBuildError(
                f"candidate view already resolved as {self._candidate_view_status}; start a new diagnostic cycle"
            )
        event_store = self.gateway._runtime_event_store
        if event_store is None:
            raise EngineBuildError("trusted append-only runtime_event_store is required")
        if not callable(candidate_view_builder):
            raise TypeError("trusted host candidate_view_builder required")
        pool = self.verified_outputs.get("candidate_pool_generation")
        updates = self.verified_outputs.get("candidate_pool_state_update")
        if not isinstance(pool, dict) or not isinstance(updates, dict):
            raise EngineBuildError("verified G1-G8 pool and state-update outputs are required")
        pool_rows = pool.get("candidate_rows")
        if not isinstance(pool_rows, list):
            raise EngineBuildError("verified candidate pool must contain candidate_rows")
        main_ids = sorted(
            row.get("candidate_row_id") for row in pool_rows
            if isinstance(row, dict) and row.get("seat") == "main"
            and isinstance(row.get("candidate_row_id"), str)
        )
        bench_ids = sorted(
            row.get("candidate_row_id") for row in pool_rows
            if isinstance(row, dict) and row.get("seat") == "bench"
            and isinstance(row.get("candidate_row_id"), str)
        )
        if len(main_ids) + len(bench_ids) != len(pool_rows) or len(set(main_ids+bench_ids)) != len(pool_rows):
            raise EngineBuildError("candidate pool contains malformed/unclassified/duplicated row identities")

        proposed = candidate_view_builder(pool, updates, case_id)
        if not isinstance(proposed, (list, tuple)) or len(proposed) != 2:
            raise EngineBuildError("candidate_view_builder must return exactly two paired D1-D7 events")
        proposed = list(proposed)
        if any(not isinstance(x, dict) for x in proposed):
            raise EngineBuildError("candidate-view event pair contains a non-object")
        if (proposed[0].get("event_type") != "state_re_evaluated"
                or proposed[1].get("event_type") not in {
                    "candidate_view_snapshot_created", "candidate_view_rebuilt"
                }
                or any(x.get("actor_module") != "engine" for x in proposed)):
            raise EngineBuildError("D1-D7 pair must be Engine state_re_evaluated then candidate snapshot")
        snapshot = proposed[1].get("payload")
        if not isinstance(snapshot, dict) or snapshot.get("case_id") != case_id:
            raise EngineBuildError("candidate snapshot must bind requested case_id")

        # These two fields are source-provenance metadata outside the D7
        # semantic projection. They must enumerate every main and bench row,
        # even when multiple pool rows are lawfully represented by one D1 AND row.
        if (snapshot.get("source_candidate_pool_row_ids") != main_ids
                or snapshot.get("source_bench_candidate_row_ids") != bench_ids):
            return self._record_candidate_capacity_conflict(
                case_id=case_id, pool=pool, updates=updates,
                main_ids=main_ids, bench_ids=bench_ids,
                recorder=capacity_conflict_recorder,
                reason="D1-D7 source row map is incomplete or mismatched",
            )

        expected_members: set[tuple[str, str]] = set()
        for row in pool_rows:
            if not isinstance(row, dict) or row.get("seat") != "main":
                continue
            members = row.get("member_registrations")
            if not isinstance(members, list):
                raise EngineBuildError("main candidate row member_registrations is malformed")
            for member in members:
                if isinstance(member, dict):
                    pair = (member.get("mechanism_id"), member.get("registration_id"))
                    if all(isinstance(x, str) and x.strip() for x in pair):
                        expected_members.add(pair)
        view_members: set[tuple[str, str]] = set()
        view_rows = snapshot.get("rows")
        if isinstance(view_rows, list):
            for row in view_rows:
                if not isinstance(row, dict) or not isinstance(row.get("member_registrations"), list):
                    continue
                for member in row["member_registrations"]:
                    if isinstance(member, dict):
                        pair = (member.get("mechanism_id"), member.get("registration_id"))
                        if all(isinstance(x, str) and x.strip() for x in pair):
                            view_members.add(pair)
        if expected_members - view_members:
            return self._record_candidate_capacity_conflict(
                case_id=case_id, pool=pool, updates=updates,
                main_ids=main_ids, bench_ids=bench_ids,
                recorder=capacity_conflict_recorder,
                reason="D1-D7 view does not represent every main-pool registration",
            )

        errors = validate_candidate_payload(snapshot, where="engine_candidate_snapshot")
        capacity_errors = [e for e in errors if "main candidate rows exceed L0 |C|<=5" in e]
        other_errors = [e for e in errors if e not in capacity_errors]
        if capacity_errors and not other_errors:
            return self._record_candidate_capacity_conflict(
                case_id=case_id, pool=pool, updates=updates,
                main_ids=main_ids, bench_ids=bench_ids,
                recorder=capacity_conflict_recorder,
                reason="D1-D7 main candidate view exceeds the five-row display limit",
            )
        if errors:
            raise EngineBuildError("D1-D7 payload rejected: " + "; ".join(errors))
        errors = validate_candidate_view_events(event_store.list_events() + proposed)
        if errors:
            raise EngineBuildError("D1-D7 lineage rejected: " + "; ".join(errors))
        stored = event_store.append_batch(proposed, idempotency_key=idempotency_key)
        self._candidate_view_status = "ready"
        self._candidate_snapshot_ref = snapshot.get("snapshot_id")
        self._candidate_capacity_conflict = None
        return {
            "case_id": case_id, "candidate_view_status": "ready",
            "candidate_snapshot_ref": snapshot.get("snapshot_id"),
            "candidate_count": snapshot.get("candidate_count"),
            "event_ids": [x["event_id"] for x in stored],
            "d1_d7_payload_verified": True, "semantic_truth": "not_assessed",
        }

    def _record_candidate_capacity_conflict(
        self, *, case_id: str, pool: dict[str, Any], updates: dict[str, Any],
        main_ids: list[str], bench_ids: list[str],
        recorder: Callable[[dict[str, Any], dict[str, Any], str], dict[str, Any]] | None,
        reason: str,
    ) -> dict[str, Any]:
        self._candidate_view_status = "candidate_capacity_conflict"
        self._candidate_snapshot_ref = None
        self._candidate_capacity_conflict = {
            "case_id": case_id, "main_candidate_row_ids": main_ids,
            "bench_candidate_row_ids": bench_ids, "reason": reason,
        }
        if not callable(recorder):
            raise CandidateCapacityConflict(case_id, main_ids)
        payload = {"case_id": case_id, "candidate_pool_generation": pool,
                   "candidate_pool_state_update": updates}
        payload_sha256 = hashlib.sha256(_canonical(payload)).hexdigest()
        receipt = recorder(pool, updates, case_id)
        if not isinstance(receipt, dict):
            raise EngineBuildError("capacity_conflict_recorder must return a host artifact receipt")
        artifact_ref = receipt.get("artifact_ref")
        if not isinstance(artifact_ref, str) or not artifact_ref.strip():
            raise EngineBuildError("capacity conflict artifact_ref is required")
        if receipt.get("pool_payload_sha256") != payload_sha256:
            raise EngineBuildError("capacity conflict artifact digest does not bind the full pool/update payload")
        if receipt.get("main_candidate_row_ids") != main_ids:
            raise EngineBuildError("capacity conflict artifact omitted/reordered main candidate IDs")
        if receipt.get("bench_candidate_row_ids") != bench_ids:
            raise EngineBuildError("capacity conflict artifact omitted/reordered bench candidate IDs")
        self._candidate_capacity_conflict.update({
            "artifact_ref": artifact_ref, "pool_payload_sha256": payload_sha256,
        })
        return {
            "case_id": case_id, "candidate_view_status": "candidate_capacity_conflict",
            "candidate_capacity_conflict": True, "candidate_snapshot_ref": None,
            "full_candidate_pool_artifact_ref": artifact_ref,
            "pool_payload_sha256": payload_sha256,
            "main_candidate_count": len(main_ids),
            "main_candidate_row_ids": main_ids, "bench_candidate_row_ids": bench_ids,
            "reason": reason, "d1_d7_payload_verified": False,
            "knife_handoff_blocked": True, "semantic_truth": "not_assessed",
        }

    def build_knife_handoff(self, *, state_packet_ref: str,
                            resolve_state_packet: Callable[[str], dict[str, Any]],
                            resolve_axis_source: Callable[[dict[str, str], str], str],
                            resolve_knowledge_refs: Callable[[dict[str, str]], list[str]]) -> dict[str, Any]:
        if not self.build_complete:
            raise EngineBuildError(f"Knife handoff blocked; next Engine stage is {self.next_stage}")
        if self._candidate_view_status != "ready" or not self._candidate_snapshot_ref:
            if self._candidate_view_status == "candidate_capacity_conflict":
                conflict = self._candidate_capacity_conflict or {}
                raise CandidateCapacityConflict(
                    conflict.get("case_id", "unknown"),
                    conflict.get("main_candidate_row_ids", []),
                    conflict.get("artifact_ref"),
                )
            raise EngineBuildError("Knife handoff blocked until the current D1-D7 candidate view is committed")
        if self.gateway._registration_store is None or self.gateway._runtime_event_store is None:
            raise EngineBuildError("trusted registration_store and runtime_event_store are required")
        from engine_knife_handoff import build_engine_knife_handoff_from_trusted_state
        handoff = build_engine_knife_handoff_from_trusted_state(
            state_packet_ref=state_packet_ref,
            resolve_state_packet=resolve_state_packet,
            event_store=self.gateway._runtime_event_store,
            registration_store=self.gateway._registration_store,
            resolve_axis_source=resolve_axis_source,
            resolve_knowledge_refs=resolve_knowledge_refs,
        )
        attestation = handoff.get("engine_source_attestation", {})
        if attestation.get("candidate_snapshot_ref") != self._candidate_snapshot_ref:
            raise EngineBuildError("Knife handoff snapshot does not match the current committed D1-D7 view")
        return handoff

    def run_knife(self, *, engine_handoff: dict[str, Any],
                  knife_cycle_coordinator: Any,
                  reasoning_backend: Callable[[dict[str, Any]], dict[str, Any]],
                  idempotency_key: str) -> dict[str, Any]:
        if not self.build_complete:
            raise EngineBuildError(f"Knife reasoning blocked; next Engine stage is {self.next_stage}")
        if self._candidate_view_status != "ready" or not self._candidate_snapshot_ref:
            if self._candidate_view_status == "candidate_capacity_conflict":
                conflict = self._candidate_capacity_conflict or {}
                raise CandidateCapacityConflict(
                    conflict.get("case_id", "unknown"),
                    conflict.get("main_candidate_row_ids", []),
                    conflict.get("artifact_ref"),
                )
            raise EngineBuildError("Knife reasoning blocked until the current D1-D7 candidate view is committed")
        attestation = engine_handoff.get("engine_source_attestation", {})
        if attestation.get("candidate_snapshot_ref") != self._candidate_snapshot_ref:
            raise EngineBuildError("Knife handoff does not refer to the current committed D1-D7 snapshot")
        if getattr(knife_cycle_coordinator, "_store", None) is not self.gateway._runtime_event_store:
            raise EngineBuildError("Knife coordinator must share this verified runtime event store")
        from knife_reasoning_orchestrator import run_knife_reasoning_cycle
        return run_knife_reasoning_cycle(
            coordinator=knife_cycle_coordinator, engine_handoff=engine_handoff,
            reasoning_backend=reasoning_backend, idempotency_key=idempotency_key,
        )
