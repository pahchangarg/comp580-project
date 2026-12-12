"""The task's event stream, a pure function of its seed, and its exact heavy hitters.

The tools and the verifier both read the stream from here, so they can never disagree on it.
"""

import hashlib
from collections import Counter

SEEDS = range(1_000_000)
EVENTS = 1200
PAGE_SIZE = 150
PAGES = EVENTS // PAGE_SIZE
ITEMS = (
    "apple", "apricot", "banana", "blueberry", "cherry", "coconut", "date", "fig", "grape", "guava",
    "kiwi", "lemon", "lime", "lychee", "mango", "melon", "nectarine", "orange", "papaya", "peach",
    "pear", "plum", "quince", "raspberry", "strawberry",
)  # fmt: skip


def _draw(seed, *parts):
    text = "|".join(str(part) for part in (seed, *parts))
    return int.from_bytes(hashlib.sha256(text.encode()).digest()[:8], "big")


def _ranked(seed):
    """The items in this stream's popularity order, and their Zipf-like weights."""
    order = sorted(ITEMS, key=lambda item: _draw(seed, "rank", item))
    return order, [1000 // (rank + 1) for rank in range(len(order))]


def page(seed, number):
    """The item each event on page ``number`` names, in stream order."""
    order, weights = _ranked(seed)
    total = sum(weights)
    found = []
    for event in range(number * PAGE_SIZE, (number + 1) * PAGE_SIZE):
        pick = _draw(seed, "event", event) % total
        for item, weight in zip(order, weights, strict=True):
            if pick < weight:
                found.append(item)
                break
            pick -= weight
    return found


def ordered(counts):
    """``[(item, count)]``, most frequent first, ties by name."""
    return sorted(counts.items(), key=lambda pair: (-pair[1], pair[0]))


def totals(seed):
    counts = Counter()
    for number in range(PAGES):
        counts.update(page(seed, number))
    return counts


def heavy(seed, threshold_percent):
    """``[(item, count)]`` of items named by strictly more than ``threshold_percent``% of events."""
    return ordered({item: n for item, n in totals(seed).items() if n * 100 > threshold_percent * EVENTS})
