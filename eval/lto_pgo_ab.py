#!/usr/bin/env python3
"""Does link-time or profile-guided optimisation make the binary faster?

    sh eval/lto_pgo_build.sh /tmp/lp g++
    python3 eval/lto_pgo_ab.py /tmp/lp 30

Times the binaries eval/lto_pgo_build.sh writes on the tests/bench.sh quick
tiers plus the recommended recipe (-c -S k4f10 -K --polish -f), interleaved
round-robin, order reversed on alternate reps, and reports each tier's MIN
wall time over the reps as a percentage against `plain`. `plain2` is a copy
of `plain`, so its column is the noise floor and nothing outside it means
anything.

Use many reps. On a shared box single-run times of one identical binary
were seen to spread 0.52-1.32 s, and at 9 reps the control still read
+15% on one tier; at 30 it came in at +-2.4%. tests/bench.sh cannot run this
A/B itself because it compares the working tree against a git ref, and these
variants differ in build flags, not in source.

It first checks every variant prints byte-identical output (bar the timing
and peak-memory lines) on a seeded -K run, since a build flag that changed
results would make the timing moot.
"""
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VARIANTS = ['plain', 'plain2', 'lto', 'pgo', 'ltopgo']
PT = ('THEQUICKANALYSISOFLANGUAGESTATISTICSSHOWSTHATENGLISHTEXTHASAMUCH'
      'HIGHERINDEXOFCOINCIDENCETHANRANDOMLYCHOSENLETTERSBECAUSESOMELETTERS')
E = ['-l', 'english']


def enc(binary, pt, pb):
    return subprocess.run([binary, '-i', '-u', 'B', '-w', '123', '-r', 'AAA',
                           '-g', 'AAA', '-s', pb], input=pt.encode(),
                          capture_output=True, check=True).stdout


def main():
    out, reps = sys.argv[1], int(sys.argv[2])
    os.chdir(ROOT)
    bins = {v: os.path.join(out, v) for v in VARIANTS}
    env = dict(os.environ, ENIGMA_SEED='0')
    ref = bins['plain']

    c80 = enc(ref, PT[:80], '')
    h80 = enc(ref, PT[:80], 'AB CD EF GH IJ KL')
    r10 = enc(ref, PT[:100], 'AQ BW CE DR FT GZ HU IJ KO LP')
    key = ['-u', 'B', '-w', '123', '-r', 'AAA', '-g', 'A..']
    sweep = ['-u', 'B', '-w', '...', '-g', '...']
    tiers = {
        'search': (c80, ['-q'] + sweep + ['-x', '3'] + E),
        'icscan': (c80, ['-i'] + sweep + ['-x', '3']),
        'hillclimb': (h80, ['-q', '-c'] + key + E),
        'fused': (h80, ['-f', '-c'] + key + E),
        'crib': (c80, ['-q'] + sweep + ['-x', '4', '-r', 'AAA', '--crib',
                                        'LANGUAGESTAT', '--crib-at', '19']
                 + E),
        'recipe': (r10, ['-c', '-S', 'k4f10', '-K', '--polish', '-f']
                   + key + ['-R', '2'] + E),
    }

    outputs = set()
    for v in VARIANTS:
        ct, args = tiers['recipe']
        r = subprocess.run([bins[v]] + args + ['--dump-all'], input=ct,
                           env=env, capture_output=True, check=True)
        # The run-time and peak-memory lines vary run to run even for one
        # binary; everything else must match.
        text = r.stdout + b''.join(l for l in r.stderr.splitlines(True)
                                   if not l.startswith((b'Finished in',
                                                        b'Precomputed')))
        outputs.add(text)
    print('outputs identical across variants:', len(outputs) == 1)

    best = {(t, v): float('inf') for t in tiers for v in VARIANTS}
    for rep in range(reps):
        order = VARIANTS if rep % 2 == 0 else VARIANTS[::-1]
        for t, (ct, args) in tiers.items():
            for v in order:
                t0 = time.perf_counter()
                subprocess.run([bins[v]] + args, input=ct, env=env,
                               stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL)
                best[(t, v)] = min(best[(t, v)], time.perf_counter() - t0)
        print('rep', rep + 1, 'done', file=sys.stderr, flush=True)

    print('min of %d reps, %% against plain' % reps)
    print('%-10s%11s' % ('tier', 'plain') +
          ''.join('%9s' % v for v in VARIANTS[1:]))
    for t in tiers:
        b = best[(t, 'plain')]
        print('%-10s%10.3fs' % (t, b) +
              ''.join('%+8.1f%%' % (100 * (best[(t, v)] / b - 1))
                      for v in VARIANTS[1:]))


if __name__ == '__main__':
    main()
