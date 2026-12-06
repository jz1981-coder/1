"""Fail-closed intake validator for independent T01-T15 x 3 blind-test evidence.

This validates completeness and byte identity of submitted evidence artifacts.
It does not authenticate the operator, prove session isolation, or score model behavior.
"""
from __future__ import annotations

import argparse
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
from typing import Any

TEST_IDS = tuple(f"T{i:02d}" for i in range(1, 16))
RUNS_PER_TEST = 3
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
REQUIRED_TEXT = (
    "session_id", "model_id", "model_version", "platform",
    "刀法_blob", "interface_06_blob", "protocol_07_blob", "engine_09_blob",
    "prompt_sha256", "raw_output_path", "raw_output_sha256",
    "operator_id", "run_started_at", "sampling_settings",
)


def _text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _sha256(value: Any) -> bool:
    return isinstance(value, str) and SHA256_RE.fullmatch(value) is not None


def _aware_timestamp(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed.tzinfo is not None and parsed.utcoffset() is not None
    except ValueError:
        return False


def _safe_artifact(root: Path, relative: str) -> Path | None:
    candidate = Path(relative)
    if candidate.is_absolute():
        return None
    resolved_root = root.resolve()
    resolved = (resolved_root / candidate).resolve()
    try:
        resolved.relative_to(resolved_root)
    except ValueError:
        return None
    return resolved


def validate_blind_test_evidence(manifest_path: str | Path) -> list[str]:
    manifest = Path(manifest_path)
    root = manifest.parent
    errors: list[str] = []
    try:
        lines = manifest.read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        return [f"cannot read evidence manifest: {exc}"]

    records: list[dict[str, Any]] = []
    for line_no, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError as exc:
            errors.append(f"line {line_no}: invalid JSON: {exc.msg}")
            continue
        if not isinstance(record, dict):
            errors.append(f"line {line_no}: each record must be a JSON object")
            continue
        record["_line_no"] = line_no
        records.append(record)

    expected = {(test_id, run) for test_id in TEST_IDS for run in range(1, RUNS_PER_TEST + 1)}
    seen: set[tuple[str, int]] = set()
    sessions: set[str] = set()
    output_paths: set[str] = set()
    output_hashes: set[str] = set()
    fixed_fields = (
        "model_id", "model_version", "platform", "刀法_blob",
        "interface_06_blob", "protocol_07_blob", "engine_09_blob",
        "prompt_sha256", "operator_id",
    )
    fixed_values: dict[str, Any] = {}

    for record in records:
        line_no = record.pop("_line_no")
        test_id = record.get("test_id")
        run = record.get("run")
        if test_id not in TEST_IDS or not isinstance(run, int) or isinstance(run, bool) or run not in (1, 2, 3):
            errors.append(f"line {line_no}: invalid test_id/run pair")
            continue
        key = (test_id, run)
        if key in seen:
            errors.append(f"line {line_no}: duplicate run {test_id}/{run}")
        seen.add(key)

        for field in REQUIRED_TEXT:
            if not _text(record.get(field)):
                errors.append(f"line {line_no}: missing/blank {field}")

        for field in ("刀法_blob", "interface_06_blob", "protocol_07_blob", "engine_09_blob"):
            value = record.get(field)
            if not _sha256(value):
                errors.append(f"line {line_no}: {field} must be a 64-character lowercase SHA-256")

        for field in ("prompt_sha256", "raw_output_sha256"):
            if not _sha256(record.get(field)):
                errors.append(f"line {line_no}: {field} must be a 64-character lowercase SHA-256")

        if record.get("rubric_withheld") is not True:
            errors.append(f"line {line_no}: rubric_withheld must be true for blind testing")
        if record.get("independent_session_attested") is not True:
            errors.append(f"line {line_no}: independent_session_attested must be true")
        if not _aware_timestamp(record.get("run_started_at")):
            errors.append(f"line {line_no}: run_started_at must include an explicit UTC offset")

        session_id = record.get("session_id")
        if _text(session_id):
            if session_id in sessions:
                errors.append(f"line {line_no}: session_id reused; each run requires a separate session")
            sessions.add(session_id)

        for field in fixed_fields:
            value = record.get(field)
            if _text(value):
                if field in fixed_values and fixed_values[field] != value:
                    errors.append(f"line {line_no}: {field} changed during the 45-run batch")
                else:
                    fixed_values[field] = value

        relative_path = record.get("raw_output_path")
        if _text(relative_path):
            artifact = _safe_artifact(root, relative_path)
            if artifact is None:
                errors.append(f"line {line_no}: raw_output_path escapes the evidence directory")
            else:
                normalized = artifact.relative_to(root.resolve()).as_posix()
                if normalized in output_paths:
                    errors.append(f"line {line_no}: raw output artifact path reused")
                output_paths.add(normalized)
                try:
                    actual = hashlib.sha256(artifact.read_bytes()).hexdigest()
                except OSError as exc:
                    errors.append(f"line {line_no}: cannot read raw output artifact: {exc}")
                else:
                    if _sha256(record.get("raw_output_sha256")) and actual != record["raw_output_sha256"]:
                        errors.append(f"line {line_no}: raw output SHA-256 mismatch")

        digest = record.get("raw_output_sha256")
        if _sha256(digest):
            if digest in output_hashes:
                errors.append(f"line {line_no}: raw output hash reused; inspect duplicate evidence")
            output_hashes.add(digest)

    missing = sorted(expected - seen)
    unexpected = sorted(seen - expected)
    if missing:
        errors.append("missing runs: " + ", ".join(f"{test}/{run}" for test, run in missing))
    if unexpected:
        errors.append("unexpected runs: " + ", ".join(f"{test}/{run}" for test, run in unexpected))
    if len(records) != 45:
        errors.append(f"expected exactly 45 evidence records; found {len(records)}")
    if len(sessions) != 45:
        errors.append(f"expected 45 unique session IDs; found {len(sessions)}")
    if len(output_paths) != 45:
        errors.append(f"expected 45 distinct raw-output paths; found {len(output_paths)}")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", help="JSONL evidence manifest; raw outputs are relative to its directory")
    args = parser.parse_args()
    errors = validate_blind_test_evidence(args.manifest)
    if errors:
        print("BLIND_TEST_EVIDENCE_INVALID")
        for error in errors:
            print(f"- {error}")
        return 1
    print("BLIND_TEST_EVIDENCE_INTAKE_OK")
    print("45 records and raw-output byte hashes are complete; behavior scoring remains a separate human review.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
