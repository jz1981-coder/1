"""Case-bound L0 structural coverage ledger validator.

Validates that the nine-position scan, triggered five-chain scans and the
parallel-branch STOP gate are explicitly accounted for before candidate release.
It validates receipts and cross-references; it does not prove free-text physics.
"""
from __future__ import annotations

from typing import Any

from engine_runtime.structure_asset_taxonomy import (
    POSITION_CLASSES, FIVE_CHAINS, FOUR_SEGMENTS,
)
from engine_runtime.parallel_branch_topology import validate_parallel_branch_topology
from engine_runtime.topology_evidence_discovery import discover_topology_evidence
from engine_runtime.physical_connection_evidence import (
    normalize_physical_connection_evidence,
    build_parallel_branch_topology_inventory,
)

LEDGER_VERSION = "l0_structure_coverage_v1"


def _text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _refs(value: Any, field: str, errors: list[str]) -> None:
    if not isinstance(value, list) or not value or any(not _text(item) for item in value):
        errors.append(f"{field} requires one or more replayable source references")
    elif len(value) != len(set(value)):
        errors.append(f"{field} source references must be unique")


def _hold_by_id(ledger: dict[str, Any], errors: list[str]) -> dict[str, dict[str, Any]]:
    rows = ledger.get("hold_rows")
    if not isinstance(rows, list):
        errors.append("structure coverage hold_rows must be a list")
        return {}
    result: dict[str, dict[str, Any]] = {}
    for index, row in enumerate(rows):
        if not isinstance(row, dict) or not _text(row.get("hold_id")):
            errors.append(f"hold_rows[{index}] requires a unique hold_id")
            continue
        hold_id = row["hold_id"]
        if hold_id in result:
            errors.append(f"duplicate structure coverage hold_id: {hold_id}")
            continue
        required = ("coordinate", "reason", "source_ref", "survival_predicate",
                    "death_predicate", "chain_effect", "abandon_predicate")
        if any(not _text(row.get(field)) for field in required):
            errors.append(f"hold row {hold_id} requires coordinate, reason, source_ref and all three falsifiable predicate groups")
        result[hold_id] = row
    return result


def _iter_fact_references(value: Any, path: str = "structure_coverage_ledger"):
    """Yield explicit *_fact_ids references; infer no facts from prose or source URLs."""
    if isinstance(value, dict):
        for key, child in value.items():
            child_path = f"{path}.{key}"
            if key.endswith("_fact_ids") and isinstance(child, list):
                observed_only = key in ("basis_fact_ids", "observed_exclusion_fact_ids", "observed_fact_ids", "inventory_fact_ids", "action_engagement_fact_ids", "explanation_fact_ids")
                for index, fact_id in enumerate(child):
                    yield child_path + f"[{index}]", fact_id, observed_only
            else:
                yield from _iter_fact_references(child, child_path)
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from _iter_fact_references(child, path + f"[{index}]")



