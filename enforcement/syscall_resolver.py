import argparse
import copy
import json
from pathlib import Path

class MappingError(ValueError):
    pass

def load_json(path):
    """Load a JSON mapping file."""
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    if not isinstance(data, dict):
        raise MappingError(f"Expected a JSON object: {path}")

    return data

def to_api_key(candidate):
    """Convert the CFG's API format to mapping-2's format"""

    parts = candidate.split(".")

    if len(parts) != 2:
        return None

    module, method = parts

    if not module.isidentifier() or not method.isidentifier():
        return None

    return f"{method}@{module}"

def resolve_api(candidate, api_to_native, native_to_syscalls):
    """Resolve a single API candidate into its native bindings and associated Linux syscalls"""
    api_key = to_api_key(candidate)

    result = {
        "candidate": candidate,
        "mapping_key": api_key,
        "identity_status": "syntactic_unverified",
        "native_bindings": {},
        "missing_native_mappings": [],
        "syscalls": [],
        "mapping_status": "unresolved"
    }

    # Locate the API in mapping-2.json
    if api_key is None or api_key not in api_to_native:
        result["reason"] = "API absent or unsupported expression"
        return result

    bindings = api_to_native[api_key]

    if not isinstance(bindings, list):
        raise MappingError(
            f"Expected a list of bindings for {api_key}"
        )

    if not bindings:
        result["reason"] = "No native bindings recorded"
        return result

    syscalls = set()

    # Resolve every native binding using mapping-1.json.
    for binding in bindings:
        if not isinstance(binding, str) or binding.count("@") != 1:
            raise MappingError(f"Malformed binding: {binding!r}")

        method, module = binding.split("@")

        if not method or not module:
            raise MappingError(f"Malformed binding: {binding!r}")

        native_module = native_to_syscalls.get(module)

        if (
            not isinstance(native_module, dict)
           or method not in native_module
        ):
            result["missing_native_mappings"].append(binding)
            continue

        binding_syscalls = native_module[method]

        if (
            not isinstance(binding_syscalls, list)
            or not all(isinstance(s, str) for s in binding_syscalls)
        ):
            raise MappingError(
                f"Invalid syscall list for {binding}"
            )

        # Preserve which binding contributed each syscall
        result["native_bindings"][binding] = sorted(
            set(binding_syscalls)
        )

        syscalls.update(binding_syscalls)

    result["syscalls"] = sorted(syscalls)

    # Evaluate mapping completeness

    missing = result["missing_native_mappings"]
    found = result["native_bindings"]

    if missing and found:
        result["mapping_status"] = "partial"
    elif missing: 
        result["mapping_status"] = "unresolved"
    else: 
        result["mapping_status"] = "resolved"

    return result 

def annotate_dfa(dfa, api_to_native, native_to_syscalls):
    """
    Add syscall mapping information to every DFA state.

    Does not modify the original DFA object.
    """
    output = copy.deepcopy(dfa)

    states = output.get("states")

    if not isinstance(states, dict):
        raise MappingError("DFA must contain a states object")

    summary = {
        "resolved": 0,
        "partial": 0,
        "unresolved": 0,
        "no_candidate": 0
    }

    for state_id, state in states.items():

        if not isinstance(state, dict):
            raise MappingError(f"Invalid state: {state_id}")

        candidate = state.get("api_candidate")

        # No API candidate was extracted from this node.
        # This does NOT prove that no syscalls are required.
        if not isinstance(candidate, str) or not candidate.strip():
            state["mapping_status"] = "no_candidate"
            state["allowed_syscalls"] = None
            state["api_resolution"] = None

            summary["no_candidate"] += 1
            continue

        # Resolve the API candidate.
        resolution = resolve_api(
            candidate,
            api_to_native,
            native_to_syscalls
        )

        state["api_resolution"] = resolution
        state["mapping_status"] = resolution["mapping_status"]

        # Incomplete mappings cannot be used as complete allowlists.
        if resolution["mapping_status"] == "resolved":
            state["allowed_syscalls"] = resolution["syscalls"]
        else:
            state["allowed_syscalls"] = None

        summary[resolution["mapping_status"]] += 1

    metadata = output.setdefault("metadata", {})

    if not isinstance(metadata, dict):
        raise MappingError("DFA metadata must be an object")

    metadata["mapping_summary"] = summary
    metadata["syscall_policy_status"] = "mapping_evidence_only"
    metadata["enforcement_ready"] = False
    metadata["limitations"] = [
        "API identities have not been verified against imports",
        "Only one API candidate is currently extracted per CFG node",
        "Runtime and asynchronous syscalls are not fully modeled",
        "Syscall mappings have not been validated as complete policies"
    ]

    return output

def main():
    root = Path(__file__).resolve().parents[1]

    parser = argparse.ArgumentParser(
        description="Attach syscall mappings to DFA states"
    )

    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)

    parser.add_argument(
        "--mapping-1",
        type=Path,
        default=root / "api_to_syscalls/mapping-1.json"
    )

    parser.add_argument(
        "--mapping-2",
        type=Path,
        default=root / "api_to_syscalls/mapping-2.json"
    )

    args = parser.parse_args()

    try:
        dfa = load_json(args.input)
        native_to_syscalls = load_json(args.mapping_1)
        api_to_native = load_json(args.mapping_2)

        result = annotate_dfa(
            dfa,
            api_to_native,
            native_to_syscalls
        )

        args.output.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        with open(args.output, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2)

    except (OSError, ValueError, json.JSONDecodeError) as exc:
        parser.error(str(exc))

    print(f"Processed {len(result['states'])} states")
    print("Mapping summary:", result["metadata"]["mapping_summary"])
    print(f"Output written to: {args.output}")


if __name__ == "__main__":
    main()
