from . import logins
from .checks import read_problem, result, seed_problem


def verify_input(tool, value):
    problem = read_problem(value) if tool == "read_shard" else seed_problem(value.seed)
    return result(problem is None, problem or "input is valid")


def verify_output(tool, input_value, output_value):
    if tool == "list_shards":
        ok = output_value.shards == list(logins.SHARDS) and output_value.days == list(logins.DAYS)
        return result(ok, "shards and days match the log" if ok else "shards or days do not match the log")
    if tool == "read_shard":
        ok = (
            output_value.shard == input_value.shard
            and output_value.day == input_value.day
            and output_value.rows == logins.rows(input_value.seed, input_value.shard, input_value.day)
        )
        return result(ok, "rows match the log" if ok else "rows do not match the log")
    return verify_counts(input_value, output_value)


def verify_counts(arguments, output):
    problem = seed_problem(arguments.seed)
    if problem:
        return result(False, problem)
    days = [entry.day for entry in output.days]
    if len(set(days)) != len(days):
        return result(False, "a day is listed twice")
    if days != list(logins.DAYS):
        missing = sorted(set(logins.DAYS) - set(days))
        extra = sorted(set(days) - set(logins.DAYS))
        return result(False, "the days are not the log's days, ascending", missing=missing, extra=extra)
    expected = logins.distinct(arguments.seed)
    wrong = {entry.day: entry.distinct_users for entry in output.days if entry.distinct_users != expected[entry.day]}
    if wrong:
        return result(
            False,
            f"{len(wrong)} of {len(days)} day counts are wrong",
            score=1 - len(wrong) / len(days),
            wrong=wrong,
            expected={day: expected[day] for day in wrong},
        )
    return result(True, "every day's distinct user count is exact")


def verify_task(arguments, output, reference, workspace):
    return verify_counts(arguments, output)
