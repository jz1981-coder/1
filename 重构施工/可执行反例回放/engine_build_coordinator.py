"""Ordered host-side Engine build pipeline and Engine -> Knife handoff.

This is an orchestration boundary, not an Engine reasoning model. A host-injected
Engine backend produces exact response bytes; the RuntimeExecutionGateway
captures and validates them. Formal registration is a host action, candidate
view construction is a separate host-owned D1-D7 step, and Knife is injected.
"""
from __future__ import annotations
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


def _canonical(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


class EngineBuildCoordinator:
    """Enforce the Engine 16-stage build order and the Engine -> Knife handoff."""

    def __init__(self, *, gateway: RuntimeExecutionGateway,
                 engine_stage_backend: Callable[[dict[str, Any]], bytes]) -> None:
        if not isinstance(gateway, RuntimeExecutionGateway):
            raise TypeError("RuntimeExecutionGateway is required")
        if not callable(engine_stage_backend):
            raise TypeError("host-injected engine_stage_backend callable required")
        self.gateway = gateway
        self.engine_stage_backend = engine_stage_backend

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
            "prior_contract_outputs": dict(self.verified_outputs),
            "host_contract_output_refs": dict(self.verified_output_refs),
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
        )
        if receipt.body.get("contract_status") != "verified":
            raise EngineStageRejected(stage_id, receipt)
        return receipt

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

    def commit_candidate_view_snapshot(self, *, case_id: str,
                                       candidate_view_builder: Callable[
                                           [dict[str, Any], dict[str, Any], str], list[dict[str, Any]]
                                       ],
                                       idempotency_key: str) -> dict[str, Any]:
        """Commit a separately built D1-D7 snapshot; never cast G1-G8 pool rows as view rows."""
        if not self.build_complete:
            raise EngineBuildError(f"candidate view blocked; next Engine stage is {self.next_stage}")
        event_store = self.gateway._runtime_event_store
        if event_store is None:
            raise EngineBuildError("trusted append-only runtime_event_store is required")
        if not callable(candidate_view_builder):
            raise TypeError("trusted host candidate_view_builder required")
        pool = self.verified_outputs.get("candidate_pool_generation")
        updates = self.verified_outputs.get("candidate_pool_state_update")
        if not isinstance(pool, dict) or not isinstance(updates, dict):
            raise EngineBuildError("verified G1-G8 pool and state-update outputs are required")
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
        errors = validate_candidate_payload(snapshot, where="engine_candidate_snapshot")
        if errors:
            raise EngineBuildError("D1-D7 payload rejected: " + "; ".join(errors))
        errors = validate_candidate_view_events(event_store.list_events() + proposed)
        if errors:
            raise EngineBuildError("D1-D7 lineage rejected: " + "; ".join(errors))
        stored = event_store.append_batch(proposed, idempotency_key=idempotency_key)
        return {
            "case_id": case_id,
            "candidate_snapshot_ref": snapshot.get("snapshot_id"),
            "candidate_count": snapshot.get("candidate_count"),
            "event_ids": [x["event_id"] for x in stored],
            "d1_d7_payload_verified": True,
            "semantic_truth": "not_assessed",
        }

    def build_knife_handoff(self, *, state_packet_ref: str,
                            resolve_state_packet: Callable[[str], dict[str, Any]],
                            resolve_axis_source: Callable[[dict[str, str], str], str],
                            resolve_knowledge_refs: Callable[[dict[str, str]], list[str]]) -> dict[str, Any]:
        if not self.build_complete:
            raise EngineBuildError(f"Knife handoff blocked; next Engine stage is {self.next_stage}")
        if self.gateway._registration_store is None or self.gateway._runtime_event_store is None:
            raise EngineBuildError("trusted registration_store and runtime_event_store are required")
        from engine_knife_handoff import build_engine_knife_handoff_from_trusted_state
        return build_engine_knife_handoff_from_trusted_state(
            state_packet_ref=state_packet_ref,
            resolve_state_packet=resolve_state_packet,
            event_store=self.gateway._runtime_event_store,
            registration_store=self.gateway._registration_store,
            resolve_axis_source=resolve_axis_source,
            resolve_knowledge_refs=resolve_knowledge_refs,
        )

    def run_knife(self, *, engine_handoff: dict[str, Any],
                  knife_cycle_coordinator: Any,
                  reasoning_backend: Callable[[dict[str, Any]], dict[str, Any]],
                  idempotency_key: str) -> dict[str, Any]:
        if not self.build_complete:
            raise EngineBuildError(f"Knife reasoning blocked; next Engine stage is {self.next_stage}")
        if getattr(knife_cycle_coordinator, "_store", None) is not self.gateway._runtime_event_store:
            raise EngineBuildError("Knife coordinator must share this verified runtime event store")
        from knife_reasoning_orchestrator import run_knife_reasoning_cycle
        return run_knife_reasoning_cycle(
            coordinator=knife_cycle_coordinator, engine_handoff=engine_handoff,
            reasoning_backend=reasoning_backend, idempotency_key=idempotency_key,
        )
