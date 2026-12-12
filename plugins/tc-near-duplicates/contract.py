"""Each tool's and task's typed input and output (see nanoagent.plugin.v0001.contract): declarations only."""

from dataclasses import dataclass
from enum import Enum
from typing import Annotated

from slimconfig import Output


class Tool(Enum):
    LIST_DOCUMENTS = "list_documents"
    READ_DOCUMENT = "read_document"
    COMPARE_DOCUMENTS = "compare_documents"
    NEAR_DUPLICATES = "near_duplicates"


class Task(Enum):
    FIND_NEAR_DUPLICATES = "find-near-duplicates"


SEED = "The corpus's number, as the task gives it, 0 to 999999"
DOC = "A document id from list_documents, e.g. d03"
JACCARD = "The Jaccard similarity of the two documents' 3-word shingle sets, rounded to 4 decimals"


@dataclass
class Pair(Output):
    doc_a: Annotated[str, "The pair's first document id, the smaller one"]
    doc_b: Annotated[str, "The pair's second document id, the larger one"]
    jaccard: Annotated[float, JACCARD]


@dataclass
class CorpusInput(Output):
    seed: Annotated[int, SEED]


@dataclass
class CorpusOutput(Output):
    doc_ids: Annotated[list[str], "Every document id in the corpus, ascending"]


@dataclass
class ReadInput(Output):
    seed: Annotated[int, SEED]
    doc_id: Annotated[str, DOC]


@dataclass
class ReadOutput(Output):
    doc_id: Annotated[str, "The document id, as given"]
    text: Annotated[str, "The document's text: lowercase words separated by single spaces"]
    words: Annotated[int, "How many words it has"]


@dataclass
class CompareInput(Output):
    seed: Annotated[int, SEED]
    doc_a: Annotated[str, DOC]
    doc_b: Annotated[str, "Another document id from list_documents"]


@dataclass
class CompareOutput(Output):
    doc_a: Annotated[str, "The smaller of the two document ids"]
    doc_b: Annotated[str, "The larger of the two document ids"]
    jaccard: Annotated[float, JACCARD]
    shared_shingles: Annotated[int, "How many 3-word shingles both documents have"]
    union_shingles: Annotated[int, "How many distinct 3-word shingles either document has"]


@dataclass
class FindInput(Output):
    seed: Annotated[int, SEED]
    threshold: Annotated[float, "A pair is a near duplicate when its Jaccard similarity is at least this, 0.05 to 1"]


@dataclass
class FindOutput(Output):
    pairs: Annotated[list[Pair], "Every near-duplicate pair, each once, smaller id first, sorted by doc_a then doc_b"]


TOOLS = {
    Tool.LIST_DOCUMENTS: (CorpusInput, CorpusOutput),
    Tool.READ_DOCUMENT: (ReadInput, ReadOutput),
    Tool.COMPARE_DOCUMENTS: (CompareInput, CompareOutput),
    Tool.NEAR_DUPLICATES: (FindInput, FindOutput),
}
TASKS = {Task.FIND_NEAR_DUPLICATES: (FindInput, FindOutput)}
