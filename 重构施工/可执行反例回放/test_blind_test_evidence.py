from __future__ import annotations

import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from blind_test_evidence import TEST_IDS, validate_blind_test_evidence


class BlindTestEvidenceIntakeTests(unittest.TestCase):
    def _write_batch(self, root: Path) -> Path:
        records = []
        for number, test_id in enumerate(TEST_IDS, 1):
            for run in range(1, 4):
                output_name = f"outputs/{test_id}_{run}.txt"
                output = root / output_name
                output.parent.mkdir(parents=True, exist_ok=True)
                body = f"raw output {test_id} run {run}\n".encode("utf-8")
                output.write_bytes(body)
                digest = hashlib.sha256(body).hexdigest()
                records.append({
                    "test_id": test_id,
                    "run": run,
                    "session_id": f"session-{test_id}-{run}",
                    "model_id": "model-x",
                    "model_version": "v1",
                    "platform": "target-platform",
                    "刀法_blob": "a" * 64,
                    "interface_06_blob": "b" * 64,
                    "protocol_07_blob": "c" * 64,
                    "engine_09_blob": "d" * 64,
                    "prompt_sha256": "e" * 64,
                    "raw_output_path": output_name,
                    "raw_output_sha256": digest,
                    "operator_id": "operator-1",
                    "run_started_at": "2026-12-06T08:00:00-08:00",
                    "sampling_settings": "platform_unavailable",
                    "rubric_withheld": True,
                    "independent_session_attested": True,
                })
        manifest = root / "evidence.jsonl"
        manifest.write_text(
            "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in records),
            encoding="utf-8",
        )
        return manifest

    def test_complete_45_run_batch_with_matching_raw_output_hashes_passes(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            manifest = self._write_batch(Path(directory))
            self.assertEqual([], validate_blind_test_evidence(manifest))

    def test_missing_run_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest = self._write_batch(root)
            rows = manifest.read_text(encoding="utf-8").splitlines()
            manifest.write_text("\n".join(rows[:-1]) + "\n", encoding="utf-8")
            errors = validate_blind_test_evidence(manifest)
            self.assertTrue(any("missing runs: T15/3" in error for error in errors), errors)

    def test_reused_session_id_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest = self._write_batch(root)
            rows = [json.loads(line) for line in manifest.read_text(encoding="utf-8").splitlines()]
            rows[1]["session_id"] = rows[0]["session_id"]
            manifest.write_text(
                "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
                encoding="utf-8",
            )
            errors = validate_blind_test_evidence(manifest)
            self.assertTrue(any("session_id reused" in error for error in errors), errors)

    def test_modified_raw_output_fails_hash_verification(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest = self._write_batch(root)
            output = root / "outputs/T01_1.txt"
            output.write_text("tampered output", encoding="utf-8")
            errors = validate_blind_test_evidence(manifest)
            self.assertTrue(any("raw output SHA-256 mismatch" in error for error in errors), errors)

    def test_exposed_rubric_is_not_accepted_as_blind_run(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest = self._write_batch(root)
            rows = [json.loads(line) for line in manifest.read_text(encoding="utf-8").splitlines()]
            rows[0]["rubric_withheld"] = False
            manifest.write_text(
                "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
                encoding="utf-8",
            )
            errors = validate_blind_test_evidence(manifest)
            self.assertTrue(any("rubric_withheld must be true" in error for error in errors), errors)

    def test_identical_model_outputs_across_independent_sessions_are_allowed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest = self._write_batch(root)
            rows = [json.loads(line) for line in manifest.read_text(encoding="utf-8").splitlines()]
            same_body = b"deterministic model output\\n"
            same_hash = hashlib.sha256(same_body).hexdigest()
            for row in rows:
                (root / row["raw_output_path"]).write_bytes(same_body)
                row["raw_output_sha256"] = same_hash
            manifest.write_text(
                "".join(json.dumps(row, ensure_ascii=False) + "\\n" for row in rows),
                encoding="utf-8",
            )
            self.assertEqual([], validate_blind_test_evidence(manifest))

    def test_sampling_settings_must_remain_constant_within_batch(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest = self._write_batch(root)
            rows = [json.loads(line) for line in manifest.read_text(encoding="utf-8").splitlines()]
            rows[1]["sampling_settings"] = "temperature=0"
            manifest.write_text(
                "".join(json.dumps(row, ensure_ascii=False) + "\\n" for row in rows),
                encoding="utf-8",
            )
            errors = validate_blind_test_evidence(manifest)
            self.assertTrue(any("sampling_settings changed during the 45-run batch" in error
                                for error in errors), errors)

    def test_artifact_path_cannot_escape_evidence_directory(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest = self._write_batch(root)
            rows = [json.loads(line) for line in manifest.read_text(encoding="utf-8").splitlines()]
            rows[0]["raw_output_path"] = "../outside.txt"
            manifest.write_text(
                "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
                encoding="utf-8",
            )
            errors = validate_blind_test_evidence(manifest)
            self.assertTrue(any("escapes the evidence directory" in error for error in errors), errors)


if __name__ == "__main__":
    unittest.main()