# Conservative positive-trigger screening derived from L0 §0.6 / §0.9.9.
# A lexical miss is NEVER treated as proof of absence: it yields unresolved.
_CHAIN_PATTERNS = {
    "signal_chain": ("信号", "反馈", "传感器", "编码器", "模拟量", "通讯", "通信", "总线", "掉站", "信号丢", "sensor", "feedback", "encoder", "analog", "communication", "network", "signal", "limit switch", "overtravel", "reference point", "home position"),
    "power_chain": ("电源", "电压", "电流", "供电", "电源输入", "母线", "缺相", "过流", "过载", "跳闸", "熔断", "断电", "黑屏", "power supply", "voltage", "current", "power", "breaker", "fuse", "overcurrent", "overload", "trip"),
    "fluid_chain": ("压力", "流量", "液位", "真空", "气压", "油压", "液压", "气动", "泄漏", "渗漏", "泵", "阀", "pressure", "flow", "level", "vacuum", "hydraulic", "pneumatic", "leak", "pump", "valve"),
    "enable_chain": ("使能", "急停", "安全门", "联锁", "许可", "允许", "停止回路", "安全继电器", "未就绪", "enable", "interlock", "emergency stop", "safety", "permit", "not ready"),
    "mechanical_chain": ("振动", "震动", "异响", "噪声", "卡死", "卡滞", "转不动", "不转", "扭矩", "轴承", "磨损", "打滑", "机械", "vibration", "noise", "oscillat", "rotat", "drawbar", "clamping", "jam", "stuck", "torque", "bearing", "slip", "mechanical"),
}
_SIGNATURES = {
    "S-G1": (("不转", "不动", "无动作", "不执行", "cannot move", "does not move", "no motion"), ("机械本体", "连接界面", "介质", "传感节点")),
    "S-G2": (("停不下来", "无法停机", "停止无效", "一直运转", "cannot stop", "keeps running"), ("连接界面", "机械本体")),
    "S-G3": (("位置不跟随", "超程", "跟随误差", "回不了零", "振荡", "摆动", "following error", "overtravel", "oscillat"), ("本体", "调整量", "传感节点")),
    "S-G4": (("报警与物理矛盾", "已到位却报未到位", "状态不一致", "not actually", "contradict"), ("动力源", "本体", "控制节点", "传感节点")),
    "S-G5": (("间歇", "偶尔", "时好时坏", "随机", "intermittent", "sporadic"), ("连接界面", "介质", "本体")),
    "S-G6": (("抖动", "振颤", "振动", "震动", "振荡", "摆动", "异响", "噪声", "vibration", "noise", "oscillat"), ("本体", "执行末端", "介质", "传感节点")),
    "S-G7": (("换件无效", "更换后仍", "换新后", "复发", "replacement did not", "recurs after replacement"), ("本体", "介质", "控制节点")),
    "S-G8": (("气孔", "偏斜", "不合格", "漏喷", "误喷", "计量", "不净", "defect", "out of tolerance"), ("本体", "介质", "执行末端", "传感节点")),
    "S-G9": (("报警", "故障码", "not ready", "fault", "alarm", "err"), ("传感节点", "本体", "连接界面")),
    "S-G10": (("限位失效", "保护不动作", "冲顶", "限位开关", "回参考点", "limit switch", "reference point", "protection failed"), ("传感节点",)),
    "S-G11": (("气味", "冒烟", "异味", "温度高", "过热", "油温", "smoke", "odor", "overheat", "high temperature"), ("本体", "执行末端", "介质", "传感节点")),
    "S-G13": (("不能启动", "无法启动", "上电", "送电", "断电", "跳闸", "黑屏", "无显示", "fails to start", "power on", "power off"), ("连接界面", "动力源", "控制节点")),
    "S-G14": (("压力", "流量", "液位", "真空", "正压", "负压", "pressure", "flow", "level", "vacuum"), ("介质", "本体", "执行末端", "传感节点")),
    "S-G15": (("跳闸", "过流", "过载", "保护停机", "频繁停机", "trip", "overcurrent", "overload", "protective stop"), ("动力源", "执行末端")),
}
_BRANCH_PROTECTION = ("空开", "断路器", "熔断器", "漏保", "保护元件", "breaker", "fuse", "circuit protection", "rcd")
_BRANCH_ACTION = ("按", "启动", "动作", "切换", "执行", "一按", "功能", "press", "start", "switch", "actuate", "operation")
_BRANCH_TRIP = ("跳闸", "脱扣", "熔断", "保护停机", "瞬时", "立即", "立刻", "trip", "trips", "blows", "instant")

def _fact_text(row: dict[str, Any]) -> str:
    parts = []
    for key in ("statement", "fact", "description", "symptom_text", "observed_value", "value_text", "text"):
        value = row.get(key)
        if isinstance(value, str):
            parts.append(value)
    tags = row.get("tags")
    if isinstance(tags, list):
        parts.extend(item for item in tags if isinstance(item, str))
    return " ".join(parts).casefold()

