""" Normalizes CFG JSON emitted by cfg.js into DFA-ready states

Usage:
    python -m enforcement.cfg_adapter --input <input>.json --output <output>.dfa.json
    python -m enforcement.cfg_adapter --input cfg.json --output global.dfa.json

"""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict, deque
from pathlib import Path
import struct
from typing import Any

class CFGFormatError(ValueError):
   """Raised when CFG input is structurally invalid or ambiguous"""

# Produces a syntactic callee name
def _stringify_callee(callee: Any) -> str | None:
    if callee is None or callee == "None":
        return None
    if isinstance(callee, str):
        return callee
    if not isinstance(callee, dict):
        return None
    kind = callee.get("type")
    if kind == "Identifier":
        return callee.get("name")
    if kind == "ThisExpression":
        return "this"
    if kind == "Super":
        return "super"
    if kind == "MemberExpression":
        obj = _stringify_callee(callee.get("object"))
        prop = _stringify_callee(callee.get("property"))
        if obj and prop:
            return f"{obj}[{prop}]" if callee.get("computed") else f"{obj}.{prop}"
    return None

def extract_api_candidates(ast_node):
    """
    Extract syntactic call targets from one CFG node's AST.
    
    Nested function bodies are intentionally not traversed:
    creating a callback does not mean executing its body.
    """
    candidates = []
    seen = set()

    function_types = {
        "FunctionDeclaration",
        "FunctionExpression",
        "ArrowFunctionExpression"
    }

    def visit(node):
        if isinstance(node, list):
            for item in node:
                visit(item)
            return

        if not isinstance(node, dict):
            return

        node_type = node.get("type")

        # Don't attribute a nested function's calls to this state.
        if node_type in function_types:
            return

        if node_type == "CallExpression":
            callee = _stringify_callee(node.get("callee"))

            if callee and callee not in seen:
                candidates.append(callee)
                seen.add(callee)

        # Continue into children, including nested call arguments.
        # The callee itself is excluded to avoid traversing
        # a function expression that is being immediately invoked.
        for key, value in node.items():
            if key in {"loc", "range", "start", "end"}:
                continue

            visit(value)

    visit(ast_node)

    return candidates

def get_node_apis(node):
    """Get API candidates from a CFG node but don't grab entry/exit nodes since they don't directly represent source-code statements"""

    node_type = node.get("type")

    structural_types = {
        "entry",
        "exit",
        "exceptional-exit",
        "exception"
    }

    # Skip API extraction for structural CFG nodes.
    if node_type in structural_types:
        return [], "structural"

    ast_node = node.get("astNode")

    if isinstance(ast_node, dict):
        return extract_api_candidates(ast_node), "ast_scanned"

    candidate = _get_api_candidate(node)

    if candidate: 
        return [candidate], "legacy_partial"

    return [], "legacy_partial"

def _get_api_candidate(node: dict[str, Any]) -> str | None:
    callee = _stringify_callee(node.get("callee"))
    obj = node.get("obj")
    if isinstance(obj, str) and obj and callee and "." not in callee and "[" not in callee:
        return f"{obj}.{callee}"
    return callee

