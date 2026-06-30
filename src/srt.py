"""srt core: deterministic integer lists (so every model and condition sees identical inputs),
robust parsing of a model's returned list, and the sort-scoring reductions the study needs -
exact-sorted correctness, whether the output kept the same multiset (a tracking check), a
three-way error classification (correct / order / set), and the depth-frontier reduction over
list length. Deterministic and exact; the ground truth is Python's sorted(), no judge.
"""
from __future__ import annotations

import random
import re
from collections import Counter
from typing import Mapping, Sequence

_INT = re.compile(r"-?\d+")


def gen_lists(length: int, n: int, seed: int) -> list[list[int]]:
    """n lists of `length` integers in 1..99 (duplicates allowed). The RNG is seeded from
    (seed, length) so each length has its own reproducible stream and a fixed seed reproduces
    identical inputs across every model and condition.
    """
    rng = random.Random(f"{seed}:{length}")
    return [[rng.randint(1, 99) for _ in range(length)] for _ in range(n)]


def parse_nums(text: str) -> list[int]:
    """Integers from the last line that contains any, reading bottom-up (so a trailing sorted
    line after reasoning is picked up). Commas and other separators are ignored.
    """
    for line in reversed(text.splitlines()):
        nums = _INT.findall(line)
        if nums:
            return [int(x) for x in nums]
    return []


def is_sorted_exact(out: Sequence[int], inp: Sequence[int]) -> bool:
    return list(out) == sorted(inp)


def multiset_preserved(out: Sequence[int], inp: Sequence[int]) -> bool:
    return Counter(out) == Counter(inp)


def classify_error(out: Sequence[int], inp: Sequence[int]) -> str:
    """correct = exactly sorted; order = same multiset but wrong order (a comparison failure);
    set = multiset changed, i.e. numbers dropped/added/altered (a tracking failure).
    """
    if is_sorted_exact(out, inp):
        return "correct"
    if multiset_preserved(out, inp):
        return "order"
    return "set"


def frontier(acc_by_len: Mapping[int, float], threshold: float) -> int:
    """Longest list length solved at or above `threshold`, counting only the contiguous run
    from the shortest length up. 0 if the shortest length already fails.
    """
    best = 0
    for length in sorted(acc_by_len):
        if acc_by_len[length] >= threshold:
            best = length
        else:
            break
    return best
