from __future__ import annotations

from pathlib import Path

from contract import (
    BuildInput,
    BuildOutput,
    FilterInput,
    FprOutput,
    KeysInput,
    KeysOutput,
    MembersOutput,
    ParametersInput,
    ParametersOutput,
    TaskInput,
    TaskOutput,
)
from verifier import bloom
from verifier.checks import fpr_problem, path_problem, seed_problem, shape_problem


def _check(problem: str | None) -> None:
    if problem:
        raise ValueError(problem)


def _load(workspace: Path, given: FilterInput) -> tuple[bytearray, int, int]:
    _check(seed_problem(given.seed) or path_problem(given.path))
    file = workspace / given.path
    if not file.is_file():
        raise FileNotFoundError(f"no filter at {given.path}: build it first")
    return bloom.loads(file.read_text(encoding="utf-8"))


def key_count(given: KeysInput, workspace: Path) -> KeysOutput:
    _check(seed_problem(given.seed))
    found = bloom.keys(given.seed)
    return KeysOutput(keys=len(found), example=found[0])


def bloom_parameters(given: ParametersInput, workspace: Path) -> ParametersOutput:
    _check("keys must be at least 1" if given.keys < 1 else fpr_problem(given.target_fpr))
    bits, hashes, expected = bloom.optimal(given.keys, given.target_fpr)
    return ParametersOutput(bits=bits, hashes=hashes, expected_fpr=expected)


def build_filter(given: BuildInput, workspace: Path) -> BuildOutput:
    _check(seed_problem(given.seed) or shape_problem(given.bits, given.hashes) or path_problem(given.path))
    array = bloom.build(given.seed, given.bits, given.hashes)
    file = workspace / given.path
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(bloom.dumps(array, given.bits, given.hashes), encoding="utf-8")
    ones = sum(byte.bit_count() for byte in array)
    return BuildOutput(path=given.path, bits=given.bits, hashes=given.hashes, bits_set=ones)


def check_members(given: FilterInput, workspace: Path) -> MembersOutput:
    array, bits, hashes = _load(workspace, given)
    missed = bloom.false_negatives(given.seed, array, bits, hashes)
    return MembersOutput(path=given.path, keys=len(bloom.keys(given.seed)), false_negatives=missed)


def measure_fpr(given: FilterInput, workspace: Path) -> FprOutput:
    array, bits, hashes = _load(workspace, given)
    found = bloom.false_positives(given.seed, array, bits, hashes)
    return FprOutput(path=given.path, probes=bloom.PROBES, false_positives=found, fpr=found / bloom.PROBES)


def reference_filter(given: TaskInput, workspace: Path) -> TaskOutput:
    _check(seed_problem(given.seed) or fpr_problem(given.target_fpr) or path_problem(given.path))
    bits, hashes, _ = bloom.optimal(len(bloom.keys(given.seed)), given.target_fpr)
    build_filter(BuildInput(seed=given.seed, bits=bits, hashes=hashes, path=given.path), workspace)
    measured = measure_fpr(FilterInput(seed=given.seed, path=given.path), workspace).fpr
    return TaskOutput(path=given.path, bits=bits, hashes=hashes, measured_fpr=measured)
