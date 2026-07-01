"""Derive the sort frontier for each (model, condition): exact-sorted accuracy by list length,
the frontier (longest list sorted at >=0.5, contiguous), how much chain-of-thought extends it,
a paired McNemar of CoT vs direct, and - the distinctive angle - how the failure mode shifts
with length, splitting errors into order errors (right numbers, wrong order = comparison) and
set errors (numbers dropped or altered = tracking). Writes bench_results/frontier.md and
curve.json. Pure derivation from results/*.jsonl; no model calls.
"""
from __future__ import annotations

import json
import math
import os
import sys
from typing import TypedDict

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from srt import frontier  # noqa: E402

MODELS = [("1.5B", "results/sr_15b.jsonl"), ("0.5B", "results/sr_05b.jsonl")]
CONDS = ["direct", "cot"]
THRESH = 0.5


class Row(TypedDict):
    model: str
    L: int
    cond: str
    idx: int
    exact: bool
    preserved: bool
    error_class: str


def load(path: str) -> list[Row]:
    return [json.loads(x) for x in open(path) if x.strip()]


def mcnemar_p(rescue: int, sabotage: int) -> float:
    n = rescue + sabotage
    if n == 0:
        return 1.0
    j = min(rescue, sabotage)
    return float(min(1.0, 2 * sum(math.comb(n, i) for i in range(j + 1)) / 2 ** n))


def acc_by_len(rows: list[Row], cond: str) -> dict[int, float]:
    out: dict[int, float] = {}
    for length in sorted({r["L"] for r in rows}):
        sub = [r for r in rows if r["cond"] == cond and r["L"] == length]
        if sub:
            out[length] = sum(1 for r in sub if r["exact"]) / len(sub)
    return out


def set_frac_by_len(rows: list[Row], cond: str) -> dict[int, float]:
    """Among ERRORS at each length, the fraction that are set errors (tracking failures)."""
    out: dict[int, float] = {}
    for length in sorted({r["L"] for r in rows}):
        errs = [r for r in rows if r["cond"] == cond and r["L"] == length
                and r["error_class"] != "correct"]
        if errs:
            out[length] = sum(1 for r in errs if r["error_class"] == "set") / len(errs)
    return out


def analyze_model(label: str, rows: list[Row]) -> dict[str, object]:
    accs = {c: acc_by_len(rows, c) for c in CONDS}
    fronts = {c: frontier(accs[c], THRESH) for c in CONDS}
    key = {(r["L"], r["idx"], r["cond"]): r["exact"] for r in rows}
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
    return {
        "label": label,
        "acc": {c: {str(k): accs[c][k] for k in accs[c]} for c in CONDS},
        "frontier": fronts, "cot_extends": fronts["cot"] - fronts["direct"],
        "cot_rescue": rescue, "cot_sabotage": sabotage,
        "mcnemar_cot_vs_direct": mcnemar_p(rescue, sabotage),
        "set_frac_direct": {str(k): v for k, v in set_frac_by_len(rows, "direct").items()},
    }


def render(r: dict[str, object]) -> list[str]:
    acc = r["acc"]
    fr = r["frontier"]
    sf = r["set_frac_direct"]
    assert isinstance(acc, dict) and isinstance(fr, dict) and isinstance(sf, dict)
    ls = sorted({int(k) for cell in acc.values() for k in cell})
    lines = [f"## {r['label']}", "", "  cond     " + "".join(f"L={x:<4}" for x in ls) + " frontier"]
    for c in CONDS:
        cell = acc[c]
        row = f"  {c:<7}  " + "".join(f"{cell.get(str(x), float('nan')):.2f}  " for x in ls)
        lines.append(row + f"  {fr[c]}")
    lines += ["",
              f"- CoT extends the sort frontier by {r['cot_extends']} (from {fr['direct']} to "
              f"{fr['cot']})",
              f"- CoT vs direct (paired): rescue {r['cot_rescue']} vs sabotage "
              f"{r['cot_sabotage']}, McNemar p={r['mcnemar_cot_vs_direct']:.4g}",
              "  direct errors that are SET errors (dropped/altered numbers) by length:",
              "    " + "  ".join(f"L{x}:{sf.get(str(x), 0.0):.2f}" for x in ls if str(x) in sf),
              ""]
    return lines


def main() -> int:
    results = []
    for label, path in MODELS:
        if not os.path.exists(path):
            print(f"MISSING {path}", file=sys.stderr)
            return 1
        results.append(analyze_model(label, load(path)))
    os.makedirs("bench_results", exist_ok=True)
    with open("bench_results/curve.json", "w") as f:
        json.dump(results, f, indent=2)
    lines = ["# sortfrontier: how long a list can a model sort, and how does it fail?", "",
             "Random integer lists (deterministic per length, identical across models and",
             "conditions). Ground truth is Python's sorted(). Frontier = longest list sorted at",
             ">=0.5, contiguous. Errors split into order errors (right numbers, wrong order) and",
             "set errors (numbers dropped or altered - a tracking failure). direct vs CoT.", ""]
    for r in results:
        lines += render(r)
    with open("bench_results/frontier.md", "w") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
