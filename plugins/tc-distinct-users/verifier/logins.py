"""The task's login log, a pure function of its seed, and its exact distinct counts.

The tools and the verifier both read the log from here, so they can never disagree on it.
"""

import hashlib
import re

SEEDS = range(1_000_000)
SHARDS = ("central", "east", "west")
DAYS = ("2026-11-02", "2026-11-03", "2026-11-04", "2026-11-05", "2026-11-06")
VALID = re.compile(r"u\d{3}")
MALFORMED = ("U{n:03d}", "u{n}", "user-{n:03d}", " u{n:03d}", "")


def _draw(seed, *parts):
    text = "|".join(str(part) for part in (seed, *parts))
    return int.from_bytes(hashlib.sha256(text.encode()).digest()[:8], "big")


def rows(seed, shard, day):
    """The shard's user id fields for the day, in log order: repeats and malformed rows included."""
    found = []
    for row in range(8 + _draw(seed, shard, day, "rows") % 7):
        user = _draw(seed, shard, day, row, "user") % 30
        if _draw(seed, shard, day, row, "malformed") % 8 == 0:
            found.append(MALFORMED[_draw(seed, shard, day, row, "how") % len(MALFORMED)].format(n=user))
        else:
            found.append(f"u{user:03d}")
    return found


def distinct(seed):
    """``{day: distinct valid user count}`` across every shard."""
    return {
        day: len({user for shard in SHARDS for user in rows(seed, shard, day) if VALID.fullmatch(user)}) for day in DAYS
    }
