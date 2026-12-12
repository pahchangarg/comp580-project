"""The task's graph, a pure function of its seed, and an exact minimum cut (Stoer-Wagner).

The tools and the verifier both build the graph from here, so they can never disagree on it.
"""

import hashlib
import itertools

NODES = 12
SEEDS = range(1_000_000)


def _draw(seed, *parts):
    text = "|".join(str(part) for part in (seed, *parts))
    return int.from_bytes(hashlib.sha256(text.encode()).digest()[:8], "big")


def build(seed):
    """``{(a, b): weight}`` with a < b: two dense clusters joined by two light bridges."""
    order = sorted(range(NODES), key=lambda node: _draw(seed, "order", node))
    clusters = (order[: NODES // 2], order[NODES // 2 :])
    edges = {}
    for cluster in clusters:
        for i, a in enumerate(cluster):
            for b in cluster[i + 1 :]:
                if _draw(seed, "edge", min(a, b), max(a, b)) % 10 < 6:
                    edges[(min(a, b), max(a, b))] = 3 + _draw(seed, "weight", min(a, b), max(a, b)) % 7
        for a, b in itertools.pairwise(cluster):  # a path keeps each cluster connected
            edges.setdefault((min(a, b), max(a, b)), 3 + _draw(seed, "path", a, b) % 5)
    for bridge in range(2):
        a = clusters[0][_draw(seed, "bridge-a", bridge) % len(clusters[0])]
        b = clusters[1][_draw(seed, "bridge-b", bridge) % len(clusters[1])]
        key = (min(a, b), max(a, b))
        edges[key] = edges.get(key, 0) + 1 + _draw(seed, "bridge-w", bridge) % 2
    return edges


def neighbors(edges, node):
    found = {}
    for (a, b), weight in edges.items():
        if a == node:
            found[b] = weight
        elif b == node:
            found[a] = weight
    return dict(sorted(found.items()))


def cut(edges, side):
    """(weight, crossing edge count) of the cut between ``side`` and the rest."""
    inside = set(side)
    crossing = [weight for (a, b), weight in edges.items() if (a in inside) != (b in inside)]
    return sum(crossing), len(crossing)


def minimum_cut(edges):
    """(weight, side) of a global minimum cut, by Stoer-Wagner; the side is ascending."""
    weights = {}
    for (a, b), weight in edges.items():
        weights.setdefault(a, {})[b] = weight
        weights.setdefault(b, {})[a] = weight
    groups = {node: [node] for node in range(NODES)}
    active = list(range(NODES))
    best = None
    while len(active) > 1:
        added = [active[0]]
        links = {node: weights.get(active[0], {}).get(node, 0) for node in active[1:]}
        while links:
            node = max(links, key=lambda n: (links[n], -n))
            phase_weight = links.pop(node)
            added.append(node)
            for other in links:
                links[other] += weights.get(node, {}).get(other, 0)
        last, before = added[-1], added[-2]
        if best is None or phase_weight < best[0]:
            best = (phase_weight, sorted(groups[last]))
        groups[before] += groups.pop(last)
        for other, weight in weights.pop(last, {}).items():
            if other == before:
                continue
            weights.setdefault(before, {})[other] = weights[before].get(other, 0) + weight
            weights[other][before] = weights[other].get(before, 0) + weight
            del weights[other][last]
        weights.get(before, {}).pop(last, None)
        active.remove(last)
    return best
