from __future__ import annotations

from pathlib import Path

from slimconfig import build_output, plain_output

import verifier
from contract import BuildInput, BuildOutput, TaskInput, TaskOutput
from plugin.filters import build_filter, reference_filter
from verifier import bloom

ARGS = {"seed": 8, "target_fpr": 0.01, "path": "filter.json"}


def task(output: dict, workspace: Path, arguments: dict = ARGS):
    given = build_output(arguments, TaskInput)
    return verifier.verify_task("build-bloom-filter", given, build_output(output, TaskOutput), None, str(workspace))


def good(workspace: Path) -> dict:
    return plain_output(reference_filter(TaskInput(**ARGS), workspace))


def test_a_correct_filter_passes(tmp_path: Path) -> None:
    assert task(good(tmp_path), tmp_path)["valid"] is True


def test_a_filter_over_the_target_rate_fails(tmp_path: Path) -> None:
    build_filter(BuildInput(seed=8, bits=512, hashes=1, path="filter.json"), tmp_path)
    array, bits, hashes = bloom.loads((tmp_path / "filter.json").read_text())
    rate = bloom.false_positives(8, array, bits, hashes) / bloom.PROBES
    verdict = task({"path": "filter.json", "bits": 512, "hashes": 1, "measured_fpr": rate}, tmp_path)
    assert verdict["valid"] is False and "1.5 times" in verdict["message"]


def test_an_oversized_filter_fails(tmp_path: Path) -> None:
    best, k, _ = bloom.optimal(len(bloom.keys(8)), 0.01)
    build_filter(BuildInput(seed=8, bits=3 * best, hashes=k, path="filter.json"), tmp_path)
    array, bits, hashes = bloom.loads((tmp_path / "filter.json").read_text())
    rate = bloom.false_positives(8, array, bits, hashes) / bloom.PROBES
    assert (
        task({"path": "filter.json", "bits": bits, "hashes": hashes, "measured_fpr": rate}, tmp_path)["valid"] is False
    )


def test_a_filter_missing_keys_fails(tmp_path: Path) -> None:
    answer = good(tmp_path)
    array, bits, hashes = bloom.loads((tmp_path / "filter.json").read_text())
    for at in bloom.positions(bloom.keys(8)[0], bits, hashes):
        array[at // 8] &= ~(1 << (at % 8))
    (tmp_path / "filter.json").write_text(bloom.dumps(array, bits, hashes))
    verdict = task(answer, tmp_path)
    assert verdict["valid"] is False and "misses" in verdict["message"]


def test_wrong_claims_missing_or_malformed_files_fail(tmp_path: Path) -> None:
    answer = good(tmp_path)
    assert task({**answer, "measured_fpr": answer["measured_fpr"] + 0.001}, tmp_path)["valid"] is False
    assert task({**answer, "hashes": answer["hashes"] + 1}, tmp_path)["valid"] is False
    assert task({**answer, "path": "other.json"}, tmp_path)["valid"] is False
    (tmp_path / "filter.json").write_text('{"bits": 8, "hashes": 1, "data": "zz"}')
    assert task(answer, tmp_path)["valid"] is False
    (tmp_path / "filter.json").unlink()
    assert task(answer, tmp_path)["valid"] is False


def test_boundary_targets(tmp_path: Path) -> None:
    assert task(good(tmp_path), tmp_path, {**ARGS, "target_fpr": 0.6})["valid"] is False
    edge = {**ARGS, "target_fpr": 0.5}
    answer = plain_output(reference_filter(TaskInput(**edge), tmp_path))
    assert task(answer, tmp_path, edge)["valid"] is True


def test_build_output_is_checked_against_the_file(tmp_path: Path) -> None:
    given = build_output({"seed": 8, "bits": 256, "hashes": 2, "path": "f.json"}, BuildInput)
    made = build_output(plain_output(build_filter(given, tmp_path)), BuildOutput)
    assert verifier.verify_output("build_filter", given, made, str(tmp_path))["valid"] is True
    made.bits_set += 1
    assert verifier.verify_output("build_filter", given, made, str(tmp_path))["valid"] is False
