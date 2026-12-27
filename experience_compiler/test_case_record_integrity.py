import unittest

from case_record_integrity import audit_case_library_text


def _library(symptom_rows, answer_rows):
    return "\n".join([
        "# 案例库",
        "",
        "## 表一 · 症状表",
        "| 编号 | 设备 | 症状 |",
        "|---|---|---|",
        *symptom_rows,
        "",
        "## 表二 · 答案表",
        "| 编号 | 真因 | 判别过程 | 结果 |",
        "|---|---|---|---|",
        *answer_rows,
        "",
    ])


class CaseRecordIntegrityTests(unittest.TestCase):
    def test_aligned_unique_symptom_and_answer_rows_are_structurally_consistent(self):
        text = _library(
            ["| C001 | pump | pressure low |", "| C002 | motor | will not start |"],
            ["| C001 | blocked filter | pressure check | cleaned |", "| C002 | failed contactor | coil check | replaced |"],
        )
        result = audit_case_library_text(text)
        self.assertEqual(result["status"], "structurally_consistent")
        self.assertEqual(result["symptom_case_count"], 2)
        self.assertEqual(result["answer_case_count"], 2)

    def test_missing_answer_and_missing_symptom_ids_are_reported(self):
        text = _library(
            ["| C001 | pump | pressure low |", "| C002 | motor | will not start |"],
            ["| C001 | blocked filter | pressure check | cleaned |", "| C003 | failed contactor | coil check | replaced |"],
        )
        result = audit_case_library_text(text)
        self.assertEqual(result["status"], "review_required")
        self.assertEqual(result["missing_answer_ids"], ["C002"])
        self.assertEqual(result["missing_symptom_ids"], ["C003"])

    def test_identical_answer_payloads_are_flagged_for_manual_review(self):
        text = _library(
            ["| C005 | generator slip-ring arcing |", "| C006 | rotor-ground alarm |"],
            ["| C005 | brush contact failure | inspect brushes | repair |", "| C006 | brush contact failure | inspect brushes | repair |"],
        )
        result = audit_case_library_text(text)
        self.assertEqual(result["status"], "review_required")
        self.assertEqual(result["identical_answer_groups"], [["C005", "C006"]])
        self.assertEqual(result["manual_review_case_ids"], ["C005", "C006"])
        self.assertIn("not automatically", result["notice"])

    def test_duplicate_rows_for_same_case_id_are_reported(self):
        text = _library(
            ["| C001 | pump | pressure low |", "| C001 | pump | pressure low again |"],
            ["| C001 | blocked filter | pressure check | cleaned |"],
        )
        result = audit_case_library_text(text)
        self.assertEqual(result["duplicate_symptom_ids"], ["C001"])

    def test_missing_table_headings_fail_closed(self):
        result = audit_case_library_text("# no tables")
        self.assertEqual(result["status"], "invalid_input")
        self.assertIn("missing symptom table heading", result["errors"])
        self.assertIn("missing answer table heading", result["errors"])

    def test_empty_input_fails_closed(self):
        result = audit_case_library_text("")
        self.assertEqual(result["status"], "invalid_input")


if __name__ == "__main__":
    unittest.main()
