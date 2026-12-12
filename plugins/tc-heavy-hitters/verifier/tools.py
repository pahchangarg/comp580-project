import json
from pathlib import Path

from . import stream
from .checks import items_problem, page_problem, path_problem, result, seed_problem, threshold_problem


def verify_input(tool, value):
    if tool == "stream_info":
        problem = seed_problem(value.seed)
    elif tool == "count_page":
        problem = page_problem(value)
    elif tool == "record_tally":
        problem = path_problem(value.path) or items_problem(value.items)
    elif tool == "read_tally":
        problem = path_problem(value.path)
    else:
        problem = threshold_problem(value)
    return result(problem is None, problem or "input is valid")


def verify_output(tool, input_value, output_value, workspace):
    if tool == "stream_info":
        ok = (output_value.events, output_value.pages, output_value.page_size) == (
            stream.EVENTS,
            stream.PAGES,
            stream.PAGE_SIZE,
        )
        return result(ok, "stream shape matches" if ok else "stream shape does not match")
    if tool == "count_page":
        counts = {}
        for item in stream.page(input_value.seed, input_value.page):
            counts[item] = counts.get(item, 0) + 1
        ok = output_value.page == input_value.page and [
            (entry.item, entry.count) for entry in output_value.counts
        ] == stream.ordered(counts)
        return result(ok, "page counts are exact" if ok else "page counts are wrong")
    if tool in ("record_tally", "read_tally"):
        saved = json.loads((Path(workspace) / input_value.path).read_text(encoding="utf-8"))
        returned = {entry.item: entry.count for entry in output_value.items}
        ok = output_value.path == input_value.path and returned == saved
        if tool == "record_tally":
            ok = ok and returned == {entry.item: entry.count for entry in input_value.items}
        return result(ok, "the tally file matches" if ok else "the tally file does not match")
    return verify_hitters(input_value, output_value)


def verify_hitters(arguments, output):
    problem = threshold_problem(arguments) or items_problem(output.items)
    if problem:
        return result(False, problem)
    expected = stream.heavy(arguments.seed, arguments.threshold_percent)
    submitted = [(entry.item, entry.count) for entry in output.items]
    if submitted == expected:
        return result(True, "exactly the heavy items, with exact counts", items=len(expected))
    names, wanted = {name for name, _ in submitted}, {name for name, _ in expected}
    if names != wanted:
        return result(
            False, "the set of heavy items is wrong", missing=sorted(wanted - names), extra=sorted(names - wanted)
        )
    if sorted(submitted) != sorted(expected):
        return result(False, "a heavy item's count is wrong", expected=dict(expected))
    return result(False, "the items are not ordered most frequent first, ties by name")


def verify_task(arguments, output, reference, workspace):
    return verify_hitters(arguments, output)
