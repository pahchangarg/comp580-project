from __future__ import annotations

from fractions import Fraction

from slimconfig import build_output

import verifier
from contract import FindInput, FindOutput
from verifier import corpus

SEED, THRESHOLD = 3, 0.5


def task(pairs: list[tuple[str, str, float]], threshold: float = THRESHOLD):
    given = build_output({"seed": SEED, "threshold": threshold}, FindInput)
    made = build_output({"pairs": [{"doc_a": a, "doc_b": b, "jaccard": j} for a, b, j in pairs]}, FindOutput)
    return verifier.verify_task("find-near-duplicates", given, made, None, "")


def test_exact_pairs_pass() -> None:
    assert task(corpus.near_duplicates(SEED, THRESHOLD))["valid"] is True


def test_missing_extra_or_wrong_similarity_fail() -> None:
    exact = corpus.near_duplicates(SEED, THRESHOLD)
    assert task(exact[:-1])["valid"] is False
    extra = next(
        (a, b)
        for a in corpus.doc_ids()
        for b in corpus.doc_ids()
        if a < b and (a, b) not in {(x, y) for x, y, _ in exact}
    )
    assert task(sorted([*exact, (*extra, 0.1)]))["valid"] is False
    a, b, j = exact[0]
    assert task([(a, b, j + 0.01), *exact[1:]])["valid"] is False


def test_malformed_pairs_fail() -> None:
    exact = corpus.near_duplicates(SEED, THRESHOLD)
    a, b, j = exact[0]
    assert task([(b, a, j), *exact[1:]])["valid"] is False  # larger id first
    assert task([exact[0], *exact])["valid"] is False  # listed twice
    assert task([("d00", "d00", 1.0)])["valid"] is False
    assert task([("d00", "d99", 1.0)])["valid"] is False
    assert task(list(reversed(exact)))["valid"] is (len(exact) == 1)


def test_a_pair_exactly_at_the_threshold_counts() -> None:
    a, b, _ = corpus.near_duplicates(SEED, THRESHOLD)[0]
    exact, _, _ = corpus.similarity(SEED, a, b)
    at = float(exact)
    if Fraction(str(at)) == exact:  # only exactly representable thresholds sit on the line
        assert (a, b) in {(x, y) for x, y, _ in corpus.near_duplicates(SEED, at)}
    assert (a, b) not in {(x, y) for x, y, _ in corpus.near_duplicates(SEED, min(1.0, float(exact) + 1e-4))}


def test_threshold_bounds() -> None:
    assert task([], threshold=0.01)["valid"] is False
    assert task(corpus.near_duplicates(SEED, 1.0), threshold=1.0)["valid"] is True
