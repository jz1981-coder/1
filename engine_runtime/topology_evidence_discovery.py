"""Conservative discovery of explicit topology statements in Engine facts.

This module never infers a physical connection from component co-mention. It
surfaces explicit directed-relation statements as review-required evidence and
extracts unresolved inspection gaps from unknown facts. It cannot certify a
complete or field-verified topology.
"""
from __future__ import annotations

import re
from typing import Any


_RELATIONS = (
    re.compile(
        r"(?P<src>[A-Za-z0-9_#./-]{1,40}(?:\s+[A-Za-z0-9_#./-]{1,24}){0,3})"
        r"\s+(?P<rel>feeds into|feeds|supplies|powers|energizes|connects to|is connected to)"
        r"\s+(?P<dst>[A-Za-z0-9_#./-]{1,40}(?:\s+[A-Za-z0-9_#./-]{1,24}){0,3})",
        re.IGNORECASE,
    ),
    re.compile(
        r"(?P<src>[^，。；,;]{1,40}?)(?P<rel>供电给|供给|连接至|连接到|接入)(?P<dst>[^，。；,;]{1,40})"
    ),
)
_ASSET_TERMS = (
    "servo drive", "servo motor", "encoder", "contactor", "circuit breaker",
    "pressure switch", "hydraulic pump", "hydraulic cylinder", "solenoid valve",
    "relief valve", "filter", "regulator", "chuck", "drawbar", "bearing",
    "plc", "motor", "pump", "valve", "cylinder", "rectifier", "clutch",
    "接触器", "断路器", "伺服驱动", "伺服电机", "编码器", "压力开关",
    "液压泵", "液压缸", "电磁阀", "溢流阀", "过滤器", "调压阀",
    "卡盘", "拉杆", "轴承", "电机", "油泵", "阀", "整流器", "离合器",
)
_DEVICE_ID = re.compile(r"\\b(?:QF|KM|KA|M|YV|SQ|SB|X|A|V|P)\\d+[A-Z]?\\b", re.IGNORECASE)
_UNKNOWN_MARKERS = (
    "not captured", "not measured", "not checked", "unknown", "have not",
    "未测", "未检查", "未捕获", "尚未", "不清楚", "未知",
)


def _fact_text(fact: dict[str, Any]) -> str:
    for key in ("statement", "fact", "description", "symptom_text", "text", "value_text"):
        value = fact.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return ""


def _clean_endpoint(value: str) -> str:
    value = re.sub(r"^(?:the|a|an)\s+", "", value.strip(), flags=re.IGNORECASE)
    value = re.sub(r"\s+(?:and|but|while|when|during|with|then|that|which)$", "", value, flags=re.IGNORECASE)
    return value.strip(" \t:：、")


def discover_topology_evidence(fact_registry: Any) -> dict[str, Any]:
    if not isinstance(fact_registry, list):
        return {
            "status": "unavailable",
            "explicit_relation_count": 0,
            "relation_evidence": [],
            "unresolved_fact_ids": [],
            "notices": ["No Engine fact registry supplied; no topology discovery was attempted."],
        }

    relations: list[dict[str, Any]] = []
    asset_mentions: list[dict[str, str]] = []
    unresolved: list[dict[str, str]] = []
    scanned: list[str] = []
    seen: set[tuple[str, str, str]] = set()

    for fact in fact_registry:
        if not isinstance(fact, dict) or fact.get("epistemic_status") != "observed":
            if isinstance(fact, dict) and fact.get("epistemic_status") == "unknown":
                text = _fact_text(fact)
                if text and any(marker in text.casefold() for marker in _UNKNOWN_MARKERS):
                    unresolved.append({
                        "fact_id": str(fact.get("fact_id", "")),
                        "statement": text,
                        "reason": "Unknown/unmeasured fact is an inspection gap, not a topology edge.",
                    })
            continue

        fact_id = fact.get("fact_id")
        statement = _fact_text(fact)
        if not isinstance(fact_id, str) or not fact_id.strip() or not statement:
            continue
        scanned.append(fact_id)

        # A mention is a retrieval hint only: it does not prove installation,
        # presence, role, or membership in a physical circuit.
        folded = statement.casefold()
        for term in _ASSET_TERMS:
            if term.casefold() in folded:
                asset_mentions.append({
                    "term": term, "fact_id": fact_id,
                    "epistemic_status": str(fact.get("epistemic_status")),
                    "mention_status": "mention_only_not_topology_node",
                })
        for match in _DEVICE_ID.finditer(statement):
            asset_mentions.append({
                "term": match.group(0), "fact_id": fact_id,
                "epistemic_status": str(fact.get("epistemic_status")),
                "mention_status": "mention_only_not_topology_node",
            })

        for pattern in _RELATIONS:
            for match in pattern.finditer(statement):
                source = _clean_endpoint(match.group("src"))
                target = _clean_endpoint(match.group("dst"))
                relation = match.group("rel").casefold()
                if not source or not target or source.casefold() == target.casefold():
                    continue
                key = (source.casefold(), relation, target.casefold())
                if key in seen:
                    existing = next(row for row in relations
                                    if (row["source_label"].casefold(), row["relation"],
                                        row["target_label"].casefold()) == key)
                    if fact_id not in existing["fact_ids"]:
                        existing["fact_ids"].append(fact_id)
                    source_ref = fact.get("source_ref")
                    if source_ref and source_ref not in existing["source_refs"]:
                        existing["source_refs"].append(source_ref)
                    continue
                seen.add(key)
                relations.append({
                    "source_label": source,
                    "relation": relation,
                    "target_label": target,
                    "fact_ids": [fact_id],
                    "source_refs": [fact.get("source_ref")] if fact.get("source_ref") else [],
                    "epistemic_status": "observed",
                    "discovery_status": "explicit_relation_requires_physical_review",
                    "may_populate_verified_topology": False,
                })

    return {
        "status": "review_required" if relations else "no_explicit_topology_relation_found",
        "scanned_observed_fact_ids": scanned,
        "explicit_relation_count": len(relations),
        "asset_mentions": asset_mentions,
        "relation_evidence": relations,
        "unresolved_fact_ids": [row["fact_id"] for row in unresolved if row["fact_id"]],
        "unresolved_inspection_gaps": unresolved,
        "completeness": "not_assessed",
        "physical_verification": "not_performed",
        "notices": [
            "Component co-mention is never converted into a connection.",
            "Explicit wording is surfaced for review only; it is not promoted to a verified topology edge.",
            "Unknown or unmeasured facts remain unresolved inspection gaps.",
            "This discovery receipt cannot satisfy Phase115's complete topology inventory gate.",
        ],
    }
