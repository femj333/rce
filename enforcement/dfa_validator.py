
"""Validate CFG-derived DFA structure and syscall mapping evidence.

Usage:
    python -m enforcement.dfa_validator --input processFile.policy.json
"""

from __future__ import annotations

import argparse
import json
from collections import defaultdict, deque
from pathlib import Path
from typing import Any


def validate_dfa(dfa: dict[str, Any]) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    info: list[str] = []

    if not isinstance(dfa, dict):
        return {
            "valid": False,
            "enforcement_ready": False,
            "errors": ["Root must be a JSON object"],
            "warnings": [],
            "info": [],
            "stats": {}
        }

    states = dfa.get("states")
    transitions = dfa.get("transitions")
    start = dfa.get("initial_state")

    if not isinstance(states, dict) or not states:
        errors.append("'states' must be a nonempty object")

    if not isinstance(transitions, list):
        errors.append("'transitions' must be an array")

    if not isinstance(start, str):
        errors.append("'initial_state' must be a string")

    if errors:
        return {
            "valid": False,
            "enforcement_ready": False,
            "errors": errors,
            "warnings": warnings,
            "info": info,
            "stats": {}
        }

    # Validate that the starting state exists.
    if start not in states:
        errors.append(
            f"Initial state {start!r} does not exist"
        )

    # Validate transitions and determinism.
    adjacency: dict[str, set[str]] = defaultdict(set)
    used_events: dict[tuple[str, str], str] = {}

    for i, edge in enumerate(transitions):
        if not isinstance(edge, dict):
            errors.append(
                f"transitions[{i}] must be an object"
            )
            continue

        src = edge.get("from")
        dst = edge.get("to")
        event = edge.get("event")

        if not isinstance(src, str) or src not in states:
            errors.append(
                f"transitions[{i}] has invalid source {src!r}"
            )

        if not isinstance(dst, str) or dst not in states:
            errors.append(
                f"transitions[{i}] has invalid target {dst!r}"
            )

        if not isinstance(event, str) or not event:
            errors.append(
                f"transitions[{i}] needs a nonempty string event"
            )

        if not all(
            isinstance(x, str) for x in (src, dst, event)
        ):
            continue

        if src not in states or dst not in states or not event:
            continue

        key = (src, event)

        if key in used_events:
            if used_events[key] != dst:
                errors.append(
                    f"Nondeterministic transition: "
                    f"{src!r} / {event!r} goes to both "
                    f"{used_events[key]!r} and {dst!r}"
                )
            else:
                warnings.append(
                    f"Duplicate transition for "
                    f"{src!r} / {event!r} -> {dst!r}"
                )
        else:
            used_events[key] = dst

        adjacency[src].add(dst)

    # Determine reachability using breadth-first search.
    reachable: set[str] = set()

    if start in states:
        pending = deque([start])
        reachable.add(start)

        while pending:
            current = pending.popleft()

            for dest in adjacency[current]:
                if dest not in reachable:
                    reachable.add(dest)
                    pending.append(dest)

    unreachable = sorted(set(states) - reachable)

    if unreachable:
        warnings.append(
            "Unreachable states from initial state: "
            + ", ".join(unreachable)
        )

    # Validate state syscall mappings.
    mapping_counts: dict[str, int] = defaultdict(int)
    unknown_extraction = []
    no_candidate_states = []
    incomplete = []

    for state_id, state in states.items():
        if not isinstance(state, dict):
            errors.append(
                f"State {state_id!r} must be an object"
            )
            continue

        status = state.get(
            "mapping_status", "not_resolved"
        )
        mapping_counts[str(status)] += 1

        apis = state.get("apis")

        # Support the older adapter's single-API schema.
        if apis is None:
            legacy = state.get("api_candidate")
            apis = (
                [legacy]
                if isinstance(legacy, str) and legacy
                else []
            )
            warnings.append(
                f"State {state_id}: legacy single-api schema"
            )

        elif (
            not isinstance(apis, list)
            or not all(isinstance(a, str) for a in apis)
        ):
            errors.append(
                f"State {state_id}: "
                "'apis' must be a list of strings"
            )
            apis = []

        if not apis:
            no_candidate_states.append(state_id)

        if state.get("api_extraction_status") != "ast_scanned":
            unknown_extraction.append(state_id)

        mapped = state.get("mapped_syscalls", [])

        if (
            not isinstance(mapped, list)
            or not all(isinstance(s, str) for s in mapped)
        ):
            errors.append(
                f"State {state_id}: "
                "mapped_syscalls must be a list of strings"
            )

        allowed = state.get("allowed_syscalls")

        if allowed is not None and (
            not isinstance(allowed, list)
            or not all(isinstance(s, str) for s in allowed)
        ):
            errors.append(
                f"State {state_id}: "
                "allowed_syscalls must be null or "
                "a list of strings"
            )

        if status != "resolved" or allowed is None:
            incomplete.append(state_id)

        # Never accept a complete-looking allowlist
        # for a state with incomplete mappings.
        if status != "resolved" and allowed is not None:
            errors.append(
                f"State {state_id}: non-resolved state "
                "has a non-null allowed_syscalls list"
            )

        if state.get("terminal") and adjacency.get(state_id):
            warnings.append(
                f"Terminal state {state_id} "
                "has outgoing transitions"
            )

    if incomplete:
        warnings.append(
            f"Incomplete or absent syscall mapping in "
            f"{len(incomplete)} state(s): "
            + ", ".join(sorted(incomplete))
        )

    if unknown_extraction:
        warnings.append(
            f"AST extraction not confirmed in "
            f"{len(unknown_extraction)} state(s); "
            "calls may be omitted"
        )

    if no_candidate_states:
        info.append(
            f"No API candidate found in "
            f"{len(no_candidate_states)} state(s); "
            "this does not imply zero syscalls"
        )

    if not any(
        isinstance(s, dict) and s.get("terminal")
        for s in states.values()
    ):
        info.append(
            "No terminal states identified "
            "(may be intentional)"
        )

    # These limitations cannot be eliminated by
    # validating the static JSON alone.
    warnings.append(
        "Opaque CFG edge IDs are not yet verified "
        "observable runtime events"
    )

    warnings.append(
        "Syntactic API names and mapping coverage "
        "are not independently verified"
    )

    return {
        "valid": not errors,
        "enforcement_ready": False,
        "errors": errors,
        "warnings": warnings,
        "info": info,
        "stats": {
            "state_count": len(states),
            "transition_count": len(transitions),
            "reachable_state_count": len(reachable),
            "unreachable_states": unreachable,
            "mapping_status_counts": dict(
                sorted(mapping_counts.items())
            ),
            "states_without_candidates": sorted(
                no_candidate_states
            )
        }
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Validate a CFG-derived DFA"
    )

    parser.add_argument(
        "--input",
        required=True,
        type=Path
    )

    parser.add_argument(
        "--report",
        type=Path,
        help="Optional JSON report output"
    )

    args = parser.parse_args()

    try:
        dfa = json.loads(
            args.input.read_text(encoding="utf-8")
        )
    except (OSError, json.JSONDecodeError) as exc:
        parser.error(str(exc))

    report = validate_dfa(dfa)

    if args.report:
        args.report.parent.mkdir(
            parents=True,
            exist_ok=True
        )
        args.report.write_text(
            json.dumps(report, indent=2) + "\n",
            encoding="utf-8"
        )

    print(json.dumps(report, indent=2))

    # Exit code 0: structurally valid.
    # Exit code 1: structural validation failed.
    raise SystemExit(0 if report["valid"] else 1)


if __name__ == "__main__":
    main()
