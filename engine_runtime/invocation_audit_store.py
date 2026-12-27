"""Transactional, multi-process-safe hash-chained model invocation audit store.

SQLite serializes writers with BEGIN IMMEDIATE. The audit stores metadata and
payload digests only; callers must not include credentials, prompts or raw replies.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from pathlib import Path
from typing import Any


def _canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False)


def _digest(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


class SQLiteInvocationAudit:
    """Append-only audit with atomic sequence/hash assignment across processes."""

    def __init__(self, path: str | Path, *, timeout_seconds: float = 30.0):
        if path is None or not str(path).strip() or str(path) == ":memory:":
            raise ValueError("a persistent invocation-audit database path is required")
        if not isinstance(timeout_seconds, (int, float)) or timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be positive")
        self.path = str(path)
        self.timeout_seconds = float(timeout_seconds)
        path_obj = Path(self.path)
        path_obj.parent.mkdir(parents=True, exist_ok=True)
        if path_obj.exists() and path_obj.stat().st_size:
            with path_obj.open("rb") as stream:
                header = stream.read(16)
            if header != b"SQLite format 3\x00":
                raise ValueError(
                    "audit path contains a non-SQLite file (possibly legacy JSONL); "
                    "choose a new .sqlite3 path or migrate the legacy audit explicitly"
                )
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.path, timeout=self.timeout_seconds, isolation_level=None)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA synchronous=FULL")
        db.execute("PRAGMA foreign_keys=ON")
        return db

    def _initialize(self) -> None:
        with self._connect() as db:
            # Avoid issuing a journal-mode transition on every worker startup. Repeated
            # concurrent PRAGMA journal_mode=WAL calls can race during process startup.
            mode = db.execute("PRAGMA journal_mode").fetchone()[0]
            if str(mode).lower() != "wal":
                db.execute("PRAGMA journal_mode=WAL")
            db.execute("""CREATE TABLE IF NOT EXISTS invocation_audit (
                sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                record_json TEXT NOT NULL,
                previous_record_hash TEXT NOT NULL,
                record_hash TEXT NOT NULL UNIQUE
            )""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS invocation_audit_no_update
                BEFORE UPDATE ON invocation_audit
                BEGIN SELECT RAISE(ABORT, 'invocation audit is append-only'); END""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS invocation_audit_no_delete
                BEFORE DELETE ON invocation_audit
                BEGIN SELECT RAISE(ABORT, 'invocation audit is append-only'); END""")

    def append(self, record: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(record, dict) or not record:
            raise ValueError("audit record must be a non-empty object")
        # Validate serializability before acquiring the write lock.
        unsigned = dict(record)
        unsigned.pop("record_hash", None)
        unsigned.pop("previous_record_hash", None)
        _canonical(unsigned)
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            previous = db.execute(
                "SELECT record_hash FROM invocation_audit ORDER BY sequence DESC LIMIT 1"
            ).fetchone()
            previous_hash = previous["record_hash"] if previous else "GENESIS"
            chained = dict(unsigned, previous_record_hash=previous_hash)
            record_hash = _digest(_canonical(chained))
            final = dict(chained, record_hash=record_hash)
            encoded = _canonical(final)
            cursor = db.execute(
                "INSERT INTO invocation_audit(record_json, previous_record_hash, record_hash) VALUES (?, ?, ?)",
                (encoded, previous_hash, record_hash),
            )
            sequence = cursor.lastrowid
            db.commit()
        return dict(final, audit_sequence=sequence)

    def read_all(self) -> list[dict[str, Any]]:
        with self._connect() as db:
            db.execute("BEGIN")
            rows = db.execute(
                "SELECT sequence, record_json, previous_record_hash, record_hash "
                "FROM invocation_audit ORDER BY sequence"
            ).fetchall()
            result = []
            for row in rows:
                record = json.loads(row["record_json"])
                record["audit_sequence"] = row["sequence"]
                result.append(record)
            db.commit()
            return result

    def verify_integrity(self) -> dict[str, Any]:
        previous_hash = "GENESIS"
        count = 0
        with self._connect() as db:
            db.execute("BEGIN")
            rows = db.execute(
                "SELECT sequence, record_json, previous_record_hash, record_hash "
                "FROM invocation_audit ORDER BY sequence"
            ).fetchall()
            for row in rows:
                try:
                    record = json.loads(row["record_json"])
                    stored_hash = record.get("record_hash")
                    stored_previous = record.get("previous_record_hash")
                    unsigned = {key: value for key, value in record.items()
                                if key not in ("record_hash", "audit_sequence")}
                    expected_hash = _digest(_canonical(unsigned))
                except (TypeError, ValueError, json.JSONDecodeError):
                    db.rollback()
                    return {"status": "error", "errors": [f"invalid audit record at sequence {row['sequence']}"]}
                if (stored_previous != previous_hash
                        or row["previous_record_hash"] != previous_hash
                        or stored_hash != row["record_hash"]
                        or expected_hash != stored_hash):
                    db.rollback()
                    return {"status": "error", "errors": [f"audit hash-chain failure at sequence {row['sequence']}"]}
                previous_hash = stored_hash
                count += 1
            db.commit()
        return {"status": "valid", "record_count": count, "head_hash": previous_hash}
