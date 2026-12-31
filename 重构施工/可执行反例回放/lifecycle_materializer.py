"""Case-scoped identity lifecycle materializer and D1-D7 event command service.

The runtime event stream remains the immutable source of truth. This module
rebuilds a disposable SQLite read model from a fully verified stream and
provides host-side split, merge and candidate-view reevaluation commands.
It validates declared contracts; it does not prove physical causality.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

from candidate_view_contract import (
    build_semantic_view_projection,
    validate_candidate_view_events,
)
from runtime_event_store import SQLiteRuntimeEventStore
from runtime_trace import validate_runtime_events
from formal_registration_store import canonical_projection, RegistrationError, RegistryConflict


class LifecycleMaterializationError(ValueError):
    pass


def _canonical(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def _text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _identity(event: dict[str, Any]) -> dict[str, str] | None:
    value = event.get("identity_snapshot")
    if not isinstance(value, dict):
        return None
    keys = ("mechanism_id", "registration_id", "revision_id")
    if not all(_text(value.get(k)) for k in keys):
        return None
    return {k: value[k] for k in keys}


class IdentityLifecycleMaterializer:
    """Rebuild case registration, alias, split and candidate-view read models."""

    def __init__(self, database_path: str | Path):
        self.path = str(database_path)
        with self._connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS lifecycle_case_projection (
                    case_id TEXT PRIMARY KEY,
                    event_count INTEGER NOT NULL,
                    event_head TEXT NOT NULL,
                    projection_json TEXT NOT NULL,
                    projection_digest TEXT NOT NULL,
                    rebuilt_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TRIGGER IF NOT EXISTS lifecycle_projection_no_delete
                    BEFORE DELETE ON lifecycle_case_projection
                    BEGIN SELECT RAISE(ABORT, 'projection rows are replaced, not deleted'); END;
            """)

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.path, timeout=15, isolation_level=None)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA busy_timeout = 15000")
        db.execute("PRAGMA foreign_keys = ON")
        return db

    @staticmethod
    def project(events: Iterable[dict[str, Any]]) -> dict[str, dict[str, Any]]:
        rows = list(events)
        errors = validate_runtime_events(rows)
        errors.extend(validate_candidate_view_events(rows))
        if errors:
            raise LifecycleMaterializationError(
                "source event stream failed contract replay: " + "; ".join(errors)
            )

        cases: dict[str, dict[str, Any]] = {}

        def case_for(case_id: Any, where: str) -> dict[str, Any]:
            if not _text(case_id):
                raise LifecycleMaterializationError(f"{where}: case_id is mandatory")
            return cases.setdefault(case_id, {
                "case_id": case_id,
                "registrations": {},
                "aliases": {},
                "splits": [],
                "merges": [],
                "snapshots": [],
                "reevaluations": [],
                "event_ids": [],
            })

        for index, event in enumerate(rows, 1):
            kind = event.get("event_type")
            payload = event.get("payload", {})
            where = f"event[{index}]/{kind}"
            if kind in {"registration_created", "registration_transition",
                        "mechanism_split", "mechanism_merge",
                        "state_re_evaluated", "candidate_view_snapshot_created",
                        "candidate_view_rebuilt"}:
                case = case_for(payload.get("case_id"), where)
                case["event_ids"].append(event.get("event_id"))

                if kind == "registration_created":
                    identity = _identity(event)
                    if identity is None:
                        raise LifecycleMaterializationError(f"{where}: complete identity_snapshot required")
                    rid = identity["registration_id"]
                    if rid in case["registrations"]:
                        raise LifecycleMaterializationError(f"{where}: registration_id already exists in case")
                    case["registrations"][rid] = {
                        **identity,
                        "case_id": case["case_id"],
                        "state": payload["state"],
                        "created_event_id": event["event_id"],
                        "created_sequence": event["sequence"],
                        "last_event_id": event["event_id"], "last_sequence": event["sequence"],
                        "parent_mechanism_id": payload.get("parent_mechanism_id"),
                        "parent_registration_id": payload.get("parent_registration_id"),
                        "history": [{
                            "event_id": event["event_id"], "sequence": event["sequence"],
                            "revision_id": identity["revision_id"], "state": payload["state"],
                            "event_type": kind,
                        }],
                    }

                elif kind == "registration_transition":
                    identity = _identity(event)
                    if identity is None:
                        raise LifecycleMaterializationError(f"{where}: complete identity_snapshot required")
                    rid = identity["registration_id"]
                    current = case["registrations"].get(rid)
                    if current is None:
                        raise LifecycleMaterializationError(f"{where}: registration is not in this case")
                    if identity["mechanism_id"] != current["mechanism_id"]:
                        raise LifecycleMaterializationError(f"{where}: mechanism_id cannot change within registration")
                    current["revision_id"] = payload["revision_id"]
                    current["state"] = payload["to_state"]
                    current["last_event_id"] = event["event_id"]
                    current["last_sequence"] = event["sequence"]
                    current["history"].append({
                        "event_id": event["event_id"], "sequence": event["sequence"],
                        "revision_id": payload["revision_id"], "state": payload["to_state"],
                        "cause": payload["cause"], "event_type": kind,
                    })

                elif kind == "mechanism_split":
                    parent_rid = payload.get("parent_registration_id")
                    parent = case["registrations"].get(parent_rid)
                    if parent is None:
                        raise LifecycleMaterializationError(f"{where}: parent registration is not in this case")
                    if payload.get("parent_mechanism_id") != parent["mechanism_id"]:
                        raise LifecycleMaterializationError(f"{where}: parent mechanism identity mismatch")
                    if payload.get("parent_old_revision_id") != parent["revision_id"]:
                        raise LifecycleMaterializationError(f"{where}: split parent revision is stale")
                    if (payload.get("parent_child_mapping_recorded") is not True
                            or payload.get("parent_marked_split_or_superseded") is not True
                            or payload.get("parent_history_preserved") is not True
                            or payload.get("automatic_evidence_copy") is not False):
                        raise LifecycleMaterializationError(f"{where}: D2 history/mapping/no-copy declarations incomplete")
                    children = payload.get("children")
                    if not isinstance(children, list) or len(children) < 2:
                        raise LifecycleMaterializationError(f"{where}: split requires at least two independently testable children")
                    parent["revision_id"] = payload["parent_new_revision_id"]
                    parent["state"] = "superseded"
                    parent["last_event_id"] = event["event_id"]
                    parent["last_sequence"] = event["sequence"]
                    parent["history"].append({
                        "event_id": event["event_id"], "sequence": event["sequence"],
                        "revision_id": parent["revision_id"], "state": "superseded",
                        "event_type": kind,
                    })
                    child_ids = []
                    for child in children:
                        if not isinstance(child, dict):
                            raise LifecycleMaterializationError(f"{where}: child entry must be an object")
                        mid, rid, rev = child.get("mechanism_id"), child.get("registration_id"), child.get("revision_id")
                        if not all(_text(v) for v in (mid, rid, rev)):
                            raise LifecycleMaterializationError(f"{where}: child requires new mechanism/registration/revision IDs")
                        if mid == parent["mechanism_id"]:
                            raise LifecycleMaterializationError(f"{where}: child must have a new mechanism identity")
                        if rid in case["registrations"]:
                            raise LifecycleMaterializationError(f"{where}: child registration ID already exists")
                        if child.get("case_id") != case["case_id"]:
                            raise LifecycleMaterializationError(f"{where}: child case_id mismatch")
                        if (child.get("parent_mechanism_id") != parent["mechanism_id"]
                                or child.get("parent_registration_id") != parent_rid):
                            raise LifecycleMaterializationError(f"{where}: child parent/derived_from mapping mismatch")
                        if child.get("state") not in {"pending", "待验"}:
                            raise LifecycleMaterializationError(f"{where}: new child must start pending")
                        if child.get("inherited_score") is not False or child.get("automatic_evidence_copy") is not False:
                            raise LifecycleMaterializationError(f"{where}: child cannot inherit parent score/evidence")
                        if not _text(child.get("child_claim")) or not _text(child.get("falsification_axis_ref")):
                            raise LifecycleMaterializationError(f"{where}: child claim and independent falsification axis are required")
                        try:
                            _definition_bytes, definition_digest = canonical_projection(child.get("definition_projection"))
                        except RegistrationError as exc:
                            raise LifecycleMaterializationError(f"{where}: child definition projection invalid: {exc}") from exc
                        if child.get("definition_digest") != definition_digest:
                            raise LifecycleMaterializationError(f"{where}: child definition digest mismatch")
                        case["registrations"][rid] = {
                            "mechanism_id": mid, "registration_id": rid, "revision_id": rev,
                            "case_id": case["case_id"], "state": child["state"],
                            "created_event_id": event["event_id"], "created_sequence": event["sequence"],
                            "last_event_id": event["event_id"], "last_sequence": event["sequence"],
                            "parent_mechanism_id": parent["mechanism_id"],
                            "parent_registration_id": parent_rid,
                            "child_claim": child["child_claim"],
                            "falsification_axis_ref": child["falsification_axis_ref"],
                            "definition_projection": child["definition_projection"],
                            "definition_digest": definition_digest,
                            "history": [{
                                "event_id": event["event_id"], "sequence": event["sequence"],
                                "revision_id": rev, "state": child["state"], "event_type": kind,
                            }],
                        }
                        child_ids.append(rid)
                    case["splits"].append({
                        "event_id": event["event_id"], "parent_registration_id": parent_rid,
                        "child_registration_ids": child_ids,
                        "evidence_mapping": payload.get("evidence_mapping", []),
                    })

                elif kind == "mechanism_merge":
                    canonical = payload.get("canonical_mechanism_id")
                    alias_ids = payload.get("alias_mechanism_ids")
                    source_ids = payload.get("source_registration_ids")
                    canonical_rid = payload.get("canonical_registration_id")
                    if not isinstance(source_ids, list) or not source_ids:
                        raise LifecycleMaterializationError(f"{where}: source registrations required")
                    sources = []
                    for rid in source_ids:
                        source = case["registrations"].get(rid)
                        if source is None:
                            raise LifecycleMaterializationError(f"{where}: source registration {rid!r} belongs to another/unknown case")
                        sources.append(source)
                    source_mechanisms = {item["mechanism_id"] for item in sources}
                    if source_mechanisms - {canonical} != set(alias_ids):
                        raise LifecycleMaterializationError(f"{where}: source registrations must exactly represent canonical plus all aliases")
                    canonical_reg = case["registrations"].get(canonical_rid)
                    if canonical_reg is None or canonical_reg["mechanism_id"] != canonical:
                        raise LifecycleMaterializationError(f"{where}: canonical registration must be an existing same-case registration")
                    if not all(payload.get(k) is True for k in (
                        "physical_causal_equivalence", "premise_equivalence", "axis_equivalence",
                        "evidence_applicability_rechecked", "history_preserved",
                    )):
                        raise LifecycleMaterializationError(f"{where}: merge equivalence/evidence/history declarations incomplete")
                    active = [
                        item for item in case["registrations"].values()
                        if item["mechanism_id"] == canonical
                        and item["state"] not in {"dead", "死亡", "终态死亡", "superseded", "已拆分", "被替代"}
                    ]
                    if len(active) != 1 or active[0]["registration_id"] != canonical_rid:
                        raise LifecycleMaterializationError(f"{where}: canonical must have exactly one non-terminal registration in this case")
                    if payload.get("canonical_registration_strategy") == "reuse_unique_active_canonical":
                        if canonical_rid not in source_ids or payload.get("canonical_registration_reason") != "unique_active_canonical":
                            raise LifecycleMaterializationError(f"{where}: invalid canonical reuse declaration")
                    elif payload.get("canonical_registration_strategy") == "new_pending_canonical":
                        if canonical_rid in source_ids or canonical_reg["state"] not in {"pending", "待验"}:
                            raise LifecycleMaterializationError(f"{where}: new canonical registration must be distinct and pending")
                        if payload.get("canonical_registration_reason") not in {"first_registration", "prior_canonical_instance_terminal"}:
                            raise LifecycleMaterializationError(f"{where}: invalid new canonical reason")
                    else:
                        raise LifecycleMaterializationError(f"{where}: unsupported canonical registration strategy")
                    for alias in alias_ids:
                        if alias == canonical:
                            raise LifecycleMaterializationError(f"{where}: canonical cannot alias itself")
                        prior = case["aliases"].get(alias)
                        if prior is not None and prior != canonical:
                            raise LifecycleMaterializationError(f"{where}: alias already points to a different canonical")
                    inherited = {a for a, target in case["aliases"].items() if target == canonical}
                    if not inherited.issubset(set(alias_ids)):
                        raise LifecycleMaterializationError(f"{where}: merge must flatten all inherited aliases")
                    for alias in alias_ids:
                        case["aliases"][alias] = canonical
                    case["merges"].append({
                        "event_id": event["event_id"], "canonical_mechanism_id": canonical,
                        "canonical_registration_id": canonical_rid,
                        "alias_mechanism_ids": list(alias_ids),
                        "source_registration_ids": list(source_ids),
                    })

                elif kind == "state_re_evaluated":
                    case["reevaluations"].append({
                        "event_id": event["event_id"], **payload,
                    })

                elif kind in {"candidate_view_snapshot_created", "candidate_view_rebuilt"}:
                    rows = payload.get("rows", [])
                    for row in rows:
                        for member in row.get("member_registrations", []):
                            reg = case["registrations"].get(member.get("registration_id"))
                            if reg is None or reg["mechanism_id"] != member.get("mechanism_id"):
                                raise LifecycleMaterializationError(
                                    f"{where}: candidate view member is not registered in this case"
                                )
                    case["snapshots"].append({
                        "event_id": event["event_id"], "sequence": event["sequence"],
                        "snapshot_id": payload["snapshot_id"],
                        "previous_snapshot_id": payload.get("previous_snapshot_id"),
                        "re_evaluation_id": payload["re_evaluation_id"],
                        "candidate_count": payload["candidate_count"],
                        "sigma": payload["sigma"],
                        "rows": rows,
                    })

        # No case may expose an alias as an active registration in its current snapshot.
        for case_id, case in cases.items():
            if case["snapshots"]:
                latest = case["snapshots"][-1]
                for row in latest["rows"]:
                    if row.get("row_status") != "active":
                        continue
                    for member in row.get("member_registrations", []):
                        mid = member.get("mechanism_id")
                        if mid in case["aliases"]:
                            raise LifecycleMaterializationError(
                                f"case {case_id}: alias mechanism {mid} appears as active candidate member"
                            )
            case["event_head"] = case["event_ids"][-1] if case["event_ids"] else None
            case["event_count"] = len(case["event_ids"])
        return cases

    def rebuild(self, events: Iterable[dict[str, Any]]) -> dict[str, dict[str, Any]]:
        cases = self.project(events)
        db = self._connect()
        try:
            db.execute("BEGIN IMMEDIATE")
            for case_id, projection in cases.items():
                raw = _canonical(projection).decode("utf-8")
                digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
                db.execute("""
                    INSERT INTO lifecycle_case_projection
                    (case_id,event_count,event_head,projection_json,projection_digest,rebuilt_at)
                    VALUES (?,?,?,?,?,CURRENT_TIMESTAMP)
                    ON CONFLICT(case_id) DO UPDATE SET
                      event_count=excluded.event_count,
                      event_head=excluded.event_head,
                      projection_json=excluded.projection_json,
                      projection_digest=excluded.projection_digest,
                      rebuilt_at=CURRENT_TIMESTAMP
                """, (case_id, projection["event_count"], projection["event_head"], raw, digest))
            db.execute("COMMIT")
            return cases
        except Exception:
            if db.in_transaction:
                db.execute("ROLLBACK")
            raise
        finally:
            db.close()

    def rebuild_from_store(self, event_store: SQLiteRuntimeEventStore) -> dict[str, dict[str, Any]]:
        # Recovery path: the immutable event stream is always authoritative.
        return self.rebuild(event_store.list_events())

    def get_case(self, case_id: str) -> dict[str, Any] | None:
        with self._connect() as db:
            row = db.execute(
                "SELECT * FROM lifecycle_case_projection WHERE case_id=?", (case_id,)
            ).fetchone()
        if row is None:
            return None
        raw = row["projection_json"]
        if hashlib.sha256(raw.encode("utf-8")).hexdigest() != row["projection_digest"]:
            raise LifecycleMaterializationError("materialized projection digest mismatch")
        return json.loads(raw)


