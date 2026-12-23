#!/usr/bin/env python3
"""--tune-phase's duplicate-phase skip: identity and speed, one binary.

    python3 eval/tune_phase_dedup_ab.py [REPS]

The phase scan (tune_phase() in src/search.cc) scores all 26 x 26 middle and
right phase pairs with the board frozen. With the offsets held, a pair
reaches the decode only through WHERE the middle and left wheels step, and a
short message leaves many pairs with the same step events -- so the scan now
skips a pair whose events match one already scored that round.
$ENIGMA_TP_DEDUP=0 turns the skip off, so both paths run from one binary.

IDENTITY: every cell runs the recommended recipe with the board hidden and
--dump-all on, skip on and off, and compares everything but the
plugboards-scored, timing and memory lines. Lengths 60..400, single- and
two-notch wheels, Norway and M4, --tune-phase 1 and 2.

SPEED: min wall time of REPS interleaved runs per arm (default 5), one
fixture per length. Byte-identical output, so wall time per run is a fair
comparison -- the climbs are the same climbs.
"""
import os
import re
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIN = os.path.join(ROOT, "enigma")
BOARD = "AQ BW CE DR FT GZ HU IJ KO LP"
RECIPE = ["-c", "-S", "k4f10", "-K", "-f", "-l", "wehrmacht"]


def corpus():
    out = []
    for name in ("enigma-army-messages-1941.txt", "enigma-messages.txt"):
        text = open(os.path.join(ROOT, "eval", name), encoding="utf-8").read()
        for blk in text.split("### Message ")[1:]:
            m = re.search(r"^DECRYPT:(.*?)(?=^[A-Z][A-Z ]*:|\Z)", blk,
                          re.S | re.M)
            if m:
                out.append(re.sub(r"[^A-Z]", "", m.group(1)))
    return "".join(out)


def run(args, text, dedup, seed="3"):
    env = dict(os.environ, ENIGMA_SEED=seed, ENIGMA_TP_DEDUP=dedup,
               ENIGMA_DATA=os.path.join(ROOT, "ngrams"))
    return subprocess.run([BIN] + args, input=text, capture_output=True,
                          text=True, env=env)


def wildcard(key):
    """The middle and right ring and start wildcarded, as --tune-phase
    requires; M4's four-character settings keep the Greek wheel's too."""
    key = list(key)
    n = 4 if "-4" in key else 3
    for flag in ("-r", "-g"):
        i = key.index(flag)
        key[i + 1] = key[i + 1][:n - 2] + ".."
    return key


def scored(err):
    m = re.search(r"scored (\d+) plugboards", err)
    return int(m.group(1)) if m else None


CELLS = [
    (60, ["-u", "B", "-w", "123", "-r", "ADF", "-g", "QWE"]),
    (107, ["-u", "C", "-w", "254", "-r", "BKZ", "-g", "XYA"]),
    (200, ["-u", "B", "-w", "176", "-r", "AMN", "-g", "LPQ"]),
    (400, ["-u", "B", "-w", "682", "-r", "AZC", "-g", "DEF"]),
    (150, ["-n", "-w", "413", "-r", "AQB", "-g", "RTZ"]),
    (120, ["-4", "-u", "b", "-w", "B312", "-r", "AADF", "-g", "KQWE"]),
]
SPEED = [(107, ["-u", "B", "-w", "254", "-r", "BKZ", "-g", "XYA"]),
         (200, ["-u", "B", "-w", "176", "-r", "AMN", "-g", "LPQ"]),
         (400, ["-u", "B", "-w", "312", "-r", "AZC", "-g", "DEF"])]


def main():
    reps = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    text = corpus()
    keep = re.compile(r"^(Analysed|Finished|Precomputed)")
    print("IDENTITY (skip on vs ENIGMA_TP_DEDUP=0, --dump-all, board hidden)")
    bad = 0
    for L, key in CELLS:
        pt = text[500:500 + L]
        ct = run(["-i"] + key + ["-s", BOARD], pt, "1").stdout
        for tp in ("1", "2"):
            args = RECIPE + wildcard(key) + ["-R", "1", "--tune-phase", tp,
                                             "--dump-all"]
            on, off = run(args, ct, "1"), run(args, ct, "0")
            same = ([l for l in (on.stdout + on.stderr).splitlines()
                     if not keep.match(l)]
                    == [l for l in (off.stdout + off.stderr).splitlines()
                        if not keep.match(l)])
            bad += not same
            a, b = scored(on.stderr), scored(off.stderr)
            print(f"  L={L:3d} {' '.join(key[:2]):8s} --tune-phase {tp}: "
                  f"{'same' if same else 'DIFFERENT'}; plugboards scored "
                  f"{a} against {b} ({100 * (a / b - 1):+.1f}%)")
    print(f"  {len(CELLS) * 2} cells, {bad} differing\n")
    print(f"SPEED (min of {reps} interleaved runs, --tune-phase 2, -R 1)")
    for L, key in SPEED:
        pt = text[500:500 + L]
        ct = run(["-i"] + key + ["-s", BOARD], pt, "1").stdout
        args = RECIPE + wildcard(key) + ["-R", "1", "--tune-phase", "2"]
        best = {"1": float("inf"), "0": float("inf")}
        for rep in range(reps):
            for d in (("1", "0") if rep % 2 == 0 else ("0", "1")):
                t0 = time.perf_counter()
                run(args, ct, d)
                best[d] = min(best[d], time.perf_counter() - t0)
        print(f"  L={L:3d}: off {best['0']:.2f} s, on {best['1']:.2f} s, "
              f"{100 * (best['1'] / best['0'] - 1):+.1f}%")


if __name__ == "__main__":
    main()
