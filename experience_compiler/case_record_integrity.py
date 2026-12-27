"""Structural integrity audit for the case-library symptom and answer tables.

This module detects missing/duplicate case rows and repeated answer payloads. It
never decides that two cases share a root cause; repeated answer payloads are
flagged for human review because they may be legitimate repeated examples or a
copy/paste mismatch between symptom and answer tables.
"""
from __future__ import annotations

import re
from collections import defaultdict
from typing import Any


_CASE_ID = re.compile(r"^C\d{3,5}$")


def _table_rows(markdown_text: str, heading: str) -> tuple[list[tuple[str, tuple[str, ...]]], bool]:
    lines = markdown_text.splitlines()
    start = next((i for i, line in enumerate(lines) if line.strip() == heading), None)
    if start is None:
        return [], False
    rows: list[tuple[str, tuple[str, ...]]] = []
    for line in lines[start + 1:]:
        if line.startswith("## "):
            break
        stripped = line.strip()
        if not stripped.startswith("|"):
            continue
        cells = tuple(cell.strip() for cell in stripped.strip("|").split("|"))
        if not cells or not _CASE_ID.fullmatch(cells[0]):
            continue
        rows.append((cells[0], cells[1:]))
    return rows, True


def audit_case_library_text(markdown_text: str) -> dict[str, Any]:
    """Return structural findings; duplicate answer payloads require human review."""
    if not isinstance(markdown_text, str) or not markdown_text.strip():
        return {"status": "invalid_input", "errors": ["markdown_text must be non-empty text"]}

    symptom_rows, has_symptom_table = _table_rows(markdown_text, "## 表一 · 症状表")
    answer_rows, has_answer_table = _table_rows(markdown_text, "## 表二 · 答案表")
    errors: list[str] = []
    if not has_symptom_table:
        errors.append("missing symptom table heading")
    if not has_answer_table:
        errors.append("missing answer table heading")
    if errors:
        return {"status": "invalid_input", "errors": errors}

    def index_rows(rows: list[tuple[str, tuple[str, ...]]]) -> tuple[dict[str, int], dict[str, tuple[str, ...]]]:
        counts: dict[str, int] = defaultdict(int)
        first_payload: dict[str, tuple[str, ...]] = {}
        for case_id, payload in rows:
            counts[case_id] += 1
            first_payload.setdefault(case_id, payload)
        return dict(counts), first_payload

    symptom_counts, symptom_payloads = index_rows(symptom_rows)
    answer_counts, answer_payloads = index_rows(answer_rows)
    duplicate_symptom_ids = sorted(case_id for case_id, count in symptom_counts.items() if count > 1)
    duplicate_answer_ids = sorted(case_id for case_id, count in answer_counts.items() if count > 1)
    missing_answer_ids = sorted(set(symptom_counts) - set(answer_counts))
    missing_symptom_ids = sorted(set(answer_counts) - set(symptom_counts))

    identical_answer_payloads: dict[tuple[str, ...], list[str]] = defaultdict(list)
    for case_id, payload in answer_payloads.items():
        normalized = tuple(" ".join(value.split()) for value in payload)
        identical_answer_payloads[normalized].append(case_id)
    duplicate_answer_groups = [
        sorted(case_ids)
        for case_ids in identical_answer_payloads.values()
        if len(case_ids) > 1
    ]
    duplicate_answer_groups.sort(key=lambda group: tuple(group))

    manual_review_ids = sorted({
        case_id
        for group in duplicate_answer_groups
        for case_id in group
    } | set(duplicate_symptom_ids) | set(duplicate_answer_ids))
    structurally_consistent = not any((
        duplicate_symptom_ids, duplicate_answer_ids,
        missing_answer_ids, missing_symptom_ids,
        duplicate_answer_groups,
    ))
    return {
        "status": "structurally_consistent" if structurally_consistent else "review_required",
        "symptom_case_count": len(symptom_counts),
        "answer_case_count": len(answer_counts),
        "duplicate_symptom_ids": duplicate_symptom_ids,
        "duplicate_answer_ids": duplicate_answer_ids,
        "missing_answer_ids": missing_answer_ids,
        "missing_symptom_ids": missing_symptom_ids,
        "identical_answer_groups": duplicate_answer_groups,
        "manual_review_case_ids": manual_review_ids,
        "notice": (
            "Identical answer payloads are not automatically treated as errors or as proof of a shared root; "
            "compare each symptom row with its answer row before scoring exact-root accuracy."
        ),
    }
