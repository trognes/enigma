#!/usr/bin/env python3
"""Does --mid-stride's cheaper sweep break more messages than more -R?

    python3 eval/mid_stride_ab.py --binary ./enigma

--mid-stride K (ENHANCEMENTS.md item 7) thins the middle wheel's start1
classes in the sweep, keeping the never-firing class and every K-th firing
one, and re-checks the dropped classes after the sweep at ring1 values
DERIVED from the winner.  With the board given that refinement loses nothing
(0 of 300 randomized trials, any K); with the board hidden it can, because
the derivation starts from the sweep's winner and a climb at a neighbouring
class does not always win.  Whether the saving, spent on restarts, pays for
that is what this measures.

  1. CALIBRATE.  Wall time per restart of the whole sweep for each arm
     against the baseline (t at -R HI minus t at -R LO, min of 2, arm order
     rotated), on fixtures of the same shape as the trials.  An arm that
     costs ratio r gets round(R / r) restarts.
  2. A/B.  A ROTOR-KEY SWEEP, since the option does nothing on the plugboard
     tier: reflector B, the true wheel order, ring0 A, start0 and the right
     wheel's ring and start given; ring1 and start1 wildcarded, which is
     what the option thins.  ~26 x (classes) keys, so a few hundred at these
     lengths -- small, and that is a limit: a wrong winner elsewhere in a
     full sweep is the stride's failure mode, and a small sweep has fewer of
     them.  10-pair board hidden, authentic HG Nord plaintext, paired (same
     ciphertext and kick seed per trial in every arm), break50, McNemar
     against the baseline.

Recipe: -c -S k4f10 -K --polish -l wehrmacht.  Nothing here uses hgnord.
"""

import argparse
import json
import multiprocessing as mp
import os
import random
import sys
import time

from climb_cut_ab import HERE, LET, RECIPE, decrypts, mcnemar, run


def fixture(corpus, L, seed):
    rng = random.Random(seed)
    pt = corpus[rng.randrange(0, len(corpus) - L):][:L]
    w = "".join(map(str, rng.sample([1, 2, 3, 4, 5], 3)))
    r = "A" + "".join(rng.choice(LET) for _ in range(2))
    g = "".join(rng.choice(LET) for _ in range(3))
    ls = list(LET)
    rng.shuffle(ls)
    pb = " ".join(ls[2 * i] + ls[2 * i + 1] for i in range(10))
    key = ["-u", "B", "-w", w, "-r", r, "-g", g]
    search = ["-u", "B", "-w", w, "-r", "A." + r[2], "-g",
              g[0] + "." + g[2]]
    return pt, key, search, pb


def arm_args(k):
    return [] if k == 1 else ["--mid-stride", str(k)]


def calibrate(binary, corpus, L, n, lo, hi, seed, strides):
    per = {k: 0.0 for k in strides}
    for f in range(n):
        pt, key, search, pb = fixture(corpus, L, seed + f)
        ct = run(binary, {}, key + ["-s", pb], pt)
        order = strides[f % len(strides):] + strides[:f % len(strides)]
        for k in order:
            best = None
            for _ in range(2):
                ts = []
                for R in (lo, hi):
                    t0 = time.perf_counter()
                    run(binary, {}, search + RECIPE + arm_args(k)
                        + ["-e", "1", "-R", str(R)], ct)
                    ts.append(time.perf_counter() - t0)
                d = (ts[1] - ts[0]) / (hi - lo)
                best = d if best is None else min(best, d)
            per[k] += best
    return {k: per[k] / per[1] for k in strides}


def trial(job):
    binary, L, seed, plan = job
    pt, key, search, pb = fixture(trial.corpus, L, seed)
    ct = run(binary, {}, key + ["-s", pb], pt)
    out = {"L": L, "seed": seed}
    for label, (k, R) in plan.items():
        got = run(binary, {}, search + RECIPE + arm_args(k)
                  + ["-e", str(seed), "-R", str(R)], ct)
        pct = sum(a == b for a, b in zip(got, pt)) / L
        out[label] = {"R": R, "pct": pct, "break": pct >= 0.5,
                      "exact": got == pt}
    return out


