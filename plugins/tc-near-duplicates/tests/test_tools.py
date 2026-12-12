from __future__ import annotations

from pathlib import Path

import pytest

from contract import CompareInput, CorpusInput, FindInput, ReadInput
from plugin.documents import compare_documents, list_documents, near_duplicates, read_document
from verifier import corpus


@pytest.mark.parametrize("seed", [0, 1, 2, 3, 4])
def test_each_corpus_has_near_duplicates_and_distinct_documents(seed: int) -> None:
    pairs = corpus.near_duplicates(seed, 0.5)
    assert pairs
    assert len(pairs) < 45


def test_tools_agree_with_the_corpus(tmp_path: Path) -> None:
    ids = list_documents(CorpusInput(seed=1), tmp_path).doc_ids
    assert ids == [f"d{n:02d}" for n in range(10)]
    doc = read_document(ReadInput(seed=1, doc_id="d08"), tmp_path)
    assert doc.words == 40 and len(doc.text.split()) == 40
    found = near_duplicates(FindInput(seed=1, threshold=0.5), tmp_path).pairs
    for pair in found:
        again = compare_documents(CompareInput(seed=1, doc_a=pair.doc_b, doc_b=pair.doc_a), tmp_path)
        assert (again.doc_a, again.doc_b, again.jaccard) == (pair.doc_a, pair.doc_b, pair.jaccard)


def test_tools_refuse_bad_input(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="unknown"):
        read_document(ReadInput(seed=1, doc_id="d10"), tmp_path)
    with pytest.raises(ValueError, match="different"):
        compare_documents(CompareInput(seed=1, doc_a="d01", doc_b="d01"), tmp_path)
    with pytest.raises(ValueError, match="threshold"):
        near_duplicates(FindInput(seed=1, threshold=0.0), tmp_path)
