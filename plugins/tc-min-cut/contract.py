"""Each tool's and task's typed input and output (see nanoagent.plugin.v0001.contract): declarations only."""

from dataclasses import dataclass
from enum import Enum
from typing import Annotated

from slimconfig import Output


class Tool(Enum):
    GRAPH_SUMMARY = "graph_summary"
    NEIGHBORS = "neighbors"
    CUT_WEIGHT = "cut_weight"
    MIN_CUT = "min_cut"


class Task(Enum):
    FIND_MIN_CUT = "find-min-cut"


SEED = "The graph's number, as the task gives it, 0 to 999999"
SIDE = "One side of the cut: node ids, each once, not empty and not every node"


@dataclass
class Neighbor(Output):
    node: Annotated[int, "The neighboring node's id"]
    weight: Annotated[int, "The weight of the edge to it"]


@dataclass
class GraphInput(Output):
    seed: Annotated[int, SEED]


@dataclass
class SummaryOutput(Output):
    nodes: Annotated[list[int], "Every node id, ascending"]
    edges: Annotated[int, "How many undirected edges the graph has"]
    total_weight: Annotated[int, "The sum of every edge's weight"]


@dataclass
class NeighborsInput(Output):
    seed: Annotated[int, SEED]
    node: Annotated[int, "The node whose edges to list"]


@dataclass
class NeighborsOutput(Output):
    node: Annotated[int, "The node, as given"]
    neighbors: Annotated[list[Neighbor], "Each node it shares an edge with, and that edge's weight, by node id"]
    degree_weight: Annotated[int, "The sum of its edges' weights"]


@dataclass
class CutInput(Output):
    seed: Annotated[int, SEED]
    side: Annotated[list[int], SIDE]


@dataclass
class CutOutput(Output):
    side: Annotated[list[int], "The side, ascending"]
    weight: Annotated[int, "The total weight of the edges with exactly one end in the side"]
    crossing_edges: Annotated[int, "How many edges cross the cut"]


@dataclass
class MinCutOutput(Output):
    side: Annotated[list[int], "One side of a minimum cut, ascending"]
    weight: Annotated[int, "The cut's weight, the smallest any cut of the graph has"]


TOOLS = {
    Tool.GRAPH_SUMMARY: (GraphInput, SummaryOutput),
    Tool.NEIGHBORS: (NeighborsInput, NeighborsOutput),
    Tool.CUT_WEIGHT: (CutInput, CutOutput),
    Tool.MIN_CUT: (GraphInput, MinCutOutput),
}
TASKS = {Task.FIND_MIN_CUT: (GraphInput, MinCutOutput)}
