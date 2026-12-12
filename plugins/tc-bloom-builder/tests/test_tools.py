from __future__ import annotations

from pathlib import Path

import pytest

from contract import BuildInput, FilterInput, KeysInput, ParametersInput, TaskInput
from plugin.filters import bloom_parameters, build_filter, check_members, key_count, measure_fpr, reference_filter


def test_optimal_filter_meets_its_target(tmp_path: Path) -> None:
    n = key_count(KeysInput(seed=5), tmp_path).keys
    params = bloom_parameters(ParametersInput(keys=n, target_fpr=0.01), tmp_path)
    build_filter(BuildInput(seed=5, bits=params.bits, hashes=params.hashes, path="f.json"), tmp_path)
    assert check_members(FilterInput(seed=5, path="f.json"), tmp_path).false_negatives == 0
    assert measure_fpr(FilterInput(seed=5, path="f.json"), tmp_path).fpr <= 0.015


def test_rebuilding_replaces_the_file(tmp_path: Path) -> None:
    build_filter(BuildInput(seed=5, bits=64, hashes=1, path="f.json"), tmp_path)
    tiny = measure_fpr(FilterInput(seed=5, path="f.json"), tmp_path).fpr
    reference_filter(TaskInput(seed=5, target_fpr=0.01, path="f.json"), tmp_path)
    assert measure_fpr(FilterInput(seed=5, path="f.json"), tmp_path).fpr < tiny


def test_tools_refuse_bad_input(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        check_members(FilterInput(seed=1, path="none.json"), tmp_path)
    with pytest.raises(ValueError, match="workspace"):
        build_filter(BuildInput(seed=1, bits=64, hashes=1, path="../f.json"), tmp_path)
    with pytest.raises(ValueError, match="hashes"):
        build_filter(BuildInput(seed=1, bits=64, hashes=0, path="f.json"), tmp_path)
    with pytest.raises(ValueError, match="target_fpr"):
        bloom_parameters(ParametersInput(keys=10, target_fpr=0.9), tmp_path)