def init(corpus):
    trial.corpus = corpus


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--binary", required=True)
    ap.add_argument("--lengths", type=int, nargs="+", default=[80, 107, 167])
    ap.add_argument("--trials", type=int, default=1000)
    ap.add_argument("--restarts", type=int, default=8)
    ap.add_argument("--strides", type=int, nargs="+", default=[2, 3])
    ap.add_argument("--calib-fixtures", type=int, default=8)
    ap.add_argument("--calib-lo", type=int, default=4)
    ap.add_argument("--calib-hi", type=int, default=32)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--seed", type=int, default=31)
    ap.add_argument("--same-r", action="store_true",
                    help="also run each stride at the baseline's -R")
    ap.add_argument("--out", default=os.path.join(
        HERE, "results-mid-stride-ab.jsonl"))
    args = ap.parse_args()
    corpus = "".join(decrypts(os.path.join(HERE, "enigma-messages.txt"))
                     + decrypts(os.path.join(
                         HERE, "enigma-army-messages-1941.txt")))
    R = args.restarts
    strides = [1] + args.strides
    report = []
    # Every calibration first: it is the only timing in the run, so once it
    # is done the box may be shared without touching a number.
    ratios = {L: calibrate(args.binary, corpus, L, args.calib_fixtures,
                           args.calib_lo, args.calib_hi,
                           args.seed * 7919 + L, strides)
              for L in args.lengths}
    print("  calibration done", file=sys.stderr)
    with open(args.out, "w", encoding="utf-8") as fh:
        for L in args.lengths:
            ratio = ratios[L]
            plan = {"base": (1, R)}
            for k in args.strides:
                if args.same_r:
                    plan[f"s{k}@R"] = (k, R)
                plan[f"s{k}@time"] = (k, max(1, round(R / ratio[k])))
            fh.write(json.dumps({"L": L, "calibration": ratio,
                                 "plan": plan}) + "\n")
            print(f"  L={L} calibration "
                  + ", ".join(f"s{k} {ratio[k]:.3f}" for k in args.strides)
                  + f"; plan {plan}", file=sys.stderr)
            jobs = [(args.binary, L, args.seed * 100003 + L * 1009 + t, plan)
                    for t in range(args.trials)]
            with mp.Pool(args.workers, initializer=init,
                         initargs=(corpus,)) as pool:
                rs = list(pool.imap_unordered(trial, jobs, chunksize=4))
            for r in rs:
                fh.write(json.dumps(r) + "\n")
            fh.flush()
            report.append((L, ratio, plan, rs))
            print(f"  L={L} done", file=sys.stderr)

    print(f"recipe {' '.join(RECIPE)}; sweep over ring1 x start1; "
          f"baseline -R {R}; break50 counts\n")
    for L, ratio, plan, rs in report:
        n = len(rs)
        base = sum(r["base"]["break"] for r in rs)
        print(f"L={L}  n={n}  base breaks {base} ({100 * base / n:.1f}%)")
        print("  wall time per restart vs base: "
              + ", ".join(f"s{k} {ratio[k]:.3f}" for k in args.strides))
        print(f"  {'arm':<10}{'R':>5}{'breaks':>8}{'only-arm':>10}"
              f"{'only-base':>11}{'z':>7}{'exact':>7}{'mean%':>7}")
        for label, (_, Rl) in plan.items():
            br = sum(r[label]["break"] for r in rs)
            a = sum(r[label]["break"] and not r["base"]["break"] for r in rs)
            b = sum(r["base"]["break"] and not r[label]["break"] for r in rs)
            ex = sum(r[label]["exact"] for r in rs)
            mean = 100 * sum(r[label]["pct"] for r in rs) / n
            print(f"  {label:<10}{Rl:>5}{br:>8}{a:>10}{b:>11}"
                  f"{mcnemar(a, b):>+7.2f}{ex:>7}{mean:>7.1f}")
        print()


if __name__ == "__main__":
    main()
