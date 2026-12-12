from pathlib import Path

from . import bloom
from .checks import fpr_problem, path_problem, result, seed_problem, shape_problem


def verify_input(tool, value):
    if tool == "key_count":
        problem = seed_problem(value.seed)
    elif tool == "bloom_parameters":
        problem = "keys must be at least 1" if value.keys < 1 else fpr_problem(value.target_fpr)
    elif tool == "build_filter":
        problem = seed_problem(value.seed) or shape_problem(value.bits, value.hashes) or path_problem(value.path)
    elif tool in ("check_members", "measure_fpr"):
        problem = seed_problem(value.seed) or path_problem(value.path)
    else:
        problem = seed_problem(value.seed) or fpr_problem(value.target_fpr) or path_problem(value.path)
    return result(problem is None, problem or "input is valid")


def _saved(workspace, path):
    return bloom.loads((Path(workspace) / path).read_text(encoding="utf-8"))


def verify_output(tool, input_value, output_value, workspace):
    if tool == "key_count":
        found = bloom.keys(input_value.seed)
        ok = output_value.keys == len(found) and output_value.example == found[0]
        return result(ok, "key count matches" if ok else "key count does not match")
    if tool == "bloom_parameters":
        bits, hashes, expected = bloom.optimal(input_value.keys, input_value.target_fpr)
        ok = (output_value.bits, output_value.hashes) == (bits, hashes) and abs(
            output_value.expected_fpr - expected
        ) < 1e-9
        return result(ok, "parameters are optimal" if ok else "parameters are not the optimal ones")
    array, bits, hashes = _saved(workspace, input_value.path)
    if tool == "build_filter":
        ok = (
            (bits, hashes) == (input_value.bits, input_value.hashes) == (output_value.bits, output_value.hashes)
            and array == bloom.build(input_value.seed, bits, hashes)
            and output_value.bits_set == sum(byte.bit_count() for byte in array)
        )
        return result(ok, "the filter file holds the keys" if ok else "the filter file is not the requested filter")
    if tool == "check_members":
        ok = output_value.false_negatives == bloom.false_negatives(input_value.seed, array, bits, hashes)
        return result(ok, "member check is exact" if ok else "member check is wrong")
    if tool == "measure_fpr":
        found = bloom.false_positives(input_value.seed, array, bits, hashes)
        ok = (
            output_value.false_positives == found
            and output_value.probes == bloom.PROBES
            and output_value.fpr == found / bloom.PROBES
        )
        return result(ok, "false-positive rate is exact" if ok else "false-positive rate is wrong")
    return verify_filter(input_value, output_value, workspace)


def verify_filter(arguments, output, workspace):
    problem = seed_problem(arguments.seed) or fpr_problem(arguments.target_fpr) or path_problem(arguments.path)
    if problem:
        return result(False, problem)
    if output.path != arguments.path:
        return result(False, f"the filter is at {output.path}, not the requested {arguments.path}")
    file = Path(workspace) / output.path
    if not file.is_file():
        return result(False, "no filter file at the path")
    try:
        array, bits, hashes = bloom.loads(file.read_text(encoding="utf-8"))
    except ValueError as error:
        return result(False, f"the filter file is malformed: {error}")
    if (bits, hashes) != (output.bits, output.hashes):
        return result(False, "the submitted bits or hashes are not the file's")
    missed = bloom.false_negatives(arguments.seed, array, bits, hashes)
    if missed:
        return result(False, f"the filter misses {missed} of its keys", false_negatives=missed)
    measured = bloom.false_positives(arguments.seed, array, bits, hashes) / bloom.PROBES
    if abs(output.measured_fpr - measured) > 1e-12:
        return result(False, "the submitted measured_fpr is not the filter's", measured=measured)
    if measured > arguments.target_fpr * 1.5:
        return result(
            False, f"the filter's false-positive rate {measured} is over 1.5 times the target", measured=measured
        )
    best, _, _ = bloom.optimal(len(bloom.keys(arguments.seed)), arguments.target_fpr)
    if bits > 2 * best:
        return result(False, f"the filter uses {bits} bits, over twice the optimal {best}", optimal=best)
    return result(
        True, "the filter holds every key and meets the target rate", measured=measured, bits=bits, optimal=best
    )


def verify_task(arguments, output, reference, workspace):
    return verify_filter(arguments, output, workspace)
