"""The task's key set, a pure function of its seed, and the Bloom filter every tool and check uses.

A filter file is JSON text: {"bits": m, "hashes": k, "data": hex of the m-bit array}. Position i of a
key is (h1 + i * h2) mod m, with h1 and h2 from the key's SHA-256 (Kirsch-Mitzenmacher double hashing).
"""

import hashlib
import json
import math

SEEDS = range(1_000_000)
PROBES = 4000
MAX_BITS = 1_000_000
MAX_HASHES = 30


def _draw(seed, *parts):
    text = "|".join(str(part) for part in (seed, *parts))
    return int.from_bytes(hashlib.sha256(text.encode()).digest()[:8], "big")


def keys(seed):
    return [f"key-{seed}-{i:04d}" for i in range(300 + _draw(seed, "keys") % 500)]


def probes(seed):
    return [f"probe-{seed}-{j:04d}" for j in range(PROBES)]


def positions(key, bits, hashes):
    digest = hashlib.sha256(key.encode()).digest()
    h1 = int.from_bytes(digest[:8], "big")
    h2 = int.from_bytes(digest[8:16], "big") | 1
    return [(h1 + i * h2) % bits for i in range(hashes)]


def build(seed, bits, hashes):
    array = bytearray((bits + 7) // 8)
    for key in keys(seed):
        for at in positions(key, bits, hashes):
            array[at // 8] |= 1 << (at % 8)
    return array


def contains(array, bits, hashes, key):
    return all(array[at // 8] >> (at % 8) & 1 for at in positions(key, bits, hashes))


def dumps(array, bits, hashes):
    return json.dumps({"bits": bits, "hashes": hashes, "data": array.hex()})


def loads(text):
    """(array, bits, hashes) from a filter file's text; ValueError when it is not a well-formed filter."""
    saved = json.loads(text)
    if not isinstance(saved, dict) or set(saved) != {"bits", "hashes", "data"}:
        raise ValueError("a filter file holds exactly bits, hashes and data")
    bits, hashes = saved["bits"], saved["hashes"]
    if (
        not isinstance(bits, int)
        or not isinstance(hashes, int)
        or not 8 <= bits <= MAX_BITS
        or not 1 <= hashes <= MAX_HASHES
    ):
        raise ValueError("the filter's bits or hashes are out of range")
    array = bytearray.fromhex(saved["data"])
    if len(array) != (bits + 7) // 8:
        raise ValueError("the filter's data does not hold exactly its bits")
    return array, bits, hashes


def false_negatives(seed, array, bits, hashes):
    return sum(not contains(array, bits, hashes, key) for key in keys(seed))


def false_positives(seed, array, bits, hashes):
    return sum(contains(array, bits, hashes, key) for key in probes(seed))


def optimal(n, p):
    """(m, k, expected false-positive rate) for n keys at target rate p."""
    bits = math.ceil(-n * math.log(p) / math.log(2) ** 2)
    hashes = max(1, round(bits / n * math.log(2)))
    return bits, hashes, (1 - math.exp(-hashes * n / bits)) ** hashes
