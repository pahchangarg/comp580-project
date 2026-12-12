from __future__ import annotations

from pathlib import Path

import pytest

from contract import LogInput, ReadInput
from plugin.log import distinct_per_day, list_shards, read_shard
from verifier import logins


def test_the_log_has_what_the_task_tests() -> None:
    rows = [row for day in logins.DAYS for shard in logins.SHARDS for row in logins.rows(4, shard, day)]
    assert any(not logins.VALID.fullmatch(row) for row in rows)
    assert len(rows) > len(set(rows))


def test_tools_agree_with_the_log(tmp_path: Path) -> None:
    listed = list_shards(LogInput(seed=4), tmp_path)
    users = {
        day: {
            row
            for shard in listed.shards
            for row in read_shard(ReadInput(seed=4, shard=shard, day=day), tmp_path).rows
            if logins.VALID.fullmatch(row)
        }
        for day in listed.days
    }
    counted = {entry.day: entry.distinct_users for entry in distinct_per_day(LogInput(seed=4), tmp_path).days}
    assert counted == {day: len(found) for day, found in users.items()}


def test_tools_refuse_bad_input(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="shard"):
        read_shard(ReadInput(seed=1, shard="north", day=logins.DAYS[0]), tmp_path)
    with pytest.raises(ValueError, match="day"):
        read_shard(ReadInput(seed=1, shard="east", day="2026-11-07"), tmp_path)
    with pytest.raises(ValueError, match="seed"):
        list_shards(LogInput(seed=1_000_000), tmp_path)
