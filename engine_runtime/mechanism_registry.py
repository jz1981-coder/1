"""Engine-owned, append-only mechanism identity lifecycle registry.

The registry issues mechanism/registration/revision identities only after an
explicit Engine review decision. It never consumes raw target-model responses.
It stores reviewed mechanism definitions and provenance references; it does
not prove the physical truth of the reviewed claim.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


TERMINAL_STATUSES = {"falsified", "superseded", "withdrawn"}
ALL_STATUSES = {"pending", "active", *TERMINAL_STATUSES}
IDENTITY_FIELDS = (
    "semantic_claim", "failure_mode", "physical_process",
    "necessary_conditions", "falsification_axes",
)


def _canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False)


def _digest(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _id(prefix: str) -> str:
    return prefix + "-" + uuid.uuid4().hex


def _text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


class EngineMechanismRegistry:
    """Durable identity registry; share its DB with the Engine authority service."""

    def __init__(self, database_path: str | Path):
        if database_path is None or not str(database_path).strip() or str(database_path) == ":memory:":
            raise ValueError("mechanism registry requires an explicit durable database path")
        self.database_path = str(database_path)
        Path(self.database_path).parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.database_path, timeout=30, isolation_level=None)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA synchronous=FULL")
        return db

    def _initialize(self) -> None:
        with self._connect() as db:
            mode = db.execute("PRAGMA journal_mode").fetchone()[0]
            if str(mode).lower() != "wal":
                db.execute("PRAGMA journal_mode=WAL")
            db.execute("""CREATE TABLE IF NOT EXISTS engine_mechanism_definitions (
                mechanism_id TEXT PRIMARY KEY,
                identity_signature TEXT NOT NULL,
                created_event_id TEXT NOT NULL UNIQUE
            )""")
            db.execute("""CREATE TABLE IF NOT EXISTS engine_mechanism_registrations (
                registration_id TEXT PRIMARY KEY,
                mechanism_id TEXT NOT NULL REFERENCES engine_mechanism_definitions(mechanism_id),
                case_id TEXT NOT NULL,
                run_id TEXT NOT NULL,
                created_event_id TEXT NOT NULL UNIQUE,
                UNIQUE(case_id, run_id, registration_id)
            )""")
            db.execute("""CREATE TABLE IF NOT EXISTS engine_mechanism_revisions (
                revision_id TEXT PRIMARY KEY,
                registration_id TEXT NOT NULL REFERENCES engine_mechanism_registrations(registration_id),
                revision_no INTEGER NOT NULL,
                payload_json TEXT NOT NULL,
                payload_hash TEXT NOT NULL,
                created_event_id TEXT NOT NULL UNIQUE,
                UNIQUE(registration_id, revision_no)
            )""")
            db.execute("""CREATE TABLE IF NOT EXISTS engine_mechanism_events (
                sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                event_id TEXT NOT NULL UNIQUE,
                event_type TEXT NOT NULL,
                mechanism_id TEXT NOT NULL,
                registration_id TEXT,
                revision_id TEXT,
                case_id TEXT NOT NULL,
                run_id TEXT NOT NULL,
                status TEXT,
                decision_id TEXT NOT NULL UNIQUE,
                event_json TEXT NOT NULL,
                event_hash TEXT NOT NULL
            )""")
            for table in (
                "engine_mechanism_definitions",
                "engine_mechanism_registrations",
                "engine_mechanism_revisions",
                "engine_mechanism_events",
            ):
                db.execute(f"""CREATE TRIGGER IF NOT EXISTS {table}_no_update
                    BEFORE UPDATE ON {table}
                    BEGIN SELECT RAISE(ABORT, 'Engine mechanism registry is append-only'); END""")
                db.execute(f"""CREATE TRIGGER IF NOT EXISTS {table}_no_delete
                    BEFORE DELETE ON {table}
                    BEGIN SELECT RAISE(ABORT, 'Engine mechanism registry is append-only'); END""")

    @staticmethod
    def _validate_review(decision: Any) -> tuple[str, str]:
        if not isinstance(decision, dict) or decision.get("owner") != "Engine":
            raise ValueError("Engine-owned review decision is required")
        if decision.get("review_status") != "approved":
            raise ValueError("mechanism identity issuance requires an approved Engine review")
        if not _text(decision.get("decision_id")):
            raise ValueError("Engine review decision_id is required")
        if not _text(decision.get("review_ref")):
            raise ValueError("Engine review_ref is required")
        if decision.get("review_scope") != "mechanism_identity_and_physical_claim":
            raise ValueError("Engine review scope must cover identity and physical claim")
        return decision["decision_id"], decision["review_ref"]

    @staticmethod
    def _validate_facts(payload: Any, fact_registry: Any) -> dict[str, dict[str, Any]]:
        if not isinstance(payload, dict):
            raise ValueError("reviewed mechanism payload must be an object")
        for field in IDENTITY_FIELDS:
            value = payload.get(field)
            if field in ("necessary_conditions", "falsification_axes"):
                if not isinstance(value, list) or not value or any(not _text(item) for item in value):
                    raise ValueError(f"{field} must be a non-empty list of explicit text")
            elif not _text(value):
                raise ValueError(f"{field} must be explicit non-empty text")
        if not isinstance(payload.get("source_fact_ids"), list) or not payload["source_fact_ids"]:
            raise ValueError("source_fact_ids must cite Engine facts")
        if not isinstance(fact_registry, list):
            raise ValueError("Engine fact registry is required")
        facts = {
            row.get("fact_id"): row for row in fact_registry
            if isinstance(row, dict) and _text(row.get("fact_id"))
        }
        refs = payload["source_fact_ids"]
        if len(set(refs)) != len(refs) or any(
            not _text(fid) or fid not in facts
            or facts[fid].get("epistemic_status") not in ("observed", "inferred")
            for fid in refs
        ):
            raise ValueError("mechanism provenance must cite unique observed/inferred Engine fact IDs")
        return facts

    @staticmethod
    def _identity_signature(payload: dict[str, Any]) -> str:
        identity = {field: payload[field] for field in IDENTITY_FIELDS}
        return _digest(_canonical(identity))

    @staticmethod
    def _event(
        *, event_type: str, mechanism_id: str, registration_id: str | None,
        revision_id: str | None, case_id: str, run_id: str, status: str | None,
        decision_id: str, review_ref: str, details: dict[str, Any],
    ) -> tuple[str, str, str]:
        event_id = _id("MEVENT")
        event = {
            "owner": "Engine", "event_id": event_id, "event_type": event_type,
            "mechanism_id": mechanism_id, "registration_id": registration_id,
            "revision_id": revision_id, "case_id": case_id, "run_id": run_id,
            "status": status, "decision_id": decision_id, "review_ref": review_ref,
            "details": details, "created_at": datetime.now(timezone.utc).isoformat(),
        }
        encoded = _canonical(event)
        return event_id, encoded, _digest(encoded)

    def _insert_event(self, db: sqlite3.Connection, event: tuple[str, str, str],
                      *, event_type: str, mechanism_id: str,
                      registration_id: str | None, revision_id: str | None,
                      case_id: str, run_id: str, status: str | None,
                      decision_id: str) -> None:
        event_id, encoded, event_hash = event
        db.execute("""INSERT INTO engine_mechanism_events
            (event_id,event_type,mechanism_id,registration_id,revision_id,
             case_id,run_id,status,decision_id,event_json,event_hash)
            VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
            (event_id,event_type,mechanism_id,registration_id,revision_id,
             case_id,run_id,status,decision_id,encoded,event_hash))

    def register_new(
        self, *, case_id: str, run_id: str, decision: dict[str, Any],
        payload: dict[str, Any], fact_registry: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Issue a new mechanism identity and first pending registration."""
        decision_id, review_ref = self._validate_review(decision)
        self._validate_facts(payload, fact_registry)
        if not _text(case_id) or not _text(run_id):
            raise ValueError("case_id and run_id are required")
        mechanism_id, registration_id, revision_id = (
            _id("MECH"), _id("MREG"), _id("MREV")
        )
        signature = self._identity_signature(payload)
        event = self._event(
            event_type="mechanism_registered", mechanism_id=mechanism_id,
            registration_id=registration_id, revision_id=revision_id,
            case_id=case_id, run_id=run_id, status="pending",
            decision_id=decision_id, review_ref=review_ref,
            details={"identity_signature": signature, "payload": payload},
        )
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                self._insert_event(db, event, event_type="mechanism_registered",
                    mechanism_id=mechanism_id, registration_id=registration_id,
                    revision_id=revision_id, case_id=case_id, run_id=run_id,
                    status="pending", decision_id=decision_id)
                db.execute("INSERT INTO engine_mechanism_definitions VALUES (?,?,?)",
                           (mechanism_id, signature, event[0]))
                db.execute("INSERT INTO engine_mechanism_registrations VALUES (?,?,?,?,?)",
                           (registration_id, mechanism_id, case_id, run_id, event[0]))
                encoded = _canonical(payload)
                db.execute("INSERT INTO engine_mechanism_revisions VALUES (?,?,?,?,?,?)",
                           (revision_id, registration_id, 1, encoded, _digest(encoded), event[0]))
                db.commit()
            except Exception:
                db.rollback()
                raise
        return {"status": "registered_pending", "mechanism_id": mechanism_id,
                "registration_id": registration_id, "revision_id": revision_id,
                "registration_status": "pending", "event_id": event[0]}

    def re_register(
        self, *, mechanism_id: str, case_id: str, run_id: str,
        decision: dict[str, Any], payload: dict[str, Any],
        fact_registry: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Create a new registration for an existing mechanism after prior terminal state."""
        decision_id, review_ref = self._validate_review(decision)
        self._validate_facts(payload, fact_registry)
        if not all(_text(value) for value in (mechanism_id, case_id, run_id)):
            raise ValueError("mechanism_id, case_id and run_id are required")
        registration_id, revision_id = _id("MREG"), _id("MREV")
        event = self._event(event_type="mechanism_reregistered",
            mechanism_id=mechanism_id, registration_id=registration_id,
            revision_id=revision_id, case_id=case_id, run_id=run_id,
            status="pending", decision_id=decision_id, review_ref=review_ref,
            details={"payload": payload, "reason": decision.get("reason")})
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                definition = db.execute(
                    "SELECT identity_signature FROM engine_mechanism_definitions WHERE mechanism_id=?",
                    (mechanism_id,)).fetchone()
                if definition is None:
                    raise ValueError("cannot re-register an unknown mechanism_id")
                if definition["identity_signature"] != self._identity_signature(payload):
                    raise ValueError("changed physical claim requires a new mechanism_id, not re-registration")
                prior = db.execute("""SELECT r.registration_id,
                    (SELECT e.status FROM engine_mechanism_events e
                     WHERE e.registration_id=r.registration_id ORDER BY e.sequence DESC LIMIT 1) AS status
                    FROM engine_mechanism_registrations r
                    WHERE r.case_id=? AND r.run_id=? AND r.mechanism_id=?""",
                    (case_id, run_id, mechanism_id)).fetchall()
                if not prior or any(row["status"] not in TERMINAL_STATUSES for row in prior):
                    raise ValueError("re-registration requires all prior case/run registrations to be terminal")
                self._insert_event(db, event, event_type="mechanism_reregistered",
                    mechanism_id=mechanism_id, registration_id=registration_id,
                    revision_id=revision_id, case_id=case_id, run_id=run_id,
                    status="pending", decision_id=decision_id)
                db.execute("INSERT INTO engine_mechanism_registrations VALUES (?,?,?,?,?)",
                           (registration_id, mechanism_id, case_id, run_id, event[0]))
                encoded = _canonical(payload)
                db.execute("INSERT INTO engine_mechanism_revisions VALUES (?,?,?,?,?,?)",
                           (revision_id, registration_id, 1, encoded, _digest(encoded), event[0]))
                db.commit()
            except Exception:
                db.rollback()
                raise
        return {"status": "reregistered_pending", "mechanism_id": mechanism_id,
                "registration_id": registration_id, "revision_id": revision_id,
                "registration_status": "pending", "event_id": event[0]}

    def revise(
        self, *, registration_id: str, decision: dict[str, Any],
        payload: dict[str, Any], fact_registry: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Append a revision without changing the registered physical proposition."""
        decision_id, review_ref = self._validate_review(decision)
        self._validate_facts(payload, fact_registry)
        if not _text(registration_id) or not _text(decision.get("reason")):
            raise ValueError("registration_id and revision reason are required")
        revision_id = _id("MREV")
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                registration = db.execute(
                    "SELECT * FROM engine_mechanism_registrations WHERE registration_id=?",
                    (registration_id,)).fetchone()
                if registration is None:
                    raise ValueError("unknown registration_id")
                latest_status = db.execute(
                    "SELECT status FROM engine_mechanism_events WHERE registration_id=? ORDER BY sequence DESC LIMIT 1",
                    (registration_id,)).fetchone()["status"]
                if latest_status not in ("pending", "active"):
                    raise ValueError("terminal registration cannot be revised")
                definition = db.execute(
                    "SELECT identity_signature FROM engine_mechanism_definitions WHERE mechanism_id=?",
                    (registration["mechanism_id"],)).fetchone()
                if definition["identity_signature"] != self._identity_signature(payload):
                    raise ValueError("changed physical claim requires a new mechanism_id and registration")
                latest = db.execute(
                    "SELECT revision_no FROM engine_mechanism_revisions WHERE registration_id=? ORDER BY revision_no DESC LIMIT 1",
                    (registration_id,)).fetchone()
                revision_no = latest["revision_no"] + 1
                event = self._event(event_type="mechanism_revision_created",
                    mechanism_id=registration["mechanism_id"], registration_id=registration_id,
                    revision_id=revision_id, case_id=registration["case_id"],
                    run_id=registration["run_id"], status=latest_status,
                    decision_id=decision_id, review_ref=review_ref,
                    details={"revision_no": revision_no, "reason": decision["reason"], "payload": payload})
                self._insert_event(db, event, event_type="mechanism_revision_created",
                    mechanism_id=registration["mechanism_id"], registration_id=registration_id,
                    revision_id=revision_id, case_id=registration["case_id"],
                    run_id=registration["run_id"], status=latest_status, decision_id=decision_id)
                encoded = _canonical(payload)
                db.execute("INSERT INTO engine_mechanism_revisions VALUES (?,?,?,?,?,?)",
                           (revision_id, registration_id, revision_no, encoded, _digest(encoded), event[0]))
                db.commit()
            except Exception:
                db.rollback()
                raise
        return {"status": "revision_created", "mechanism_id": registration["mechanism_id"],
                "registration_id": registration_id, "revision_id": revision_id,
                "revision_no": revision_no, "event_id": event[0]}

    def transition_status(
        self, *, registration_id: str, new_status: str,
        decision: dict[str, Any],
    ) -> dict[str, Any]:
        """Append an Engine status decision; terminal registrations cannot be revived."""
        decision_id, review_ref = self._validate_review(decision)
        if new_status not in ALL_STATUSES or not _text(registration_id):
            raise ValueError("valid registration_id and status are required")
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                registration = db.execute(
                    "SELECT * FROM engine_mechanism_registrations WHERE registration_id=?",
                    (registration_id,)).fetchone()
                if registration is None:
                    raise ValueError("unknown registration_id")
                current = db.execute(
                    "SELECT status FROM engine_mechanism_events WHERE registration_id=? ORDER BY sequence DESC LIMIT 1",
                    (registration_id,)).fetchone()["status"]
                allowed = {
                    "pending": {"active", "withdrawn"},
                    "active": {"falsified", "superseded", "withdrawn"},
                }
                if new_status not in allowed.get(current, set()):
                    raise ValueError(f"invalid registration status transition: {current} -> {new_status}")
                event = self._event(event_type="registration_status_changed",
                    mechanism_id=registration["mechanism_id"], registration_id=registration_id,
                    revision_id=None, case_id=registration["case_id"],
                    run_id=registration["run_id"], status=new_status,
                    decision_id=decision_id, review_ref=review_ref,
                    details={"prior_status": current, "reason": decision.get("reason")})
                self._insert_event(db, event, event_type="registration_status_changed",
                    mechanism_id=registration["mechanism_id"], registration_id=registration_id,
                    revision_id=None, case_id=registration["case_id"],
                    run_id=registration["run_id"], status=new_status, decision_id=decision_id)
                db.commit()
            except Exception:
                db.rollback()
                raise
        return {"status": "status_changed", "registration_id": registration_id,
                "prior_status": current, "registration_status": new_status, "event_id": event[0]}

    def get_registration(self, registration_id: str) -> dict[str, Any] | None:
        with self._connect() as db:
            row = db.execute(
                "SELECT * FROM engine_mechanism_registrations WHERE registration_id=?",
                (registration_id,)).fetchone()
            if row is None:
                return None
            events = db.execute(
                "SELECT * FROM engine_mechanism_events WHERE registration_id=? ORDER BY sequence",
                (registration_id,)).fetchall()
            if not events:
                raise RuntimeError("registration has no immutable lifecycle event")
            for event in events:
                if _digest(event["event_json"]) != event["event_hash"]:
                    raise RuntimeError("mechanism lifecycle event integrity check failed")
            latest = events[-1]
            revision = db.execute(
                "SELECT * FROM engine_mechanism_revisions WHERE registration_id=? ORDER BY revision_no DESC LIMIT 1",
                (registration_id,)).fetchone()
            if revision is None or _digest(revision["payload_json"]) != revision["payload_hash"]:
                raise RuntimeError("mechanism revision integrity check failed")
            return {
                "mechanism_id": row["mechanism_id"],
                "registration_id": registration_id,
                "revision_id": revision["revision_id"],
                "revision_no": revision["revision_no"],
                "registration_status": latest["status"],
                "case_id": row["case_id"], "run_id": row["run_id"],
                "payload": json.loads(revision["payload_json"]),
                "event_ids": [event["event_id"] for event in events],
            }

    def identity_snapshot(self, *, case_id: str, run_id: str,
                          mechanism_ids: list[str]) -> list[dict[str, str]]:
        """Build the exact current identity triples for active Engine registrations."""
        if not isinstance(mechanism_ids, list) or not mechanism_ids or len(set(mechanism_ids)) != len(mechanism_ids):
            raise ValueError("mechanism_ids must be a non-empty unique list")
        snapshot = []
        for mechanism_id in mechanism_ids:
            with self._connect() as db:
                rows = db.execute(
                    "SELECT registration_id FROM engine_mechanism_registrations WHERE mechanism_id=? AND case_id=? AND run_id=?",
                    (mechanism_id, case_id, run_id)).fetchall()
            active = []
            for row in rows:
                state = self.get_registration(row["registration_id"])
                if state and state["registration_status"] == "active":
                    active.append(state)
            if len(active) != 1:
                raise ValueError(f"{mechanism_id} must have exactly one active registration in this case/run")
            active_row = active[0]
            snapshot.append({
                "mechanism_id": active_row["mechanism_id"],
                "registration_id": active_row["registration_id"],
                "revision_id": active_row["revision_id"],
            })
        return snapshot

    def active_mechanism_ids(self, *, case_id: str, run_id: str) -> list[str]:
        """Return all active mechanism identities for one Engine case/run."""
        if not _text(case_id) or not _text(run_id):
            raise ValueError("case_id and run_id are required")
        with self._connect() as db:
            rows = db.execute(
                "SELECT registration_id, mechanism_id FROM engine_mechanism_registrations WHERE case_id=? AND run_id=?",
                (case_id, run_id),
            ).fetchall()
        active = []
        for row in rows:
            state = self.get_registration(row["registration_id"])
            if state and state["registration_status"] == "active":
                active.append(row["mechanism_id"])
        return sorted(active)

    def verify_integrity(self) -> dict[str, Any]:
        with self._connect() as db:
            events = db.execute("SELECT * FROM engine_mechanism_events ORDER BY sequence").fetchall()
            revisions = db.execute("SELECT * FROM engine_mechanism_revisions").fetchall()
        errors = []
        for row in events:
            if _digest(row["event_json"]) != row["event_hash"]:
                errors.append("event hash mismatch: " + row["event_id"])
        for row in revisions:
            if _digest(row["payload_json"]) != row["payload_hash"]:
                errors.append("revision hash mismatch: " + row["revision_id"])
        return {"status": "valid" if not errors else "invalid",
                "event_count": len(events), "revision_count": len(revisions),
                "errors": errors}
