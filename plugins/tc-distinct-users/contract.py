"""Each tool's and task's typed input and output (see nanoagent.plugin.v0001.contract): declarations only."""

from dataclasses import dataclass
from enum import Enum
from typing import Annotated

from slimconfig import Output


class Tool(Enum):
    LIST_SHARDS = "list_shards"
    READ_SHARD = "read_shard"
    DISTINCT_PER_DAY = "distinct_per_day"


class Task(Enum):
    COUNT_DISTINCT_USERS = "count-distinct-users"


SEED = "The login log's number, as the task gives it, 0 to 999999"


@dataclass
class DayCount(Output):
    day: Annotated[str, "The day, YYYY-MM-DD"]
    distinct_users: Annotated[int, "How many different valid user ids logged in that day, across every shard"]


@dataclass
class LogInput(Output):
    seed: Annotated[int, SEED]


@dataclass
class ShardsOutput(Output):
    shards: Annotated[list[str], "The log's shard names"]
    days: Annotated[list[str], "The days the log covers, YYYY-MM-DD, ascending"]


@dataclass
class ReadInput(Output):
    seed: Annotated[int, SEED]
    shard: Annotated[str, "A shard name from list_shards"]
    day: Annotated[str, "A day from list_shards, YYYY-MM-DD"]


@dataclass
class ReadOutput(Output):
    shard: Annotated[str, "The shard, as given"]
    day: Annotated[str, "The day, as given"]
    rows: Annotated[
        list[str], "Each login row's user id field exactly as logged, in log order, malformed ones included"
    ]


@dataclass
class DistinctOutput(Output):
    days: Annotated[list[DayCount], "Every day the log covers, ascending, with its distinct valid user count"]


TOOLS = {
    Tool.LIST_SHARDS: (LogInput, ShardsOutput),
    Tool.READ_SHARD: (ReadInput, ReadOutput),
    Tool.DISTINCT_PER_DAY: (LogInput, DistinctOutput),
}
TASKS = {Task.COUNT_DISTINCT_USERS: (LogInput, DistinctOutput)}
