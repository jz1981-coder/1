"""Keep the Yuanbao protocol's JSONL event matrix synchronized with runtime_trace.py."""

from __future__ import annotations

from pathlib import Path
import re
import unittest

from runtime_trace import IDENTITY_EVENTS, OWNER, REQUIRED


PROTOCOL_PATH = Path(__file__).resolve().parents[1] / "元宝网页版对话运行协议_v0.1.md"


def read_protocol() -> str:
    return PROTOCOL_PATH.read_text(encoding="utf-8")


def parse_event_matrix(protocol: str) -> dict[str, tuple[str, set[str]]]:
    matrix: dict[str, tuple[str, set[str]]] = {}
    in_table = False
    for line in protocol.splitlines():
        if line.strip() == "| event_type | actor_module | 必需 payload 字段 | 用途 |":
            in_table = True
            continue
        if not in_table:
            continue
        if not line.lstrip().startswith("|"):
            break
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) != 4:
            continue
        event_match = re.findall(r"`([^`]+)`", cells[0])
        actor_match = re.findall(r"`([^`]+)`", cells[1])
        required_fields = set(re.findall(r"`([^`]+)`", cells[2]))
        if not event_match or not actor_match:
            continue
        event_type = event_match[0]
        if event_type in matrix:
            raise AssertionError(f"duplicate event_type in protocol table: {event_type}")
        matrix[event_type] = (actor_match[0], required_fields)
    return matrix


class RuntimeProtocolSyncTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.protocol = read_protocol()
        cls.matrix = parse_event_matrix(cls.protocol)

    def test_protocol_event_matrix_matches_runtime_schema(self) -> None:
        self.assertEqual(set(self.matrix), set(REQUIRED))
        for event_type, required_fields in REQUIRED.items():
            with self.subTest(event_type=event_type):
                actor, documented_fields = self.matrix[event_type]
                self.assertEqual(actor, OWNER[event_type])
                self.assertEqual(documented_fields, required_fields)

    def test_identity_snapshot_requirements_are_explicit(self) -> None:
        self.assertIn("额外顶层身份快照要求", self.protocol)
        for event_type in IDENTITY_EVENTS:
            with self.subTest(event_type=event_type):
                self.assertIn(f"`{event_type}`", self.protocol)
        self.assertIn("`target_identity_snapshot`", self.protocol)

    def test_knowledge_and_hook_receipt_events_are_in_schema(self) -> None:
        self.assertIn("knowledge_receipt_recorded", REQUIRED)
        self.assertIn("hook_receipt_recorded", REQUIRED)
        self.assertEqual("engine", OWNER["knowledge_receipt_recorded"])
        self.assertEqual("engine", OWNER["hook_receipt_recorded"])
        self.assertIn("retrieval_status", REQUIRED["knowledge_receipt_recorded"])
        self.assertIn("lifecycle", REQUIRED["hook_receipt_recorded"])
        self.assertIn("declared", self.protocol)
        self.assertIn("loaded", self.protocol)
        self.assertIn("fired", self.protocol)
        self.assertIn("returned", self.protocol)
        self.assertIn("verified", self.protocol)
        self.assertIn("当前仍不能由 schema 代替的运行证据", self.protocol)
        self.assertNotIn("当前 schema 的显式缺口", self.protocol)


if __name__ == "__main__":
    unittest.main()