class IdentityLifecycleCommands:
    """Host-side event commands; caller supplies engine-owned semantic findings."""

    def __init__(self, event_store: SQLiteRuntimeEventStore,
                 materializer: IdentityLifecycleMaterializer,
                 registration_store: Any | None = None):
        self.store = event_store
        self.materializer = materializer
        self.registration_store = registration_store
        # Startup recovery: rebuild the projection and synchronize the formal
        # registration lookup index from the immutable event stream.
        self._refresh()

    def _refresh(self) -> dict[str, dict[str, Any]]:
        cases = self.materializer.rebuild_from_store(self.store)
        sync_state = getattr(self.registration_store, "sync_lifecycle_case", None)
        if callable(sync_state):
            for case_id, projection in cases.items():
                sync_state(case_id, projection["registrations"])
        return cases

    def transition(self, *, case_id: str, registration_id: str,
                   to_state: str, cause: str, idempotency_key: str,
                   own_axis_evidence: bool = False,
                   evidence_refs: list[str] | None = None,
                   covered_axes: list[str] | None = None,
                   aggregation_event_id: str | None = None) -> list[dict[str, Any]]:
        cases = self._refresh()
        case = cases.get(case_id)
        if case is None:
            raise LifecycleMaterializationError("unknown case")
        current = case["registrations"].get(registration_id)
        if current is None:
            raise LifecycleMaterializationError("registration does not belong to case")
        if not _text(to_state) or not _text(cause):
            raise LifecycleMaterializationError("to_state and cause are required")
        terminal = {"dead", "死亡", "终态死亡", "superseded", "已拆分", "被替代"}
        if current["state"] in terminal:
            raise LifecycleMaterializationError("terminal registration cannot be revived or transitioned")
        if to_state in {"superseded", "已拆分", "被替代"}:
            raise LifecycleMaterializationError("superseded state must be emitted through a validated split event")
        if to_state in {"dead", "死亡", "终态死亡"}:
            if cause == "direction_exclusion":
                raise LifecycleMaterializationError("direction exclusion cannot kill a mechanism")
            if own_axis_evidence is not True or not evidence_refs or not covered_axes:
                raise LifecycleMaterializationError("registration death requires own-axis evidence, evidence_refs and covered_axes")
            if any(not _text(v) for v in evidence_refs + covered_axes):
                raise LifecycleMaterializationError("death evidence and covered axes must be non-empty text references")
        if to_state == current["state"]:
            raise LifecycleMaterializationError("registration transition must change state")
        new_revision = "REV-TRANS-" + hashlib.sha256(
            (idempotency_key + registration_id + current["revision_id"]).encode()
        ).hexdigest()[:18].upper()
        event = {
            "actor_module": "engine", "event_type": "registration_transition",
            "identity_snapshot": {
                "mechanism_id": current["mechanism_id"],
                "registration_id": registration_id,
                "revision_id": new_revision,
            },
            "payload": {
                "case_id": case_id, "registration_id": registration_id,
                "to_state": to_state, "cause": cause, "revision_id": new_revision,
                "from_revision_id": current["revision_id"],
                **({"aggregation_event_id": aggregation_event_id} if aggregation_event_id else {}),
                "own_axis_evidence": own_axis_evidence,
                "evidence_refs": evidence_refs or [],
                "covered_axes": covered_axes or [],
            },
        }
        result = self.store.append_batch([event], idempotency_key=idempotency_key)
        self._refresh()
        return result

    def split(self, *, case_id: str, parent_registration_id: str,
              children: list[dict[str, Any]], mapping_record_ref: str,
              evidence_mapping: list[dict[str, Any]],
              idempotency_key: str) -> list[dict[str, Any]]:
        cases = self._refresh()
        case = cases.get(case_id)
        if case is None:
            raise LifecycleMaterializationError("unknown case")
        parent = case["registrations"].get(parent_registration_id)
        if parent is None:
            raise LifecycleMaterializationError("parent registration does not belong to case")
        if not _text(mapping_record_ref) or not isinstance(evidence_mapping, list):
            raise LifecycleMaterializationError("split mapping record and explicit evidence mapping list required")
        prepared_children = []
        seen_definition_digests: set[str] = set()
        find_digest = getattr(self.registration_store, "find_identity_by_digest", None)
        for index, child in enumerate(children, 1):
            if not isinstance(child, dict):
                raise LifecycleMaterializationError("each child must be an object")
            try:
                definition_bytes, definition_digest = canonical_projection(child.get("definition_projection"))
            except RegistrationError as exc:
                raise LifecycleMaterializationError(f"child definition projection invalid: {exc}") from exc
            if definition_digest in seen_definition_digests:
                raise LifecycleMaterializationError("two split children cannot claim the same canonical definition")
            seen_definition_digests.add(definition_digest)
            if callable(find_digest):
                existing_mechanism = find_digest(definition_digest)
                if existing_mechanism is not None:
                    raise LifecycleMaterializationError(
                        f"split child definition already belongs to mechanism {existing_mechanism}; do not mint a duplicate identity"
                    )
            seed = hashlib.sha256(
                (case_id + "|" + idempotency_key + "|" + str(index) + "|" + definition_digest).encode()
            ).hexdigest().upper()
            prepared = {
                "mechanism_id": "MECH-SPLIT-" + seed[:24],
                "registration_id": "REGI-SPLIT-" + seed[24:48],
                "revision_id": "REV-SPLIT-" + seed[48:64],
                "definition_projection": child["definition_projection"],
                "definition_digest": definition_digest,
                "child_claim": child.get("child_claim"),
                "falsification_axis_ref": child.get("falsification_axis_ref"),
                "state": "pending",
                "case_id": case_id,
                "parent_mechanism_id": parent["mechanism_id"],
                "parent_registration_id": parent_registration_id,
                "inherited_score": False,
                "automatic_evidence_copy": False,
            }
            prepared_children.append(prepared)
        child_registration_ids = {item.get("registration_id") for item in prepared_children}
        for mapping in evidence_mapping:
            if not isinstance(mapping, dict):
                raise LifecycleMaterializationError("split evidence mapping rows must be objects")
            required_mapping = (
                "source_evidence_ref", "child_registration_id", "physical_quantity",
                "trigger_window", "operating_state", "coverage_scope",
                "applicability_result", "applicability_basis_ref",
            )
            if any(not _text(mapping.get(field)) for field in required_mapping):
                raise LifecycleMaterializationError("split evidence mapping lacks a source, child, physical axis, coverage or basis field")
            if mapping["child_registration_id"] not in child_registration_ids:
                raise LifecycleMaterializationError("split evidence mapping targets a child outside this split")
            if mapping["applicability_result"] not in {"applicable", "not_applicable", "pending"}:
                raise LifecycleMaterializationError("split evidence mapping applicability_result is invalid")
        payload = {
            "case_id": case_id,
            "parent_mechanism_id": parent["mechanism_id"],
            "parent_registration_id": parent_registration_id,
            "parent_old_revision_id": parent["revision_id"],
            "parent_new_revision_id": f"REV-SPLIT-{hashlib.sha256((idempotency_key + parent_registration_id).encode()).hexdigest()[:16].upper()}",
            "parent_child_mapping_recorded": True,
            "parent_child_mapping_record_ref": mapping_record_ref,
            "parent_marked_split_or_superseded": True,
            "parent_history_preserved": True,
            "automatic_evidence_copy": False,
            "evidence_mapping": evidence_mapping,
            "children": prepared_children,
        }
        event = {"actor_module": "engine", "event_type": "mechanism_split", "payload": payload}
        result = self.store.append_batch([event], idempotency_key=idempotency_key)
        self._refresh()
        return result

    def merge(self, *, case_id: str, canonical_mechanism_id: str,
              alias_mechanism_ids: list[str], source_registration_ids: list[str],
              physical_causal_equivalence: bool, premise_equivalence: bool,
              axis_equivalence: bool, evidence_applicability_rechecked: bool,
              evidence_mapping_refs: list[str], idempotency_key: str) -> list[dict[str, Any]]:
        cases = self._refresh()
        case = cases.get(case_id)
        if case is None:
            raise LifecycleMaterializationError("unknown case")
        if not all(isinstance(v, bool) and v for v in (
            physical_causal_equivalence, premise_equivalence, axis_equivalence,
            evidence_applicability_rechecked,
        )):
            raise LifecycleMaterializationError("merge requires explicit positive equivalence and evidence recheck declarations")
        if not evidence_mapping_refs or any(not _text(v) for v in evidence_mapping_refs):
            raise LifecycleMaterializationError("merge requires explicit evidence applicability mapping references")
        regs = case["registrations"]
        sources = [regs.get(rid) for rid in source_registration_ids]
        if not sources or any(x is None for x in sources):
            raise LifecycleMaterializationError("all merge source registrations must belong to this case")
        source_mechanisms = {x["mechanism_id"] for x in sources}
        if source_mechanisms - {canonical_mechanism_id} != set(alias_mechanism_ids):
            raise LifecycleMaterializationError("source registrations must exactly represent canonical plus all aliases")
        active = [
            x for x in regs.values()
            if x["mechanism_id"] == canonical_mechanism_id
            and x["state"] not in {"dead", "死亡", "终态死亡", "superseded", "已拆分", "被替代"}
        ]
        events: list[dict[str, Any]] = []
        if len(active) > 1:
            raise LifecycleMaterializationError("multiple active canonical registrations; merge blocked")
        if len(active) == 1:
            canonical = active[0]
            strategy, reason = "reuse_unique_active_canonical", "unique_active_canonical"
            if canonical["registration_id"] not in source_registration_ids:
                raise LifecycleMaterializationError("reused canonical registration must be included among merge sources")
        else:
            canonical_rid = "REGI-" + hashlib.sha256((idempotency_key + canonical_mechanism_id).encode()).hexdigest()[:24].upper()
            canonical_rev = "REV-" + hashlib.sha256((idempotency_key + canonical_rid).encode()).hexdigest()[:16].upper()
            canonical = {
                "mechanism_id": canonical_mechanism_id, "registration_id": canonical_rid,
                "revision_id": canonical_rev, "state": "pending",
            }
            prior = [x for x in regs.values() if x["mechanism_id"] == canonical_mechanism_id]
            reason = "prior_canonical_instance_terminal" if prior else "first_registration"
            strategy = "new_pending_canonical"
            events.append({
                "actor_module": "engine", "event_type": "registration_created",
                "identity_snapshot": {
                    "mechanism_id": canonical_mechanism_id,
                    "registration_id": canonical_rid, "revision_id": canonical_rev,
                },
                "payload": {
                    "case_id": case_id, "mechanism_id": canonical_mechanism_id,
                    "registration_id": canonical_rid, "revision_id": canonical_rev,
                    "state": "pending",
                },
            })
        inherited_aliases = [a for a, target in case["aliases"].items() if target == canonical_mechanism_id]
        if not set(inherited_aliases).issubset(set(alias_mechanism_ids)):
            raise LifecycleMaterializationError("merge must explicitly flatten every inherited alias")
        flattened_aliases = list(dict.fromkeys(alias_mechanism_ids + inherited_aliases))
        payload = {
            "case_id": case_id,
            "canonical_mechanism_id": canonical_mechanism_id,
            "alias_mechanism_ids": flattened_aliases,
            "source_registration_ids": list(dict.fromkeys(source_registration_ids)),
            "physical_causal_equivalence": True,
            "premise_equivalence": True,
            "axis_equivalence": True,
            "evidence_applicability_rechecked": True,
            "evidence_mapping_refs": evidence_mapping_refs,
            "history_preserved": True,
            "canonical_registration_id": canonical["registration_id"],
            "canonical_registration_strategy": strategy,
            "canonical_registration_reason": reason,
        }
        events.append({"actor_module": "engine", "event_type": "mechanism_merge", "payload": payload})
        result = self.store.append_batch(events, idempotency_key=idempotency_key)
        self._refresh()
        return result

    def reevaluate_candidate_view(self, *, case_id: str, diagnostic_state_ref: str,
                                  evaluation_reason: str, rows: list[dict[str, Any]],
                                  idempotency_key: str) -> list[dict[str, Any]]:
        cases = self._refresh()
        case = cases.get(case_id)
        if case is None:
            raise LifecycleMaterializationError("unknown case")
        prior_snapshot = case["snapshots"][-1] if case["snapshots"] else None
        base_id = prior_snapshot["snapshot_id"] if prior_snapshot else None
        snapshot_id = "CV-" + hashlib.sha256((idempotency_key + case_id).encode()).hexdigest()[:20].upper()
        reeval_id = "RE-" + hashlib.sha256((idempotency_key + diagnostic_state_ref).encode()).hexdigest()[:20].upper()
        projection_payload = {
            "snapshot_id": snapshot_id,
            "previous_snapshot_id": base_id,
            "re_evaluation_id": reeval_id,
            "rebuild_reason": evaluation_reason,
            "source_state_ref": diagnostic_state_ref,
            "candidate_count": len(rows),
            "sigma": sum(float(row["confidence_value"]) for row in rows),
            "rows": rows,
        }
        projection = build_semantic_view_projection(projection_payload)
        previous_projection = None
        if prior_snapshot is not None:
            previous_projection = build_semantic_view_projection({
                "snapshot_id": prior_snapshot["snapshot_id"],
                "previous_snapshot_id": prior_snapshot["previous_snapshot_id"],
                "re_evaluation_id": prior_snapshot["re_evaluation_id"],
                "rebuild_reason": "prior",
                "source_state_ref": "prior",
                "candidate_count": prior_snapshot["candidate_count"],
                "sigma": prior_snapshot["sigma"],
                "rows": prior_snapshot["rows"],
            })
        changed = previous_projection is None or projection != previous_projection
        event_payload = {
            "case_id": case_id,
            "re_evaluation_id": reeval_id,
            "cycle_id": "CYCLE-" + hashlib.sha256((idempotency_key + ":cycle").encode()).hexdigest()[:16].upper(),
            "diagnostic_state_ref": diagnostic_state_ref,
            "base_snapshot_id": base_id,
            "evaluation_reason": evaluation_reason,
            "semantic_view_projection": projection,
            "evaluation_result": "changed" if changed else "unchanged",
        }
        events = [{"actor_module": "engine", "event_type": "state_re_evaluated", "payload": event_payload}]
        if changed:
            events.append({
                "actor_module": "engine",
                "event_type": "candidate_view_snapshot_created" if base_id is None else "candidate_view_rebuilt",
                "payload": {**projection_payload, "case_id": case_id},
            })
        result = self.store.append_batch(events, idempotency_key=idempotency_key)
        self._refresh()
        return result
