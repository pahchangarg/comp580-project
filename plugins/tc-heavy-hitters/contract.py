"""Each tool's and task's typed input and output (see nanoagent.plugin.v0001.contract): declarations only."""

from dataclasses import dataclass
from enum import Enum
from typing import Annotated

from slimconfig import Output


class Tool(Enum):
    STREAM_INFO = "stream_info"
    COUNT_PAGE = "count_page"
    RECORD_TALLY = "record_tally"
    READ_TALLY = "read_tally"
    HEAVY_HITTERS = "heavy_hitters"


class Task(Enum):
    FIND_HEAVY_HITTERS = "find-heavy-hitters"


SEED = "The event stream's number, as the task gives it, 0 to 999999"
PATH = "A JSON file relative to the plugin workspace, e.g. tally.json"


@dataclass
class ItemCount(Output):
    item: Annotated[str, "The item's name"]
    count: Annotated[int, "How many events name it"]


@dataclass
class StreamInput(Output):
    seed: Annotated[int, SEED]


@dataclass
class StreamOutput(Output):
    events: Annotated[int, "How many events the stream holds"]
    pages: Annotated[int, "How many pages it is split into, numbered from 0"]
    page_size: Annotated[int, "Events per page"]


@dataclass
class PageInput(Output):
    seed: Annotated[int, SEED]
    page: Annotated[int, "The page number, from 0"]


@dataclass
class PageOutput(Output):
    page: Annotated[int, "The page, as given"]
    counts: Annotated[list[ItemCount], "Each item on the page and its count there, most frequent first, ties by name"]


@dataclass
class TallyInput(Output):
    path: Annotated[str, PATH]
    items: Annotated[list[ItemCount], "The running totals to save, replacing whatever the file held"]


@dataclass
class TallyOutput(Output):
    path: Annotated[str, "The file, as given"]
    items: Annotated[list[ItemCount], "The totals the file holds, by item name"]


@dataclass
class ReadTallyInput(Output):
    path: Annotated[str, PATH]


@dataclass
class HittersInput(Output):
    seed: Annotated[int, SEED]
    threshold_percent: Annotated[
        int, "An item is heavy when strictly more than this percent of all events name it, 1 to 50"
    ]


@dataclass
class HittersOutput(Output):
    items: Annotated[
        list[ItemCount], "Every heavy item and its exact count over the whole stream, most frequent first, ties by name"
    ]


TOOLS = {
    Tool.STREAM_INFO: (StreamInput, StreamOutput),
    Tool.COUNT_PAGE: (PageInput, PageOutput),
    Tool.RECORD_TALLY: (TallyInput, TallyOutput),
    Tool.READ_TALLY: (ReadTallyInput, TallyOutput),
    Tool.HEAVY_HITTERS: (HittersInput, HittersOutput),
}
TASKS = {Task.FIND_HEAVY_HITTERS: (HittersInput, HittersOutput)}
