from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from contract import (
    HittersInput,
    HittersOutput,
    ItemCount,
    PageInput,
    PageOutput,
    ReadTallyInput,
    StreamInput,
    StreamOutput,
    TallyInput,
    TallyOutput,
)
from verifier import stream
from verifier.checks import items_problem, page_problem, path_problem, seed_problem, threshold_problem


def _check(problem: str | None) -> None:
    if problem:
        raise ValueError(problem)


def _tally_file(workspace: Path, path: str) -> Path:
    _check(path_problem(path))
    return workspace / path


def stream_info(given: StreamInput, workspace: Path) -> StreamOutput:
    _check(seed_problem(given.seed))
    return StreamOutput(events=stream.EVENTS, pages=stream.PAGES, page_size=stream.PAGE_SIZE)


def count_page(given: PageInput, workspace: Path) -> PageOutput:
    _check(page_problem(given))
    counts = Counter(stream.page(given.seed, given.page))
    return PageOutput(page=given.page, counts=[ItemCount(item=i, count=n) for i, n in stream.ordered(counts)])


def record_tally(given: TallyInput, workspace: Path) -> TallyOutput:
    file = _tally_file(workspace, given.path)
    _check(items_problem(given.items))
    items = sorted(given.items, key=lambda entry: entry.item)
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(json.dumps({entry.item: entry.count for entry in items}), encoding="utf-8")
    return TallyOutput(path=given.path, items=items)


def read_tally(given: ReadTallyInput, workspace: Path) -> TallyOutput:
    file = _tally_file(workspace, given.path)
    if not file.is_file():
        raise FileNotFoundError(f"no tally saved at {given.path}")
    saved = json.loads(file.read_text(encoding="utf-8"))
    return TallyOutput(path=given.path, items=[ItemCount(item=i, count=n) for i, n in sorted(saved.items())])


def heavy_hitters(given: HittersInput, workspace: Path) -> HittersOutput:
    _check(threshold_problem(given))
    return HittersOutput(
        items=[ItemCount(item=i, count=n) for i, n in stream.heavy(given.seed, given.threshold_percent)]
    )
