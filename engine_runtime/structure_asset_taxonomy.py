"""Closed structural credential taxonomy copied from L0/L1 authority.

Only L1 Appendix 7's published subcategories for positions 3, 5, 6 and 7
are enumerated here. The remaining five position classes intentionally have
no invented subcategory list.
"""
from __future__ import annotations

from typing import Any


POSITION_CLASSES = (
    "动力源", "传输路径", "连接界面", "控制节点", "执行末端",
    "传感节点", "本体", "介质", "调整量",
)

POSITION_SUBCLASSES = {
    "连接界面": (
        "3a 端子/压接",
        "3b 插接件",
        "3c 汇接层",
        "3d 敷设与屏蔽",
        "3e 紧固连接",
    ),
    "执行末端": (
        "5a 执行本体",
        "5b 端部附件",
        "5c 紧固件",
        "5d 传动/支撑件",
    ),
    "传感节点": (
        "6a 开关型",
        "6b 模拟与检测回路",
        "6c 脉冲型",
        "6d 安装态",
    ),
    "本体": (
        "7a 受热面/承压件",
        "7b 运动部件",
        "7c 绝缘体",
        "7d 结构件",
    ),
}

FIVE_CHAINS = (
    "signal_chain", "power_chain", "fluid_chain", "enable_chain", "mechanical_chain",
)
FOUR_SEGMENTS = (
    "source_end", "middle_segment", "receiving_end", "symptom_terminal",
)
FIVE_CHAIN_SEGMENT_COORDINATES = frozenset(
    f"{chain}:{segment}" for chain in FIVE_CHAINS for segment in FOUR_SEGMENTS
)


def validate_structure_source_credential(credential: Any) -> str | None:
    if not isinstance(credential, dict) or credential.get("kind") != "structure":
        return None
    coordinates = (
        bool(isinstance(credential.get("direction_card_id"), str) and credential["direction_card_id"].strip()),
        bool(isinstance(credential.get("position_class"), str) and credential["position_class"].strip()),
        bool(isinstance(credential.get("five_chain_segment"), str) and credential["five_chain_segment"].strip()),
    )
    if sum(coordinates) != 1:
        return "structure credential must identify exactly one direction card, position class, or five-chain segment"
    if credential.get("position_subclass") is not None and not coordinates[1]:
        return "position_subclass is only valid when its parent position_class is explicitly present"
    if not isinstance(credential.get("source_ref"), str) or not credential["source_ref"].strip():
        return "structure credential requires a replayable library source_ref"

    if coordinates[1]:
        position_class = credential["position_class"]
        if position_class not in POSITION_CLASSES:
            return f"position_class must be one of the nine L0 closed classes: {', '.join(POSITION_CLASSES)}"
        subclass = credential.get("position_subclass")
        if position_class in POSITION_SUBCLASSES:
            if subclass not in POSITION_SUBCLASSES[position_class]:
                return f"{position_class} requires an exact L1 Appendix 7 subclass; invented or missing subclass is prohibited"
        elif subclass is not None:
            return f"{position_class} has no empirical Appendix 7 subclass list; do not invent a position_subclass"

    if coordinates[2] and credential["five_chain_segment"] not in FIVE_CHAIN_SEGMENT_COORDINATES:
        return "five_chain_segment must identify one of five L0 chains and one of its four named segments"
    return None
