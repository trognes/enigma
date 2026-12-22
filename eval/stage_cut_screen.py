#!/usr/bin/env python3
"""Cut hopeless restarts between the k4 pre-pass and the f10 target stage?
A zero-code screen, against the shipped binary.

    python3 eval/stage_cut_screen.py cost      # wrong-key stage-0 share
    python3 eval/stage_cut_screen.py trials    # per-restart records
    python3 eval/stage_cut_screen.py simulate --share 80=0.34 ...

The idea: after a restart's cheap k4 stage, skip its expensive f10 stage
when the stage-0 score falls below a gate set from WRONG keys on the same
ciphertext -- the calibration --gated-cap uses. ENHANCEMENTS.md 2b already
checked the within-trial version (keep the top fraction of ONE trial's
restarts) and found ~5%, under resolution. An absolute wrong-key gate is a
different question: in a sweep nearly every restart is on a wrong key, and
even a failing restart at the true key may outscore them.

Three parts:

  cost      Seconds per restart over 676 WRONG keys (a different wheel
            order), -R HI minus -R LO so startup cancels, for -S k4 alone,
            k4f10, and k4f10 --gated-cap 200. A cut restart still pays k4,
            so share = t(k4) / t(k4f10) prices it.
  trials    Per fixture (rotor key given, 10-pair board hidden, authentic
            plaintext, the plugboard tier): -S k4 --dump-all -R R0 gives
            each restart's stage-0 board and k-score; -S k4f10 --dump-all
            -R R0, with and without --gated-cap 200, gives each restart's
            converged board. Same seed at -T 1, so dump line i is restart i
            in every run (the stage-0 board is a deterministic function of
            (key, restart) -- what --seed-dedup rests on). A restart is
            "good" when its converged board decrypts >= 50% of the letters.
            Then -S k4 -R 1 --dump-all over 676 wrong keys gives the gate's
            distribution.
  simulate  For a budget of B plain restarts, a gate at the q-th quantile
            of the wrong-key k-scores cuts a fraction q of wrong-key
            restarts, so a restart costs share + (1 - share)(1 - q) and the
            arm gets round(B / that) restarts. A trial breaks if any of its
            first R restarts is good (and, in the arm, scores at or above
            the gate). Paired McNemar against the plain B.

Approximation: --polish runs once on the best board after all restarts and
is not in the dump, so "breaks" here means a converged restart broke it --
the same for both arms. Recipe: -c -S k4f10 -K -l wehrmacht. No hgnord.
"""
import argparse
import json
import math
import multiprocessing as mp
import os
import random
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from climb_cut_ab import LET, decrypts, fixture   # noqa: E402
from restart_ladder import core_table, pct_correct  # noqa: E402

BIN = os.path.join(os.path.dirname(HERE), "enigma")
BASE = ["-c", "-K", "-l", "wehrmacht", "-T", "1"]
GC = ["--gated-cap", "200"]
ENV = dict(os.environ, ENIGMA_DATA=os.path.join(os.path.dirname(HERE),
                                                "ngrams"))
ENV.pop("ENIGMA_SEED", None)


def corpus():
    return "".join(decrypts(os.path.join(HERE, "enigma-messages.txt"))
                   + decrypts(os.path.join(
                       HERE, "enigma-army-messages-1941.txt")))


def quantile(xs, q):
    return xs[min(len(xs) - 1, int(q * len(xs)))]


def run(args, text):
    p = subprocess.run([BIN] + args, input=text, capture_output=True,
                       text=True, check=True, env=ENV)
    return p


def dump(args, text):
    rows = []
    for line in run(args + ["--dump-all"], text).stderr.splitlines():
        f = line.split()
        if f and f[0] == "dumpall":
            rows.append((float(f[4]), " ".join(sorted(f[5:]))))
    return rows


def wrong_key(key, rng):
    w = key[3]
    while True:
        w2 = "".join(map(str, rng.sample([1, 2, 3, 4, 5], 3)))
        if w2 != w:
            break
    return ["-u", "B", "-w", w2, "-r", key[5], "-g", rng.choice(LET) + ".."]


def cost(args):
    text = corpus()
    arms = {"k4": ["-S", "k4"], "plain": ["-S", "k4f10", "-f"],
            "gc": ["-S", "k4f10", "-f"] + GC}
    print(f"seconds per restart over 676 wrong keys, -R {args.hi} minus "
          f"-R {args.lo}, min of 2 reps, {args.fixtures} fixtures\n")
    for L in args.lengths:
        tot = {a: 0.0 for a in arms}
        for f in range(args.fixtures):
            pt, key, pb = fixture(text, L, args.seed * 1009 + L * 31 + f)
            ct = run(key + ["-s", pb], pt).stdout.strip()
            wk = wrong_key(key, random.Random(f))
            names = list(arms)
            order = names[f % 3:] + names[:f % 3]
            for a in order:
                best = None
                for _ in range(2):
                    ts = []
                    for R in (args.lo, args.hi):
                        t0 = time.perf_counter()
                        run(BASE + arms[a] + wk + ["-e", "1", "-R", str(R)],
                            ct)
                        ts.append(time.perf_counter() - t0)
                    d = (ts[1] - ts[0]) / (args.hi - args.lo) / 676
                    best = d if best is None else min(best, d)
                tot[a] += best
        print(f"L={L}: k4 {1e6 * tot['k4'] / args.fixtures:.0f} us, "
              f"k4f10 {1e6 * tot['plain'] / args.fixtures:.0f} us, "
              f"k4f10 gated {1e6 * tot['gc'] / args.fixtures:.0f} us; "
              f"share {tot['k4'] / tot['plain']:.3f} plain, "
              f"{tot['k4'] / tot['gc']:.3f} gated", flush=True)


