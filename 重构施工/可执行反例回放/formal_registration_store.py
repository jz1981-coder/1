"""Host-side SQLite reference store for formal mechanism registration.

This is a persistence adapter prototype, not a production identity service.
The only accepted input is a resolution artifact returned by a host-owned
resolver callback. Model-supplied IDs, receipts, or registry rows are ignored.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import sqlite3
import uuid
from pathlib import Path
from typing import Any, Callable

PROJECTION_FIELDS = (
    "causal_subject", "causal_process", "operating_preconditions",
    "result_boundary", "falsifiable_axis", "counterfactual_prediction",
)


class RegistrationError(ValueError):
    pass


class IdempotencyConflict(RegistrationError):
    pass


class RegistryConflict(RegistrationError):
    pass


@dataclass(frozen=True)
class RegistrationReceipt:
    receipt_id: str
    idempotency_key: str
    request_digest: str
    action: str
    mechanism_id: str
    registration_id: str
    claim_id: str
    claim_revision_id: str
    case_id: str
    registration_revision_id: str
    registration_created: bool
    resolution_artifact_ref: str
    created_at: str


def canonical_projection(projection: dict[str, Any]) -> tuple[bytes, str]:
    if not isinstance(projection, dict):
        raise RegistrationError("definition projection must be an object")
    if set(projection) != set(PROJECTION_FIELDS):
        raise RegistrationError("definition projection must contain exactly six fields")
    for key in ("causal_subject", "causal_process", "result_boundary",
                "counterfactual_prediction"):
        if not isinstance(projection.get(key), str) or not projection[key].strip():
            raise RegistrationError(f"{key} must be non-empty text")
    for key in ("operating_preconditions", "falsifiable_axis"):
        value = projection.get(key)
        if (not isinstance(value, list) or not value
                or any(not isinstance(x, str) or not x.strip() for x in value)):
            raise RegistrationError(f"{key} must be a non-empty list of text")
    raw = json.dumps(projection, ensure_ascii=False, sort_keys=True,
                     separators=(",", ":")).encode("utf-8")
    return raw, hashlib.sha256(raw).hexdigest()


class SQLiteRegistrationStore:
    """Atomic append-only registration ledger.

    resolve_host_artifact(ref) must be supplied by trusted host code. It must
    return a host-verified identity_resolution artifact and its bound claim
    definition. Never implement it by reading model-authored JSON directly.
    """

    def __init__(self, database_path: str | Path,
                 resolve_host_artifact: Callable[[str, str | None], dict[str, Any]]) -> None:
        if not callable(resolve_host_artifact):
            raise TypeError("trusted host artifact resolver is required")
        self.path = str(database_path)
        self.resolve_host_artifact = resolve_host_artifact
        with self._connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS mechanism_identity (
                    mechanism_id TEXT PRIMARY KEY,
                    definition_digest TEXT NOT NULL UNIQUE,
                    definition_projection_json TEXT NOT NULL,
                    status TEXT NOT NULL CHECK(status = 'active'),
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS mechanism_registration (
                    registration_id TEXT PRIMARY KEY,
                    mechanism_id TEXT NOT NULL REFERENCES mechanism_identity(mechanism_id),
                    case_id TEXT,
                    revision_id TEXT NOT NULL,
                    state TEXT NOT NULL CHECK(state = 'active'),
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS registration_receipt (
                    receipt_id TEXT PRIMARY KEY,
                    idempotency_key TEXT NOT NULL UNIQUE,
                    request_digest TEXT NOT NULL,
                    action TEXT NOT NULL CHECK(action IN ('created','reused_existing')),
                    mechanism_id TEXT NOT NULL REFERENCES mechanism_identity(mechanism_id),
                    registration_id TEXT NOT NULL REFERENCES mechanism_registration(registration_id),
                    claim_id TEXT NOT NULL,
                    claim_revision_id TEXT NOT NULL,
                    case_id TEXT,
                    registration_revision_id TEXT,
                    registration_created INTEGER NOT NULL DEFAULT 0,
                    resolution_artifact_ref TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_registration_receipt_mechanism
                    ON registration_receipt(mechanism_id);
                CREATE TABLE IF NOT EXISTS registration_lifecycle_state (
                    registration_id TEXT PRIMARY KEY,
                    mechanism_id TEXT NOT NULL,
                    case_id TEXT NOT NULL,
                    revision_id TEXT NOT NULL,
                    state TEXT NOT NULL,
                    last_event_id TEXT,
                    last_sequence INTEGER
                );
                CREATE INDEX IF NOT EXISTS idx_lifecycle_case_mechanism
                    ON registration_lifecycle_state(case_id, mechanism_id, state);
                CREATE TRIGGER IF NOT EXISTS registration_receipt_no_update
                    BEFORE UPDATE ON registration_receipt
                    BEGIN SELECT RAISE(ABORT, 'registration receipts are append-only'); END;
                CREATE TRIGGER IF NOT EXISTS registration_receipt_no_delete
                    BEFORE DELETE ON registration_receipt
                    BEGIN SELECT RAISE(ABORT, 'registration receipts are append-only'); END;
            """)
            # Upgrade older prototype databases without assigning legacy rows to
            # an invented case. NULL case_id rows remain unscoped and are not reused.
            registration_columns = {row["name"] for row in db.execute(
                "PRAGMA table_info(mechanism_registration)").fetchall()}
            if "case_id" not in registration_columns:
                db.execute("ALTER TABLE mechanism_registration ADD COLUMN case_id TEXT")
            receipt_columns = {row["name"] for row in db.execute(
                "PRAGMA table_info(registration_receipt)").fetchall()}
            for column, declaration in (
                ("case_id", "TEXT"),
                ("registration_revision_id", "TEXT"),
                ("registration_created", "INTEGER NOT NULL DEFAULT 0"),
            ):
                if column not in receipt_columns:
                    db.execute(f"ALTER TABLE registration_receipt ADD COLUMN {column} {declaration}")
            # Lifecycle status is materialized from the immutable runtime event
            # stream. The old uniqueness index on the issuance table cannot model
            # death/re-entry, so active-instance uniqueness is enforced against
            # the current lifecycle projection inside BEGIN IMMEDIATE.
            db.execute("DROP INDEX IF EXISTS idx_one_active_registration_per_mechanism")
            db.execute("DROP INDEX IF EXISTS idx_one_active_registration_per_case_mechanism")
            db.execute("""
                INSERT OR IGNORE INTO registration_lifecycle_state
                (registration_id,mechanism_id,case_id,revision_id,state)
                SELECT registration_id,mechanism_id,case_id,revision_id,'pending'
                FROM mechanism_registration WHERE case_id IS NOT NULL
            """)

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.path, timeout=15, isolation_level=None)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        db.execute("PRAGMA busy_timeout = 15000")
        return db

    def register(self, *, resolution_artifact_ref: str,
                 idempotency_key: str, case_id: str,
                 claim_id: str | None = None) -> RegistrationReceipt:
        if not isinstance(resolution_artifact_ref, str) or not resolution_artifact_ref.strip():
            raise RegistrationError("host resolution artifact ref is required")
        if not isinstance(idempotency_key, str) or not idempotency_key.strip():
            raise RegistrationError("idempotency key is required")
        if not isinstance(case_id, str) or not case_id.strip():
            raise RegistrationError("case_id is required for case-scoped registration")

        # Resolve only through trusted host adapter. Caller cannot supply a decision,
        # mechanism ID, projection, or receipt body.
        resolved = self.resolve_host_artifact(resolution_artifact_ref, claim_id)
        if not isinstance(resolved, dict) or resolved.get("host_verified") is not True:
            raise RegistrationError("resolution artifact is not host-verified")
        decision = resolved.get("decision")
        claim = resolved.get("claim")
        if not isinstance(decision, dict) or not isinstance(claim, dict):
            raise RegistrationError("verified decision and claim are required")
        if claim_id is not None and (not isinstance(claim_id, str) or not claim_id.strip()):
            raise RegistrationError("claim_id must be non-empty text")
        if claim_id is not None and claim.get("claim_id") != claim_id:
            raise RegistrationError("host resolver returned a different claim_id")
        if decision.get("claim_id") != claim.get("claim_id"):
            raise RegistrationError("host resolver decision/claim mismatch")
        status = decision.get("status")
        if status not in ("map_existing", "create_new"):
            raise RegistrationError("only map_existing/create_new decisions can be registered")
        claim_id, revision = claim.get("claim_id"), claim.get("claim_revision_id")
        if not all(isinstance(x, str) and x.strip() for x in (claim_id, revision)):
            raise RegistrationError("exact claim and revision IDs are required")
        projection = claim.get("definition_projection")
        projection_bytes, projection_digest = canonical_projection(projection)
        if decision.get("claim_id") != claim_id or decision.get("claim_revision_id") != revision:
            raise RegistrationError("decision does not bind exact claim revision")
        if resolved.get("resolution_artifact_ref") != resolution_artifact_ref:
            raise RegistrationError("host resolver artifact ref mismatch")

        target = decision.get("target_mechanism_id")
        if status == "map_existing":
            if not isinstance(target, str) or not target.strip():
                raise RegistrationError("map_existing requires an existing target mechanism ID")
        elif target not in (None, ""):
            raise RegistrationError("create_new must not carry a pre-minted mechanism ID")

        request_material = {
            "resolution_artifact_ref": resolution_artifact_ref,
            "case_id": case_id,
            "claim_id": claim_id, "claim_revision_id": revision,
            "status": status, "target_mechanism_id": target,
            "definition_digest": projection_digest,
        }
        request_digest = hashlib.sha256(json.dumps(
            request_material, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")).hexdigest()

        db = self._connect()
        try:
            db.execute("BEGIN IMMEDIATE")
            prior = db.execute(
                "SELECT * FROM registration_receipt WHERE idempotency_key = ?",
                (idempotency_key,),
            ).fetchone()
            if prior:
                if prior["request_digest"] != request_digest:
                    raise IdempotencyConflict("idempotency key reused for a different request")
                db.execute("COMMIT")
                return self._receipt(prior)

            if status == "map_existing":
                row = db.execute(
                    "SELECT mechanism_id, definition_digest FROM mechanism_identity WHERE mechanism_id = ?",
                    (target,),
                ).fetchone()
                if row is None:
                    raise RegistryConflict("target mechanism ID is not registered and active")
                if row["definition_digest"] != projection_digest:
                    raise RegistryConflict("mapped definition differs from registered identity")
                mechanism_id = target
                action = "reused_existing"
            else:
                # Unique digest is the final race-safe duplicate guard.
                row = db.execute(
                    "SELECT mechanism_id FROM mechanism_identity WHERE definition_digest = ?",
                    (projection_digest,),
                ).fetchone()
                if row:
                    raise RegistryConflict(
                        "create_new conflicts with an existing identical mechanism definition; "
                        "identity resolution must map_existing or remain blocked_unknown"
                    )
                else:
                    mechanism_id = "MECH-" + uuid.uuid4().hex.upper()
                    now = datetime.now(timezone.utc).isoformat()
                    db.execute(
                        "INSERT INTO mechanism_identity VALUES (?, ?, ?, 'active', ?)",
                        (mechanism_id, projection_digest,
                         projection_bytes.decode("utf-8"), now),
                    )
                    action = "created"

            active_regs = db.execute(
                """SELECT l.registration_id, l.revision_id
                   FROM registration_lifecycle_state l
                   JOIN mechanism_registration m ON m.registration_id=l.registration_id
                   WHERE l.mechanism_id = ? AND l.case_id = ?
                     AND l.state NOT IN ('dead','死亡','终态死亡','superseded','已拆分','被替代')""",
                (mechanism_id, case_id),
            ).fetchall()
            if len(active_regs) > 1:
                raise RegistryConflict("multiple active registrations for canonical mechanism")
            if active_regs:
                registration_id = active_regs[0]["registration_id"]
                registration_revision = active_regs[0]["revision_id"]
                registration_created = False
            else:
                registration_id = "REGI-" + uuid.uuid4().hex.upper()
                registration_revision = "R-" + uuid.uuid4().hex[:12].upper()
                db.execute(
                    """INSERT INTO mechanism_registration
                       (registration_id,mechanism_id,case_id,revision_id,state,created_at)
                       VALUES (?,?,?,?,'active',?)""",
                    (registration_id, mechanism_id, case_id, registration_revision,
                     datetime.now(timezone.utc).isoformat()),
                )
                db.execute(
                    """INSERT INTO registration_lifecycle_state
                       (registration_id,mechanism_id,case_id,revision_id,state)
                       VALUES (?,?,?,?, 'pending')""",
                    (registration_id, mechanism_id, case_id, registration_revision),
                )
                registration_created = True
            now = datetime.now(timezone.utc).isoformat()
            receipt_id = "RCPT-" + uuid.uuid4().hex.upper()
            db.execute(
                """INSERT INTO registration_receipt
                   (receipt_id,idempotency_key,request_digest,action,mechanism_id,
                    registration_id,claim_id,claim_revision_id,case_id,
                    registration_revision_id,registration_created,
                    resolution_artifact_ref,created_at)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (receipt_id, idempotency_key, request_digest, action, mechanism_id,
                 registration_id, claim_id, revision, case_id,
                 registration_revision, int(registration_created),
                 resolution_artifact_ref, now),
            )
            row = db.execute(
                "SELECT * FROM registration_receipt WHERE receipt_id = ?",
                (receipt_id,),
            ).fetchone()
            db.execute("COMMIT")
            return self._receipt(row)
        except Exception:
            if db.in_transaction:
                db.execute("ROLLBACK")
            raise
        finally:
            db.close()

    @staticmethod
    def _receipt(row: sqlite3.Row) -> RegistrationReceipt:
        return RegistrationReceipt(
            receipt_id=row["receipt_id"],
            idempotency_key=row["idempotency_key"],
            request_digest=row["request_digest"],
            action=row["action"],
            mechanism_id=row["mechanism_id"],
            registration_id=row["registration_id"],
            claim_id=row["claim_id"],
            claim_revision_id=row["claim_revision_id"],
            case_id=row["case_id"],
            registration_revision_id=row["registration_revision_id"],
            registration_created=bool(row["registration_created"]),
            resolution_artifact_ref=row["resolution_artifact_ref"],
            created_at=row["created_at"],
        )

    def find_identity_by_digest(self, definition_digest: str) -> str | None:
        with self._connect() as db:
            row = db.execute(
                "SELECT mechanism_id FROM mechanism_identity WHERE definition_digest=?",
                (definition_digest,),
            ).fetchone()
        return row["mechanism_id"] if row else None

    def get_identity(self, mechanism_id: str) -> dict[str, Any] | None:
        with self._connect() as db:
            row = db.execute(
                "SELECT * FROM mechanism_identity WHERE mechanism_id = ?",
                (mechanism_id,),
            ).fetchone()
        if row is None:
            return None
        return {
            "mechanism_id": row["mechanism_id"],
            "definition_digest": row["definition_digest"],
            "definition_projection": json.loads(row["definition_projection_json"]),
            "status": row["status"],
            "created_at": row["created_at"],
        }

    def sync_lifecycle_case(self, case_id: str,
                             registrations: dict[str, dict[str, Any]]) -> None:
        """Refresh the rebuildable current-state index from a verified event projection."""
        if not isinstance(case_id, str) or not case_id.strip():
            raise RegistrationError("case_id is required for lifecycle synchronization")
        if not isinstance(registrations, dict):
            raise RegistrationError("registrations must be a case projection mapping")
        db = self._connect()
        try:
            db.execute("BEGIN IMMEDIATE")
            for rid, item in registrations.items():
                if not isinstance(item, dict):
                    raise RegistrationError("lifecycle registration row must be an object")
                mid, rev, state = item.get("mechanism_id"), item.get("revision_id"), item.get("state")
                if not all(isinstance(v, str) and v.strip() for v in (rid, mid, rev, state)):
                    raise RegistrationError("lifecycle projection row is missing identity/state")
                definition = item.get("definition_projection")
                if definition is not None:
                    definition_bytes, definition_digest = canonical_projection(definition)
                    if item.get("definition_digest") != definition_digest:
                        raise RegistrationError("lifecycle definition digest mismatch")
                    existing_identity = db.execute(
                        "SELECT definition_digest FROM mechanism_identity WHERE mechanism_id=?", (mid,)
                    ).fetchone()
                    digest_owner = db.execute(
                        "SELECT mechanism_id FROM mechanism_identity WHERE definition_digest=?", (definition_digest,)
                    ).fetchone()
                    if existing_identity and existing_identity["definition_digest"] != definition_digest:
                        raise RegistryConflict("split child mechanism_id conflicts with stored definition")
                    if digest_owner and digest_owner["mechanism_id"] != mid:
                        raise RegistryConflict("split child definition duplicates another canonical mechanism identity")
                    db.execute(
                        """INSERT OR IGNORE INTO mechanism_identity
                           (mechanism_id,definition_digest,definition_projection_json,status,created_at)
                           VALUES (?,?,?,'active',?)""",
                        (mid, definition_digest, definition_bytes.decode("utf-8"),
                         datetime.now(timezone.utc).isoformat()),
                    )
                identity_exists = db.execute(
                    "SELECT 1 FROM mechanism_identity WHERE mechanism_id=?", (mid,)
                ).fetchone()
                if identity_exists:
                    db.execute(
                        """INSERT OR IGNORE INTO mechanism_registration
                           (registration_id,mechanism_id,case_id,revision_id,state,created_at)
                           VALUES (?,?,?,?, 'active',?)""",
                        (rid, mid, case_id, rev, datetime.now(timezone.utc).isoformat()),
                    )
                db.execute("""
                    INSERT INTO registration_lifecycle_state
                    (registration_id,mechanism_id,case_id,revision_id,state,last_event_id,last_sequence)
                    VALUES (?,?,?,?,?,?,?)
                    ON CONFLICT(registration_id) DO UPDATE SET
                      mechanism_id=excluded.mechanism_id,
                      case_id=excluded.case_id,
                      revision_id=excluded.revision_id,
                      state=excluded.state,
                      last_event_id=excluded.last_event_id,
                      last_sequence=excluded.last_sequence
                """, (rid, mid, case_id, rev, state,
                      item.get("last_event_id", item.get("created_event_id")),
                      item.get("last_sequence", item.get("created_sequence"))))
            db.execute("COMMIT")
        except Exception:
            if db.in_transaction:
                db.execute("ROLLBACK")
            raise
        finally:
            db.close()

    def list_registrations(self) -> list[dict[str, Any]]:
        with self._connect() as db:
            rows = db.execute(
                """SELECT m.*, l.state AS lifecycle_state,
                          l.revision_id AS lifecycle_revision_id,
                          l.last_event_id, l.last_sequence
                   FROM mechanism_registration m
                   LEFT JOIN registration_lifecycle_state l
                     ON l.registration_id=m.registration_id
                   ORDER BY m.rowid"""
            ).fetchall()
        return [dict(row) for row in rows]

    def list_receipts(self) -> list[RegistrationReceipt]:
        with self._connect() as db:
            rows = db.execute(
                "SELECT * FROM registration_receipt ORDER BY rowid"
            ).fetchall()
        return [self._receipt(row) for row in rows]