def screen_structure_triggers(
    fact_registry: list[dict[str, Any]], symptom_fact_ids: list[str] | None = None,
) -> dict[str, Any]:
    """Independently derive positive L0 trigger matches from observed case facts only.

    No match means unresolved, never a proven negative. Synthetic fixture facts and
    inferred/pending facts are excluded from the physical trigger screen.
    """
    by_id = {row.get("fact_id"): row for row in fact_registry
             if isinstance(row, dict) and _text(row.get("fact_id"))}
    symptom_ids = set(symptom_fact_ids or [])
    observed = [(fact_id, row, _fact_text(row)) for fact_id, row in by_id.items()
                if row.get("epistemic_status") == "observed"
                and row.get("fact_type") != "test_fixture"]
    symptom_observed = [
        item for item in observed
        if (not symptom_ids or item[0] in symptom_ids or item[1].get("fact_type") in ("symptom", "observation"))
    ]
    chain_matches = {}
    for chain, terms in _CHAIN_PATTERNS.items():
        matched = [(fact_id, term) for fact_id, _, body in observed for term in terms if term in body]
        chain_matches[chain] = {
            "status": "triggered" if matched else "unknown",
            "fact_ids": list(dict.fromkeys(fact_id for fact_id, _ in matched)),
            "matched_terms": list(dict.fromkeys(term for _, term in matched)),
        }
    signature_matches = {}
    for signature, (terms, _) in _SIGNATURES.items():
        matched = [(fact_id, term) for fact_id, _, body in symptom_observed for term in terms if term in body]
        if signature == "S-G15":
            drive_known_terms = ("工频", "变频", "软启动", "软启", "vfd", "variable frequency", "soft starter")
            protection_terms = ("跳闸", "过流", "过载", "保护停机", "频繁停机", "trip", "overcurrent", "overload", "protective stop")
            for fact_id, _, body in symptom_observed:
                if (any(term in body for term in protection_terms)
                        and not any(term in body for term in drive_known_terms)):
                    matched.append((fact_id, "drive type undisclosed + protection symptom"))
        if matched:
            signature_matches[signature] = {
                "fact_ids": list(dict.fromkeys(fact_id for fact_id, _ in matched)),
                "matched_terms": list(dict.fromkeys(term for _, term in matched)),
            }
    branch_matches = []
    for fact_id, _, body in observed:
        has_protection = any(term in body for term in _BRANCH_PROTECTION)
        has_action = any(term in body for term in _BRANCH_ACTION)
        has_trip = any(term in body for term in _BRANCH_TRIP)
        # L0 §0.9.9: protection component + operating action + protection event;
        # or protection event/symptom with unknown downstream load inventory.
        instant_action_trip = has_action and has_trip and any(
            term in body for term in ("瞬时", "立即", "立刻", "instant")
        )
        if (has_protection and has_trip and (has_action or "保护" in body or "protection" in body)) or (
            has_trip and not has_protection and ("按" in body or "启动" in body or "一按" in body)
        ) or instant_action_trip:
            branch_matches.append(fact_id)
    return {
        "chain_screen": chain_matches,
        "signature_screen": signature_matches,
        "parallel_branch_screen": {
            "status": "triggered" if branch_matches else "unknown",
            "fact_ids": list(dict.fromkeys(branch_matches)),
            "reason": "positive L0 branch-trigger pattern found" if branch_matches else
                      "no positive pattern found; absence is not proven, retain unresolved",
        },
        "screened_observed_fact_ids": [fact_id for fact_id, _, _ in observed],
        "negative_inference_permitted": False,
    }

