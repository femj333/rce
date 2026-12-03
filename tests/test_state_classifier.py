
import unittest

from enforcement.state_classifier import classify_state


class TestStateClassifier(unittest.TestCase):

    def test_structural_state(self):
        state = {
            "node_type": "entry",
            "apis": [],
            "api_extraction_status": "structural",
            "mapping_status": "no_candidate"
        }

        result = classify_state(state)

        self.assertEqual(
            result["state_class"], "structural"
        )

    def test_control_flow_only(self):
        state = {
            "node_type": "LogicalExpression",
            "apis": [],
            "api_extraction_status": "ast_scanned",
            "mapping_status": "no_candidate"
        }

        result = classify_state(state)

        self.assertEqual(
            result["state_class"], "control_flow_only"
        )

    def test_api_bearing(self):
        state = {
            "node_type": "CallExpression",
            "apis": ["fs.statSync"],
            "api_extraction_status": "ast_scanned",
            "mapping_status": "resolved"
        }

        result = classify_state(state)

        self.assertEqual(
            result["state_class"], "api_bearing"
        )

    def test_unresolved_api(self):
        state = {
            "node_type": "CallExpression",
            "apis": ["unknown.method"],
            "api_extraction_status": "ast_scanned",
            "mapping_status": "unresolved"
        }

        result = classify_state(state)

        self.assertEqual(
            result["state_class"], "unresolved"
        )

    def test_legacy_extraction(self):
        state = {
            "node_type": "CallExpression",
            "apis": ["fs.readFileSync"],
            "api_extraction_status": "legacy_partial",
            "mapping_status": "partial"
        }

        result = classify_state(state)

        self.assertEqual(
            result["state_class"], "unclassified"
        )

    def test_every_state_requires_baseline(self):
        state = {
            "node_type": "exit",
            "apis": [],
            "api_extraction_status": "structural",
            "mapping_status": "no_candidate"
        }

        result = classify_state(state)

        self.assertTrue(result["requires_baseline"])


if __name__ == "__main__":
    unittest.main()
