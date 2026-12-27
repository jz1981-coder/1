"""Assemble an EC plan by compiling accepted experiences into draft actions.

The assembler does not generate Engine candidates, infer physical truth, compare
actions, select a first action, or authorize field execution. It only compiles
accepted structured mappings, merges their draft actions, updates provenance,
and runs the structural validator.
"""
from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path
from typing import Any

from compile_experience_action import compile_experience_actions
from validate_ec_plan import validate_plan


def compile_plan(plan: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(plan, dict):
        return {"status": "error", "errors": ["plan must be an object"]}

    compiled = copy.deepcopy(plan)
    engine_mechanisms = compiled.get("engine_mechanism_ids", [])
    predictions = compiled.get("mechanism_predictions", [])
    prediction_ids = [
        item.get("prediction_id")
        for item in predictions
        if isinstance(item, dict) and isinstance(item.get("prediction_id"), str)
    ]
    experiences = compiled.get("experiences", [])
    actions = compiled.get("actions", [])

    if not isinstance(engine_mechanisms, list) or not isinstance(predictions, list):
        return {"status": "error", "errors": ["Engine mechanism IDs and predictions must be lists"]}
    if not isinstance(experiences, list) or not isinstance(actions, list):
        return {"status": "error", "errors": ["experiences and actions must be lists"]}

    generated: list[dict[str, Any]] = []
    errors: list[str] = []
    for experience in experiences:
        if not isinstance(experience, dict):
            errors.append("experience entries must be objects")
            continue
        if experience.get("trigger_match") != "match" or experience.get("mapping_status") != "pass":
            continue
        exp_id = experience.get("experience_id")
        already_present = any(
            isinstance(action, dict)
            and action.get("origin") == "experience"
            and action.get("experience_id") == exp_id
            for action in actions
        )
        if already_present:
            continue
        result = compile_experience_actions(experience, engine_mechanisms, prediction_ids)
        if result.get("status") != "compiled":
            errors.extend(result.get("errors", [result.get("reason", f"could not compile {exp_id}")]))
            continue
        generated.extend(result["actions"])

    if errors:
        return {"status": "error", "errors": errors}

    existing_ids = {
        action.get("action_id")
        for action in actions
        if isinstance(action, dict) and isinstance(action.get("action_id"), str)
    }
    generated_ids = [action["action_id"] for action in generated]
    if len(generated_ids) != len(set(generated_ids)):
        return {"status": "error", "errors": ["generated experience action IDs are not unique"]}
    collisions = existing_ids.intersection(generated_ids)
    if collisions:
        return {"status": "error", "errors": [f"generated action ID collision: {sorted(collisions)}"]}

    compiled["actions"] = actions + generated
    experience_action_ids = [
        action.get("action_id")
        for action in compiled["actions"]
        if isinstance(action, dict) and action.get("origin") == "experience"
    ]

    generation_audit = compiled.get("generation_audit")
    if not isinstance(generation_audit, dict):
        return {"status": "error", "errors": ["generation_audit must be an object"]}
    generation_audit["experience_action_ids"] = experience_action_ids
    if experience_action_ids:
        generation_audit["no_experience_action_reason"] = ""

    contribution = compiled.get("experience_contribution")
    if not isinstance(contribution, dict):
        return {"status": "error", "errors": ["experience_contribution must be an object"]}
    contribution["action_ids"] = experience_action_ids

    validation_errors = validate_plan(compiled)
    if validation_errors:
        return {
            "status": "validation_error",
            "errors": validation_errors,
            "generated_action_ids": generated_ids,
            "plan": compiled,
        }

    return {
        "status": "compiled",
        "generated_action_ids": generated_ids,
        "plan": compiled,
        "notice": (
            "Experience actions are draft candidates only. Generated actions remain "
            "safety_status=unknown and cannot be selected until target-site safety review "
            "and comparison with physical-model/existing-evidence actions."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Compile accepted EC experiences into draft action candidates.")
    parser.add_argument("input", help="Input EC plan JSON")
    parser.add_argument("-o", "--output", help="Output compiled EC plan JSON; defaults to stdout")
    args = parser.parse_args()

    try:
        plan = json.loads(Path(args.input).read_text(encoding="utf-8"))
    except Exception as exc:
        print(json.dumps({"status": "error", "errors": [f"could not read input JSON: {exc}"]}, ensure_ascii=False))
        return 2

    result = compile_plan(plan)
    rendered = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output:
        Path(args.output).write_text(rendered + "\n", encoding="utf-8")
    else:
        print(rendered)
    return 0 if result.get("status") == "compiled" else 1


if __name__ == "__main__":
    raise SystemExit(main())
