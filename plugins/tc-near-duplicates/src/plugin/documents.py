from __future__ import annotations

from pathlib import Path

from contract import (
    CompareInput,
    CompareOutput,
    CorpusInput,
    CorpusOutput,
    FindInput,
    FindOutput,
    Pair,
    ReadInput,
    ReadOutput,
)
from verifier import corpus
from verifier.checks import doc_problem, seed_problem, threshold_problem


def _check(problem: str | None) -> None:
    if problem:
        raise ValueError(problem)


def list_documents(given: CorpusInput, workspace: Path) -> CorpusOutput:
    _check(seed_problem(given.seed))
    return CorpusOutput(doc_ids=corpus.doc_ids())


def read_document(given: ReadInput, workspace: Path) -> ReadOutput:
    _check(seed_problem(given.seed) or doc_problem(given.doc_id))
    found = corpus.words(given.seed, given.doc_id)
    return ReadOutput(doc_id=given.doc_id, text=" ".join(found), words=len(found))


def compare_documents(given: CompareInput, workspace: Path) -> CompareOutput:
    _check(seed_problem(given.seed) or doc_problem(given.doc_a, given.doc_b))
    low, high = sorted((given.doc_a, given.doc_b))
    exact, shared, union = corpus.similarity(given.seed, low, high)
    return CompareOutput(
        doc_a=low, doc_b=high, jaccard=corpus.rounded(exact), shared_shingles=shared, union_shingles=union
    )


def near_duplicates(given: FindInput, workspace: Path) -> FindOutput:
    _check(seed_problem(given.seed) or threshold_problem(given.threshold))
    return FindOutput(
        pairs=[Pair(doc_a=a, doc_b=b, jaccard=j) for a, b, j in corpus.near_duplicates(given.seed, given.threshold)]
    )