def adapt_cfg(graph: dict[str, Any], source_name: str | None = None) -> dict[str, Any]:
    # converts cfg.js output to a transition system

    if not isinstance(graph, dict):
        raise CFGFormatError("CFG root must be a JSON object")
    nodes = graph.get("nodes")
    edges = graph.get("edges")
    if not isinstance(nodes, list) or not isinstance(edges, list):
        raise CFGFormatError("CFG must contain 'nodes' and 'edges' arrays")
    if not nodes:
        raise CFGFormatError("CFG cannot contain zero nodes")

    by_id: dict[int, dict[str, Any]] = {}
    for i, node in enumerate(nodes):
        if not isinstance(node, dict) or type(node.get("id")) is not int:
            raise CFGFormatError(f"nodes[{i}] must have an integer id")
        nid = node["id"]
        if nid in by_id:
            raise CFGFormatError(f"Duplicate node id {nid}")
        by_id[nid] = node

    entries = [nid for nid, node in by_id.items() if node.get("type") == "entry"]
    if len(entries) != 1:
        raise CFGFormatError(f"Expected exactly one entry node, found {len(entries)}")
    initial = entries[0]

    states = {}
    
    for nid, node in sorted(by_id.items()):
        node_type = node.get("type")

        if node_type is not None and not isinstance(node_type, str):
            raise CFGFormatError(
                f"Node {nid}: 'type' must be a string or null"
            )

        # Extract every API candidate visible in this CFG node.
        apis, extraction_status = get_node_apis(node)

        states[f"q{nid}"] = {
            "cfg_node_id": nid,
            "node_type": node_type,
            "location": node.get("loc", node.get("location")),

            # Preserve original information.
            "callee": node.get("callee"),
            "object": node.get("obj"),
            "parameters": node.get("params"),

            # New multi-API representation.
            "apis": apis,
            "api_extraction_status": extraction_status,

            # To be populated by syscall_resolver.py.
            "api_resolutions": {},
            "mapped_syscalls": [],
            "allowed_syscalls": None,
            "mapping_status": "not_resolved",

            "terminal": node_type in {
                "exit", "exceptional-exit", "exception"
            }
        }

    transitions = []
    edge_counts: Counter[tuple[int, int]] = Counter()
    adjacency: dict[int, set[int]] = defaultdict(set)
    for i, edge in enumerate(edges):
        if not isinstance(edge, dict):
            raise CFGFormatError(f"edges[{i}] must be an object")
        src, dst = edge.get("source"), edge.get("target")
        if type(src) is not int or type(dst) is not int:
            raise CFGFormatError(f"edges[{i}]: source and target must be integer node IDs")
        if src not in by_id or dst not in by_id:
            raise CFGFormatError(f"edges[{i}] references unknown node ({src} -> {dst})")
        raw_type = edge.get("type")
        if raw_type is not None and not isinstance(raw_type, str):
            raise CFGFormatError(f"edges[{i}].type must be a string or null")
        duplicate_index = edge_counts[(src, dst)]
        edge_counts[(src, dst)] += 1
        transitions.append({
            "from": f"q{src}",
            "event": f"edge:{src}:{dst}:{duplicate_index}",
            "to": f"q{dst}",
            "cfg_edge_type": raw_type,
            "cfg_edge_index": i,
        })
        adjacency[src].add(dst)

    visited = {initial}
    pending = deque([initial])
    while pending:
        for successor in adjacency[pending.popleft()]:
            if successor not in visited:
                visited.add(successor)
                pending.append(successor)

    return {
        "schema_version": 1,
        "name": graph.get("function") or source_name or "global",
        "initial_state": f"q{initial}",
        "states": states,
        "transitions": transitions,
        "metadata": {
            "source_format": "source_to_apis/cfg.js",
            "state_granularity": "CFG node (not necessarily basic block)",
            "transition_semantics": "opaque CFG edge IDs; runtime instrumentation pending",
            "automaton_status": "partial dfa",
            "unreachable_states": [f"q{nid}" for nid in sorted(by_id) if nid not in visited],
            "syscall_policy_status": "not_computed",
        },
    }

def main() -> None:
    parser = argparse.ArgumentParser(description="Adapt cfg.js JSON into a DFA-ready state graph")
    parser.add_argument("--input", required=True, type=Path, help="Input cfg.js JSON file")
    parser.add_argument("--output", required=True, type=Path, help="Output normalized JSON file")
    args = parser.parse_args()
    try:
        with args.input.open(encoding="utf-8") as fp:
            graph = json.load(fp)
        output = adapt_cfg(graph, source_name="global" if args.input.name == "cfg.json" else args.input.stem)
    except (OSError, json.JSONDecodeError, CFGFormatError) as exc:
        parser.error(str(exc))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(output, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {len(output['states'])} states and {len(output['transitions'])} transitions to {args.output}")

if __name__ == "__main__":
    main()
