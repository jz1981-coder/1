"""Host-side coordinator for Knife plans and one Engine <-> Knife diagnostic cycle.

New Knife plans should enter through submit_knife_prediction_plan, which
validates Knife-owned prediction derivation and discrimination before recording.

This module only coordinates receipts and immutable event references. It does
not infer mechanisms, judge evidence, promote candidates, or decide root cause.
A trusted Engine-owned adjudicator must be injected by the host. Without one,
the coordinator fails closed before reading injection; previously committed
Knife facts remain in the append-only ledger for audit.
"""
from __future__ import annotations

from typing import Any, Callable, Iterable
import hashlib
import json

from runtime_event_store import SQLiteRuntimeEventStore
from engine_evidence_adjudicator import adjudicate_cycle_evidence as build_cycle_evidence_judgements
from cross_round_evidence_ledger import aggregate_cross_round_evidence


class CycleCoordinationError(RuntimeError):
    """Raised when a diagnostic cycle cannot safely advance."""


EngineCycleExecutor = Callable[
    [list[dict[str, Any]], str, str],
    Iterable[dict[str, Any]],
]

_ENGINE_CYCLE_EVENT_TYPES = {
    "reading_effectiveness_reviewed",
    "dual_layer_reordered",
    "full_matrix_snapshotted",
    "candidate_interaction_reviewed",
    "state_re_evaluated",
    "candidate_view_snapshot_created",
    "candidate_view_rebuilt",
    "state_packet_reissued",
    "seal_and_backup_reviewed",
    "cycle_audit_completed",
}


