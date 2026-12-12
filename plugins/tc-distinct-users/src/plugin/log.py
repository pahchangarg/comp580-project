from __future__ import annotations

from pathlib import Path

from contract import DayCount, DistinctOutput, LogInput, ReadInput, ReadOutput, ShardsOutput
from verifier import logins
from verifier.checks import read_problem, seed_problem


def list_shards(given: LogInput, workspace: Path) -> ShardsOutput:
    problem = seed_problem(given.seed)
    if problem:
        raise ValueError(problem)
    return ShardsOutput(shards=list(logins.SHARDS), days=list(logins.DAYS))


def read_shard(given: ReadInput, workspace: Path) -> ReadOutput:
    problem = read_problem(given)
    if problem:
        raise ValueError(problem)
    return ReadOutput(shard=given.shard, day=given.day, rows=logins.rows(given.seed, given.shard, given.day))


def distinct_per_day(given: LogInput, workspace: Path) -> DistinctOutput:
    problem = seed_problem(given.seed)
    if problem:
        raise ValueError(problem)
    return DistinctOutput(days=[DayCount(day=day, distinct_users=n) for day, n in logins.distinct(given.seed).items()])
