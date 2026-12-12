from . import graph
from .checks import result, seed_problem, side_problem


def verify_input(tool, value):
    problem = seed_problem(value.seed)
    if problem is None and tool == "neighbors" and value.node not in range(graph.NODES):
        problem = f"node must be between 0 and {graph.NODES - 1}"
    if problem is None and tool == "cut_weight":
        problem = side_problem(value.side)
    return result(problem is None, problem or "input is valid")


def verify_output(tool, input_value, output_value):
    edges = graph.build(input_value.seed)
    if tool == "graph_summary":
        ok = (
            output_value.nodes == list(range(graph.NODES))
            and output_value.edges == len(edges)
            and output_value.total_weight == sum(edges.values())
        )
        return result(ok, "summary matches the graph" if ok else "summary does not match the graph")
    if tool == "neighbors":
        found = {n.node: n.weight for n in output_value.neighbors}
        expected = graph.neighbors(edges, input_value.node)
        ok = (
            output_value.node == input_value.node
            and [n.node for n in output_value.neighbors] == sorted(found)
            and found == expected
            and output_value.degree_weight == sum(expected.values())
        )
        return result(ok, "neighbors match the graph" if ok else "neighbors do not match the graph")
    if tool == "cut_weight":
        weight, crossing = graph.cut(edges, input_value.side)
        ok = (
            output_value.side == sorted(input_value.side)
            and output_value.weight == weight
            and output_value.crossing_edges == crossing
        )
        return result(ok, "cut weight is exact" if ok else "cut weight is wrong", weight=weight)
    # min_cut, the reference tool
    return verify_min_cut(input_value, output_value)


def verify_min_cut(arguments, output):
    problem = seed_problem(arguments.seed) or side_problem(output.side)
    if problem:
        return result(False, problem)
    edges = graph.build(arguments.seed)
    weight, _ = graph.cut(edges, output.side)
    best, _side = graph.minimum_cut(edges)
    if output.weight != weight:
        return result(False, f"the submitted weight {output.weight} is not the side's cut weight {weight}")
    if weight != best:
        return result(False, f"the cut weighs {weight}, but the minimum cut weighs {best}", minimum=best)
    return result(True, "a minimum cut", weight=weight)


def verify_task(arguments, output, reference, workspace):
    verdict = verify_min_cut(arguments, output)
    if verdict["valid"] and reference is not None and reference.weight != output.weight:
        return result(False, "the cut's weight differs from the reference minimum", reference=reference.weight)
    return verdict
