import unittest

from src.validation.dataset_results import validate_training_result


ALGORITHMS = ["EST", "LFT"]


def valid_payload():
    return {
        "instance": "small",
        "status": "VALID_INSTANCE",
        "results": {
            "EST": {"success": True, "makespan": 5.0},
            "LFT": {"success": True, "makespan": 6.0},
        },
    }


class DatasetResultValidationTests(unittest.TestCase):
    def test_accepts_complete_valid_strict_result(self):
        is_valid, _ = validate_training_result(valid_payload(), ALGORITHMS)
        self.assertTrue(is_valid)

    def test_rejects_legacy_result_without_valid_status(self):
        payload = valid_payload()
        payload.pop("status")
        is_valid, reason = validate_training_result(payload, ALGORITHMS)
        self.assertFalse(is_valid)
        self.assertIn("VALID_INSTANCE", reason)

    def test_rejects_missing_or_failed_priority_rule(self):
        payload = valid_payload()
        payload["results"]["LFT"]["success"] = False
        is_valid, reason = validate_training_result(payload, ALGORITHMS)
        self.assertFalse(is_valid)
        self.assertIn("LFT", reason)


if __name__ == "__main__":
    unittest.main()