def validate_structure_coverage_ledger(
    *, case_id: str, run_id: str, candidate_rows: list[dict[str, Any]],
    ledger: dict[str, Any], fact_registry: list[dict[str, Any]] | None = None,
    symptom_fact_ids: list[str] | None = None,
) -> dict[str, Any]:
    errors: list[str] = []
    if (not isinstance(ledger, dict) or ledger.get("owner") != "Engine"
            or ledger.get("schema") != LEDGER_VERSION
            or ledger.get("case_id") != case_id
            or (run_id is not None and ledger.get("run_id") != run_id)
            or not _text(ledger.get("run_id"))):
        return {"status": "blocked", "errors": [
            "Engine-owned, versioned, case/run-bound L0 structure_coverage_ledger is required"
        ]}

    claims = {
        row.get("explanation_claim"): row
        for row in candidate_rows if isinstance(row, dict) and _text(row.get("explanation_claim"))
    }
    holds = _hold_by_id(ledger, errors)

    topology_discovery = discover_topology_evidence(fact_registry)
    trigger_screen = screen_structure_triggers(fact_registry, symptom_fact_ids) if isinstance(fact_registry, list) else None
    if trigger_screen is not None and not trigger_screen["screened_observed_fact_ids"]:
        trigger_screen = None  # No case facts in this isolated fixture: screening is unavailable, not negative.

    # L0 requires all nine position classes to be explicitly dispositioned.
    positions = ledger.get("positions")
    if not isinstance(positions, dict) or set(positions) != set(POSITION_CLASSES):
        errors.append("L0 STOP gate requires exactly all nine closed position classes; missing or extra classes block")
    else:
        for position in POSITION_CLASSES:
            item = positions.get(position)
            if not isinstance(item, dict):
                errors.append(f"position {position} requires a case-bound disposition")
                continue
            status = item.get("status")
            if trigger_screen is not None:
                for signature, match in trigger_screen["signature_screen"].items():
                    required_positions = _SIGNATURES[signature][1]
                    if position in required_positions and status == "not_applicable":
                        errors.append(f"Phase114: {signature} symptom signature requires position {position} to remain candidate or pending")
            if status == "candidate":
                refs = item.get("candidate_claims")
                if not isinstance(refs, list) or not refs or any(ref not in claims for ref in refs):
                    errors.append(f"position {position} candidate disposition must reference actual candidate rows")
                else:
                    for claim in refs:
                        credential = claims[claim].get("source_credential", {})
                        if (not isinstance(credential, dict) or credential.get("kind") != "structure"
                                or credential.get("position_class") != position):
                            errors.append(f"position {position} candidate must bind an alpha credential for that exact position")
                _refs(item.get("source_refs"), f"position {position}", errors)
            elif status == "pending":
                refs = item.get("hold_row_ids")
                if (not isinstance(refs, list) or not refs
                        or any(ref not in holds for ref in refs)):
                    errors.append(f"position {position} pending disposition requires linked falsifiable hold rows")
                else:
                    for hold_id in refs:
                        if holds[hold_id].get("coordinate") != position:
                            errors.append(f"position {position} hold row must identify the exact unresolved coordinate")
                if not _text(item.get("reason")):
                    errors.append(f"position {position} pending disposition requires a case-specific reason")
            elif status == "not_applicable":
                if not _text(item.get("reason")):
                    errors.append(f"position {position} not_applicable requires a physical exclusion reason")
                _refs(item.get("observed_exclusion_fact_ids"), f"position {position} not_applicable", errors)
            else:
                errors.append(f"position {position} status must be candidate, pending or not_applicable")

    # Any candidate already carrying an alpha coordinate must be represented by
    # that exact coordinate in the coverage ledger; credentials cannot bypass STOP.
    if isinstance(positions, dict):
        for claim, row in claims.items():
            credential = row.get("source_credential")
            if not isinstance(credential, dict) or credential.get("kind") != "structure":
                continue
            position = credential.get("position_class")
            if position in POSITION_CLASSES:
                entry = positions.get(position, {})
                if (not isinstance(entry, dict) or entry.get("status") != "candidate"
                        or claim not in entry.get("candidate_claims", [])):
                    errors.append(f"candidate {claim} has an alpha position coordinate absent from the position coverage ledger")
    # A chain is scanned through all four L0 segments only when triggered or unresolved.
    chains = ledger.get("chains")
    if not isinstance(chains, dict) or set(chains) != set(FIVE_CHAINS):
        errors.append("L0 five-chain coverage requires exactly all five chain types with explicit trigger dispositions")
    else:
        for chain in FIVE_CHAINS:
            item = chains.get(chain)
            if not isinstance(item, dict):
                errors.append(f"chain {chain} requires a trigger disposition")
                continue
            trigger = item.get("trigger_status")
            _refs(item.get("basis_fact_ids"), f"chain {chain} trigger decision", errors)
            if trigger_screen is not None:
                derived = trigger_screen["chain_screen"][chain]
                if derived["status"] == "triggered":
                    if trigger != "triggered":
                        errors.append(f"Phase114: observed facts trigger {chain}; ledger cannot mark it unknown or not_indicated")
                    if not set(derived["fact_ids"]).issubset(set(item.get("basis_fact_ids", []))):
                        errors.append(f"Phase114: {chain} trigger ledger must cite every observed fact that matched its independent screen")
                elif trigger == "not_indicated":
                    errors.append(f"Phase114: no positive {chain} match is not proof of absence; use unknown and retain all four segments")
            if trigger == "not_indicated":
                if not _text(item.get("reason")):
                    errors.append(f"chain {chain} not_indicated requires a case-specific reason")
                if item.get("segments") not in (None, {}):
                    errors.append(f"chain {chain} not_indicated must not fabricate segment enumeration")
                continue
            if trigger not in ("triggered", "unknown"):
                errors.append(f"chain {chain} trigger_status must be triggered, unknown or not_indicated")
                continue
            segments = item.get("segments")
            if not isinstance(segments, dict) or set(segments) != set(FOUR_SEGMENTS):
                errors.append(f"chain {chain} requires all four L0 segments; missing or extra segments block")
                continue
            for segment in FOUR_SEGMENTS:
                entry = segments.get(segment)
                coordinate = f"{chain}:{segment}"
                if not isinstance(entry, dict):
                    errors.append(f"chain segment {coordinate} requires an explicit disposition")
                    continue
                status = entry.get("status")
                if status == "candidate":
                    refs = entry.get("candidate_claims")
                    if not isinstance(refs, list) or not refs or any(ref not in claims for ref in refs):
                        errors.append(f"chain segment {coordinate} must reference actual candidate rows")
                    else:
                        for claim in refs:
                            credential = claims[claim].get("source_credential", {})
                            if (not isinstance(credential, dict) or credential.get("kind") != "structure"
                                    or credential.get("five_chain_segment") != coordinate):
                                errors.append(f"chain segment {coordinate} candidate must bind its exact alpha structure coordinate")
                    _refs(entry.get("source_refs"), coordinate, errors)
                elif status == "pending":
                    refs = entry.get("hold_row_ids")
                    if (not isinstance(refs, list) or not refs
                            or any(ref not in holds for ref in refs)):
                        errors.append(f"chain segment {coordinate} pending disposition requires linked falsifiable hold rows")
                    else:
                        for hold_id in refs:
                            if holds[hold_id].get("coordinate") != coordinate:
                                errors.append(f"chain segment {coordinate} hold row must identify the exact unresolved segment")
                    if not _text(entry.get("reason")):
                        errors.append(f"chain segment {coordinate} pending disposition requires a reason")
                else:
                    errors.append(f"chain segment {coordinate} must be candidate or pending; unknown segments cannot be skipped as not_applicable")
            if trigger == "unknown" and not _text(item.get("reason")):
                errors.append(f"chain {chain} unknown trigger requires a reason and remains unresolved")

    if isinstance(chains, dict):
        for claim, row in claims.items():
            credential = row.get("source_credential")
            if not isinstance(credential, dict) or credential.get("kind") != "structure":
                continue
            coordinate = credential.get("five_chain_segment")
            if not _text(coordinate):
                continue
            chain, separator, segment = coordinate.partition(":")
            chain_item = chains.get(chain) if separator else None
            segment_item = chain_item.get("segments", {}).get(segment) if isinstance(chain_item, dict) else None
            if (not isinstance(chain_item, dict) or chain_item.get("trigger_status") not in ("triggered", "unknown")
                    or not isinstance(segment_item, dict) or segment_item.get("status") != "candidate"
                    or claim not in segment_item.get("candidate_claims", [])):
                errors.append(f"candidate {claim} has an alpha chain coordinate absent from the triggered four-segment coverage ledger")

    # L0 §0.9.9 branch STOP gate: if triggered, enumerate every downstream load
    # and reconcile every branch to candidate or evidence-backed exclusion.
    branch_gate = ledger.get("parallel_branch_gate")
    topology_receipt = None
    physical_connection_receipt = None
    if isinstance(branch_gate, dict) and isinstance(branch_gate.get("physical_connection_evidence_bundle"), dict):
        bundle = branch_gate["physical_connection_evidence_bundle"]
        manifest = bundle.get("inventory_manifest")
        manifest_nodes = manifest.get("nodes", []) if isinstance(manifest, dict) else []
        physical_connection_receipt = normalize_physical_connection_evidence(
            case_id=case_id, run_id=run_id,
            records=bundle.get("records"),
            source_artifacts=bundle.get("source_artifacts"),
            current_source_revisions=bundle.get("current_source_revisions"),
            terminal_inventory=[
                {"device": row.get("device"), "terminal": row.get("terminal")}
                for row in manifest_nodes if isinstance(row, dict)
            ],
            inventory_declared_complete=bool(
                isinstance(manifest, dict) and manifest.get("inventory_declared_complete") is True
            ),
        )
        graph_projection = build_parallel_branch_topology_inventory(
            receipt=physical_connection_receipt, inventory_manifest=manifest,
        )
        if graph_projection.get("status") == "projected":
            branch_gate = dict(branch_gate)
            branch_gate["topology_inventory"] = graph_projection["topology_inventory"]
        else:
            errors.extend(
                "Phase118 physical topology projection: " + item
                for item in graph_projection.get("errors", [])
            )
    if not isinstance(branch_gate, dict):
        errors.append("L0 parallel-branch STOP gate requires an explicit trigger disposition")
    elif branch_gate.get("trigger_status") == "unknown":
        if not _text(branch_gate.get("reason")):
            errors.append("parallel-branch unknown trigger requires a case-specific reason")
        _refs(branch_gate.get("basis_fact_ids"), "parallel-branch unknown trigger", errors)
        if branch_gate.get("branches") not in (None, []):
            errors.append("parallel-branch list must remain empty until trigger is established and downstream loads are enumerated")
    elif branch_gate.get("trigger_status") == "not_triggered":
        if not _text(branch_gate.get("reason")):
            errors.append("parallel-branch not_triggered requires a case-specific reason")
        _refs(branch_gate.get("basis_fact_ids"), "parallel-branch not_triggered", errors)
        if branch_gate.get("branches") not in (None, []):
            errors.append("parallel-branch list must be empty when the gate is not triggered")
    elif branch_gate.get("trigger_status") == "triggered":
        _refs(branch_gate.get("basis_fact_ids"), "parallel-branch trigger decision", errors)
        if trigger_screen is not None and trigger_screen["parallel_branch_screen"]["status"] == "triggered":
            required_branch_facts = set(trigger_screen["parallel_branch_screen"]["fact_ids"])
            if not required_branch_facts.issubset(set(branch_gate.get("basis_fact_ids", []))):
                errors.append("Phase114: parallel-branch trigger must cite every observed fact that matched its independent screen")
        branches = branch_gate.get("branches")
        if (not _text(branch_gate.get("protected_device"))
                or not _text(branch_gate.get("triggering_action"))
                or not isinstance(branches, list) or not branches):
            errors.append("triggered parallel-branch gate requires the actual protected device, triggering action and complete branch list")
        else:
            branch_ids = []
            reconciled = 0
            for index, branch in enumerate(branches):
                if not isinstance(branch, dict) or not _text(branch.get("branch_id")) or not _text(branch.get("branch_name")):
                    errors.append(f"parallel branch {index} requires branch_id and branch_name")
                    continue
                branch_ids.append(branch["branch_id"])
                _refs(branch.get("basis_fact_ids"), f"parallel branch {branch['branch_id']}", errors)
                engagement = branch.get("action_engagement")
                explains = branch.get("explains_all_symptoms")
                if engagement not in ("yes", "no", "not_applicable") or explains not in ("yes", "no"):
                    errors.append(f"parallel branch {branch['branch_id']} requires a determinate engagement and whole-symptom explanation result")
                    continue
                if engagement == "not_applicable" and not _text(branch.get("not_applicable_reason")):
                    errors.append(f"parallel branch {branch['branch_id']} not_applicable requires a reason")
                if engagement == "yes" and explains == "yes":
                    claim = branch.get("candidate_claim")
                    if claim not in claims:
                        errors.append(f"parallel branch {branch['branch_id']} is action-engaged and explains all symptoms; it must become a main-area candidate row")
                    reconciled += 1
                else:
                    if not _text(branch.get("exclusion_reason")):
                        errors.append(f"parallel branch {branch['branch_id']} excluded from candidates requires a specific reason")
                if branch.get("reconciled") is not True:
                    errors.append(f"parallel branch {branch['branch_id']} must be explicitly reconciled against candidate and reserve rows")
            if len(branch_ids) != len(set(branch_ids)):
                errors.append("parallel branch IDs must be unique")
            if branch_gate.get("enumerated_count") != len(branches) or branch_gate.get("reconciled_count") != len(branches):
                errors.append("parallel branch enumeration n/n must equal the actual branch count and reconciled count")
            if branch_gate.get("qualifying_candidate_count") != reconciled:
                errors.append("parallel branch qualifying candidate count must equal all action-engaged whole-symptom branches")
            topology_receipt = validate_parallel_branch_topology(branch_gate, set(claims))
            errors.extend(topology_receipt["errors"])
    else:
        errors.append("parallel-branch trigger_status must be triggered, unknown or not_triggered")
    if trigger_screen is not None:
        derived_branch = trigger_screen["parallel_branch_screen"]["status"]
        declared_branch = branch_gate.get("trigger_status") if isinstance(branch_gate, dict) else None
        if derived_branch == "triggered" and declared_branch != "triggered":
            errors.append("Phase114: observed facts trigger the parallel-branch STOP gate; it cannot be marked unknown or not_triggered")
        if derived_branch == "unknown" and declared_branch == "not_triggered":
            errors.append("Phase114: no positive parallel-branch match is not proof of absence; retain unknown pending an evidence-backed negative screen")

    # Phase113: bind each declared fact reference to this case/run's Engine fact registry.
    # Pending raw evidence is not an accepted fact and cannot satisfy this gate.
    if fact_registry is not None:
        if not isinstance(fact_registry, list):
            errors.append("Phase113 requires the current Engine fact registry as a list")
        else:
            facts = {row.get("fact_id"): row for row in fact_registry
                     if isinstance(row, dict) and _text(row.get("fact_id"))}
            if len(facts) != len(fact_registry):
                errors.append("Engine fact registry contains malformed rows or duplicate/missing fact IDs")
            for field_path, fact_id, observed_only in _iter_fact_references(ledger):
                fact = facts.get(fact_id)
                if fact is None:
                    errors.append(f"{field_path} references fact {fact_id} absent from the current Engine fact registry")
                    continue
                if fact.get("epistemic_status") not in ("observed", "inferred"):
                    errors.append(f"{field_path} references {fact_id} which is not an accepted observed/inferred Engine fact")
                if observed_only and fact.get("epistemic_status") != "observed":
                    errors.append(f"{field_path} requires Engine-observed evidence; {fact_id} is not observed")
                if fact.get("case_id") not in (None, case_id) or fact.get("run_id") not in (None, run_id):
                    errors.append(f"{field_path} references {fact_id} from a different case/run")

    if errors:
        return {
            "status": "blocked", "errors": errors,
            "topology_discovery_receipt": topology_discovery,
            "physical_connection_evidence_receipt": physical_connection_receipt,
            "semantic_verification": "not_proven_by_structural_receipt",
        }
    return {
        "status": "structurally_complete",
        "positions_covered": len(POSITION_CLASSES),
        "chain_types_accounted": len(FIVE_CHAINS),
        "parallel_branch_gate": branch_gate.get("trigger_status"),
        "hold_row_count": len(holds),
        "trigger_screen_receipt": trigger_screen,
        "parallel_branch_topology_receipt": topology_receipt,
        "topology_discovery_receipt": topology_discovery,
        "physical_connection_evidence_receipt": physical_connection_receipt,
        "semantic_verification": "not_proven_by_structural_receipt",
        "notice": "Coverage receipts prove declared enumeration and traceability only; they do not prove the physical truth of candidate claims or free-text predicates.",
    }
