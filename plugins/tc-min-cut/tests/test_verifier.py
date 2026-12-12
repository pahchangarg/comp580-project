from __future__ import annotations

from pathlib import Path

from slimconfig import build_output, plain_output

import verifier
from contract import CutInput, CutOutput, GraphInput, MinCutOutput, NeighborsInput, NeighborsOutput
from plugin.mincut import cut_weight, min_cut, neighbors
from verifier import graph

SEED = {"seed": 11}


def task(output: dict, reference: dict | None = None):
    given = build_output(SEED, GraphInput)
    made = build_output(output, MinCutOutput)
    ref = build_output(reference, MinCutOutput) if reference else None
    return verifier.verify_task("find-min-cut", given, made, ref, "")


def best() -> dict:
    return plain_output(min_cut(GraphInput(**SEED), Path(".")))


def test_correct_cut_passes_including_its_complement() -> None:
    answer = best()
    assert task(answer, answer)["valid"] is True
    other = sorted(set(range(graph.NODES)) - set(answer["side"]))
    assert task({"side": other, "weight": answer["weight"]}, answer)["valid"] is True


def test_suboptimal_cut_fails() -> None:
    edges = graph.build(SEED["seed"])
    answer = best()
    worse = next([node] for node in range(graph.NODES) if graph.cut(edges, [node])[0] > answer["weight"])
    weight = graph.cut(edges, worse)[0]
    verdict = task({"side": worse, "weight": weight}, answer)
    assert verdict["valid"] is False and "minimum" in verdict["message"]


def test_wrong_weight_fails() -> None:
    answer = best()
    assert task({**answer, "weight": answer["weight"] - 1}, answer)["valid"] is False


def test_missing_and_malformed_sides_fail() -> None:
    answer = best()
    assert task({"side": [], "weight": 0}, answer)["valid"] is False
    assert task({"side": list(range(graph.NODES)), "weight": 0}, answer)["valid"] is False
    assert task({"side": [answer["side"][0]] * 2, "weight": answer["weight"]}, answer)["valid"] is False
    assert task({"side": [12], "weight": answer["weight"]}, answer)["valid"] is False


def test_boundary_seeds_and_inputs() -> None:
    assert verifier.verify_input("graph_summary", build_output({"seed": 0}, GraphInput))["valid"] is True
    assert verifier.verify_input("graph_summary", build_output({"seed": 999999}, GraphInput))["valid"] is True
    assert verifier.verify_input("graph_summary", build_output({"seed": 1000000}, GraphInput))["valid"] is False
    assert verifier.verify_input("neighbors", build_output({"seed": 1, "node": 12}, NeighborsInput))["valid"] is False


def test_tool_outputs_are_checked(tmp_path: Path) -> None:
    given = build_output({"seed": 5, "node": 0}, NeighborsInput)
    made = build_output(plain_output(neighbors(given, tmp_path)), NeighborsOutput)
    assert verifier.verify_output("neighbors", given, made, str(tmp_path))["valid"] is True
    made.degree_weight += 1
    assert verifier.verify_output("neighbors", given, made, str(tmp_path))["valid"] is False
    cut_in = build_output({"seed": 5, "side": [0, 1]}, CutInput)
    cut_out = build_output(plain_output(cut_weight(cut_in, tmp_path)), CutOutput)
    assert verifier.verify_output("cut_weight", cut_in, cut_out, str(tmp_path))["valid"] is True
    cut_out.weight += 1
    assert verifier.verify_output("cut_weight", cut_in, cut_out, str(tmp_path))["valid"] is False
