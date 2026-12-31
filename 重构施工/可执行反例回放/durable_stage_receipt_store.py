"""Durable append-only storage for host-captured Engine stage receipts.

Exact request/response bytes are retained with each signed receipt so a restarted
host can re-run its pinned stage verifier and rebuild same-run dependencies. This
is a SQLite reference adapter, not a substitute for production KMS/DB controls.
"""
from __future__ import annotations
from dataclasses import dataclass
import hashlib
import json
import sqlite3
from pathlib import Path
from typing import Any

class StageReceiptStoreError(RuntimeError):
    pass

def _canonical(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")

def _digest(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()

@dataclass(frozen=True)
class StoredStageReceipt:
    body: dict[str, Any]
    signature: str
    input_bytes: bytes
    output_bytes: bytes

class SQLiteStageReceiptStore:
    """Append-only per-run stage receipt and byte store with a local hash chain."""
    GENESIS = "0" * 64

    def __init__(self, database_path: str | Path) -> None:
        self.path = str(database_path)
        with self._connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS runtime_stage_receipt (
                    run_id TEXT NOT NULL,
                    sequence INTEGER NOT NULL,
                    receipt_id TEXT NOT NULL,
                    body_json TEXT NOT NULL,
                    signature TEXT NOT NULL,
                    input_bytes BLOB NOT NULL,
                    output_bytes BLOB NOT NULL,
                    previous_hash TEXT NOT NULL,
                    record_hash TEXT NOT NULL,
                    PRIMARY KEY(run_id, sequence),
                    UNIQUE(run_id, receipt_id)
                );
                CREATE TRIGGER IF NOT EXISTS runtime_stage_receipt_no_update
                    BEFORE UPDATE ON runtime_stage_receipt
                    BEGIN SELECT RAISE(ABORT, 'stage receipts are append-only'); END;
                CREATE TRIGGER IF NOT EXISTS runtime_stage_receipt_no_delete
                    BEFORE DELETE ON runtime_stage_receipt
                    BEGIN SELECT RAISE(ABORT, 'stage receipts are append-only'); END;
            """)

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.path, timeout=15, isolation_level=None)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA busy_timeout = 15000")
        return db

    @classmethod
    def _record_hash(cls, *, run_id: str, sequence: int,
                     body: dict[str, Any], signature: str,
                     input_bytes: bytes, output_bytes: bytes,
                     previous_hash: str) -> str:
        material = {
            "run_id": run_id, "sequence": sequence,
            "receipt_id": body.get("receipt_id"), "body": body,
            "signature": signature, "input_sha256": _digest(input_bytes),
            "output_sha256": _digest(output_bytes), "previous_hash": previous_hash,
        }
        return _digest(_canonical(material))

    @classmethod
    def _decode_and_verify_rows(cls, rows: list[sqlite3.Row],
                                run_id: str) -> list[StoredStageReceipt]:
        result: list[StoredStageReceipt] = []
        previous_hash = cls.GENESIS
        expected_sequence = 1
        for row in rows:
            try:
                body = json.loads(row["body_json"])
                signature = row["signature"]
                input_bytes = bytes(row["input_bytes"])
                output_bytes = bytes(row["output_bytes"])
            except Exception as exc:
                raise StageReceiptStoreError("persisted stage receipt is malformed") from exc
            sequence = row["sequence"]
            if (not isinstance(body, dict) or body.get("run_id") != run_id
                    or sequence != expected_sequence or body.get("sequence") != expected_sequence
                    or body.get("receipt_id") != f"{run_id}:stage:{expected_sequence}"
                    or row["receipt_id"] != body.get("receipt_id")):
                raise StageReceiptStoreError("persisted stage receipt identity/sequence mismatch")
            if body.get("input_sha256") != _digest(input_bytes):
                raise StageReceiptStoreError("persisted stage input bytes do not match receipt digest")
            if body.get("output_sha256") != _digest(output_bytes):
                raise StageReceiptStoreError("persisted stage output bytes do not match receipt digest")
            if row["previous_hash"] != previous_hash:
                raise StageReceiptStoreError("persisted stage receipt chain is discontinuous")
            expected_hash = cls._record_hash(
                run_id=run_id, sequence=sequence, body=body, signature=signature,
                input_bytes=input_bytes, output_bytes=output_bytes,
                previous_hash=previous_hash,
            )
            if row["record_hash"] != expected_hash:
                raise StageReceiptStoreError("persisted stage receipt record hash mismatch")
            result.append(StoredStageReceipt(body=body, signature=signature,
                input_bytes=input_bytes, output_bytes=output_bytes))
            previous_hash = expected_hash
            expected_sequence += 1
        return result

    def append(self, *, run_id: str, body: dict[str, Any], signature: str,
               input_bytes: bytes, output_bytes: bytes) -> StoredStageReceipt:
        if not isinstance(run_id, str) or not run_id.strip():
            raise StageReceiptStoreError("run_id must be non-empty")
        if not isinstance(body, dict) or body.get("run_id") != run_id:
            raise StageReceiptStoreError("receipt body must belong to the requested run")
        if not isinstance(signature, str) or not signature.strip():
            raise StageReceiptStoreError("receipt signature is required")
        if not isinstance(input_bytes, bytes) or not isinstance(output_bytes, bytes):
            raise StageReceiptStoreError("exact input/output bytes are required")
        if body.get("input_sha256") != _digest(input_bytes):
            raise StageReceiptStoreError("input bytes do not match receipt digest")
        if body.get("output_sha256") != _digest(output_bytes):
            raise StageReceiptStoreError("output bytes do not match receipt digest")
        db = self._connect()
        try:
            db.execute("BEGIN IMMEDIATE")
            rows = db.execute(
                "SELECT * FROM runtime_stage_receipt WHERE run_id=? ORDER BY sequence",
                (run_id,),
            ).fetchall()
            verified = self._decode_and_verify_rows(rows, run_id)
            expected_sequence = len(verified) + 1
            sequence = body.get("sequence")
            if (not isinstance(sequence, int) or isinstance(sequence, bool)
                    or sequence != expected_sequence
                    or body.get("receipt_id") != f"{run_id}:stage:{expected_sequence}"):
                raise StageReceiptStoreError("new stage receipt sequence is not the next run sequence")
            previous_hash = self.GENESIS if not rows else rows[-1]["record_hash"]
            record_hash = self._record_hash(
                run_id=run_id, sequence=sequence, body=body, signature=signature,
                input_bytes=input_bytes, output_bytes=output_bytes,
                previous_hash=previous_hash,
            )
            db.execute(
                """INSERT INTO runtime_stage_receipt
                   (run_id,sequence,receipt_id,body_json,signature,input_bytes,
                    output_bytes,previous_hash,record_hash)
                   VALUES (?,?,?,?,?,?,?,?,?)""",
                (run_id, sequence, body["receipt_id"], _canonical(body).decode("utf-8"),
                 signature, input_bytes, output_bytes, previous_hash, record_hash),
            )
            db.execute("COMMIT")
            return StoredStageReceipt(body=dict(body), signature=signature,
                input_bytes=input_bytes, output_bytes=output_bytes)
        except Exception:
            if db.in_transaction:
                db.execute("ROLLBACK")
            raise
        finally:
            db.close()

    def list_run(self, run_id: str) -> list[StoredStageReceipt]:
        if not isinstance(run_id, str) or not run_id.strip():
            raise StageReceiptStoreError("run_id must be non-empty")
        with self._connect() as db:
            rows = db.execute(
                "SELECT * FROM runtime_stage_receipt WHERE run_id=? ORDER BY sequence",
                (run_id,),
            ).fetchall()
        return self._decode_and_verify_rows(rows, run_id)

    def verify_run(self, run_id: str) -> list[str]:
        try:
            self.list_run(run_id)
            return []
        except StageReceiptStoreError as exc:
            return [str(exc)]
