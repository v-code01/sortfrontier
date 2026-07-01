#!/usr/bin/env python3
"""Independent verification of the headline, sharing NO code with src/srt.py or
tools/analyze.py. Re-reads the raw JSONL and recomputes, from scratch, exact-sort accuracy by
length, the frontier, the paired CoT-vs-direct McNemar, and the set-error fraction among errors,
then asserts: (1) sort accuracy collapses with list length and the smaller model's frontier is
shorter; (2) contrary to its effect on arithmetic, CoT does NOT extend the sort frontier and
significantly HURTS the small model; (3) the failure mode shifts with length - short-list errors
keep the numbers (order errors) while long-list errors drop or alter them (set errors), rising
to near-total by the longest list on both models. Exit non-zero on mismatch. Run in the gate.
"""
from __future__ import annotations

import json
import sys
from math import comb

PATHS = {"1.5B": "results/sr_15b.jsonl", "0.5B": "results/sr_05b.jsonl"}


def rows_of(path: str) -> list[dict[str, object]]:
    return [json.loads(x) for x in open(path) if x.strip()]


def acc_by_len(rows: list[dict[str, object]], cond: str) -> dict[int, float]:
    out: dict[int, float] = {}
    for length in sorted({int(r["L"]) for r in rows}):  # type: ignore[call-overload]
        sub = [r for r in rows if r["cond"] == cond and int(r["L"]) == length]  # type: ignore[call-overload]
        if sub:
            out[length] = sum(1 for r in sub if r["exact"]) / len(sub)
    return out


def frontier(acc: dict[int, float], thr: float = 0.5) -> int:
    best = 0
    for length in sorted(acc):
        if acc[length] >= thr:
            best = length
        else:
            break
    return best


def set_frac(rows: list[dict[str, object]], cond: str, length: int) -> float:
    errs = [r for r in rows if r["cond"] == cond and int(r["L"]) == length  # type: ignore[call-overload]
            and r["error_class"] != "correct"]
    if not errs:
        return 0.0
    return sum(1 for r in errs if r["error_class"] == "set") / len(errs)


def cot_pairs(rows: list[dict[str, object]]) -> tuple[int, int]:
    key = {(r["L"], r["idx"], r["cond"]): bool(r["exact"]) for r in rows}
    rescue = sabotage = 0
    for (length, i, cond), ok in key.items():
        if cond != "direct":
            continue
        cot = key.get((length, i, "cot"))
        if cot is None:
            continue
        if cot and not ok:
            rescue += 1
        elif ok and not cot:
            sabotage += 1
    return rescue, sabotage


def mcnemar(rescue: int, sabotage: int) -> float:
    n = rescue + sabotage
    if n == 0:
        return 1.0
    j = min(rescue, sabotage)
    return float(min(1.0, 2 * sum(comb(n, i) for i in range(j + 1)) / 2 ** n))


def main() -> int:
    data = {m: rows_of(p) for m, p in PATHS.items()}
    dfr = {m: frontier(acc_by_len(data[m], "direct")) for m in PATHS}
    cfr = {m: frontier(acc_by_len(data[m], "cot")) for m in PATHS}
    lens = {m: sorted({int(r["L"]) for r in data[m]})  # type: ignore[call-overload]
            for m in PATHS}

    collapse_ok = mode_shift_ok = cot_no_help = True
    for m in PATHS:
        rows = data[m]
        ad = acc_by_len(rows, "direct")
        ls = lens[m]
        if not (ad[ls[-1]] < ad[ls[0]] and dfr[m] <= 12):
            collapse_ok = False
        lo, hi = set_frac(rows, "direct", ls[0]), set_frac(rows, "direct", ls[-1])
        if not (hi > 0.8 and lo < 0.2 and hi > lo):
            mode_shift_ok = False
        rescue, sabotage = cot_pairs(rows)
        p = mcnemar(rescue, sabotage)
        if cfr[m] > dfr[m]:                       # CoT must NOT extend the sort frontier
            cot_no_help = False
        print(f"  {m}: direct frontier {dfr[m]}, CoT frontier {cfr[m]}; "
              f"CoT rescue {rescue} vs sabotage {sabotage} (p={p:.3g}); "
              f"set-error frac L{ls[0]}={lo:.2f} -> L{ls[-1]}={hi:.2f}")

    small_shorter = dfr["0.5B"] <= dfr["1.5B"]
    r05, s05 = cot_pairs(data["0.5B"])
    cot_hurts_small = s05 > r05 and mcnemar(r05, s05) < 0.05
    print(f"  sort accuracy collapses with length, small frontier <= large: "
          f"{collapse_ok and small_shorter}")
    print(f"  CoT does NOT extend the sort frontier (either model): {cot_no_help}")
    print(f"  CoT significantly HURTS the small model: {cot_hurts_small}")
    print(f"  failure mode shifts order -> set with length (both models): {mode_shift_ok}")

    if collapse_ok and small_shorter and cot_no_help and cot_hurts_small and mode_shift_ok:
        print("VERIFY OK: sorting collapses with length via a shift to tracking (set) errors, "
              "and CoT does not help - it hurts the small model")
        return 0
    print("VERIFY FAILED", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
