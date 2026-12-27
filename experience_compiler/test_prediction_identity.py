import unittest

from prediction_identity import prediction_identity_digest


class PredictionIdentityDigestTests(unittest.TestCase):
    def test_digest_is_order_independent_but_revision_sensitive(self):
        a = {"prediction_id": "P1", "mechanism_id": "M1", "registration_id": "R1", "revision_id": "V1"}
        b = {"prediction_id": "P2", "mechanism_id": "M2", "registration_id": "R2", "revision_id": "V2"}
        self.assertEqual(prediction_identity_digest([a, b]), prediction_identity_digest([b, a]))
        changed = {**a, "revision_id": "V1-CHANGED"}
        self.assertNotEqual(prediction_identity_digest([a, b]), prediction_identity_digest([changed, b]))

    def test_rejects_duplicate_prediction_ids_and_incomplete_refs(self):
        a = {"prediction_id": "P1", "mechanism_id": "M1", "registration_id": "R1", "revision_id": "V1"}
        with self.assertRaises(ValueError):
            prediction_identity_digest([a, a])
        with self.assertRaises(ValueError):
            prediction_identity_digest([{"prediction_id": "P1"}])


if __name__ == "__main__":
    unittest.main()
