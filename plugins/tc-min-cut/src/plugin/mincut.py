from __future__ import annotations

from pathlib import Path

from contract import (
    CutInput,
    CutOutput,
    GraphInput,
    MinCutOutput,
    Neighbor,
    NeighborsInput,
    NeighborsOutput,
    SummaryOutput,
)
from verifier import graph
from verifier.checks import seed_problem, side_problem


def _edges(seed: int) -> dict[tuple[int, int], int]:
    problem = seed_problem(seed)
    if problem:
        raise ValueError(problem)
    return graph.build(seed)


def graph_summary(given: GraphInput, workspace: Path) -> SummaryOutput:
    edges = _edges(given.seed)
    return SummaryOutput(nodes=list(range(graph.NODES)), edges=len(edges), total_weight=sum(edges.values()))


def neighbors(given: NeighborsInput, workspace: Path) -> NeighborsOutput:
    edges = _edges(given.seed)
    if given.node not in range(graph.NODES):
        raise ValueError(f"node must be between 0 and {graph.NODES - 1}")
    found = graph.neighbors(edges, given.node)
    return NeighborsOutput(
        node=given.node,
        neighbors=[Neighbor(node=node, weight=weight) for node, weight in found.items()],
        degree_weight=sum(found.values()),
    )


def cut_weight(given: CutInput, workspace: Path) -> CutOutput:
    edges = _edges(given.seed)
    problem = side_problem(given.side)
    if problem:
        raise ValueError(problem)
    weight, crossing = graph.cut(edges, given.side)
    return CutOutput(side=sorted(given.side), weight=weight, crossing_edges=crossing)


def min_cut(given: GraphInput, workspace: Path) -> MinCutOutput:
    weight, side = graph.minimum_cut(_edges(given.seed))
    return MinCutOutput(side=side, weight=weight)
