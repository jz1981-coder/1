"""Static regression checks for the repository's untrusted-PR CI workflows."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = (
    ROOT / ".github/workflows/contract-replay.yml",
    ROOT / ".github/workflows/e-kb10-v02-mutation.yml",
)


class WorkflowSecurityTests(unittest.TestCase):
    def test_workflow_files_exist(self):
        for path in WORKFLOWS:
            with self.subTest(path=str(path)):
                self.assertTrue(path.is_file())

    def test_workflows_have_explicit_read_only_token_permissions(self):
        for path in WORKFLOWS:
            text = path.read_text(encoding="utf-8")
            with self.subTest(path=str(path)):
                self.assertRegex(text, r"(?m)^permissions:\n  contents: read\s*$")
                self.assertNotRegex(text, r"(?m)^\s+(?:contents|pull-requests|actions|id-token):\s*write\s*$")

    def test_actions_are_pinned_to_full_commit_shas(self):
        for path in WORKFLOWS:
            text = path.read_text(encoding="utf-8")
            uses = re.findall(r"(?m)^\s+uses:\s*([^\s]+)", text)
            with self.subTest(path=str(path)):
                self.assertTrue(uses)
                for action in uses:
                    self.assertRegex(action, r"^[^@]+@[0-9a-f]{40}$")

    def test_checkout_does_not_persist_credentials(self):
        for path in WORKFLOWS:
            text = path.read_text(encoding="utf-8")
            with self.subTest(path=str(path)):
                self.assertIn("persist-credentials: false", text)

    def test_no_pull_request_target_or_secret_references(self):
        for path in WORKFLOWS:
            text = path.read_text(encoding="utf-8")
            with self.subTest(path=str(path)):
                self.assertNotIn("pull_request_target:", text)
                self.assertNotRegex(text, r"secrets\.[A-Za-z_][A-Za-z0-9_]*")
                self.assertNotIn("id-token: write", text)

    def test_runtime_validator_does_not_import_test_module_as_runtime_dependency(self):
        source = (Path(__file__).parent / "runtime_trace.py").read_text(encoding="utf-8")
        self.assertNotIn("from test_contract_replay import", source)
        self.assertIn("from semantic_contract import validate_trace", source)


if __name__ == "__main__":
    unittest.main()
