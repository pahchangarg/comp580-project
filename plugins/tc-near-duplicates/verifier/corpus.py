"""The task's corpus, a pure function of its seed, and exact shingle similarities.

The tools and the verifier both read the corpus from here, so they can never disagree on it.
"""

import hashlib
from fractions import Fraction

SEEDS = range(1_000_000)
DOCUMENTS = 10
WORDS = 40
SHINGLE = 3
VOCABULARY = (
    "agent", "batch", "cache", "delta", "edge", "filter", "graph", "hash", "index", "join",
    "key", "log", "merge", "node", "order", "page", "query", "range", "shard", "table",
    "update", "value", "write", "yield", "zone", "array", "bucket", "count", "digest", "entry",
    "frame", "group", "heap", "input", "jitter", "kernel", "lease", "map", "null", "offset",
)  # fmt: skip


def _draw(seed, *parts):
    text = "|".join(str(part) for part in (seed, *parts))
    return int.from_bytes(hashlib.sha256(text.encode()).digest()[:8], "big")


def doc_ids():
    return [f"d{number:02d}" for number in range(DOCUMENTS)]


def _original(seed, number):
    return [VOCABULARY[_draw(seed, "word", number, i) % len(VOCABULARY)] for i in range(WORDS)]


def words(seed, doc_id):
    """The document's words. Documents 7 to 9 copy one of 0 to 6 with a few words changed."""
    number = int(doc_id[1:])
    if number < 7:
        return _original(seed, number)
    source = _draw(seed, "source", number) % 7
    copied = _original(seed, source)
    for change in range(1 + _draw(seed, "changes", number) % 6):
        at = _draw(seed, "at", number, change) % WORDS
        copied[at] = VOCABULARY[_draw(seed, "swap", number, change) % len(VOCABULARY)]
    return copied


def shingles(found):
    return {tuple(found[i : i + SHINGLE]) for i in range(len(found) - SHINGLE + 1)}


def similarity(seed, doc_a, doc_b):
    """(exact Jaccard as a Fraction, shared, union) of the two documents' shingle sets."""
    a, b = shingles(words(seed, doc_a)), shingles(words(seed, doc_b))
    shared, union = len(a & b), len(a | b)
    return Fraction(shared, union), shared, union


def rounded(fraction):
    return round(float(fraction), 4)


def near_duplicates(seed, threshold):
    """``[(doc_a, doc_b, jaccard)]`` of every pair whose exact Jaccard is at least ``threshold``."""
    ids = doc_ids()
    found = []
    for i, doc_a in enumerate(ids):
        for doc_b in ids[i + 1 :]:
            exact, _, _ = similarity(seed, doc_a, doc_b)
            if exact >= Fraction(str(threshold)):
                found.append((doc_a, doc_b, rounded(exact)))
    return found
