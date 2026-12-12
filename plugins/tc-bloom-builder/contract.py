"""Each tool's and task's typed input and output (see nanoagent.plugin.v0001.contract): declarations only."""

from dataclasses import dataclass
from enum import Enum
from typing import Annotated

from slimconfig import Output


class Tool(Enum):
    KEY_COUNT = "key_count"
    BLOOM_PARAMETERS = "bloom_parameters"
    BUILD_FILTER = "build_filter"
    CHECK_MEMBERS = "check_members"
    MEASURE_FPR = "measure_fpr"
    REFERENCE_FILTER = "reference_filter"


class Task(Enum):
    BUILD_BLOOM_FILTER = "build-bloom-filter"


SEED = "The key set's number, as the task gives it, 0 to 999999"
PATH = "A filter file relative to the plugin workspace, ending in .json, e.g. filter.json"


@dataclass
class KeysInput(Output):
    seed: Annotated[int, SEED]


@dataclass
class KeysOutput(Output):
    keys: Annotated[int, "How many keys the set holds"]
    example: Annotated[str, "The first key, to show their form"]


@dataclass
class ParametersInput(Output):
    keys: Annotated[int, "How many keys the filter will hold, at least 1"]
    target_fpr: Annotated[float, "The false-positive rate to aim for, between 0.0001 and 0.5"]


@dataclass
class ParametersOutput(Output):
    bits: Annotated[int, "The optimal bit count m = ceil(-n ln p / (ln 2)^2)"]
    hashes: Annotated[int, "The optimal hash count k = max(1, round(m / n * ln 2))"]
    expected_fpr: Annotated[float, "The false-positive rate these give in theory, (1 - e^(-k n / m))^k"]


@dataclass
class BuildInput(Output):
    seed: Annotated[int, SEED]
    bits: Annotated[int, "The filter's bit count m, 8 to 1000000"]
    hashes: Annotated[int, "The filter's hash count k, 1 to 30"]
    path: Annotated[str, PATH]


@dataclass
class BuildOutput(Output):
    path: Annotated[str, "The filter file, as given; it replaces any file there"]
    bits: Annotated[int, "The filter's bit count"]
    hashes: Annotated[int, "The filter's hash count"]
    bits_set: Annotated[int, "How many of its bits are 1"]


@dataclass
class FilterInput(Output):
    seed: Annotated[int, SEED]
    path: Annotated[str, PATH]


@dataclass
class MembersOutput(Output):
    path: Annotated[str, "The filter file, as given"]
    keys: Annotated[int, "How many of the set's keys were tested"]
    false_negatives: Annotated[int, "How many of them the filter says are absent"]


@dataclass
class FprOutput(Output):
    path: Annotated[str, "The filter file, as given"]
    probes: Annotated[int, "How many keys outside the set were tested"]
    false_positives: Annotated[int, "How many of them the filter says are present"]
    fpr: Annotated[float, "false_positives / probes"]


@dataclass
class TaskInput(Output):
    seed: Annotated[int, SEED]
    target_fpr: Annotated[float, "The false-positive rate the filter must meet, between 0.0001 and 0.5"]
    path: Annotated[str, PATH]


@dataclass
class TaskOutput(Output):
    path: Annotated[str, "The filter file built in the workspace"]
    bits: Annotated[int, "Its bit count m"]
    hashes: Annotated[int, "Its hash count k"]
    measured_fpr: Annotated[float, "Its false-positive rate as measure_fpr returned it"]


TOOLS = {
    Tool.KEY_COUNT: (KeysInput, KeysOutput),
    Tool.BLOOM_PARAMETERS: (ParametersInput, ParametersOutput),
    Tool.BUILD_FILTER: (BuildInput, BuildOutput),
    Tool.CHECK_MEMBERS: (FilterInput, MembersOutput),
    Tool.MEASURE_FPR: (FilterInput, FprOutput),
    Tool.REFERENCE_FILTER: (TaskInput, TaskOutput),
}
TASKS = {Task.BUILD_BLOOM_FILTER: (TaskInput, TaskOutput)}
