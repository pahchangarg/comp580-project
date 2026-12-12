"""Checks shared by the tool verifiers. Pure functions of their arguments."""

from .corpus import SEEDS, doc_ids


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


def doc_problem(*ids):
    known = doc_ids()
    for doc_id in ids:
        if doc_id not in known:
            return f"unknown document id {doc_id!r}; the corpus has {known[0]} to {known[-1]}"
    if len(ids) == 2 and ids[0] == ids[1]:
        return "compare two different documents"
    return None


def threshold_problem(threshold):
    if not 0.05 <= threshold <= 1:
        return "threshold must be between 0.05 and 1"
    return None
