"""Checks shared by the tool verifiers. Pure functions of their arguments."""

from .logins import DAYS, SEEDS, SHARDS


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


def read_problem(value):
    if value.shard not in SHARDS:
        return f"shard must be one of {', '.join(SHARDS)}"
    if value.day not in DAYS:
        return f"day must be one of {', '.join(DAYS)}"
    return seed_problem(value.seed)
