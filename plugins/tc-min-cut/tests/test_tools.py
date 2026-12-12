from __future__ import annotations

from itertools import combinations
from pathlib import Path

import pytest

from contract import CutInput, GraphInput, NeighborsInput
from plugin.mincut import cut_weight, graph_summary, min_cut, neighbors
from verifier import graph


@pytest.mark.parametrize("seed", [0, 1, 7, 42, 999999])
def test_stoer_wagner_matches_brute_force(seed: int) -> None:
    edges = graph.build(seed)
    best = min(
        graph.cut(edges, side)[0] for size in range(1, graph.NODES) for side in combinations(range(graph.NODES), size)
    )
    weight, side = graph.minimum_cut(edges)
    assert weight == best
    assert graph.cut(edges, side)[0] == best


def test_tools_agree_with_the_graph(tmp_path: Path) -> None:
    summary = graph_summary(GraphInput(seed=3), tmp_path)
    assert summary.nodes == list(range(12))
    total = sum(neighbors(NeighborsInput(seed=3, node=n), tmp_path).degree_weight for n in summary.nodes)
    assert total == 2 * summary.total_weight
    best = min_cut(GraphInput(seed=3), tmp_path)
    assert cut_weight(CutInput(seed=3, side=best.side), tmp_path).weight == best.weight


def test_tools_refuse_bad_input(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="seed"):
        graph_summary(GraphInput(seed=-1), tmp_path)
    with pytest.raises(ValueError, match="node"):
        neighbors(NeighborsInput(seed=1, node=12), tmp_path)
    with pytest.raises(ValueError, match="every node"):
        cut_weight(CutInput(seed=1, side=list(range(12))), tmp_path)
