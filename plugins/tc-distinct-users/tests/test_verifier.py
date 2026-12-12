from __future__ import annotations

from slimconfig import build_output

import verifier
from contract import DistinctOutput, LogInput, ReadInput, ReadOutput
from verifier import logins

SEED = 9


def task(days: list[dict]):
    given = build_output({"seed": SEED}, LogInput)
    made = build_output({"days": days}, DistinctOutput)
    return verifier.verify_task("count-distinct-users", given, made, None, "")


def exact() -> list[dict]:
    return [{"day": day, "distinct_users": n} for day, n in logins.distinct(SEED).items()]


def test_correct_counts_pass() -> None:
    assert task(exact())["valid"] is True


def test_a_wrong_count_fails_with_partial_score() -> None:
    days = exact()
    days[2]["distinct_users"] += 1
    verdict = task(days)
    assert verdict["valid"] is False and verdict["score"] == 0.8


def test_counting_malformed_rows_fails() -> None:
    loose = {
        day: len(
            {row.strip().lower() for shard in logins.SHARDS for row in logins.rows(SEED, shard, day) if row.strip()}
        )
        for day in logins.DAYS
    }
    assert loose != logins.distinct(SEED)
    assert task([{"day": day, "distinct_users": n} for day, n in loose.items()])["valid"] is False


def test_missing_duplicate_extra_or_unordered_days_fail() -> None:
    days = exact()
    assert task(days[:-1])["valid"] is False
    assert task([*days, days[0]])["valid"] is False
    assert task([*days, {"day": "2026-11-07", "distinct_users": 0}])["valid"] is False
    assert task(list(reversed(days)))["valid"] is False
    assert task([])["valid"] is False


def test_boundary_inputs() -> None:
    assert verifier.verify_input("list_shards", build_output({"seed": 0}, LogInput))["valid"] is True
    assert verifier.verify_input("list_shards", build_output({"seed": -1}, LogInput))["valid"] is False
    bad_day = build_output({"seed": 1, "shard": "east", "day": "2026-11-01"}, ReadInput)
    assert verifier.verify_input("read_shard", bad_day)["valid"] is False


def test_tool_output_is_checked() -> None:
    given = build_output({"seed": 1, "shard": "east", "day": logins.DAYS[0]}, ReadInput)
    rows = logins.rows(1, "east", logins.DAYS[0])
    good = build_output({"shard": "east", "day": logins.DAYS[0], "rows": rows}, ReadOutput)
    assert verifier.verify_output("read_shard", given, good, "")["valid"] is True
    bad = build_output({"shard": "east", "day": logins.DAYS[0], "rows": rows[1:]}, ReadOutput)
    assert verifier.verify_output("read_shard", given, bad, "")["valid"] is False
