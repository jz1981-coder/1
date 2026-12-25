#!/usr/bin/env python3
"""Render full, blind-safe Knife executor prompts from Engine-owned snapshots."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "experience_compiler"))

from experience_atom_retrieval import retrieve_static_atoms, retrieve_strategy_operators
from knife_executor_contract import build_knife_executor_prompt_payload, render_knife_executor_prompt


INPUT_PATH = REPO_ROOT / "blind_tests" / "phase91_inputs" / "phase92_engine_snapshots_v1.json"
OUTPUT_DIR = REPO_ROOT / "blind_tests" / "phase92_rendered_prompts"
CATALOG_PATH = REPO_ROOT / "experience_compiler" / "experience_atom_catalog_v1.json"


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> None:
    source = _load_json(INPUT_PATH)
    catalog = _load_json(CATALOG_PATH)
    if source.get("schema_version") != "phase92_blind_prompt_inputs_v1":
        raise SystemExit("unsupported Phase91 input schema")
    if source.get("answer_rows_opened") is not False:
        raise SystemExit("Phase91 inputs must remain answer-hidden")

    atoms_by_id = {row["atom_id"]: row for row in catalog.get("atoms", [])}
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    manifest: dict[str, Any] = {
        "schema_version": "phase92_rendered_prompt_manifest_v1",
        "source_schema_version": source["schema_version"],
        "cases": [],
    }

    for case in source.get("cases", []):
        case_id = case["case_id"]
        engine_snapshot = dict(case["engine_snapshot"])
        if engine_snapshot.get("case_id") != case_id:
            raise SystemExit(f"{case_id}: case_id mismatch")

        observed_fact_ids = [
            row["fact_id"] for row in engine_snapshot.get("engine_fact_registry", [])
            if row.get("epistemic_status") == "observed"
        ]
        unknown_ids = [
            row["fact_id"] for row in engine_snapshot.get("engine_fact_registry", [])
            if row.get("epistemic_status") == "unknown"
        ]
        engine_snapshot.update({
            "owner": "Engine",
            "experience_catalog_id": catalog["catalog_id"],
            "signal_vocabulary_version": catalog["signal_vocabulary"]["version"],
            "observed_fact_ids": observed_fact_ids,
            "unknown_ids": unknown_ids,
        })

        atom_result = retrieve_static_atoms(catalog, engine_snapshot)
        operator_result = retrieve_strategy_operators(catalog, engine_snapshot)
        if atom_result.get("status") != "retrieved":
            raise SystemExit(f"{case_id}: atom retrieval failed: {atom_result.get('errors')}")
        if operator_result.get("status") != "retrieved":
            raise SystemExit(f"{case_id}: operator retrieval failed: {operator_result.get('errors')}")

        operator_candidates = operator_result["candidates"]
        required_atom_ids = {
            atom_id
            for operator in operator_candidates
            for atom_id in operator.get("source_atom_ids", [])
        }
        retrieved_atom_ids = {
            row["atom_id"] for row in atom_result.get("candidates", [])
        }
        all_atom_ids = required_atom_ids | retrieved_atom_ids
        missing = sorted(all_atom_ids - set(atoms_by_id))
        if missing:
            raise SystemExit(f"{case_id}: catalog missing required source atoms: {missing}")
        candidate_atoms = [atoms_by_id[atom_id] for atom_id in sorted(all_atom_ids)]

        engine_snapshot["host_atom_retrieval_audit"] = atom_result["audit"]
        engine_snapshot["host_operator_retrieval_audit"] = operator_result["audit"]
        payload = build_knife_executor_prompt_payload(
            engine_snapshot,
            candidate_atoms,
            operator_candidates,
            operator_result["audit"],
        )
        prompt = render_knife_executor_prompt(
            engine_snapshot,
            candidate_atoms,
            operator_candidates,
            operator_result["audit"],
        )
        output_path = OUTPUT_DIR / f"{case_id}.txt"
        output_path.write_text(prompt, encoding="utf-8")
        protocol_count = payload["required_protocol_review_count"]
        if protocol_count != 48:
            raise SystemExit(f"{case_id}: expected 48 required protocol reviews, got {protocol_count}")
        manifest["cases"].append({
            "case_id": case_id,
            "snapshot_id": engine_snapshot["snapshot_id"],
            "prompt_file": output_path.name,
            "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
            "required_protocol_review_count": protocol_count,
            "eligible_operator_ids": [row["operator_id"] for row in operator_candidates],
            "supporting_atom_ids": sorted(all_atom_ids),
            "host_atom_candidate_count": len(atom_result.get("candidates", [])),
        })

    (OUTPUT_DIR / "PROMPT_MANIFEST.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "rendered_case_count": len(manifest["cases"]),
        "output_dir": str(OUTPUT_DIR.relative_to(REPO_ROOT)),
        "manifest": str((OUTPUT_DIR / "PROMPT_MANIFEST.json").relative_to(REPO_ROOT)),
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