class EngineKnifeCycleCoordinator:
    """Append-only coordinator; Engine adjudication remains an injected owner.

    The callback signature is:
        executor(event_snapshot, cycle_id, previous_state_packet_ref) -> events

    The callback must be a trusted host-wired Engine implementation. It must
    return only Engine-owned cycle events. Model-authored decisions must not be
    passed as a trusted callback.
    """

    def __init__(
        self,
        *,
        event_store: SQLiteRuntimeEventStore,
        engine_cycle_executor: EngineCycleExecutor | None = None,
    ) -> None:
        if event_store is None or not callable(getattr(event_store, "append_batch", None)):
            raise TypeError("event_store must provide append_batch")
        self._store = event_store
        self._engine_cycle_executor = engine_cycle_executor

    def record_knife_plan(
        self, payload: dict[str, Any], *, idempotency_key: str
    ) -> dict[str, Any]:
        self._require_payload(payload, {
            "action_id", "action_plan_receipt_id",
            "target_identity_snapshot", "unknown_to_distinguish",
        }, "Knife plan")
        return self._append_one("knife", "knife_plan", payload, idempotency_key)

    def submit_knife_prediction_plan(
        self,
        *,
        engine_handoff: dict[str, Any],
        knife_predictions: list[dict[str, Any]],
        coverage_assessments: list[dict[str, Any]],
        plan: dict[str, Any],
        idempotency_key: str,
        safety_authorization: dict[str, Any] | None = None,
        safety_authorization_verifier: Any | None = None,
        joint_candidate_analyses: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """Validate Knife-owned derivation/discrimination before recording a plan.

        The adapter validates Knife outputs only. It does not adjudicate evidence
        or mutate Engine candidate/registration state.
        """
        from knife_runtime_adapter import submit_knife_plan
        return submit_knife_plan(
            coordinator=self,
            engine_handoff=engine_handoff,
            knife_predictions=knife_predictions,
            coverage_assessments=coverage_assessments,
            plan=plan,
            idempotency_key=idempotency_key,
            safety_authorization=safety_authorization,
            safety_authorization_verifier=safety_authorization_verifier,
            joint_candidate_analyses=joint_candidate_analyses,
        )

    def record_execution_report(
        self, payload: dict[str, Any], *, idempotency_key: str
    ) -> dict[str, Any]:
        self._require_payload(payload, {
            "action_id", "action_plan_receipt_id",
            "target_identity_snapshot", "raw_observations", "execution_status",
        }, "Knife execution report")
        return self._append_one(
            "knife", "knife_execution_report", payload, idempotency_key
        )

    def record_ledger_facts(
        self, payload: dict[str, Any], *, idempotency_key: str
    ) -> dict[str, Any]:
        self._require_payload(payload, {
            "action_id", "action_plan_receipt_id",
            "target_identity_snapshot", "raw_observations",
        }, "Knife ledger append")
        return self._append_one(
            "knife_ledger", "ledger_append", payload, idempotency_key
        )

    def run_engine_cycle(
        self,
        *,
        cycle_id: str,
        previous_state_packet_ref: str,
        reading_injections: list[dict[str, Any]],
        reading_batch_idempotency_key: str,
        engine_batch_idempotency_key: str,
    ) -> dict[str, Any]:
        """Inject ledger-backed readings, then call the Engine-owned adjudicator.

        Reading events are committed only after an Engine adjudicator has been
        configured. The Engine result is validated and committed as one atomic
        batch. If the adjudicator is missing, no reading-injection event is
        created. If it raises or returns an invalid/incomplete event bundle,
        no Engine cycle result is persisted; the committed reading prefix and
        prior ledger facts remain auditable.
        """
        if not cycle_id.strip() or not previous_state_packet_ref.strip():
            raise ValueError("cycle_id and previous_state_packet_ref are required")
        if self._engine_cycle_executor is None:
            raise CycleCoordinationError(
                "Engine adjudicator is not configured; facts remain recorded, "
                "but no candidate state change or state packet may be fabricated"
            )
        if not isinstance(reading_injections, list) or not reading_injections:
            raise ValueError("reading_injections must be a non-empty list")

        injected_payloads = []
        for index, item in enumerate(reading_injections, 1):
            self._require_payload(item, {
                "reading_event_id", "reading_ref", "ledger_event_id",
                "action_id", "action_plan_receipt_id", "target_identity_snapshot",
                "reported_by", "reported_at", "observed_at",
            }, f"reading injection {index}")
            injected_payloads.append({
                "cycle_id": cycle_id,
                "source_type": "knife_ledger",
                **item,
            })

        reading_events = self._store.append_batch(
            [
                {
                    "actor_module": "engine",
                    "event_type": "reading_injected",
                    "payload": payload,
                }
                for payload in injected_payloads
            ],
            idempotency_key=reading_batch_idempotency_key,
        )

        event_snapshot = self._store.list_events()
        try:
            proposed = self._engine_cycle_executor(
                event_snapshot, cycle_id, previous_state_packet_ref
            )
        except Exception as exc:
            raise CycleCoordinationError(
                "Engine adjudicator failed; no Engine cycle events were committed"
            ) from exc

        if not isinstance(proposed, (list, tuple)):
            raise CycleCoordinationError(
                "Engine adjudicator must return an explicit list/tuple of events"
            )
        proposed_events = list(proposed)
        if not proposed_events:
            raise CycleCoordinationError("Engine adjudicator returned no cycle events")
        if any(not isinstance(event, dict) for event in proposed_events):
            raise CycleCoordinationError("Engine adjudicator returned a non-object event")

        event_types = [event.get("event_type") for event in proposed_events]
        if any(kind not in _ENGINE_CYCLE_EVENT_TYPES for kind in event_types):
            raise CycleCoordinationError(
                "Engine adjudicator returned an event outside the Engine cycle contract"
            )
        interaction_indexes = [
            index for index, kind in enumerate(event_types)
            if kind == "candidate_interaction_reviewed"
        ]
        reevaluation_indexes = [
            index for index, kind in enumerate(event_types)
            if kind == "state_re_evaluated"
        ]
        matrix_indexes = [
            index for index, kind in enumerate(event_types)
            if kind == "full_matrix_snapshotted"
        ]
        if len(interaction_indexes) != 1 or len(reevaluation_indexes) != 1 or len(matrix_indexes) != 1:
            raise CycleCoordinationError(
                "Engine cycle must contain exactly one full matrix, candidate interaction review and state re-evaluation"
            )
        interaction_index = interaction_indexes[0]
        reevaluation_index = reevaluation_indexes[0]
        matrix_index = matrix_indexes[0]
        if not matrix_index < interaction_index < reevaluation_index:
            raise CycleCoordinationError(
                "candidate interaction review must follow the full matrix and precede state re-evaluation"
            )
        interaction_payload = proposed_events[interaction_index].get("payload", {})
        if (interaction_payload.get("contract_status") != "verified"
                or interaction_payload.get("semantic_status") != "not_assessed"
                or not isinstance(interaction_payload.get("reviewed_candidate_row_ids"), list)
                or not isinstance(interaction_payload.get("joint_candidate_row_ids"), list)
                or not isinstance(interaction_payload.get("pair_review_count"), int)
                or isinstance(interaction_payload.get("pair_review_count"), bool)
                or interaction_payload.get("pair_review_count") < 0):
            raise CycleCoordinationError(
                "candidate interaction review must be host-contract-verified with explicit scope and counts"
            )
        review_digest = interaction_payload.get("interaction_review_digest")
        if (not isinstance(review_digest, str) or len(review_digest) != 64
                or any(ch not in "0123456789abcdef" for ch in review_digest)):
            raise CycleCoordinationError("candidate interaction review digest must be SHA-256 hex")
        if not all(isinstance(interaction_payload.get(key), str) and interaction_payload[key].strip()
                   for key in ("candidate_pool_ref", "interaction_review_ref")):
            raise CycleCoordinationError("candidate interaction review requires pool and review artifact refs")
        reevaluation_payload = proposed_events[reevaluation_index].get("payload", {})
        for event_field, review_field in (
            ("candidate_pool_ref", "candidate_pool_ref"),
            ("candidate_interaction_review_ref", "interaction_review_ref"),
            ("candidate_interaction_review_digest", "interaction_review_digest"),
        ):
            if reevaluation_payload.get(event_field) != interaction_payload.get(review_field):
                raise CycleCoordinationError(
                    f"state re-evaluation {event_field} must bind the preceding interaction review"
                )
        if any(event.get("actor_module") != "engine" for event in proposed_events):
            raise CycleCoordinationError(
                "only Engine-owned events may close the adjudication half of a cycle"
            )
        if any(
            not isinstance(event.get("payload"), dict)
            or event["payload"].get("cycle_id") != cycle_id
            for event in proposed_events
        ):
            raise CycleCoordinationError(
                "every Engine cycle event must reference the requested cycle_id"
            )
        if event_types[-1] != "cycle_audit_completed":
            raise CycleCoordinationError(
                "Engine cycle result must end with cycle_audit_completed"
            )
        packet_events = [
            event for event in proposed_events
            if event.get("event_type") == "state_packet_reissued"
        ]
        if len(packet_events) != 1:
            raise CycleCoordinationError(
                "Engine cycle result must contain exactly one state_packet_reissued event"
            )
        if (packet_events[0]["payload"].get("previous_state_packet_ref")
                != previous_state_packet_ref):
            raise CycleCoordinationError(
                "Engine state packet does not extend the supplied previous packet"
            )
        packet_payload = packet_events[0]["payload"]
        for event_field in (
            "candidate_pool_ref", "candidate_interaction_review_ref",
            "candidate_interaction_review_digest",
        ):
            if packet_payload.get(event_field) != reevaluation_payload.get(event_field):
                raise CycleCoordinationError(
                    f"reissued state packet {event_field} differs from the interaction-reviewed re-evaluation"
                )

        # append_batch validates the combined historical stream and this entire
        # proposed Engine batch before committing any event in the batch.
        engine_events = self._store.append_batch(
            proposed_events,
            idempotency_key=engine_batch_idempotency_key,
        )
        final_events = self._store.list_events()
        latest_packet = packet_events[0]["payload"]["state_packet_ref"]
        return {
            "cycle_id": cycle_id,
            "reading_event_ids": [
                event["payload"]["reading_event_id"] for event in reading_events
            ],
            "engine_event_ids": [event["event_id"] for event in engine_events],
            "previous_state_packet_ref": previous_state_packet_ref,
            "state_packet_ref": latest_packet,
            "candidate_view_snapshot_ref": packet_events[0]["payload"][
                "candidate_view_snapshot_ref"
            ],
            "event_count": len(final_events),
            "cycle_status": "structurally_committed",
            "semantic_status": "not_verified_by_coordinator",
        }

    def adjudicate_and_record_cycle_evidence(
        self,
        *,
        cycle_id: str,
        sealed_mechanisms: dict[str, dict[str, Any]],
        idempotency_key: str,
    ) -> list[dict[str, Any]]:
        """Run the deterministic Engine predicate adjudicator on a recorded cycle.

        Definitions must be loaded from the sealed Engine state packet by the
        trusted host. Knife cannot supply or overwrite them. This command
        persists observation-level judgements only; formal lifecycle changes
        still require the separate own-axis evidence and transition contract.
        """
        events = build_cycle_evidence_judgements(
            events=self._store.list_events(),
            cycle_id=cycle_id,
            mechanisms=sealed_mechanisms,
        )
        return self.record_evidence_judgements(
            events, idempotency_key=idempotency_key
        )

    def aggregate_cross_round_evidence(
        self,
        *,
        mechanism_identity: dict[str, str],
        death_confirmation_policy: dict[str, Any],
        idempotency_key: str,
    ) -> dict[str, Any]:
        """Accumulate independent, axis-specific judgements across cycles."""
        projection = aggregate_cross_round_evidence(
            events=self._store.list_events(),
            mechanism_identity=mechanism_identity,
            death_confirmation_policy=death_confirmation_policy,
        )
        canonical = json.dumps(projection, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        aggregation_id = "AGG-" + hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:20].upper()
        identity = projection["mechanism_identity"]
        payload = {
            "aggregation_id": aggregation_id,
            **identity,
            **{k: v for k, v in projection.items() if k != "mechanism_identity"},
        }
        stored = self._store.append_batch(
            [{"actor_module": "engine", "event_type": "mechanism_evidence_aggregated",
              "payload": payload}],
            idempotency_key=idempotency_key,
        )
        return stored[0]

    def confirm_registration_death_from_aggregate(
        self,
        *,
        lifecycle_commands: Any,
        case_id: str,
        registration_id: str,
        aggregation_event_id: str,
        mechanism_identity: dict[str, str],
        death_confirmation_policy: dict[str, Any],
        idempotency_key: str,
    ) -> list[dict[str, Any]]:
        """Explicitly apply a formal death transition after re-verifying the aggregate.

        This is a separate Engine command. It recomputes the aggregate from the
        immutable evidence stream rather than trusting a caller-supplied count.
        """
        if not callable(getattr(lifecycle_commands, "transition", None)):
            raise TypeError("lifecycle_commands must expose the Engine lifecycle transition")
        events = self._store.list_events()
        aggregate_event = next((e for e in events if e.get("event_id") == aggregation_event_id), None)
        if aggregate_event is None or aggregate_event.get("event_type") != "mechanism_evidence_aggregated":
            raise CycleCoordinationError("aggregation_event_id does not resolve to a stored Engine aggregation")
        p = aggregate_event.get("payload", {})
        if (p.get("registration_id") != registration_id
                or any(p.get(k) != mechanism_identity.get(k) for k in (
                    "mechanism_id", "registration_id", "revision_id"
                ))):
            raise CycleCoordinationError("aggregate identity does not match requested registration")
        fresh = aggregate_cross_round_evidence(
            events=events,
            mechanism_identity=mechanism_identity,
            death_confirmation_policy=death_confirmation_policy,
        )
        comparable = {k: v for k, v in p.items() if k not in {"aggregation_id"}}
        expected = {
            **mechanism_identity,
            **{k: v for k, v in fresh.items() if k != "mechanism_identity"},
        }
        if comparable != expected or fresh.get("death_confirmation_threshold_met") is not True:
            raise CycleCoordinationError("fresh cross-round evidence does not meet the sealed death policy")
        evidence_refs = sorted(set(
            fresh["reading_refs"] + fresh["ledger_event_ids"] + [aggregation_event_id]
        ))
        return lifecycle_commands.transition(
            case_id=case_id,
            registration_id=registration_id,
            to_state="dead",
            cause="cross_round_own_axis_confirmation",
            own_axis_evidence=True,
            evidence_refs=evidence_refs,
            covered_axes=fresh["required_axes"],
            aggregation_event_id=aggregation_event_id,
            idempotency_key=idempotency_key,
        )

    def project_candidate_evidence_matrix(
        self,
        *,
        candidate_view_snapshot_ref: str,
    ) -> dict[str, Any]:
        """Build a read-only candidate/member evidence projection from stored events.

        The projection is Engine-side diagnostic input. It does not change
        candidate scores, lifecycle states, or the persisted candidate view.
        """
        if not isinstance(candidate_view_snapshot_ref, str) or not candidate_view_snapshot_ref.strip():
            raise ValueError("candidate_view_snapshot_ref is required")
        events = self._store.list_events()
        snapshots = [
            event for event in events
            if event.get("event_type") in {"candidate_view_snapshot_created", "candidate_view_rebuilt"}
            and event.get("payload", {}).get("snapshot_id") == candidate_view_snapshot_ref
        ]
        if len(snapshots) != 1:
            raise CycleCoordinationError(
                "candidate_view_snapshot_ref must resolve to exactly one stored candidate snapshot"
            )
        from candidate_evidence_matrix import build_candidate_evidence_matrix
        return build_candidate_evidence_matrix(
            candidate_snapshot=snapshots[0]["payload"],
            events=events,
        )

    def project_candidate_discrimination_matrix(
        self,
        *,
        candidate_view_snapshot_ref: str,
    ) -> dict[str, Any]:
        """Legacy read-only projection; not an authority for new Knife planning."""
        evidence = self.project_candidate_evidence_matrix(
            candidate_view_snapshot_ref=candidate_view_snapshot_ref
        )
        events = self._store.list_events()
        snapshots = [
            event for event in events
            if event.get("event_type") in {"candidate_view_snapshot_created", "candidate_view_rebuilt"}
            and event.get("payload", {}).get("snapshot_id") == candidate_view_snapshot_ref
        ]
        if len(snapshots) != 1:
            raise CycleCoordinationError(
                "candidate_view_snapshot_ref must resolve to exactly one stored candidate snapshot"
            )
        from candidate_discrimination_matrix import build_candidate_discrimination_matrix
        return build_candidate_discrimination_matrix(
            candidate_snapshot=snapshots[0]["payload"],
            candidate_evidence_matrix=evidence,
        )

    def reissue_unchanged_candidate_state_packet(
        self,
        *,
        cycle_id: str,
        previous_state_packet_ref: str,
        matrix_snapshot_ref: str,
        candidate_view_snapshot_ref: str,
        idempotency_key: str,
    ) -> dict[str, Any]:
        """Close a cycle without inventing candidate promotion or demotion.

        Requires a complete dual-layer matrix and an O-matrix review plus
        Engine judgement for every injected reading. The existing candidate
        snapshot is retained in the next packet; unresolved candidates survive.
        """
        for name, value in (
            ("cycle_id", cycle_id),
            ("previous_state_packet_ref", previous_state_packet_ref),
            ("matrix_snapshot_ref", matrix_snapshot_ref),
            ("candidate_view_snapshot_ref", candidate_view_snapshot_ref),
        ):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")

        events = self._store.list_events()
        matrices = [
            event for event in events
            if event.get("event_type") == "full_matrix_snapshotted"
            and event.get("payload", {}).get("cycle_id") == cycle_id
        ]
        if len(matrices) != 1 or matrices[0]["payload"].get("matrix_snapshot_ref") != matrix_snapshot_ref:
            raise CycleCoordinationError("cycle must resolve to exactly one matching full matrix snapshot")

        interaction_events = [
            event for event in events
            if event.get("event_type") == "candidate_interaction_reviewed"
            and event.get("payload", {}).get("cycle_id") == cycle_id
        ]
        if len(interaction_events) != 1:
            raise CycleCoordinationError(
                "cycle requires exactly one host-verified candidate interaction review"
            )
        interaction_payload = interaction_events[0].get("payload", {})
        if (interaction_payload.get("contract_status") != "verified"
                or interaction_payload.get("semantic_status") != "not_assessed"
                or not all(isinstance(interaction_payload.get(key), str)
                           and interaction_payload[key].strip()
                           for key in ("candidate_pool_ref", "interaction_review_ref",
                                       "interaction_review_digest"))):
            raise CycleCoordinationError(
                "candidate interaction review must be host-verified and digest-bound"
            )

        injections = [
            event for event in events
            if event.get("event_type") == "reading_injected"
            and event.get("payload", {}).get("cycle_id") == cycle_id
        ]
        reviews = {
            event.get("payload", {}).get("reading_event_id")
            for event in events
            if event.get("event_type") == "reading_effectiveness_reviewed"
            and event.get("payload", {}).get("cycle_id") == cycle_id
        }
        judgements = {
            event.get("payload", {}).get("reading_ref")
            for event in events
            if event.get("event_type") == "mechanism_evidence_judged"
            and event.get("payload", {}).get("cycle_id") == cycle_id
        }
        if not injections or any(
            item.get("payload", {}).get("reading_event_id") not in reviews
            or item.get("payload", {}).get("reading_ref") not in judgements
            for item in injections
        ):
            raise CycleCoordinationError("every injected reading needs an O-matrix review and Engine judgement")

        snapshots = [
            event for event in events
            if event.get("event_type") in {"candidate_view_snapshot_created", "candidate_view_rebuilt"}
            and event.get("payload", {}).get("snapshot_id") == candidate_view_snapshot_ref
        ]
        if len(snapshots) != 1:
            raise CycleCoordinationError("candidate view reference must resolve to exactly one snapshot")
        snapshot = snapshots[0]["payload"]
        matrix_case = matrices[0].get("payload", {}).get("case_id")
        if matrix_case is not None and snapshot.get("case_id") != matrix_case:
            raise CycleCoordinationError("candidate snapshot and matrix case mismatch")
        if any(
            event.get("event_type") == "state_packet_reissued"
            and event.get("payload", {}).get("cycle_id") == cycle_id
            for event in events
        ) or any(
            event.get("event_type") == "state_re_evaluated"
            and event.get("payload", {}).get("cycle_id") == cycle_id
            for event in events
        ):
            raise CycleCoordinationError("cycle already has a state reevaluation or packet")
        from candidate_view_contract import build_semantic_view_projection

        seed = json.dumps(
            [cycle_id, previous_state_packet_ref, matrix_snapshot_ref,
             candidate_view_snapshot_ref, interaction_payload["interaction_review_digest"]], ensure_ascii=False, separators=(",", ":")
        )
        digest = hashlib.sha256(seed.encode("utf-8")).hexdigest()[:20].upper()
        re_id = "RE-" + digest
        state_ref = "STATE-" + digest
        packet_ref = "STATE-PACKET-" + digest
        ledger_refs = sorted({
            item.get("payload", {}).get("ledger_event_id") for item in injections
            if isinstance(item.get("payload", {}).get("ledger_event_id"), str)
        })
        limitations = [
            "candidate view intentionally unchanged; this builder does not infer candidate promotion or demotion",
            "unresolved candidates remain in the packet for the next Knife action",
            "packet completion is structural and does not establish physical root cause",
        ]
        proposed = [
            {"actor_module": "engine", "event_type": "state_re_evaluated", "payload": {
                "re_evaluation_id": re_id, "cycle_id": cycle_id,
                "diagnostic_state_ref": state_ref,
                "base_snapshot_id": candidate_view_snapshot_ref,
                "evaluation_reason": "cycle evidence recorded; no candidate disposition change authorized",
                "semantic_view_projection": build_semantic_view_projection(snapshot),
                "evaluation_result": "unchanged",
                "candidate_pool_ref": interaction_payload["candidate_pool_ref"],
                "candidate_interaction_review_ref": interaction_payload["interaction_review_ref"],
                "candidate_interaction_review_digest": interaction_payload["interaction_review_digest"],
            }},
            {"actor_module": "engine", "event_type": "state_packet_reissued", "payload": {
                "cycle_id": cycle_id, "previous_state_packet_ref": previous_state_packet_ref,
                "state_packet_ref": packet_ref, "matrix_snapshot_ref": matrix_snapshot_ref,
                "candidate_view_snapshot_ref": candidate_view_snapshot_ref,
                "candidate_view_changed": False,
                "candidate_pool_ref": interaction_payload["candidate_pool_ref"],
                "candidate_interaction_review_ref": interaction_payload["interaction_review_ref"],
                "candidate_interaction_review_digest": interaction_payload["interaction_review_digest"],
            }},
            {"actor_module": "engine", "event_type": "seal_and_backup_reviewed", "payload": {
                "cycle_id": cycle_id, "seal_ref": "SEAL-" + digest,
                "backup_ref": "BACKUP-" + digest, "reconsideration_refs": [],
                "review_status": "reviewed",
            }},
            {"actor_module": "engine", "event_type": "cycle_audit_completed", "payload": {
                "cycle_id": cycle_id, "audit_ref": "AUDIT-" + digest,
                "ledger_event_refs": ledger_refs,
                "state_event_refs": [matrix_snapshot_ref, packet_ref, candidate_view_snapshot_ref],
                "cycle_status": "completed_unchanged_candidate_view",
                "limitations": limitations,
            }},
        ]
        stored = self._store.append_batch(proposed, idempotency_key=idempotency_key)
        return {
            "cycle_id": cycle_id, "state_packet_ref": packet_ref,
            "candidate_view_snapshot_ref": candidate_view_snapshot_ref,
            "candidate_view_changed": False,
            "candidate_count": snapshot.get("candidate_count"),
            "engine_event_ids": [item["event_id"] for item in stored],
            "cycle_status": "structurally_committed",
            "semantic_status": "candidate_disposition_unchanged",
            "limitations": limitations,
        }

    def record_evidence_judgements(
        self,
        events: list[dict[str, Any]],
        *,
        idempotency_key: str,
    ) -> list[dict[str, Any]]:
        """Persist Engine-owned observation judgements as immutable events.

        Events must be produced by the deterministic evidence adjudicator and
        must not claim a formal registration-state mutation. The event store
        validates ledger/O-matrix provenance before committing the batch.
        """
        if not isinstance(events, list) or not events:
            raise ValueError("evidence judgement events must be a non-empty list")
        for index, event in enumerate(events, 1):
            if not isinstance(event, dict):
                raise TypeError(f"evidence judgement event {index} must be an object")
            if event.get("actor_module") != "engine" or event.get("event_type") != "mechanism_evidence_judged":
                raise ValueError(f"event {index} is not an Engine-owned evidence judgement")
            payload = event.get("payload")
            if not isinstance(payload, dict) or payload.get("formal_state_changed") is not False:
                raise ValueError(f"event {index} cannot mutate formal registration state")
        return self._store.append_batch(events, idempotency_key=idempotency_key)

    def list_events(self) -> list[dict[str, Any]]:
        return self._store.list_events()

    @staticmethod
    def _require_payload(
        payload: dict[str, Any], required: set[str], label: str
    ) -> None:
        if not isinstance(payload, dict):
            raise TypeError(f"{label} payload must be an object")
        missing = required - payload.keys()
        if missing:
            raise ValueError(f"{label} missing fields: {sorted(missing)}")
        for field in required:
            if payload.get(field) is None:
                raise ValueError(f"{label} field {field} cannot be null")

    def _append_one(
        self,
        actor: str,
        event_type: str,
        payload: dict[str, Any],
        idempotency_key: str,
    ) -> dict[str, Any]:
        stored = self._store.append_batch(
            [{
                "actor_module": actor,
                "event_type": event_type,
                "payload": dict(payload),
            }],
            idempotency_key=idempotency_key,
        )
        return stored[0]
