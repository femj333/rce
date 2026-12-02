
import unittest

from enforcement.bitmap_compiler import (
    encode_bitmap,
    compile_dfa
)


class TestBitmapCompiler(unittest.TestCase):

    def test_bitmap_bits(self):
        # read=0, write=1, openat=257 on x86-64.
        bitmap = encode_bitmap({0, 1, 257}, 512)

        self.assertEqual(len(bitmap), 64)

        # Both bit 0 and bit 1 must be set.
        self.assertEqual(bitmap[0], 0b00000011)

        # openat (257) is bit 1 in byte 32.
        self.assertEqual(bitmap[32], 0b00000010)

    def test_compile_resolved_state(self):
        dfa = {
            "initial_state": "q0",
            "transitions": [],
            "states": {
                "q0": {
                    "mapping_status": "resolved",
                    "allowed_syscalls": [
                        "read", "write", "openat"
                    ]
                }
            }
        }

        syscall_table = {
            "read": 0,
            "write": 1,
            "openat": 257
        }

        result = compile_dfa(dfa, syscall_table)

        state = result["states"]["q0"]

        self.assertEqual(state["syscall_count"], 3)
        self.assertIsNotNone(state["bitmap_hex"])
        self.assertEqual(len(state["bitmap_hex"]), 128)

    def test_incomplete_state_skipped(self):
        dfa = {
            "states": {
                "q0": {
                    "mapping_status": "partial",
                    "allowed_syscalls": None
                }
            }
        }

        result = compile_dfa(
            dfa, {"read": 0}
        )

        self.assertIsNone(
            result["states"]["q0"]["bitmap_hex"]
        )

        self.assertEqual(
            result["summary"]["states_skipped"], 1
        )

    def test_unknown_syscall_skipped(self):
        dfa = {
            "states": {
                "q0": {
                    "mapping_status": "resolved",
                    "allowed_syscalls": [
                        "nonexistent_syscall"
                    ]
                }
            }
        }

        result = compile_dfa(dfa, {"read": 0})

        self.assertIsNone(
            result["states"]["q0"]["bitmap_hex"]
        )


if __name__ == "__main__":
    unittest.main()
