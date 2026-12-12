"""Checks shared by the tool verifiers. Pure functions of their arguments."""

from .graph import NODES, SEEDS


def result(valid, message, *, score=None, **details):
    return {
        "valid": valid,
        "score": float(valid) if score is None else score,
        "message": message,
        "details": details,
    }


def seed_problem(seed):
    if seed not in SEEDS:
        return f"seed must be between {SEEDS.start} and {SEEDS.stop - 1}"
    return None


def side_problem(side):
    if not side:
        return "the side is empty"
    if len(set(side)) != len(side):
        return "a node is in the side twice"
    if any(node not in range(NODES) for node in side):
        return f"a node id is not between 0 and {NODES - 1}"
    if len(side) == NODES:
        return "the side holds every node, so nothing is cut"
    return None
