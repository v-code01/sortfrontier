"""Sweep exact list-sorting accuracy over list length and condition (direct vs chain-of-thought)
for one model. Lists are generated deterministically per length, so every model and condition
sees identical inputs and CoT-vs-direct is paired. Ground truth is Python's sorted(); the model
output is parsed and scored, with each result classified as correct, an order error (same
numbers, wrong order), or a set error (numbers dropped or altered). No judge. Writes
results/<model>.jsonl.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from srt import classify_error, gen_lists, is_sorted_exact, multiset_preserved, parse_nums  # noqa: E402

_SYS = {
    "direct": ("Sort the numbers in ascending order. Reply with only the sorted numbers "
               "separated by spaces, nothing else."),
    "cot": ("Sort the numbers in ascending order. Think step by step, then write the final "
            "sorted list on the last line as space-separated numbers."),
}
_MAXTOK = {"direct": 64, "cot": 384}


def ask(url: str, model: str, cond: str, nums: list[int]) -> list[int]:
    payload = json.dumps({"model": model,
                          "messages": [{"role": "system", "content": _SYS[cond]},
                                       {"role": "user", "content": " ".join(map(str, nums))}],
                          "temperature": 0.0, "max_tokens": _MAXTOK[cond], "seed": 1}).encode()
    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            j = json.loads(r.read())
        return parse_nums(str(j["choices"][0]["message"]["content"]))
    except Exception:  # noqa: BLE001
        return []


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", default="8081")
    ap.add_argument("--model", default="qwen-sr")
    ap.add_argument("--n", type=int, default=40)
    ap.add_argument("--lengths", default="3,5,8,12,16")
    ap.add_argument("--seed", type=int, default=20260710)
    ap.add_argument("--concurrency", type=int, default=6)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    url = f"http://127.0.0.1:{args.port}/v1/chat/completions"
    lengths = [int(x) for x in args.lengths.split(",")]
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    jobs = []
    for length in lengths:
        for i, lst in enumerate(gen_lists(length, args.n, args.seed)):
            for cond in ("direct", "cot"):
                jobs.append((length, cond, i, lst))

    def run(job: tuple[int, str, int, list[int]]) -> dict[str, object]:
        length, cond, i, lst = job
        out = ask(url, args.model, cond, lst)
        return {"model": args.model, "L": length, "cond": cond, "idx": i, "inp": lst,
                "out": out, "exact": is_sorted_exact(out, lst),
                "preserved": multiset_preserved(out, lst),
                "error_class": classify_error(out, lst)}

    with ThreadPoolExecutor(max_workers=args.concurrency) as pool, \
            open(args.out, "w", buffering=1) as f:
        for c, row in enumerate(pool.map(run, jobs)):
            f.write(json.dumps(row) + "\n")
            if (c + 1) % 100 == 0:
                print(f"  {args.model} {c + 1}/{len(jobs)}", flush=True)
    print(f"# SWEEP_DONE {args.model}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
