#!/usr/bin/env python3
"""Would a --ring-stride for the MIDDLE wheel lose the key?  (ENHANCEMENTS.md
item 7; a screen, no C changes.)

    python3 eval/mid_stride_screen.py [TRIALS] [SEED]

With ring1 and start1 both wildcarded, the middle-wheel collapse (§7.12)
already keeps one start1 per STEPPING CLASS: start1 values that, with ring1
chosen to hold the true offset, step the middle and left wheels at the same
places and so decode identically. The proposed stride keeps only every K-th
class, ordered by when the left wheel first steps, and would leave the rest
to a refinement pass around the coarse winner -- the shape --ring-stride has
for the right wheel.

The refinement can only finish what the coarse pass started: the coarse
winner has to be the true key's neighbourhood. When the stride drops the
true class, the nearest kept classes decode with the left wheel stepping at
the wrong place -- a window of letters, ~26 per class of distance, with the
left wheel's offset one off -- and the question is whether a plugboard climb
there still recovers the message.

Per trial (authentic plaintext, random key, 10-pair board hidden, recipe
-c -S k4f10 -K --polish -f -l wehrmacht -R 8):
  * group the 26 start1 values (ring1 holding the true offset) by their exact
    stepping events, order the classes by first left step;
  * for K = 2 and 3, is the true class kept? If not, climb at each kept
    neighbour's representative and keep the best by score;
  * compare with the climb at the true key: break50 (>= 50% of letters
    right against the true plaintext) and mean %-correct.

The neighbour's decrypt cannot be fully right even with the true board -- the
window is wrong by construction -- so its ceiling is below 100%; break50 is
the measure that matters, since a coarse winner that reads is what the
refinement needs.
"""
import json
import multiprocessing as mp
import os
import random
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from climb_cut_ab import LET, decrypts, fixture   # noqa: E402

BIN = os.path.join(os.path.dirname(HERE), "enigma")
RECIPE = ["-c", "-S", "k4f10", "-K", "--polish", "-f", "-l", "wehrmacht",
          "-R", "8", "-T", "1"]
NOTCH = ["Q", "E", "V", "J", "Z", "MZ", "MZ", "MZ"]
ENV = dict(os.environ, ENIGMA_DATA=os.path.join(os.path.dirname(HERE),
                                                "ngrams"))


def events(w1, w2, g1, g2, L):
    """Stepping events, as src/machine.cc's step_events(): (i, left)."""
    out = []
    for i in range(L):
        if chr(65 + g1) in NOTCH[w1]:
            out.append((i, 1))
            g1 = (g1 + 1) % 26
        elif chr(65 + g2) in NOTCH[w2]:
            out.append((i, 0))
            g1 = (g1 + 1) % 26
        g2 = (g2 + 1) % 26
    return tuple(out)


def classes(key, L):
    """start1 values grouped by stepping class, ordered by first left step."""
    w = key[3]
    w1, w2 = int(w[1]) - 1, int(w[2]) - 1
    g2 = ord(key[7][2]) - 65
    groups = {}
    for s1 in range(26):
        groups.setdefault(events(w1, w2, s1, g2, L), []).append(s1)

    def first_left(ev):
        lefts = [i for i, f in ev if f]
        return lefts[0] if lefts else L
    order = sorted(groups.items(), key=lambda kv: (first_left(kv[0]),
                                                   min(kv[1])))
    return [sorted(v) for _, v in order]


def climb(key, ct, pt, seed):
    env = dict(ENV, ENIGMA_SEED=str(seed))
    p = subprocess.run([BIN] + RECIPE + key + ["--dump-all"], input=ct,
                       capture_output=True, text=True, env=env)
    best = max((float(l.split()[4]) for l in p.stderr.splitlines()
                if l.startswith("dumpall")), default=-1e9)
    got = p.stdout.strip()
    pct = sum(a == b for a, b in zip(got, pt)) / len(pt)
    return pct, best


