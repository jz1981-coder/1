"""Host-side receipt gateway prototype for Engine execution.

The gateway captures model I/O at a trusted adapter boundary, signs receipts,
and derives manifests only from verified receipts. It does not itself prove
semantic correctness: without a trusted deterministic stage verifier, every
stage remains unverified and candidate finalization fails closed.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import hmac
import json
from typing import Any, Callable, Iterable

from stage_contracts import make_contract_verifier
from identity_event_ledger import SQLiteIdentityEventLedger
from runtime_event_store import SQLiteRuntimeEventStore

from execution_completeness import (
    REQUIRED_BUILD_STEPS,
    validate_candidate_finalization,
)
from durable_stage_receipt_store import SQLiteStageReceiptStore, StageReceiptStoreError

Verifier = Callable[[str, bytes, bytes, dict[str, Any]], dict[str, Any]]


def _canonical(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")


def _sha256(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


@dataclass(frozen=True)
class Receipt:
    body: dict[str, Any]
    signature: str


class RuntimeExecutionGateway:
    """A minimal trusted-boundary prototype; secret must never enter model context."""

    def __init__(self, *, run_id: str, signing_key: bytes,
                 verifier: Verifier | None = None, registration_store: Any | None = None,
                 identity_event_ledger: SQLiteIdentityEventLedger | None = None,
                 runtime_event_store: SQLiteRuntimeEventStore | None = None,
                 execution_receipt_store: SQLiteStageReceiptStore | None = None) -> None:
        if not isinstance(run_id, str) or not run_id.strip():
            raise ValueError("run_id must be non-empty")
        if not isinstance(signing_key, bytes) or len(signing_key) < 32:
            raise ValueError("signing_key must contain at least 32 bytes")
        self.run_id = run_id
        self._key = signing_key
        self._verifier = verifier
        self._registration_store = registration_store
        if identity_event_ledger is not None:
            self._identity_event_ledger = identity_event_ledger
        elif registration_store is not None and getattr(registration_store, "path", None):
            # Share the registration DB so event history survives process restart.
            self._identity_event_ledger = SQLiteIdentityEventLedger(registration_store.path)
        else:
            self._identity_event_ledger = None
        if runtime_event_store is not None:
            self._runtime_event_store = runtime_event_store
        elif registration_store is not None and getattr(registration_store, "path", None):
            self._runtime_event_store = SQLiteRuntimeEventStore(registration_store.path)
        else:
            self._runtime_event_store = None
        self._lifecycle_materializer = None
        if self._runtime_event_store is not None:
            from lifecycle_materializer import IdentityLifecycleMaterializer
            self._lifecycle_materializer = IdentityLifecycleMaterializer(self._runtime_event_store.path)
        self._execution_receipt_store = execution_receipt_store
        if self._execution_receipt_store is None:
            stage_db_path = (getattr(self._runtime_event_store, "path", None)
                             or getattr(registration_store, "path", None))
            if stage_db_path:
                self._execution_receipt_store = SQLiteStageReceiptStore(stage_db_path)
        self._host_registration_receipts: dict[str, dict[str, Any]] = {}
        # Rehydrate durable registration receipts; E8 stage outputs remain run-scoped
        # and must still be revalidated in this run before registration can proceed.
        if registration_store is not None and callable(getattr(registration_store, "list_receipts", None)):
            for saved in registration_store.list_receipts():
                self._host_registration_receipts[saved.receipt_id] = {
                    "receipt_id": saved.receipt_id,
                    "idempotency_key": saved.idempotency_key,
                    "request_digest": saved.request_digest,
                    "action": saved.action,
                    "mechanism_id": saved.mechanism_id,
                    "registration_id": saved.registration_id,
                    "claim_id": saved.claim_id,
                    "claim_revision_id": saved.claim_revision_id,
                    "case_id": saved.case_id,
                    "registration_revision_id": saved.registration_revision_id,
                    "registration_created": saved.registration_created,
                    "resolution_artifact_ref": saved.resolution_artifact_ref,
                    "created_at": saved.created_at,
                }
        self._receipts: list[Receipt] = []
        # Only host-verified stage outputs may satisfy downstream stage dependencies.
        self._contract_validated_stage_outputs: dict[str, dict[str, Any]] = {}
        self._contract_validated_stage_output_refs: dict[str, str] = {}
        self._sequence = 0
        # Recover the append-only registration event streams first. Formal-
        # registration stage outputs may contain event references that must be
        # rehydrated from those trusted ledgers before stage replay validation.
        self._recover_registration_events()
        self._enrich_registration_receipt_event_refs()
        self._restore_stage_receipts()

    def _invalidate_stage_and_downstream(self, stage_id: str) -> None:
        start = REQUIRED_BUILD_STEPS.index(stage_id)
        for dependent in REQUIRED_BUILD_STEPS[start:]:
            self._contract_validated_stage_outputs.pop(dependent, None)
            self._contract_validated_stage_output_refs.pop(dependent, None)

    def _stage_verifier_context(self, stage_id: str,
                                caller_context: dict[str, Any] | None = None) -> dict[str, Any]:
        context = dict(caller_context or {})
        if stage_id in {
            "five_step_model_rebuild", "direction_scan_pass_2",
            "mechanism_evidence_assessment", "claim_admissibility",
            "identity_resolution", "formal_registration",
            "candidate_route_accounting", "candidate_pool_generation",
            "candidate_pool_state_update",
        }:
            context["prior_contract_outputs"] = dict(self._contract_validated_stage_outputs)
            context["host_contract_output_refs"] = dict(self._contract_validated_stage_output_refs)
            context["host_registration_receipts"] = dict(self._host_registration_receipts)
        return context

    def _restore_stage_receipts(self) -> None:
        """Revalidate and restore this run's append-only stage history after restart."""
        if self._execution_receipt_store is None:
            return
        for saved in self._execution_receipt_store.list_run(self.run_id):
            body = dict(saved.body)
            stage_id = body.get("stage_id")
            if stage_id not in REQUIRED_BUILD_STEPS:
                raise StageReceiptStoreError("persisted receipt contains an unknown Engine stage")
            receipt = Receipt(body=body, signature=saved.signature)
            if not self.verify_receipt(receipt):
                raise StageReceiptStoreError("persisted stage receipt HMAC verification failed")
            if (body.get("input_sha256") != _sha256(saved.input_bytes)
                    or body.get("output_sha256") != _sha256(saved.output_bytes)):
                raise StageReceiptStoreError("persisted stage byte digest mismatch")
            self._invalidate_stage_and_downstream(stage_id)
            if self._verifier is None:
                if body.get("contract_status") == "verified":
                    raise StageReceiptStoreError(
                        "trusted verifier is required to rehydrate a verified stage"
                    )
            else:
                verification = self._verifier(
                    stage_id, saved.input_bytes, saved.output_bytes,
                    self._stage_verifier_context(stage_id),
                )
                if not isinstance(verification, dict):
                    raise StageReceiptStoreError("trusted verifier returned a malformed replay result")
                contract_verified = verification.get("contract_verified") is True
                semantic_verified = contract_verified and verification.get("semantic_verified") is True
                contract_status = "verified" if contract_verified else "unverified"
                semantic_status = "verified" if semantic_verified else (
                    "not_assessed" if contract_verified else "unverified"
                )
                if (contract_status != body.get("contract_status")
                        or semantic_status != body.get("semantic_status")
                        or _canonical(verification) != _canonical(body.get("verification"))):
                    raise StageReceiptStoreError(
                        "persisted stage no longer passes the current pinned verifier; start a new run"
                    )
                if contract_verified:
                    try:
                        parsed = json.loads(saved.output_bytes.decode("utf-8"))
                    except (UnicodeDecodeError, json.JSONDecodeError):
                        parsed = None
                    if isinstance(parsed, dict):
                        self._contract_validated_stage_outputs[stage_id] = parsed
                        self._contract_validated_stage_output_refs[stage_id] = body["output_ref"]
            self._receipts.append(receipt)
            self._sequence = body["sequence"]

    def _recover_registration_events(self) -> None:
        """Repair registration/event-append crash windows from durable host receipts."""
        receipts = list(self._host_registration_receipts.values())

        # A registration-store commit and identity-event append are separate SQLite
        # transactions. Reconcile the gap idempotently from the immutable host receipt.
        if self._identity_event_ledger is not None:
            chain_errors = self._identity_event_ledger.verify_chain()
            if chain_errors:
                raise StageReceiptStoreError(
                    "identity event ledger integrity failure: " + "; ".join(chain_errors)
                )
            events = self._identity_event_ledger.list_events()
            by_receipt = {
                event.payload.get("receipt_id"): event
                for event in events
                if event.event_type == "formal_registration"
                and isinstance(event.payload, dict)
            }
            for receipt in receipts:
                expected_payload = {
                    "receipt_id": receipt.get("receipt_id"),
                    "registration_id": receipt.get("registration_id"),
                    "registration_revision_id": receipt.get("registration_revision_id"),
                    "registration_created": receipt.get("registration_created"),
                    "case_id": receipt.get("case_id"),
                    "mechanism_id": receipt.get("mechanism_id"),
                    "claim_id": receipt.get("claim_id"),
                    "claim_revision_id": receipt.get("claim_revision_id"),
                    "resolution_artifact_ref": receipt.get("resolution_artifact_ref"),
                    "action": receipt.get("action"),
                }
                event = by_receipt.get(receipt.get("receipt_id"))
                if event is None:
                    event = self._identity_event_ledger.append(
                        event_type="formal_registration",
                        target_ref=receipt.get("mechanism_id"),
                        idempotency_key=f"formal-registration:{receipt.get('receipt_id')}",
                        payload=expected_payload,
                        occurred_at=receipt.get("created_at"),
                    )
                    by_receipt[receipt.get("receipt_id")] = event
                if (event.target_ref != receipt.get("mechanism_id")
                        or event.payload != expected_payload):
                    raise StageReceiptStoreError(
                        "persisted identity event conflicts with trusted registration receipt"
                    )
            chain_errors = self._identity_event_ledger.verify_chain()
            if chain_errors:
                raise StageReceiptStoreError(
                    "identity event chain failed after recovery: " + "; ".join(chain_errors)
                )

        if self._runtime_event_store is not None:
            events = self._runtime_event_store.list_events()
            by_registration = {
                event.get("payload", {}).get("registration_id"): event
                for event in events
                if event.get("event_type") == "registration_created"
                and isinstance(event.get("payload"), dict)
            }
            for receipt in receipts:
                if receipt.get("registration_created") is not True:
                    continue
                rid = receipt.get("registration_id")
                expected = {
                    "case_id": receipt.get("case_id"),
                    "mechanism_id": receipt.get("mechanism_id"),
                    "registration_id": rid,
                    "revision_id": receipt.get("registration_revision_id"),
                }
                existing = by_registration.get(rid)
                if existing is not None:
                    payload = existing.get("payload", {})
                    identity = existing.get("identity_snapshot", {})
                    if (payload.get("case_id") != expected["case_id"]
                            or payload.get("mechanism_id") != expected["mechanism_id"]
                            or payload.get("revision_id") != expected["revision_id"]
                            or payload.get("state") != "pending"
                            or any(identity.get(k) != expected[k]
                                   for k in ("mechanism_id", "registration_id", "revision_id"))):
                        raise StageReceiptStoreError(
                            "persisted runtime registration event conflicts with trusted host receipt"
                        )
                    continue
                created = self._runtime_event_store.append_batch(
                    [{
                        "actor_module": "engine",
                        "event_type": "registration_created",
                        "identity_snapshot": {
                            "mechanism_id": expected["mechanism_id"],
                            "registration_id": expected["registration_id"],
                            "revision_id": expected["revision_id"],
                        },
                        "payload": {**expected, "state": "pending"},
                    }],
                    idempotency_key=f"registration-created:{rid}",
                )[0]
                by_registration[rid] = created

            if self._lifecycle_materializer is not None:
                projected = self._lifecycle_materializer.rebuild_from_store(self._runtime_event_store)
                sync_state = getattr(self._registration_store, "sync_lifecycle_case", None)
                if callable(sync_state):
                    for case_id, projection in projected.items():
                        sync_state(case_id, projection["registrations"])

    def _enrich_registration_receipt_event_refs(self) -> None:
        """Rebuild event references only from verified durable event ledgers."""
        identity_events: dict[str, Any] = {}
        if self._identity_event_ledger is not None:
            errors = self._identity_event_ledger.verify_chain()
            if errors:
                raise StageReceiptStoreError(
                    "identity event ledger integrity failure: " + "; ".join(errors)
                )
            for event in self._identity_event_ledger.list_events():
                if event.event_type != "formal_registration" or not isinstance(event.payload, dict):
                    continue
                receipt_id = event.payload.get("receipt_id")
                if isinstance(receipt_id, str):
                    identity_events[receipt_id] = event

        runtime_events: dict[str, dict[str, Any]] = {}
        if self._runtime_event_store is not None:
            for record in self._runtime_event_store.list_verified_event_records():
                event = record["event"]
                if event.get("event_type") != "registration_created":
                    continue
                payload = event.get("payload", {})
                if isinstance(payload, dict) and isinstance(payload.get("registration_id"), str):
                    runtime_events[payload["registration_id"]] = {
                        "event": event,
                        "event_hash": record["event_hash"],
                    }

        for receipt_id, receipt in self._host_registration_receipts.items():
            identity_event = identity_events.get(receipt_id)
            if self._identity_event_ledger is not None:
                if identity_event is None:
                    raise StageReceiptStoreError(
                        "formal registration receipt has no recoverable identity event"
                    )
                expected = {
                    "receipt_id": receipt.get("receipt_id"),
                    "registration_id": receipt.get("registration_id"),
                    "registration_revision_id": receipt.get("registration_revision_id"),
                    "registration_created": receipt.get("registration_created"),
                    "case_id": receipt.get("case_id"),
                    "mechanism_id": receipt.get("mechanism_id"),
                    "claim_id": receipt.get("claim_id"),
                    "claim_revision_id": receipt.get("claim_revision_id"),
                    "resolution_artifact_ref": receipt.get("resolution_artifact_ref"),
                    "action": receipt.get("action"),
                }
                if identity_event.payload != expected or identity_event.target_ref != receipt.get("mechanism_id"):
                    raise StageReceiptStoreError(
                        "identity event payload does not match registration receipt"
                    )
                receipt["identity_event_ref"] = identity_event.event_id
                receipt["identity_event_hash"] = identity_event.event_hash

            if receipt.get("registration_created") is True and self._runtime_event_store is not None:
                runtime_record = runtime_events.get(receipt.get("registration_id"))
                if runtime_record is None:
                    raise StageReceiptStoreError(
                        "new registration receipt has no recoverable runtime event"
                    )
                event = runtime_record["event"]
                payload = event.get("payload", {})
                identity = event.get("identity_snapshot", {})
                if (payload.get("case_id") != receipt.get("case_id")
                        or payload.get("mechanism_id") != receipt.get("mechanism_id")
                        or payload.get("revision_id") != receipt.get("registration_revision_id")
                        or payload.get("state") != "pending"
                        or identity.get("mechanism_id") != receipt.get("mechanism_id")
                        or identity.get("registration_id") != receipt.get("registration_id")
                        or identity.get("revision_id") != receipt.get("registration_revision_id")):
                    raise StageReceiptStoreError(
                        "runtime event payload does not match registration receipt"
                    )
                receipt["runtime_event_ref"] = event["event_id"]
                receipt["runtime_event_sequence"] = event["sequence"]

    def capture_stage(self, *, stage_id: str, input_bytes: bytes,
                      output_bytes: bytes, input_ref: str, output_ref: str,
                      verifier_context: dict[str, Any] | None = None) -> Receipt:
        """Capture exact host-observed request/response bytes.

        A stage is semantically completed only when a separate semantic verifier returns
        semantic_verified=True. A structural contract verifier can establish only
        contract_status; it cannot promote model reasoning to semantic completion.
        """
        if stage_id not in REQUIRED_BUILD_STEPS:
            raise ValueError(f"unknown stage_id: {stage_id}")
        if not isinstance(input_bytes, bytes) or not isinstance(output_bytes, bytes):
            raise TypeError("input_bytes and output_bytes must be exact captured bytes")
        if not input_ref or not output_ref:
            raise ValueError("host artifact references are required")
        next_sequence = self._sequence + 1
        self._invalidate_stage_and_downstream(stage_id)
        verification: dict[str, Any] = {
            "contract_verified": False, "semantic_verified": False,
            "semantic_assessment": "not_assessed", "reason": "no_trusted_verifier"
        }
        if self._verifier is not None:
            context = self._stage_verifier_context(stage_id, verifier_context)
            candidate = self._verifier(stage_id, input_bytes, output_bytes, context)
            if not isinstance(candidate, dict):
                raise TypeError("trusted verifier must return an object")
            verification = candidate
        contract_verified = verification.get("contract_verified") is True
        semantic_verified = contract_verified and verification.get("semantic_verified") is True
        parsed_output = None
        if contract_verified:
            try:
                parsed_output = json.loads(output_bytes.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                parsed_output = None
        body = {
            "receipt_id": f"{self.run_id}:stage:{next_sequence}",
            "run_id": self.run_id,
            "sequence": next_sequence,
            "captured_at": datetime.now(timezone.utc).isoformat(),
            "stage_id": stage_id,
            "input_ref": input_ref,
            "output_ref": output_ref,
            "input_sha256": _sha256(input_bytes),
            "output_sha256": _sha256(output_bytes),
            "capture_status": "captured",
            "contract_status": "verified" if contract_verified else "unverified",
            "semantic_status": "verified" if semantic_verified else (
                "not_assessed" if contract_verified else "unverified"
            ),
            "verification": verification,
        }
        signature = hmac.new(self._key, _canonical(body), hashlib.sha256).hexdigest()
        receipt = Receipt(body=body, signature=signature)
        if self._execution_receipt_store is not None:
            self._execution_receipt_store.append(
                run_id=self.run_id, body=body, signature=signature,
                input_bytes=input_bytes, output_bytes=output_bytes,
            )
        self._sequence = next_sequence
        self._receipts.append(receipt)
        if contract_verified and isinstance(parsed_output, dict):
            self._contract_validated_stage_outputs[stage_id] = parsed_output
            self._contract_validated_stage_output_refs[stage_id] = output_ref
        return receipt

    def register_formal_identity(self, *, case_id: str, claim_id: str,
                                 idempotency_key: str, input_ref: str) -> Receipt:
        """Run registration as a host action, never as model-authored stage output."""
        if not isinstance(case_id, str) or not case_id.strip():
            raise RuntimeError("host case_id is required for formal registration")
        if self._registration_store is None:
            raise RuntimeError("trusted registration store is not configured")
        identity_output = self._contract_validated_stage_outputs.get("identity_resolution")
        identity_ref = self._contract_validated_stage_output_refs.get("identity_resolution")
        if not isinstance(identity_output, dict) or not identity_ref:
            raise RuntimeError("same-run host contract-validated identity_resolution required")
        decisions = identity_output.get("decisions")
        if not isinstance(decisions, list):
            raise RuntimeError("host-validated identity decisions missing")
        matches = [x for x in decisions if isinstance(x, dict) and x.get("claim_id") == claim_id]
        if len(matches) != 1:
            raise RuntimeError("claim must resolve to exactly one same-run identity decision")
        if matches[0].get("status") not in ("map_existing", "create_new"):
            raise RuntimeError("blocked identity decision cannot be registered")
        store_receipt = self._registration_store.register(
            resolution_artifact_ref=identity_ref, idempotency_key=idempotency_key,
            case_id=case_id, claim_id=claim_id)
        identity_event = None
        if self._identity_event_ledger is not None:
            identity_event = self._identity_event_ledger.append(
                event_type="formal_registration",
                target_ref=store_receipt.mechanism_id,
                idempotency_key=f"formal-registration:{store_receipt.receipt_id}",
                payload={
                    "receipt_id": store_receipt.receipt_id,
                    "registration_id": store_receipt.registration_id,
                    "registration_revision_id": store_receipt.registration_revision_id,
                    "registration_created": store_receipt.registration_created,
                    "case_id": store_receipt.case_id,
                    "mechanism_id": store_receipt.mechanism_id,
                    "claim_id": store_receipt.claim_id,
                    "claim_revision_id": store_receipt.claim_revision_id,
                    "resolution_artifact_ref": store_receipt.resolution_artifact_ref,
                    "action": store_receipt.action,
                },
                occurred_at=store_receipt.created_at,
            )
        runtime_event = None
        if self._runtime_event_store is not None and store_receipt.registration_created:
            runtime_event = self._runtime_event_store.append_batch(
                [{
                    "actor_module": "engine",
                    "event_type": "registration_created",
                    "identity_snapshot": {
                        "mechanism_id": store_receipt.mechanism_id,
                        "registration_id": store_receipt.registration_id,
                        "revision_id": store_receipt.registration_revision_id,
                        "case_id": store_receipt.case_id,
                    },
                    "payload": {
                        "mechanism_id": store_receipt.mechanism_id,
                        "registration_id": store_receipt.registration_id,
                        "revision_id": store_receipt.registration_revision_id,
                        "state": "pending",
                        "case_id": store_receipt.case_id,
                    },
                }],
                idempotency_key=f"registration-created:{store_receipt.registration_id}",
            )[0]
            if self._lifecycle_materializer is not None:
                # Crash recovery is deterministic: the immutable event stream is
                # authoritative; this table is only a rebuildable read model.
                projected = self._lifecycle_materializer.rebuild_from_store(self._runtime_event_store)
                sync_state = getattr(self._registration_store, "sync_lifecycle_case", None)
                if callable(sync_state) and case_id in projected:
                    sync_state(case_id, projected[case_id]["registrations"])
        receipt_body = {
            "receipt_id": store_receipt.receipt_id,
            "idempotency_key": store_receipt.idempotency_key,
            "request_digest": store_receipt.request_digest,
            "action": store_receipt.action,
            "mechanism_id": store_receipt.mechanism_id,
            "registration_id": store_receipt.registration_id,
            "registration_revision_id": store_receipt.registration_revision_id,
            "registration_created": store_receipt.registration_created,
            "case_id": store_receipt.case_id,
            "claim_id": store_receipt.claim_id,
            "claim_revision_id": store_receipt.claim_revision_id,
            "resolution_artifact_ref": store_receipt.resolution_artifact_ref,
            "created_at": store_receipt.created_at,
        }
        if identity_event is not None:
            receipt_body["identity_event_ref"] = identity_event.event_id
            receipt_body["identity_event_hash"] = identity_event.event_hash
        if runtime_event is not None:
            receipt_body["runtime_event_ref"] = runtime_event["event_id"]
            receipt_body["runtime_event_sequence"] = runtime_event["sequence"]
        self._host_registration_receipts[store_receipt.receipt_id] = dict(receipt_body)
        cumulative_receipts = [
            item for item in self._host_registration_receipts.values()
            if item.get("resolution_artifact_ref") == identity_ref
        ]
        stage_output = {"stage_id": "formal_registration",
                        "registrations": cumulative_receipts,
                        "identity_resolution_output_ref": identity_ref}
        return self.capture_stage(
            stage_id="formal_registration",
            input_bytes=_canonical({"case_id": case_id, "claim_id": claim_id,
                                    "idempotency_key": idempotency_key}),
            output_bytes=_canonical(stage_output), input_ref=input_ref,
            output_ref=f"host://{self.run_id}/formal-registration/{store_receipt.receipt_id}")

    def verify_receipt(self, receipt: Receipt) -> bool:
        if not isinstance(receipt, Receipt):
            return False
        expected = hmac.new(self._key, _canonical(receipt.body), hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected, receipt.signature)

    def build_manifest(self) -> dict[str, Any]:
        """Derive execution coverage from gateway receipts, never from model JSON."""
        coverage_by_step: dict[str, dict[str, Any]] = {}
        for receipt in self._receipts:
            if not self.verify_receipt(receipt):
                raise ValueError("receipt signature invalid")
            body = receipt.body
            stage_id = body["stage_id"]
            # A new receipt for any stage invalidates that stage and every
            # downstream execution produced before this receipt. This rule is
            # applied to the manifest as well as the in-memory verifier context.
            stage_index = REQUIRED_BUILD_STEPS.index(stage_id)
            for dependent in REQUIRED_BUILD_STEPS[stage_index:]:
                coverage_by_step.pop(dependent, None)
            verified = body.get("semantic_status") == "verified"
            proof = body.get("verification", {})
            if body.get("semantic_status") == "verified":
                coverage_by_step[body["stage_id"]] = {
                    "step_id": body["stage_id"],
                    "status": proof.get("stage_status", "completed"),
                    "rule_refs": proof.get("rule_refs", []),
                    "input_refs": [body["input_ref"]],
                    "evidence_refs": proof.get("evidence_refs", []),
                    "output_ref": body["output_ref"],
                    **{k: v for k, v in proof.items()
                       if k not in {"verified", "rule_refs", "evidence_refs"}},
                }
            else:
                coverage_by_step[body["stage_id"]] = {
                    "step_id": body["stage_id"],
                    "status": "unverified",
                    "contract_status": body.get("contract_status", "unverified"),
                    "semantic_status": body.get("semantic_status", "unverified"),
                    "limitation": proof.get("reason", "semantic execution not independently verified"),
                    "input_refs": [body["input_ref"]],
                    "evidence_refs": proof.get("evidence_refs", []),
                    "output_ref": body["output_ref"],
                    **{k: v for k, v in proof.items()
                       if k not in {"contract_verified", "semantic_verified", "semantic_assessment", "rule_refs", "evidence_refs"}},
                }
        coverage = [
            coverage_by_step.get(step, {
                "step_id": step, "status": "not_started",
                "limitation": "no host-captured stage receipt",
            })
            for step in REQUIRED_BUILD_STEPS
        ]
        return {
            "run_id": self.run_id,
            "receipt_refs": [r.body["receipt_id"] for r in self._receipts],
            "execution_coverage": coverage,
            "candidate_route_accounting": [],
            "candidate_pipeline": {"candidate_generation_status": "not_started"},
        }

    def finalize_candidates(self, candidate_payload: dict[str, Any],
                            candidate_routes: list[dict[str, Any]],
                            candidate_generation_status: str) -> list[str]:
        manifest = self.build_manifest()
        manifest["candidate_route_accounting"] = candidate_routes
        manifest["candidate_pipeline"] = {
            "candidate_generation_status": candidate_generation_status
        }
        return validate_candidate_finalization(manifest, candidate_payload)


def verify_receipt_chain(receipts: Iterable[Receipt], signing_key: bytes) -> list[str]:
    """Independent audit helper for exported receipts."""
    errors: list[str] = []
    previous = 0
    seen: set[str] = set()
    for index, receipt in enumerate(receipts, 1):
        if not isinstance(receipt, Receipt):
            errors.append(f"receipt[{index}] malformed")
            continue
        body = receipt.body
        expected = hmac.new(signing_key, _canonical(body), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected, receipt.signature):
            errors.append(f"receipt[{index}] signature invalid")
        seq = body.get("sequence")
        if not isinstance(seq, int) or isinstance(seq, bool) or seq != previous + 1:
            errors.append(f"receipt[{index}] sequence gap or duplicate")
        else:
            previous = seq
        rid = body.get("receipt_id")
        if not isinstance(rid, str) or rid in seen:
            errors.append(f"receipt[{index}] receipt_id missing or duplicated")
        else:
            seen.add(rid)
    return errors


def create_contract_gateway(*, run_id: str, signing_key: bytes,
                            inventory: dict[str, Any],
                            artifact_exists: Callable[[str], bool],
                            registration_store: Any | None = None,
                            identity_event_ledger: SQLiteIdentityEventLedger | None = None,
                            runtime_event_store: SQLiteRuntimeEventStore | None = None,
                            execution_receipt_store: SQLiteStageReceiptStore | None = None) -> RuntimeExecutionGateway:
    """Create a gateway whose stage verifier uses host-pinned stage contracts.

    The inventory and artifact resolver must be supplied by the host, not the
    model. Passing model-provided inventories defeats the trust boundary.
    """
    verifier = make_contract_verifier(
        inventory=inventory, artifact_exists=artifact_exists
    )
    return RuntimeExecutionGateway(
        run_id=run_id, signing_key=signing_key, verifier=verifier,
        registration_store=registration_store,
        identity_event_ledger=identity_event_ledger,
        runtime_event_store=runtime_event_store,
        execution_receipt_store=execution_receipt_store,
    )
