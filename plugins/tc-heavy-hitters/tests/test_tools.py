from __future__ import annotations

from collections import Counter
from pathlib import Path

import pytest

from contract import HittersInput, ItemCount, PageInput, ReadTallyInput, StreamInput, TallyInput
from plugin.hitters import count_page, heavy_hitters, read_tally, record_tally, stream_info
from verifier import stream


def test_page_counts_sum_to_the_heavy_hitters(tmp_path: Path) -> None:
    info = stream_info(StreamInput(seed=2), tmp_path)
    totals = Counter()
    for number in range(info.pages):
        totals.update(
            {entry.item: entry.count for entry in count_page(PageInput(seed=2, page=number), tmp_path).counts}
        )
    assert sum(totals.values()) == info.events
    heavy = heavy_hitters(HittersInput(seed=2, threshold_percent=5), tmp_path).items
    assert [(e.item, e.count) for e in heavy] == stream.ordered({i: n for i, n in totals.items() if n * 100 > 5 * 1200})
    assert heavy  # the Zipf-like weights make some items heavy at 5%


def test_tally_round_trips_and_replaces(tmp_path: Path) -> None:
    record_tally(TallyInput(path="t/tally.json", items=[ItemCount(item="fig", count=3)]), tmp_path)
    record_tally(TallyInput(path="t/tally.json", items=[ItemCount(item="kiwi", count=4)]), tmp_path)
    assert read_tally(ReadTallyInput(path="t/tally.json"), tmp_path).items == [ItemCount(item="kiwi", count=4)]


def test_tools_refuse_bad_input(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="page"):
        count_page(PageInput(seed=1, page=stream.PAGES), tmp_path)
    with pytest.raises(ValueError, match="workspace"):
        record_tally(TallyInput(path="../tally.json", items=[]), tmp_path)
    with pytest.raises(FileNotFoundError):
        read_tally(ReadTallyInput(path="none.json"), tmp_path)
    with pytest.raises(ValueError, match="threshold"):
        heavy_hitters(HittersInput(seed=1, threshold_percent=0), tmp_path)
