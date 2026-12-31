import base64
import copy
import hashlib
import unittest
from datetime import datetime, timezone

try:
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from verify_trust_anchor import (
        CHECKPOINT_SCHEMA, canonical_checkpoint_bytes, verify_checkpoint,
    )
    CRYPTO_AVAILABLE = True
except ImportError:
    CRYPTO_AVAILABLE = False


@unittest.skipUnless(CRYPTO_AVAILABLE, 'cryptography dependency is installed in the dedicated v0.2 workflow')
class TrustAnchorTests(unittest.TestCase):
    def setUp(self):
        self.private_key = Ed25519PrivateKey.generate()
        self.public_bytes = self.private_key.public_key().public_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PublicFormat.Raw,
        )
        self.public_hex = self.public_bytes.hex()
        self.checkpoint = {
            "schema_version": CHECKPOINT_SCHEMA,
            "key_id": hashlib.sha256(self.public_bytes).hexdigest()[:16],
            "repository": "jz1981-coder/1",
            "branch": "refactor/four-module-architecture",
            "commit_sha": "a" * 40,
            "fixture_path": "重构施工/可执行反例回放/fixtures/e_kb_10_dimensional_comparison_v0.2.json",
            "event_chain_head": "b" * 64,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        self.signature = base64.b64encode(
            self.private_key.sign(canonical_checkpoint_bytes(self.checkpoint))
        ).decode("ascii")
        self.expected = dict(
            expected_repository=self.checkpoint["repository"],
            expected_branch=self.checkpoint["branch"],
            expected_commit_sha=self.checkpoint["commit_sha"],
            expected_event_chain_head=self.checkpoint["event_chain_head"],
            expected_fixture_path=self.checkpoint["fixture_path"],
        )

    def verify(self, checkpoint=None, signature=None, public_key=None, **overrides):
        args = dict(self.expected)
        args.update(overrides)
        return verify_checkpoint(
            checkpoint or self.checkpoint,
            signature or self.signature,
            public_key or self.public_hex,
            **args,
        )

    def test_valid_signed_checkpoint_accepted(self):
        self.assertIsNone(self.verify())

    def test_tampered_chain_head_rejected(self):
        changed = copy.deepcopy(self.checkpoint)
        changed["event_chain_head"] = "c" * 64
        with self.assertRaisesRegex(ValueError, "signature verification failed"):
            self.verify(checkpoint=changed, expected_event_chain_head="c" * 64)

    def test_wrong_trusted_public_key_rejected(self):
        other = Ed25519PrivateKey.generate().public_key().public_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PublicFormat.Raw,
        ).hex()
        with self.assertRaisesRegex(ValueError, "key_id"):
            self.verify(public_key=other)

    def test_signature_from_another_key_rejected(self):
        other = Ed25519PrivateKey.generate()
        sig = base64.b64encode(other.sign(canonical_checkpoint_bytes(self.checkpoint))).decode("ascii")
        with self.assertRaisesRegex(ValueError, "signature verification failed"):
            self.verify(signature=sig)

    def test_wrong_repository_rejected(self):
        with self.assertRaisesRegex(ValueError, "repository mismatch"):
            self.verify(expected_repository="attacker/repo")

    def test_wrong_branch_rejected(self):
        with self.assertRaisesRegex(ValueError, "branch mismatch"):
            self.verify(expected_branch="main")

    def test_wrong_commit_rejected(self):
        with self.assertRaisesRegex(ValueError, "commit_sha mismatch"):
            self.verify(expected_commit_sha="c" * 40)

    def test_wrong_fixture_chain_head_rejected(self):
        with self.assertRaisesRegex(ValueError, "event_chain_head mismatch"):
            self.verify(expected_event_chain_head="d" * 64)

    def test_wrong_fixture_path_rejected(self):
        with self.assertRaisesRegex(ValueError, "fixture_path mismatch"):
            self.verify(expected_fixture_path="elsewhere.json")

    def test_unknown_checkpoint_field_rejected(self):
        changed = copy.deepcopy(self.checkpoint)
        changed["extra"] = "not allowed"
        with self.assertRaisesRegex(ValueError, "fields"):
            self.verify(checkpoint=changed)

    def test_malformed_signature_rejected(self):
        with self.assertRaisesRegex(ValueError, "base64"):
            self.verify(signature="not base64!")

    def test_wrong_key_id_rejected(self):
        changed = copy.deepcopy(self.checkpoint)
        changed["key_id"] = "0" * 16
        with self.assertRaisesRegex(ValueError, "key_id"):
            self.verify(checkpoint=changed)


if __name__ == "__main__":
    unittest.main()