def trial(job):
    L, seed, R0 = job
    pt, key, pb = fixture(trial.text, L, seed)
    ct = run(key + ["-s", pb], pt).stdout.strip()
    core = core_table(key[3], key[5], key[7], L)
    ctn = [ord(c) - 65 for c in ct]
    ptn = [ord(c) - 65 for c in pt]
    common = BASE + key + ["-e", str(seed), "-R", str(R0)]
    s0 = dump(common + ["-S", "k4"], ct)
    out = {"L": L, "seed": seed, "s0": [round(s, 4) for s, _ in s0]}
    for name, extra in (("plain", []), ("gc", GC)):
        fin = dump(common + ["-S", "k4f10", "-f"] + extra, ct)
        if len(fin) != R0 or len(s0) != R0:
            out["error"] = f"rows {len(s0)} {len(fin)}"
            return out
        out[name] = "".join("1" if pct_correct(b, ctn, core, ptn) >= 50
                            else "0" for _, b in fin)
    wk = wrong_key(key, random.Random(seed))
    wrong = sorted(s for s, _ in dump(
        BASE + ["-S", "k4"] + wk + ["-e", str(seed), "-R", "1"], ct))
    # The gate at every whole percentile, not all 676 scores: exact for any
    # two-decimal q, and a tenth of the file.
    out["wq"] = [round(quantile(wrong, k / 100), 4) for k in range(101)]
    return out


def init(text):
    trial.text = text


def trials(args):
    text = corpus()
    jobs = [(L, args.seed * 100003 + L * 1009 + t, args.restarts)
            for L in args.lengths for t in range(args.trials)]
    with open(args.out, "w", encoding="utf-8") as fh, \
            mp.Pool(args.workers, initializer=init,
                    initargs=(text,)) as pool:
        for n, r in enumerate(pool.imap_unordered(trial, jobs, chunksize=2)):
            fh.write(json.dumps(r) + "\n")
            if (n + 1) % 100 == 0:
                print(n + 1, "trials", file=sys.stderr, flush=True)




def simulate(args):
    share = {}
    for s in args.share:
        L, v = s.split("=")
        share[int(L)] = float(v)
    rows = [json.loads(l) for l in open(args.out, encoding="utf-8")]
    rows = [r for r in rows if "error" not in r]
    for base in ("plain", "gc"):
        a_of = share if base == "plain" else {
            int(s.split("=")[0]): float(s.split("=")[1])
            for s in args.share_gc}
        print(f"\n=== baseline k4f10{' --gated-cap 200' * (base == 'gc')}")
        for L in sorted({r["L"] for r in rows}):
            rs = [r for r in rows if r["L"] == L]
            a = a_of[L]
            for B in args.budgets:
                b0 = ["1" in r[base][:B] for r in rs]
                print(f"L={L} B={B} share={a:.3f}: base breaks "
                      f"{sum(b0)}/{len(rs)}")
                for q in args.quantiles:
                    R = round(B / (a + (1 - a) * (1 - q)))
                    if R > len(rs[0]["s0"]):
                        print(f"  q={q:.2f}: needs -R {R}, recorded "
                              f"{len(rs[0]['s0'])}")
                        continue
                    hit = kept = 0
                    win = lose = 0
                    for r, base_b in zip(rs, b0):
                        g = r["wq"][round(q * 100)]
                        good = [i for i in range(R) if r[base][i] == "1"]
                        surv = [i for i in good if r["s0"][i] >= g]
                        hit += len(good)
                        kept += len(surv)
                        arm_b = bool(surv)
                        win += arm_b and not base_b
                        lose += base_b and not arm_b
                    z = 0.0 if win + lose == 0 else \
                        (win - lose) / math.sqrt(win + lose)
                    print(f"  q={q:.2f} -R {R:3d}: breaks "
                          f"{sum(b0) + win - lose} (+{win} -{lose}, "
                          f"z={z:+.2f}); good restarts kept "
                          f"{kept}/{hit} ({100 * kept / max(1, hit):.0f}%)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["cost", "trials", "simulate"])
    ap.add_argument("--lengths", type=int, nargs="+", default=[80, 107, 167])
    ap.add_argument("--trials", type=int, default=600)
    ap.add_argument("--restarts", type=int, default=100)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--seed", type=int, default=149)
    ap.add_argument("--fixtures", type=int, default=6)
    ap.add_argument("--lo", type=int, default=1)
    ap.add_argument("--hi", type=int, default=5)
    ap.add_argument("--out", default=os.path.join(
        HERE, "results-stage-cut.jsonl"))
    ap.add_argument("--share", nargs="*", default=[],
                    help="L=share of a wrong-key restart spent in k4, plain")
    ap.add_argument("--share-gc", nargs="*", default=[],
                    help="the same under --gated-cap 200")
    ap.add_argument("--budgets", type=int, nargs="+", default=[16, 32])
    ap.add_argument("--quantiles", type=float, nargs="+",
                    default=[0.5, 0.7, 0.8, 0.9, 0.95])
    args = ap.parse_args()
    {"cost": cost, "trials": trials, "simulate": simulate}[args.mode](args)


if __name__ == "__main__":
    main()
