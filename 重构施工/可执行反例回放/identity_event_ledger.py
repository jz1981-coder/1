"""SQLite append-only identity event ledger with a verifiable hash chain.

This module stores immutable event payloads and idempotency receipts. It does
not invent or enforce identity lifecycle transitions: transition legality must
come from the authoritative L0 version loaded by the host.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import sqlite3
from pathlib import Path
from typing import Any


class EventLedgerError(ValueError):
    pass


class EventIdempotencyConflict(EventLedgerError):
    pass


def _canonical(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


@dataclass(frozen=True)
class IdentityEvent:
    event_id: str
    sequence: int
    event_type: str
    target_ref: str
    idempotency_key: str
    request_digest: str
    payload: dict[str, Any]
    occurred_at: str
    previous_hash: str
    event_hash: str


class SQLiteIdentityEventLedger:
    """Durable event journal. Can share the SQLite database used by registration."""

    GENESIS = "0" * 64

    def __init__(self, database_path: str | Path) -> None:
        self.path = str(database_path)
        with self._connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS identity_event (
                    event_id TEXT PRIMARY KEY,
                    sequence INTEGER NOT NULL UNIQUE,
                    event_type TEXT NOT NULL,
                    target_ref TEXT NOT NULL,
                    idempotency_key TEXT NOT NULL UNIQUE,
                    request_digest TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    occurred_at TEXT NOT NULL,
                    previous_hash TEXT NOT NULL,
                    event_hash TEXT NOT NULL UNIQUE
                );
                CREATE TRIGGER IF NOT EXISTS identity_event_no_update
                    BEFORE UPDATE ON identity_event
                    BEGIN SELECT RAISE(ABORT, 'identity events are append-only'); END;
                CREATE TRIGGER IF NOT EXISTS identity_event_no_delete
                    BEFORE DELETE ON identity_event
                    BEGIN SELECT RAISE(ABORT, 'identity events are append-only'); END;
            """)

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.path, timeout=15, isolation_level=None)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA busy_timeout = 15000")
        return db

    @staticmethod
    def _to_event(row: sqlite3.Row) -> IdentityEvent:
        return IdentityEvent(
            event_id=row["event_id"], sequence=row["sequence"],
            event_type=row["event_type"], target_ref=row["target_ref"],
            idempotency_key=row["idempotency_key"],
            request_digest=row["request_digest"],
            payload=json.loads(row["payload_json"]),
            occurred_at=row["occurred_at"],
            previous_hash=row["previous_hash"], event_hash=row["event_hash"],
        )

    def append(self, *, event_type: str, target_ref: str,
               idempotency_key: str, payload: dict[str, Any],
               occurred_at: str | None = None) -> IdentityEvent:
        for name, value in (("event_type", event_type), ("target_ref", target_ref),
                            ("idempotency_key", idempotency_key)):
            if not isinstance(value, str) or not value.strip():
                raise EventLedgerError(f"{name} must be non-empty text")
        if not isinstance(payload, dict):
            raise EventLedgerError("payload must be an object")
        try:
            payload_json = _canonical(payload).decode("utf-8")
        except (TypeError, ValueError) as exc:
            raise EventLedgerError("payload must be finite JSON data") from exc
        request = {
            "event_type": event_type, "target_ref": target_ref,
            "payload": json.loads(payload_json),
        }
        digest = hashlib.sha256(_canonical(request)).hexdigest()
        timestamp = occurred_at or datetime.now(timezone.utc).isoformat()
        if not isinstance(timestamp, str) or not timestamp.strip():
            raise EventLedgerError("occurred_at must be non-empty text")

        db = self._connect()
        try:
            db.execute("BEGIN IMMEDIATE")
            # Never extend a corrupted chain; preserve it for forensic review.
            existing = db.execute(
                "SELECT * FROM identity_event ORDER BY sequence"
            ).fetchall()
            expected_sequence = 1
            previous_hash = self.GENESIS
            for existing_row in existing:
                existing_event = self._to_event(existing_row)
                if existing_event.sequence != expected_sequence:
                    raise EventLedgerError("existing identity event sequence is discontinuous")
                if existing_event.previous_hash != previous_hash:
                    raise EventLedgerError("existing identity event previous_hash is invalid")
                existing_body = {
                    "event_id": existing_event.event_id,
                    "sequence": existing_event.sequence,
                    "event_type": existing_event.event_type,
                    "target_ref": existing_event.target_ref,
                    "idempotency_key": existing_event.idempotency_key,
                    "request_digest": existing_event.request_digest,
                    "payload": existing_event.payload,
                    "occurred_at": existing_event.occurred_at,
                    "previous_hash": existing_event.previous_hash,
                }
                if hashlib.sha256(_canonical(existing_body)).hexdigest() != existing_event.event_hash:
                    raise EventLedgerError("existing identity event hash is invalid")
                expected_request = {
                    "event_type": existing_event.event_type,
                    "target_ref": existing_event.target_ref,
                    "payload": existing_event.payload,
                }
                if hashlib.sha256(_canonical(expected_request)).hexdigest() != existing_event.request_digest:
                    raise EventLedgerError("existing identity event request digest is invalid")
                expected_sequence += 1
                previous_hash = existing_event.event_hash

            prior = db.execute(
                "SELECT * FROM identity_event WHERE idempotency_key=?",
                (idempotency_key,),
            ).fetchone()
            if prior is not None:
                if prior["request_digest"] != digest:
                    raise EventIdempotencyConflict(
                        "idempotency key already belongs to a different event"
                    )
                db.execute("COMMIT")
                return self._to_event(prior)

            tail = db.execute(
                "SELECT sequence,event_hash FROM identity_event ORDER BY sequence DESC LIMIT 1"
            ).fetchone()
            sequence = 1 if tail is None else int(tail["sequence"]) + 1
            previous_hash = self.GENESIS if tail is None else tail["event_hash"]
            event_id = f"IDEV-{sequence:012d}-{digest[:12].upper()}"
            body = {
                "event_id": event_id, "sequence": sequence,
                "event_type": event_type, "target_ref": target_ref,
                "idempotency_key": idempotency_key, "request_digest": digest,
                "payload": json.loads(payload_json), "occurred_at": timestamp,
                "previous_hash": previous_hash,
            }
            event_hash = hashlib.sha256(_canonical(body)).hexdigest()
            db.execute(
                """INSERT INTO identity_event
                (event_id,sequence,event_type,target_ref,idempotency_key,
                 request_digest,payload_json,occurred_at,previous_hash,event_hash)
                VALUES (?,?,?,?,?,?,?,?,?,?)""",
                (event_id, sequence, event_type, target_ref, idempotency_key,
                 digest, payload_json, timestamp, previous_hash, event_hash),
            )
            row = db.execute(
                "SELECT * FROM identity_event WHERE event_id=?", (event_id,)
            ).fetchone()
            db.execute("COMMIT")
            return self._to_event(row)
        except Exception:
            if db.in_transaction:
                db.execute("ROLLBACK")
            raise
        finally:
            db.close()

    def get_by_idempotency_key(self, key: str) -> IdentityEvent | None:
        with self._connect() as db:
            row = db.execute(
                "SELECT * FROM identity_event WHERE idempotency_key=?", (key,)
            ).fetchone()
        return None if row is None else self._to_event(row)

    def list_events(self, *, after_sequence: int = 0) -> list[IdentityEvent]:
        with self._connect() as db:
            rows = db.execute(
                "SELECT * FROM identity_event WHERE sequence>? ORDER BY sequence",
                (after_sequence,),
            ).fetchall()
        return [self._to_event(row) for row in rows]

    def verify_chain(self) -> list[str]:
        errors: list[str] = []
        expected_sequence = 1
        previous_hash = self.GENESIS
        for event in self.list_events():
            if event.sequence != expected_sequence:
                errors.append(
                    f"sequence gap: expected {expected_sequence}, got {event.sequence}"
                )
            if event.previous_hash != previous_hash:
                errors.append(f"{event.event_id}: previous_hash mismatch")
            body = {
                "event_id": event.event_id, "sequence": event.sequence,
                "event_type": event.event_type, "target_ref": event.target_ref,
                "idempotency_key": event.idempotency_key,
                "request_digest": event.request_digest, "payload": event.payload,
                "occurred_at": event.occurred_at,
                "previous_hash": event.previous_hash,
            }
            expected_hash = hashlib.sha256(_canonical(body)).hexdigest()
            if event.event_hash != expected_hash:
                errors.append(f"{event.event_id}: event_hash mismatch")
            request = {
                "event_type": event.event_type, "target_ref": event.target_ref,
                "payload": event.payload,
            }
            expected_digest = hashlib.sha256(_canonical(request)).hexdigest()
            if event.request_digest != expected_digest:
                errors.append(f"{event.event_id}: request_digest mismatch")
            expected_sequence += 1
            previous_hash = event.event_hash
        return errors
