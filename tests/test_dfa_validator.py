
import unittest
from copy import deepcopy

from enforcement.dfa_validator import validate_dfa


class TestDFAValidator(unittest.TestCase):

    def setUp(self):
        self.dfa = {
            "initial_state": "q0",
            "states": {
                "q0": {
                    "apis": [],
                    "api_extraction_status": "ast_scanned",
                    "mapped_syscalls": [],
                    "allowed_syscalls": None,
                    "mapping_status": "no_candidate",
                    "terminal": False
                },
                "q1": {
                    "apis": ["fs.readFileSync"],
                    "api_extraction_status": "ast_scanned",
                    "mapped_syscalls": ["read", "openat"],
                    "allowed_syscalls": ["read", "openat"],
                    "mapping_status": "resolved",
                    "terminal": True
                }
            },
            "transitions": [
                {
                    "from": "q0",
                    "event": "edge:0:1:0",
                    "to": "q1"
                }
            ]
        }

    def test_valid_dfa(self):
        result = validate_dfa(self.dfa)
        self.assertTrue(result["valid"])

    def test_invalid_initial_state(self):
        dfa = deepcopy(self.dfa)
        dfa["initial_state"] = "q99"

        result = validate_dfa(dfa)
        self.assertFalse(result["valid"])

    def test_invalid_transition(self):
        dfa = deepcopy(self.dfa)
        dfa["transitions"][0]["to"] = "q99"

        result = validate_dfa(dfa)
        self.assertFalse(result["valid"])

    def test_nondeterministic_transition(self):
        dfa = deepcopy(self.dfa)

        dfa["transitions"].append({
            "from": "q0",
            "event": "edge:0:1:0",
            "to": "q0"
        })

        result = validate_dfa(dfa)
        self.assertFalse(result["valid"])

    def test_unreachable_state(self):
        dfa = deepcopy(self.dfa)

        dfa["states"]["q2"] = {
            "apis": [],
            "mapped_syscalls": [],
            "allowed_syscalls": None,
            "mapping_status": "no_candidate"
        }

        result = validate_dfa(dfa)

        self.assertIn(
            "q2",
            result["stats"]["unreachable_states"]
        )

    def test_incomplete_mapping(self):
        dfa = deepcopy(self.dfa)

        dfa["states"]["q1"]["mapping_status"] = "partial"

        result = validate_dfa(dfa)
        self.assertFalse(result["valid"])


if __name__ == "__main__":
    unittest.main()
