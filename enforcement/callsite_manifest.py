"""
Create deterministic app-wide state and API-site IDs from policy.json files

Run:
  python3 callsite_manifest.py --policies output/stress_demo \
      --source examples/stress_demo.js \
      --output output/stress_demo/callsites.json

This creates candidate API-site identities. Current policies store enclosing CFG-node
locations, not exact CallExpression locations; runtime matching requires refinement.

"""

import argparse
import json 
import re 
from pathlib import Path 

def state_order(state_id):
    match = re.fullmatch(r"q(\d+)", state_id)
    return (0, int(match.group(1))) if match else (1, state_id)

def collect_manifest(policies_root: Path, source: str) -> dict: 
    policy_files = sorted(policies_root.rglob("policy.json"),
                          key=lambda path: path.relative_to(policies_root).as_posix())

    if not policy_files:
        raise ValueError(f"No policy.json files found under {policies_root}")

    manifest = {
        "schema_version": 1,
        "source": source,
        "scope": "discovered_policies_only",
        "matching_status": "provisional_enclosing_cfg_node_locations",
        "functions": [],
        "states": [],
        "callsites": [],
        "warnings": [],
    }
    next_state_id = 0 
    next_callsite_id = 0

    for function_id, policy_path in enumerate(policy_files):
        policy = json.loads(policy_path.read_text(encoding="utf-8"))
        function_name = policy.get("name", policy_path.parent.name)
        local_states = policy["states"]
        local_to_global = {}
        for local_id in sorted(local_states, key=state_order):
            local_to_global[local_id] = next_state_id 
            next_state_id += 1

        initial = policy["initial_state"]
        if initial not in local_to_global:
            raise ValueError(f"Invalid initial state {initial} in {policy_path}")
        manifest["functions"].append({
            "function_id": function_id,
            "function_name": function_name,
            "policy_path": policy_path.relative_to(policies_root).as_posix(),
            "initial_state_id": local_to_global[initial],
        })
        for local_id in sorted(local_states, key=state_order):
            state = local_states[local_id]
            global_id = local_to_global[local_id]
            apis = state.get("apis", [])
            manifest["states"].append({
                "state_id": global_id,
                "function_id": function_id,
                "local_state": local_id,
                "state_class": state.get("state_class"),
                "mapping_status": state.get("mapping_status"),
            })
            if len(apis) > 1:
                manifest["warnings"].append(
                    f"{function_name}/{local_id} contains {len(apis)} distinct API "
                    "candidates inside one CFG node; their precise call sites are unknown"
                )
            for api in sorted(set(apis)):
                manifest["callsites"].append({
                    "callsite_id": next_callsite_id,
                    "function_id": function_id,
                    "state_id": global_id,
                    "local_state": local_id,
                    "api_candidate": api,
                    "enclosing_cfg_node_location": state.get("location"),
                    "exact_call_expression_location": None,
                    "match_status": "needs_exact_call_expression_location_and_v8_validation",
                })
                next_callsite_id += 1

    manifest["counts"] = {
        "functions": len(manifest["functions"]),
        "states": len(manifest["states"]),
        "api_candidates": len(manifest["callsites"]),
    }
    manifest["warnings"].append(
        "Global scope, nested functions, aliases, and dynamic calls may be missing "
        "if they are not represented in the input policy files"
    )
    manifest["warnings"].append(
        "An API candidate is not proof of a V8 native callback event; "
        "this manifest is not yet a runtime lookup or enforcement artifact"
    )
    return manifest   


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--policies", type=Path, required=True,
                        help="Application output directory containing function/policy.json")
    parser.add_argument("--source", required=True,
                        help="Source path as displayed in the manifest")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = collect_manifest(args.policies.resolve(), args.source)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print("Generated:", args.output)
    print("Counts:", result["counts"])
    if result["warnings"]:
        print("Warnings:")
        for warning in result["warnings"]:
            print(" -", warning)


if __name__ == "__main__":
    main()
