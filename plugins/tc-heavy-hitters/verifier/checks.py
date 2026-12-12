"""Checks shared by the tool verifiers. Pure functions of their arguments and the files on disk."""

from pathlib import Path

from .stream import PAGES, SEEDS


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


def page_problem(value):
    if value.page not in range(PAGES):
        return f"page must be between 0 and {PAGES - 1}"
    return seed_problem(value.seed)


def threshold_problem(value):
    if not 1 <= value.threshold_percent <= 50:
        return "threshold_percent must be between 1 and 50"
    return seed_problem(value.seed)


def path_problem(path):
    parts = Path(path).parts
    if Path(path).is_absolute() or ".." in parts or not parts or not path.endswith(".json"):
        return "path must be a .json file inside the plugin workspace"
    return None


def items_problem(items):
    names = [entry.item for entry in items]
    if len(set(names)) != len(names):
        return "an item is listed twice"
    if any(entry.count < 0 for entry in items):
        return "a count is negative"
    return None