def at_start1(key, s1):
    """The key with start1 = s1 and ring1 moved to hold the offset."""
    r, g = key[5], key[7]
    o1 = (ord(g[1]) - ord(r[1])) % 26
    r1 = (s1 - o1) % 26
    k = list(key)
    k[5] = r[0] + chr(65 + r1) + r[2]
    k[7] = g[0] + chr(65 + s1) + g[2]
    return k


def kept(ncls, K, keep_last):
    """Ranks the coarse pass keeps. keep_last always keeps the final class --
    the start1 values whose middle wheel never reaches its notch, which is
    where the true key sits most of the time -- and strides the rest."""
    if keep_last:
        return {r for r in range(ncls - 1) if r % K == 0} | {ncls - 1}
    return {r for r in range(ncls) if r % K == 0}


def trial(job):
    L, seed = job
    pt, key, pb = fixture(trial.text, L, seed)
    ct = subprocess.run([BIN] + key + ["-s", pb], input=pt,
                        capture_output=True, text=True,
                        env=ENV).stdout.strip()
    cls = classes(key, L)
    g1 = ord(key[7][1]) - 65
    true_rank = next(i for i, c in enumerate(cls) if g1 in c)
    out = {"L": L, "seed": seed, "nclass": len(cls), "rank": true_rank}
    out["true"] = climb(key, ct, pt, seed)
    cache = {}
    for name, K, kl in (("K2", 2, False), ("K3", 3, False),
                        ("L2", 2, True), ("L3", 3, True)):
        keep = kept(len(cls), K, kl)
        out[name + "_keys"] = len(keep)
        if true_rank in keep:
            out[name] = None             # the true class is kept: no loss
            continue
        # the nearest kept class on each side
        lo = max((r for r in keep if r < true_rank), default=None)
        hi = min((r for r in keep if r > true_rank), default=None)
        best = None
        for nb in (lo, hi):
            if nb is None:
                continue
            if nb not in cache:
                cache[nb] = climb(at_start1(key, cls[nb][0]), ct, pt, seed)
            r = cache[nb]
            if best is None or r[1] > best[1]:
                best = r
        out[name] = best
    return out


def init(text):
    trial.text = text


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 200
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 173
    text = "".join(decrypts(os.path.join(HERE, "enigma-messages.txt"))
                   + decrypts(os.path.join(HERE,
                                           "enigma-army-messages-1941.txt")))
    jobs = [(L, seed * 100003 + L * 1009 + t)
            for L in (80, 107, 167) for t in range(n)]
    with mp.Pool(4, initializer=init, initargs=(text,)) as pool:
        rows = list(pool.imap_unordered(trial, jobs, chunksize=2))
    with open(os.path.join(HERE, "results-mid-stride-screen.jsonl"), "w",
              encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")
    print(f"{n} trials per length, seed {seed}; true rotor key, board hidden,"
          f" -R 8. break50 = >= 50% of letters right.\n")
    for L in (80, 107, 167):
        rs = [r for r in rows if r["L"] == L]
        ncl = sum(r["nclass"] for r in rs) / len(rs)
        tb = sum(r["true"][0] >= 0.5 for r in rs)
        print(f"L={L}: {ncl:.1f} classes on average; true key breaks "
              f"{tb}/{len(rs)}")
        for name, label in (("K2", "stride 2"), ("K3", "stride 3"),
                            ("L2", "keep-last, stride 2"),
                            ("L3", "keep-last, stride 3")):
            drop = [r for r in rs if r[name] is not None]
            nb = sum(r[name][0] >= 0.5 for r in drop)
            tb_d = sum(r["true"][0] >= 0.5 for r in drop)
            lost = sum(r["true"][0] >= 0.5 and r[name][0] < 0.5
                       for r in drop)
            gained = sum(r["true"][0] < 0.5 and r[name][0] >= 0.5
                         for r in drop)
            save = (sum(r["nclass"] for r in rs)
                    / sum(r[name + "_keys"] for r in rs))
            print(f"  {label:20s}: {save:.2f}x fewer keys; true class "
                  f"dropped in {len(drop):3d}/{len(rs)}; breaks there "
                  f"{tb_d} -> {nb} (lost {lost}, gained {gained}); overall "
                  f"{tb} -> {tb - lost + gained}")

if __name__ == "__main__":
    main()
