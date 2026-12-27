import multiprocessing
import sqlite3
import tempfile
import unittest
from pathlib import Path

from engine_runtime.invocation_audit_store import SQLiteInvocationAudit


def _append_records(path: str, worker: int, count: int) -> None:
    audit = SQLiteInvocationAudit(path)
    for index in range(count):
        audit.append({
            "provider_id": "test-provider",
            "worker": worker,
            "invocation": index,
            "outcome": "synthetic",
        })


class SQLiteInvocationAuditTests(unittest.TestCase):
    def test_multiple_processes_append_without_lost_or_forked_chain(self):
        with tempfile.TemporaryDirectory() as directory:
            path = str(Path(directory) / "audit.sqlite3")
            SQLiteInvocationAudit(path)
            workers = 6
            per_worker = 12
            context = multiprocessing.get_context("spawn")
            processes = [
                context.Process(target=_append_records, args=(path, worker, per_worker))
                for worker in range(workers)
            ]
            for process in processes:
                process.start()
            for process in processes:
                process.join(30)
            self.assertTrue(all(not process.is_alive() for process in processes))
            self.assertEqual([process.exitcode for process in processes], [0] * workers)
            audit = SQLiteInvocationAudit(path)
            records = audit.read_all()
            self.assertEqual(len(records), workers * per_worker)
            self.assertEqual([row["audit_sequence"] for row in records],
                             list(range(1, workers * per_worker + 1)))
            self.assertEqual(audit.verify_integrity()["status"], "valid")
            self.assertEqual(audit.verify_integrity()["record_count"], workers * per_worker)

    def test_audit_rows_are_immutable(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "audit.sqlite3"
            audit = SQLiteInvocationAudit(path)
            audit.append({"provider_id": "test", "outcome": "ok"})
            with sqlite3.connect(path) as db:
                with self.assertRaises(sqlite3.IntegrityError):
                    db.execute("UPDATE invocation_audit SET record_hash='tampered' WHERE sequence=1")
                with self.assertRaises(sqlite3.IntegrityError):
                    db.execute("DELETE FROM invocation_audit WHERE sequence=1")

    def test_legacy_jsonl_file_is_not_mistaken_for_a_sqlite_database(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "legacy.jsonl"
            legacy = '{"schema":"legacy-audit"}\\n'
            path.write_text(legacy, encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "legacy JSONL"):
                SQLiteInvocationAudit(path)
            self.assertEqual(path.read_text(encoding="utf-8"), legacy)

    def test_invalid_records_are_rejected_before_write(self):
        with tempfile.TemporaryDirectory() as directory:
            audit = SQLiteInvocationAudit(Path(directory) / "audit.sqlite3")
            with self.assertRaises(ValueError):
                audit.append({})
            with self.assertRaises(ValueError):
                audit.append({"not_json": float("nan")})
            self.assertEqual(audit.verify_integrity()["record_count"], 0)


if __name__ == "__main__":
    unittest.main()
