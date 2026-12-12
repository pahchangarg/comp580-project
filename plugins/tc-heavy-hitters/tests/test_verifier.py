from __future__ import annotations

from pathlib import Path

from slimconfig import build_output, plain_output

import verifier
from contract import HittersInput, HittersOutput, ItemCount, TallyInput, TallyOutput
from plugin.hitters import record_tally
from verifier import stream

SEED, THRESHOLD = 6, 5


def task(items: list[tuple[str, int]], threshold: int = THRESHOLD):
    given = build_output({"seed": SEED, "threshold_percent": threshold}, HittersInput)
    made = build_output({"items": [{"item": i, "count": n} for i, n in items]}, HittersOutput)
    return verifier.verify_task("find-heavy-hitters", given, made, None, "")


def test_exact_answer_passes() -> None:
    assert task(stream.heavy(SEED, THRESHOLD))["valid"] is True


def test_missing_extra_or_miscounted_items_fail() -> None:
    exact = stream.heavy(SEED, THRESHOLD)
    assert task(exact[:-1])["valid"] is False
    light = next(i for i, n in stream.ordered(stream.totals(SEED)) if i not in dict(exact))
    assert task([*exact, (light, 1)])["valid"] is False
    assert task([(exact[0][0], exact[0][1] + 1), *exact[1:]])["valid"] is False
    assert task(list(reversed(exact)))["valid"] is False


def test_an_item_at_exactly_the_threshold_is_not_heavy() -> None:
    # Find a seed and threshold where some item sits exactly on the line, then check it is excluded.
    for seed in range(200):
        for item, n in stream.totals(seed).items():
            if (n * 100) % stream.EVENTS == 0 and 1 <= n * 100 // stream.EVENTS <= 50:
                threshold = n * 100 // stream.EVENTS
                assert item not in dict(stream.heavy(seed, threshold))
                return
    raise AssertionError("no boundary case in the first 200 seeds")


def test_malformed_output_fails() -> None:
    exact = stream.heavy(SEED, THRESHOLD)
    assert task([exact[0], exact[0]])["valid"] is False
    assert task([(exact[0][0], -1)])["valid"] is False
    assert task([])["valid"] is False
    assert task(exact, threshold=0)["valid"] is False


def test_tally_output_is_checked_against_the_file(tmp_path: Path) -> None:
    given = build_output({"path": "tally.json", "items": [{"item": "fig", "count": 3}]}, TallyInput)
    made = build_output(plain_output(record_tally(given, tmp_path)), TallyOutput)
    assert verifier.verify_output("record_tally", given, made, str(tmp_path))["valid"] is True
    made.items = [ItemCount(item="fig", count=4)]
    assert verifier.verify_output("record_tally", given, made, str(tmp_path))["valid"] is False
