
import unittest

from enforcement.cfg_adapter import (
    extract_api_candidates
)

from enforcement.syscall_resolver import (
    annotate_dfa
)

from enforcement.cfg_adapter import (
    extract_api_candidates,
    get_node_apis
)

class TestMultiAPI(unittest.TestCase):

    def test_nested_calls(self):
        # Represents fs.writeFileSync("x",
        #     fs.readFileSync("y"))
        ast = {
            "type": "CallExpression",
            "callee": {
                "type": "MemberExpression",
                "computed": False,
                "object": {
                    "type": "Identifier",
                    "name": "fs"
                },
                "property": {
                    "type": "Identifier",
                    "name": "writeFileSync"
                }
            },
            "arguments": [{
                "type": "CallExpression",
                "callee": {
                    "type": "MemberExpression",
                    "computed": False,
                    "object": {
                        "type": "Identifier",
                        "name": "fs"
                    },
                    "property": {
                        "type": "Identifier",
                        "name": "readFileSync"
                    }
                },
                "arguments": []
            }]
        }

        self.assertEqual(
            extract_api_candidates(ast),
            ["fs.writeFileSync", "fs.readFileSync"]
        )

    def test_syscall_union(self):
        dfa = {
            "states": {
                "q1": {
                    "apis": ["fs.readFile", "fs.stat"],
                    "api_extraction_status": "ast_scanned"
                }
            }
        }

        api_mapping = {
            "readFile@fs": ["open@fs"],
            "stat@fs": ["stat@fs"]
        }

        native_mapping = {
            "fs": {
                "open": ["openat", "read", "close"],
                "stat": ["newfstatat", "close"]
            }
        }

        result = annotate_dfa(
            dfa, api_mapping, native_mapping
        )

        state = result["states"]["q1"]

        self.assertEqual(
            state["allowed_syscalls"],
            ["close", "newfstatat", "openat", "read"]
        )

        self.assertEqual(
            state["mapping_status"],
            "resolved"
        )

    def test_missing_mapping(self):
        dfa = {
            "states": {
                "q1": {
                    "apis": ["fs.readFile", "missing.api"],
                    "api_extraction_status": "ast_scanned"
                }
            }
        }

        result = annotate_dfa(
            dfa,
            {"readFile@fs": ["open@fs"]},
            {"fs": {"open": ["openat"]}}
        )

        state = result["states"]["q1"]

        self.assertEqual(
            state["mapping_status"], "partial"
        )

        self.assertIsNone(
            state["allowed_syscalls"]
        )

        self.assertEqual(
            state["mapped_syscalls"], ["openat"]
        )

    
    def test_structural_node_no_apis(self):
        # Simulates an entry node whose AST contains
        # the entire function body.
        entry_node = {
            "type": "entry",
            "astNode": {
                "type": "CallExpression",
                "callee": {
                    "type": "MemberExpression",
                    "computed": False,
                    "object": {
                        "type": "Identifier",
                        "name": "fs"
                    },
                    "property": {
                        "type": "Identifier",
                        "name": "readFileSync"
                    }
                },
                "arguments": []
            }
        }
    
        apis, status = get_node_apis(entry_node)
    
        self.assertEqual(apis, [])
        self.assertEqual(status, "structural")

    
    def test_syscall_free_path_join(self):
        from enforcement.syscall_resolver import resolve_api
    
        result = resolve_api(
            "path.join",
            {},
            {}
        )
    
        self.assertEqual(
            result["mapping_status"], "resolved"
        )
    
        self.assertEqual(result["syscalls"], [])
    
        self.assertEqual(
            result["reason"], "verified_syscall_free"
        )


if __name__ == "__main__":
    unittest.main()
