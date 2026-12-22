#!/usr/bin/env python3
"""Summarise the --stage-cut end-to-end A/B (ENHANCEMENTS.md item 26).

    python3 eval/stage_cut_ab_report.py eval/results-stage-cut-ab-L*.jsonl

Each file is one length from eval/climb_cut_ab.py, run with
--fixed gatedcap@16 gcsc30@R, where R matches --gated-cap 200 -R 16 on the
wrong-key cost per restart (eval/results-stage-cut-wrongkey.txt). Reports
break50 (>= 50% of letters), exact recovery and mean %-correct per arm, and
paired McNemar z for the cut against --gated-cap alone -- the comparison
that decides -- and for each against the plain recipe.
"""
import json
import math
import sys


def mcnemar(rows, a, b, key):
    wa = sum(1 for r in rows if r[a][key] and not r[b][key])
    wb = sum(1 for r in rows if r[b][key] and not r[a][key])
    z = 0.0 if wa + wb == 0 else (wa - wb) / math.sqrt(wa + wb)
    return wa, wb, z


def main():
    pooled = {"win": 0, "lose": 0}
    for path in sys.argv[1:]:
        lines = [json.loads(l) for l in open(path, encoding="utf-8")]
        plan = lines[0]["plan"]
        rows = [r for r in lines[1:] if "seed" in r]
        L = rows[0]["L"]
        gc = next(k for k in plan if k.startswith("gatedcap@"))
        sc = next(k for k in plan if k.startswith("gcsc30@"))
        print(f"L={L}: {len(rows)} paired trials")
        for k in ("base", gc, sc):
            n = len(rows)
            b = sum(r[k]["break"] for r in rows)
            e = sum(r[k]["exact"] for r in rows)
            m = 100.0 * sum(r[k]["pct"] for r in rows) / n
            print(f"  {k:14s} -R {plan[k][1]:2d}: break50 {b:4d}  "
                  f"exact {e:4d}  mean {m:5.1f}%")
        for a, b in ((sc, gc), (gc, "base"), (sc, "base")):
            wa, wb, z = mcnemar(rows, a, b, "break")
            print(f"  {a} vs {b}: +{wa} -{wb}, z = {z:+.2f}")
        wa, wb, _ = mcnemar(rows, sc, gc, "break")
        pooled["win"] += wa
        pooled["lose"] += wb
    w, l = pooled["win"], pooled["lose"]
    z = 0.0 if w + l == 0 else (w - l) / math.sqrt(w + l)
    print(f"pooled, stage cut vs --gated-cap alone: +{w} -{l}, z = {z:+.2f}")


if __name__ == "__main__":
    main()
