"""Checks shared by the tool verifiers. Pure functions of their arguments and the files on disk."""

from pathlib import Path

from .bloom import MAX_BITS, MAX_HASHES, SEEDS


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


def fpr_problem(rate):
    if not 0.0001 <= rate <= 0.5:
        return "target_fpr must be between 0.0001 and 0.5"
    return None


def shape_problem(bits, hashes):
    if not 8 <= bits <= MAX_BITS:
        return f"bits must be between 8 and {MAX_BITS}"
    if not 1 <= hashes <= MAX_HASHES:
        return f"hashes must be between 1 and {MAX_HASHES}"
    return None


def path_problem(path):
    parts = Path(path).parts
    if Path(path).is_absolute() or ".." in parts or not parts or not path.endswith(".json"):
        return "path must be a .json file inside the plugin workspace"
    return None
