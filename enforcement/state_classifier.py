"""
Classifies CFG-Derived DFA States
"""

from multiprocessing import Value


STRUCTURAL_TYPES = frozenset({
    "entry",
    "exit",
    "exception",
    "exceptional-exit"
})

def classify_state(state: dict) -> dict:
    """
    Classify one state using CFG node info, API extraction status, and mapping status

    Returns classification metadata without modifying the original state
    """

    node_type = state.get("node_type")
    extraction = state.get("api_extraction_status")
    mapping = state.get("mapping_status")
    apis = state.get("apis", [])

    if not isinstance(apis, list):
        raise ValueError("State 'apis' must be a list")

    if not all(isinstance(api, str) for api in apis):
        raise ValueError("APIs must be strings")

    # Structural CFG markers

    if node_type in STRUCTURAL_TYPES:
        if apis: 
            raise ValueError(
                "Structural state unexpectedly contains APIs"
            )

        return {
            "state_class": "structural",
            "classification_confidence": "structural",
            "requires_baseline": True
        }

    # Nodes with insufficient extraction info
    if extraction != "ast_scanned":
        return {
            "state_class": "unclassified",
            "classification_confidence": "insufficient_evidence",
            "requires_baseline": True
        }

    # No syntactically detected API calls
    if not apis:
        return {
            "state_class": "control_flow_only",
            "classification_confidence": "syntactic",
            "requires_baseline": True
        }

    # All recognized API candidates mapped
    if mapping == "resolved":
        return {
            "state_class": "api_bearing",
            "classification_confidence": "mapping_resolved",
            "requires_baseline": True
        }

    # Calls exist, but mapping is incomplete 
    return {
        "state_class": "unresolved",
        "classification_confidence": "incomplete_mapping",
        "requires_baseline": True
    }