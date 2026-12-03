
import argparse
import json
from pathlib import Path


def inspect_policy(path):
    with open(path, encoding="utf-8") as f:
        dfa = json.load(f)

    print(f"\nAutomaton: {dfa['name']}")
    print(f"Initial state: {dfa['initial_state']}")
    print(f"States: {len(dfa['states'])}")
    print(f"Transitions: {len(dfa['transitions'])}")

    print("\nSTATE SYSCALL MAPPINGS")
    print("=" * 65)

    for state_id, state in dfa["states"].items():
        print(f"\nState: {state_id}")
        print(f"  CFG node: {state.get('cfg_node_id')}")
        print(f"  Type: {state.get('node_type')}")
        print(f"  APIs: {state.get('apis', [])}")

        status = state.get("mapping_status")
        print(f"  Mapping status: {status}")

        syscalls = state.get("mapped_syscalls", [])
        print(f"  Mapped syscall count: {len(syscalls)}")

        if syscalls:
            print(f"  Syscalls: {', '.join(syscalls)}")

        if status != "resolved":
            print("  WARNING: No complete allowlist established")

    print("\nTRANSITIONS")
    print("=" * 65)

    for transition in dfa["transitions"]:
        src = transition["from"]
        dst = transition["to"]
        event = transition["event"]
        edge_type = transition.get("cfg_edge_type")

        print(f"{src} --[{event} / {edge_type}]--> {dst}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("policy", type=Path)
    args = parser.parse_args()

    inspect_policy(args.policy)
