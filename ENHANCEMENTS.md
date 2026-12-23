# ENHANCEMENTS.md — the open issues

What is still worth doing. Everything else — how each of these was arrived at,
what was tried and measured down, and the pitfalls list — is history and lives
in `archived/`, chiefly `archived/IMPROVEMENTS.md` (open work and pitfalls as of
archiving), `archived/PERFORMANCE.md` (every measurement), `archived/cribs.md`
(the crib programme) and `archived/refinement.md` (the derived `--ring-stride`
refinement). **`archived/` is read-only** — cite it by section, never edit it.

**Where things stand.** The tool is correct, warning-free under the project's
flag set on g++ and clang, clean under ASan/UBSan/TSan/valgrind/cppcheck/
clang-tidy, multi-threaded, and supports standard / Norway / M4. Nothing below
is a known bug. Two measurements frame the list and both say the same thing —
**there is little apparent headroom left**, though neither is a proof and this
conclusion has been drawn before and been wrong:

- **Search looks compute-bound.** Essentially every miss on the
  plugboard-recovery tier is a *search* failure, and the exact-recovery curve is
  still climbing at `-R 256`. No truth-free way to exploit the restart
  population is known, so raw `-R` bought with `-T` remains the dependable
  lever.
- **Scoring looks near its ceiling.** The discrimination floor is ~1% at L40–60
  and ~0 beyond, and the residue at L40 is information rather than model —
  unicity distance is ≈25 characters. But this was the stated position
  immediately before `-f` shipped and gained +3.0–4.4pp, so treat "no headroom"
  as a prior, not a finding.

Recommended recipe: `-c -S m4f10 -J --polish -f -l <lang> -T <cores> -R <high>`.

---

## Search and scoring

**1. ILS with incumbent-walk acceptance.** Nominally open, a long shot:
converged boards are *scattered* rather than clustered near the truth, and
clustering is the structure ILS would need. → `archived/IMPROVEMENTS.md` §2.

**2. Scoring failures on REAL TRAFFIC are not narrow — the "5–10% at L40, 0
elsewhere" figure is an ENGLISH-PROSE number.** This item used to read that the
only observed scoring failures sit at the identifiability floor, so
length-sensitive scoring could only help at L ≲ 40 and the payoff is small.
That conclusion rests on `make crackquality`, whose corpus is 477 characters of
**English prose**, and it does not survive the swap to authentic telegraphic
German. Same harness, same model, same everything but the plaintext
(`eval/joint_score_gain.py`, 200 trials, `-q`, L = 40):

| plaintext | search fail | **scoring fail** |
|---|---:|---:|
| English prose (`-q -l english`) | 100.0% | **0.0%** |
| authentic telegraphic German (`-q -l wehrmacht`) | 44.0% | **56.0%** |

**A SECOND variable moves it too: search strength.** A stronger climb converts
search failures into scoring failures, because it reaches boards a weak climb
never found and those boards overfit. On the same German corpus at L = 40,
`-q` gives 56% scoring failures and the recommended `-f -S i4f10 -J --polish`
gives **90%**; on the English corpus, adding `-J --polish -R 8` to `-q` moves
crackquality's own split from 0% to 2%. So "how much of the residual is
scoring" is a property of the corpus AND the search, not of the message length
alone, and any single number for it needs both stated.

Why this matters: telegraphic German is flatter to score than prose — X
separators, spelled-out numbers, a small vocabulary — so the true plaintext
stands less far above a wrong decrypt. At 40 letters with ten plugs the climb
is fitting ~10 free parameters to 40 characters, and on that corpus it usually
wins. The conclusion that discrimination "has essentially no ceiling left to
recover" is therefore a statement about English prose.

**It is not a dead end, because §3a shows the fix.** A second message on the
same day key overturns essentially all of them — see the table there.
→ `archived/IMPROVEMENTS.md` §2, §4; `eval/results-joint-score-gain.txt`.

### 2a. Alternatives to IC for the PRE-PASS — part measured, part still plan

The staged climb opens with a low-order stage (`--score i4f10` / `m4f10`) whose
job is to steer the first few plugs into a good basin. **This section was
written as a pure PLAN and is now part measurement — check each experiment's
own status line before citing it:**

| | experiment | status |
|---|---|---|
| **A** | model versus cap | **measured** — model dominates cap 4× at L = 167 |
| **B** | cap sweep | **blocked** — the IC pre-pass cap is inert in 1…4 |
| **C** | third-moment coincidence Σf³ | **measured down** — never built |
| **D** | best-of-two seeds per restart | **answered by F** — see F |
| **E** | fuse mono and IC (`-S k`) | **measured, adopted** — see its note |
| **F** | many cheap seeds, promote a subset | **measured down** |

Effect sizes carrying a CI are measurements; the rest is arithmetic on corpus
statistics, kept because it is the design record.

**What is already settled, and should not be re-derived.** IC versus mono is
measured and length-dependent (mono leans at L = 60, IC wins by 2.81pp at
L = 167, indistinguishable at 107). A **bigram** pre-pass measured much worse
than IC. **χ²** lost to IC as the `-F` tier-1 model. Extra stages after IC add
little.

**The constraint a pre-pass model must satisfy is robustness to a very high
letter-error rate**, not smoothness. At cap 4 against ten true plugs most
positions still decrypt wrong, and a contiguous quadgram is destroyed by any
one wrong letter inside it — so ordered n-gram models have almost no signal
there. IC and mono survive because they are order-free. That is the likeliest
reason bigram already lost: brittle without being much stronger.

**A structural asymmetry worth naming.** Decryption is `p = S[core(S[c])]`, so
toggling a plug changes both the core's input and a *relabeling* of the output.
**IC is invariant under relabeling the output**, so it responds to only half of
what a move does. That is simultaneously why its surface is clean — no gradient
from a cosmetic permutation — and why it is weak. Mono and χ² see both halves:
more signal, and more to overfit. The evidence on which matters is mixed (χ²
lost in one context, mono is competitive in another), so this is a hypothesis
to test, not a finding.

**The untried candidate is a HIGHER-ORDER coincidence.** IC is Σf², the
pair-coincidence rate; nothing forces order 2. Over the 6119 letters of the 52
corpus decrypts, contrast against the flat null:

| statistic | corpus | flat | contrast |
|---|---:|---:|---:|
| Σf² (IC) | 0.0571 | 0.0385 | 1.49× |
| Σf³ | 0.00422 | 0.00148 | **2.85×** |
| Σf⁴ | 0.00037 | 0.00006 | 6.44× |

Contrast alone proves nothing, since higher moments are noisier. The comparison
that matters is **event counts at operational length**, here L = 60:

| statistic | comparisons | expected (flat) | corpus | excess/√exp |
|---|---:|---:|---:|---:|
| IC | 1 770 pairs | 68 | 101 | ~4.0 |
| Σf³ | 34 220 triples | 51 | 144 | **~13** |
| digraphic IC | 1 711 bigram pairs | 2.5 | 9.0 | ~4.0 |

**That ~13 is a naive UPPER BOUND**, and a first probe says it is worse than
that — see the next paragraph. The closed form the pre-flight check uses rests
on pair-coincidence indicators being *exactly* uncorrelated under a uniform
null (the shared-index covariance `Σp³ − (Σp²)²` vanishes); that property does
**not** extend to triples, which are positively correlated, so the true
variance is higher by an unknown factor.

**MEASURED, and it deflates the idea: `z` is the wrong summary here.** 2000
random 60-letter corpus windows against 2000 uniform-random texts, unbiased
falling-factorial estimators:

| k | German | uniform | z | German over the null's 95th pct |
|---:|---:|---:|---:|---:|
| 2 (IC) | 5.99e-02 | 3.87e-02 | 4.47 | **91.5%** |
| 3 | 4.57e-03 | 1.47e-03 | 5.75 | 91.0% |
| 4 | 3.89e-04 | 5.52e-05 | 6.86 | 82.3% |
| 5 | 3.40e-05 | 2.12e-06 | 8.12 | 68.8% |

**`z` rises monotonically with `k` while the actual separation peaks at k = 2–3
and then collapses.** The columns disagree because the null grows badly
right-skewed as `k` rises, so a mean shift of many "sd" stops implying the
distributions come apart. That is the same failure `--confidence` already
documents for IC itself (6.1σ observed against 4.4 predicted, because IC's null
is a quadratic form in the histogram rather than a sum over positions). Higher
moments make it worse. **On the metric that is not fooled, Σf³ is level with
plain IC and k ≥ 4 is clearly worse.**

**This does not settle it, in either direction.** German-versus-uniform is the
easy case, and a climb does not detect against a null — it *orders boards*. The
decisive question stays the one in step C1 below: does the statistic separate
`j` correct plugs from `j+1`? But the case for building the token is much
weaker than the contrast table alone suggests, and k ≥ 4 can be dropped now.

**Digraphic IC is a trap, and the reason is granularity rather than
discriminability.** Its contrast beats IC's, but it rests on about **nine
events** at L = 60. A plug toggle either creates a bigram coincidence or does
not, so the surface is a coarse step function — disqualifying for a hill-climb
whatever its separation. That is the same sparsity that presumably sank the
bigram pre-pass, and it is why this one is planned *not* to be built.

**Σf³ would be nearly free.** The fused scorer already accumulates the 26-bin
letter histogram for IC, so the extra cost is 26 multiplies per scored board,
and `ENIGMA_IC_BLEND` shows the blend machinery already exists.

#### The experiments, cheapest first

**A. Model versus cap — needs NO code, and is the gap that matters most.**
Nobody has isolated whether a pre-pass earns its keep because the *model*
differs from the target or merely because the *cap* is tight. `-S f4f10` parses
and runs today, and `eval/prepass_ab.py --arms` is a **paired two-arm**
harness (`nargs=2`), so this is a small set of pairwise A/Bs rather than one
four-way run:

| pair | what it prices |
|---|---|
| `f10` vs `f4f10` | the CAP alone — same model both sides |
| `f4f10` vs `i4f10` | the MODEL alone — same cap both sides |
| `i4f10` vs `m4f10` | already measured, the continuity check |

Run at L = 60 and L = 167, the two ends of the known IC/mono crossover.

**MEASURED, and the model wins by 4× — plus a trap worth knowing about**
(2000 paired trials per cell, `-R 8`, `eval/results-prepass-model-vs-cap.txt`):

| | L = 60 | L = 167 |
|---|---|---|
| `f10` → `f4f10` (the **cap**) | −0.87pp, ns | **−4.36pp** |
| `f4f10` → `i4f10` (the **model**) | −0.31pp, ns | **−17.84pp** |
| `i4f10` → `m4f10` (continuity) | −2.21pp (mono ahead) | +3.86pp (IC ahead) |

**The pre-pass is not a cap effect**, which is what this was run to rule out
before spending effort on experiment E — the model channel is worth 17.84pp
against the cap's 4.36pp at L = 167, with `score_iter` matched within 3% on the
model row.

**`-S f4f10` is a trap**: using the target model as the pre-pass costs 17.84pp,
six times what the entire IC-versus-mono question is worth. §6.10's mechanism
taken to its limit — sharper models "over-commit and lose at low R" and `-f` is
the sharpest available. **Invisible at L = 60** (−0.31pp: sixty letters is too
little for `-f`'s n-gram half to say anything at four plugs, so `f4`
degenerates to IC) and severe at operational length, which is the worst
possible place for it to hide.

**The continuity arm did double duty.** It reproduces the documented crossover
and sharpens it — CLAUDE.md has mono +1.77pp at L = 60 with the CI spanning
zero and IC +2.81pp at 167; this reads +2.21pp (p = 0.015) and +3.86pp
(p = 0.000). Both ends now significant. It also proves the two L = 60 nulls are
genuine: the same length and trial count resolves 2.21pp, so the instrument is
not blind there, the cap simply does not move it.

**The cap row was challenged and survived.** `f10` and `f4f10` differ by *two*
things — the cap, and being a two-stage schedule — so labelling that row "the
cap" assumes the extra stage is free. It is: `f10` vs `f10f10` reads +0.00pp,
CI [+0.00, +0.00], zero discordant, because a converged stage re-converges
immediately. The −4.36pp is the cap.

**Not settled: only `-R 8` was run.** §6.10 established the pre-pass ordering is
restart-budget-dependent, so none of this should be assumed to hold at the high
`-R` the restart ladder now recommends — the `f4` trap in particular might
soften where many restarts can recover from over-commitment.

**B. Cap sweep — BLOCKED AS DESIGNED; the IC pre-pass cap is inert.** The plan
was `i1f10` … `i6f10` against the `i4f10` default. The first cell killed it:

| | diff | CI | discordant |
|---|---:|---|---:|
| `i1f10` vs `i4f10` | +0.00pp | [−0.00, +0.01] | **0 of 2000** |

Identical exact recovery (1569 both) and `score_iter` within 0.01% — caps 1 and
4 on an IC pre-pass run the *same search*, trial for trial, so sweeping them
measures nothing.

**Why, and it is documented.** Without `-M` the cap is only a *growth ceiling* —
at or over it, adds are blocked but count-preserving moves are not — and the
default `--random 10` kick starts every restart at ten plugs, so a tight cap
has nothing to block. That is CLAUDE.md's "flat plateau … `-M` is what makes a
tight cap bite", and it should have been read before the sweep was launched.

**The cap is not inert in general**, so do not over-correct: `i1f10` vs `if10`
(uncapped) *does* differ (41 discordant of 200, 20% more `score_iter`), and
final plug counts at `-R 4` are `f4` → 7, `f10` → 10, `i4` → 8, `i10` → 10. The
grip is model-dependent and simply absent in 1…4 for IC.

**To ask the intended question** the cap has to bite: add `-M`, or use a kick
smaller than the cap. Both move off the recommended recipe, so it is a
deliberate choice rather than a default. **Unresolved:** why caps 1 and 4 give
identical results *through* an IC pre-pass when as sole stages they converge on
different plug counts — the following `f10` stage erases that difference, yet
the pre-pass *model* survives the same stage with a 17.84pp effect.

**C. Third-moment coincidence — MEASURED DOWN, do not build the token.** The
offline gate ran and Σf³ failed it (`eval/coincidence_order_probe.py`, results
in `eval/results-coincidence-order.txt`).

**The gate was the right test because contrast is not the right test.**
Separation from a uniform null measures *detection* — is this text German? A
pre-pass does not detect, it **orders boards**: at each step it must rank a
board with one more CORRECT plug above one with one more WRONG plug. So the
probe builds boards with `n` plugs of which `c` are correct (`n` = 1…4, the
cap) and reports `AUC = P(the statistic ranks c+1 above c)`, 6000 draws per
cell — exactly the comparison the climb makes.

Mean AUC over the ten (n, c) cells:

| | L = 40 | L = 60 | L = 100 |
|---|---:|---:|---:|
| IC (Σf²) | **0.543** | **0.561** | **0.593** |
| Σf³ | 0.539 | 0.560 | 0.591 |
| mono | 0.563 | 0.572 | 0.591 |

**Σf³ is at or below IC in all thirty cells.** No length, plug count or `c`
where the third moment orders boards better. Separated by `c` — which correct
plug is being added, averaged over the board sizes that reach it — the same
holds in all twelve cells, and the gap *widens* with `c`:

| → c | L = 40 | L = 60 | L = 100 |
|---:|---|---|---|
| 1 | .528 / .524 / **.541** | .545 / .544 / **.551** | **.569** / .568 / .565 |
| 2 | .543 / .540 / **.566** | .564 / .562 / **.567** | **.597** / .595 / .593 |
| 3 | .561 / .558 / **.585** | .578 / .577 / **.597** | .611 / .607 / **.616** |
| 4 | .568 / .561 / **.600** | .585 / .584 / **.618** | .637 / .632 / **.637** |

(ic / cc3 / mono.) **At `c` = 0 the question changes**, since there is no
`c` = −1 to climb from: it asks whether a statistic prefers a board carrying
*wrong* plugs to the empty board. AUC of `n` wrong plugs against no plugs:

| wrong plugs | L = 40 | L = 60 | L = 100 |
|---:|---|---|---|
| 1 | .493 / .495 / .490 | .492 / .491 / .487 | .487 / .489 / .486 |
| 4 | .461 / .467 / .456 | .464 / .463 / .435 | .451 / .457 / .453 |

**All three pass, and all three pass only just.** Every value is below 0.5 and
falls monotonically as junk accumulates, so none of them *drives*
over-plugging. But the penalty for a wrong plug is 0.01–0.05 below chance
against a 0.03–0.14 reward for a correct one, and a single random wrong plug
still beats the empty board 49% of the time — while the climb takes the **best
of 325** toggles. At ~0.49 per candidate the best of ~300 wrong ones beats the
empty board essentially always. **That is the over-plugging mechanism,
measured**: the statistics do not cause it, they are simply far too weak to
resist selection at that fan-out — which makes the plug cap and `-M`
load-bearing rather than tuning knobs. Note also that mono resists wrong plugs
harder than IC at the short lengths (.435 against .464 at L = 60) and converges
by L = 100, so at short lengths it is better on *both* axes — a cleaner account
of the crossover than "mono is sharper".

Two further readings. **Every statistic improves
monotonically with `c`**, so the pre-pass gets easier as it goes and the hard
decision is the *first* plug, at AUC .53–.57. And **mono's advantage over IC
grows with `c` at every length** (+.013 → +.032 at L = 40, +.006 → +.033 at 60,
−.004 → .000 at 100) — a monotone pattern rather than one cell, which
**predicts something for experiment B**: if mono keeps gaining as plugs
accumulate, raising the *mono* cap should pay more than raising the IC cap,
`m6`/`m8` beating `m4` by more than `i6` beats `i4`. Do not read the L = 100,
`c` = 1 cell as "IC wins the first plug" — its +.004 sits at the per-cell SE of
~.005. Dropped per the condition fixed
in advance — *no blend was tried*, which is what writing the condition down
beforehand was for, since the 2.85× contrast table is exactly the sort of
number that would have justified one more attempt.

**Why detection and ordering come apart.** Raising the moment order
concentrates the statistic on the largest frequencies (at k → ∞ it is just
`max_x f_x`). That sharpens German-versus-uniform, because German is peaked.
It does not sharpen the *plug* question, because one plug moves two letters'
counts by a few units and a statistic dominated by the tallest bars is less
sensitive to that, not more.

**The probe validates itself on a known effect**, which is what makes the
negative worth trusting: the `mono` column reproduces the documented mono/IC
crossover unasked — mono ahead by .020 at L = 40 and .011 at 60, IC ahead by
.002 at 100. CLAUDE.md records that end-to-end from 2000-trial paired recovery
sweeps; this probe never sees a climb or a recovery rate and finds the same
ordering and the same crossover point. An instrument that resolves a ~1–2pp
end-to-end effect would have seen one in Σf³.

**The incidental finding is worth more than the headline: EVERY AUC IS BETWEEN
0.52 AND 0.64.** Even the best statistic at the longest length ranks a better
board above a worse one only ~60% of the time; at L = 40 with one plug set it
is 0.53, barely above chance. **The pre-pass is a weak instrument**, which is
why the whole mono-versus-IC debate spans ~2pp end-to-end — the two differ by
0.01–0.02 of AUC on a scale where both are near a coin flip. Any replacement
statistic is competing for that same narrow margin, and the reframe below
(deduce the first plugs instead of scoring them) is not competing on this
scale at all.

**D. Best-of-two SEEDS inside each restart — a portfolio variant not yet
measured** (generalised by **F** below, which shares D's unresolved crux and
should be gated on the same measurement). Running IC and mono pre-passes and
taking the better is a natural idea and has been **measured down twice**, so
read those first: the 50/50
IC+mono restart portfolio lands between IC and mono, below pure mono
(`archived/PERFORMANCE.md` §6.10, `eval/prepass_portfolio.py`), and the
greedy+SA portfolio is neutral-to-negative for a reason spelled out there.

**The premise is right and the accounting is what fails.** The complementarity
is real — for greedy+SA, at *double* budget the union beat the best single by
**+10–17pp**, with large only-A and only-B sets — but halving each solver to
fund both cost 11–14pp, almost exactly cancelling it. The rule recorded there:
a portfolio helps only when *neither* solver dominates **and the split is
cheap**. Note also that the restart-ladder work (`eval/restart_ladder.py`)
makes the halving penalty **worse**: recovery is still climbing steeply at
`-R 5000`, and a steep curve is exactly where halving hurts most.

**And a hedge is only worth paying for when the selector is unobservable.**
Here it is observable — the IC/mono winner is length-dependent and the
ciphertext's length is known — so picking from the table beats mixing.

**What is left untested is a cheaper split.** §6.10 divided *restarts* between
two whole configs. The alternative is to run both pre-passes **inside** each
restart and keep the better seed before the expensive `f10` stage. From §6.10's
own `score_iter` ratios (`q10` = 0.594× `i4q10`, `m4q10` = 0.983×) each
pre-pass is ~0.40 of a restart, so doing both costs ~**1.39×** — 72% of the
restarts retained rather than 50%, which is the "cheap split" the rejection
says a portfolio needs.

**The crux is a correlation nobody has checked**, and it should be measured
before any code: is the 4-plug seed that scores better *under the target model*
the one that ends up climbing higher? A pre-pass exists precisely because its
model differs from the target, so that cannot be assumed — and if the
correlation is weak, "keep the better seed" is picking at random for 1.39× the
price. `--dump-all` over both arms on the same problems answers it offline.

**MEASURED, BY EXPERIMENT F, AND D FALLS WITH IT.** The correlation is weak:
AUC 0.687 for the target model's own score, 0.677 for the pre-pass model's
(`eval/results-experiment-f.txt`). D is exactly F's `k = 2` row — best-of-two
lifts a seed's success 8.21% → 10.45%, and at 1.34× cost that is a **net loss**
at matched budget (28.14% against 29.01% at budget 4). So "keep the better
seed" is not picking at random, but it does not pick well enough to pay for
itself. The oracle would (14.65% at `k = 2`), which is the unselectability
finding, not a reason to keep looking.

**E. FUSE mono and IC into one pre-pass score, the way `-f` fuses `-a` with
IC.** The most promising of these, and the cheapest to run.

**It is nearly free, which `-f`'s fusion was not.** `ic_score_decode()` builds a
26-bin histogram and returns `Σ n_x(n_x−1)/n(n−1)`; the monogram score is
`Σ_x freq[x]·mono8[x]` over that *same* histogram. One decode pass yields both,
so mono+IC costs about what either costs alone — no second table and no second
gather, where `-f` had to accumulate IC alongside a gather-bound quad loop.

**But the `-f` precedent is WEAKER than it looks, and the reason matters.** `-f`
fused an order-*sensitive* model with an order-*free* one — genuinely different
views of the text. mono+IC is a linear form and a quadratic form of one
histogram: more expressive than either, but carrying **no** information about
letter order. The mechanism behind `-f`'s +3–4pp is therefore not the mechanism
here, and the gain should not be expected to transfer on that basis.

**The complementarity it does have runs along the identity axis.** IC is
relabel-invariant, mono is not — one reads only the shape of the distribution,
the other which letter holds which count. That is a real difference, and at cap
4 the order information order-sensitive models want is mostly destroyed anyway,
which is the original argument for an order-free pre-pass.

**The strongest argument is the length crossover itself.** Mono leans at L = 60,
ties at 107, IC wins at 167 — and IC's variance goes as `1/C(n,2)`. That pattern
is the signature of two estimators with different *precision* profiles rather
than two different models, and blending is the standard fix: one fixed `λ`
should be at least as good as the better of the two at **both** ends, removing
the length-dependent choice entirely.

**Zero-code stand-in available today:** `-S m2i2f10` — mono for the first two
plugs, then IC for the next two. Sequential rather than blended, so not the same
thing, but the "extra stages after IC add little" result was measured on
`i4m4`, not on this order.

**Falsification, in advance:** `λ` is a free parameter and this is exactly where
a probe gets tuned until it wins. Fix `λ` by the same method `-f`'s 30 was
fixed, measure once at L = 60 and L = 167, and if the blend fails to beat
*both* `m4f10` and `i4f10` at *both* lengths, drop it rather than re-tuning.

**THE OFFLINE GATE PASSES — decisively, and unlike experiment C**
(`eval/results-mono-ic-blend.txt`). The same AUC probe, with `λ` swept in
units of each statistic's spread (`r` = IC's sd-weight against mono's):

| | L = 40 | L = 60 | L = 100 |
|---|---:|---:|---:|
| pure mono | .563 | .572 | .591 |
| pure IC | .543 | .561 | .593 |
| **best blend** | **.571** (r=0.5) | **.587** (r=1) | **.622** (r=1) |
| gain | +.007 | +.016 | **+.029** |

**Held out, not fitted:** `r` was chosen on seed 1 and re-measured on a
disjoint draw (seed 77) at +.006 / +.012 / +.025 — same optimum, same shape.
The plateau is broad, every `r` from 0.25 to 2.0 beating both pure statistics
at L ≥ 60, so this is not knife-edge tuning.

**The L = 100 cell is the telling one.** There pure mono (.591) and pure IC
(.593) are individually interchangeable, and fusing them gains **+.029** —
two statistics of equal strength combining to something clearly better, which
is complementarity rather than one being sharper, exactly what the
relabel-invariance argument predicts. For scale, the whole mono-versus-IC
question spans .010–.020 of AUC and is worth ~2pp end-to-end.

**Extended to L = 167, and the blend still wins.** The sweep first stopped at
L = 100, leaving the operational length — and, because of the λ drift, the
riskiest cell — unprobed:

| L | pure mono | pure IC | best blend | peak r | gain |
|---:|---:|---:|---:|---:|---:|
| 40 | **.563** | .543 | .571 | 0.5 | +.007 |
| 60 | **.572** | .561 | .587 | 1.0 | +.015 |
| 100 | .591 | **.593** | .622 | 1.0 | +.029 |
| 167 | .601 | **.625** | **.645** | 1.0–2.0 | +.020 |

It beats both components at all four lengths and keeps its over-plugging
advantage at 167 (.407 at four wrong plugs, against IC .432 and mono .433).
The documented mono/IC crossover also appears as a clean four-point curve —
mono ahead at 40 and 60, tied at 100, IC clearly ahead at 167.

**`λ` is NOT length-invariant, and L = 167 settles the design.**
`sd(mono)/sd(ic)` measures 7.4 / 8.8 / 11.0 / **14.2** — close to the √L theory
predicts, since IC is a rate over `C(L,2)` pairs while mono is a mean of `L`
terms — while the measured peak `r` *rises* with length. The two compound
rather than cancel:

| L | peak r | `λ = 0.1·L` gives | fixed `λ = 6.5` gives |
|---:|---:|---:|---:|
| 40 | 0.5 | 0.54 | 0.88 |
| 167 | 1.0–2.0 | **1.18** | 0.46 |

**A length-proportional λ tracks the peak; a fixed one drifts away from it**,
worst at exactly the length that matters. With only L ≤ 100 probed the two
rules looked comparable — they are not. **Recommended: `λ = 0.1 ×
textlength`**, which the binary can compute as easily as a baked constant.

**It does not buy the gain against over-plugging** — the one way this could
have been a false economy, now measured. AUC of `n` *wrong* plugs against the
empty board, where **lower means more resistant**, blend at r = 1:

| wrong plugs | L = 40 | L = 60 | L = 100 |
|---:|---|---|---|
| 1 | .493 / .490 / **.490** | .492 / .487 / **.484** | .487 / .486 / **.480** |
| 4 | .461 / .456 / **.448** | .464 / .435 / **.427** | .451 / .453 / **.432** |

(ic / mono / blend.) At or below **both** components in every cell, the margin
widening as junk accumulates — and L = 100 shows the complementarity signature
again, ic .451 and mono .453 tied while the blend reaches .432. So it finds
correct plugs better *and* rejects wrong ones better.

**And the gain is at every `c`, not one plug count.** Blend against the better
component: +.005…+.011 at L = 40, +.013…+.020 at L = 60, +.024…+.034 at
L = 100 — twelve cells of twelve, growing with length and, at L = 100, with
`c` as well.

**One gap remains, and it is the important one.** The probe never runs a climb,
so there is no end-to-end number: the AUC-to-recovery conversion is unknown and
the single calibration point (.010–.020 ↔ ~2pp) is not enough to extrapolate
from. L = 167 also sits outside the probed range, and the λ drift is why that
is the risky cell. The falsification condition above still has to be met after
the token is built.

**E IS NOW MEASURED END TO END — the condition FAILED on one cell of four, and
`k4f10` was adopted for telegraphic traffic anyway**
(`eval/results-monoic-endtoend.txt`). `k4f10`
minus the named arm, 2000 paired trials per cell, telegraphic German,
plugboard tier, `-R 8`:

| L | vs `i4f10` | vs `m4f10` |
|---:|---:|---:|
| 60 | +2.73 [+1.69, +3.77] | **+0.52 [−0.58, +1.62]** |
| 100 | +6.12 [+4.23, +8.00] | +4.95 [+3.06, +6.84] |
| 167 | +4.45 [+2.85, +6.05] | +8.31 [+6.54, +10.07] |

The L = 60 cell against mono is a **tie**, so "beat both at both" is not met.
The arguments for keeping it are that the failure is a tie rather than a loss,
and that at L = 60 every arm scores 14–17% mean correct at ~5% exact recovery,
i.e. that cell ranks pre-passes in a regime where the message essentially never
breaks. **λ was retuned and then reverted**: `1.1·√L` (IC contributing one sd
at every length, correcting an exponent that really is wrong — see
`eval/results-monoic-lambda.txt`) measured **null** in a paired A/B, pooled
−0.40pp [−1.09, +0.28], so `0.1·L` stands and these numbers describe the
shipping configuration. **`-S k4f10` is now the recommended pre-pass for
telegraphic traffic at every measured length** — a decision taken on the
evidence above rather than on a passed gate, which is the distinction this
paragraph exists to keep.

**The decisive cell holds across five seeds** — +4.45/+4.94/+6.10/+6.94/+4.66,
pooled **+5.01pp** [+3.86, +6.16], z = 8.5, Q = 2.07 on 4 df (p = 0.72). That
matches the evidential standard of the `i4f10` recommendation it displaces
(five seeds, Q = 1.65 on 4 df) at nearly twice the effect size.

**L = 100 was added after seeing the L = 60 tie**, which is post hoc and cannot
convert a failed condition into a passed one. What it legitimately did was
characterise the effect, and it changed the reading: with 60 and 167 only, the
failing cell was half the evidence; with 100 in, `k4f10` beats **both**
components at both operational lengths and the failure is confined to the
single shortest one.

**Two methodological findings worth more than the token itself.**

- **The AUC probe predicts ORDERING, not magnitude.** Probe gain over the
  better component was +.015/+.029/+.020 at L = 60/100/167; end to end it is
  +0.52/+4.95/+4.45. The ordering matches exactly and the probe called the
  **inverted U in length** before any climb ran — but the implied conversion
  spans **6×** (35/171/223 pp per AUC unit), worst at L = 60 where the floor
  effect lives. So this probe ranks candidate statistics and must never be used
  to size an end-to-end gain. That is the standing answer to the "one
  calibration point" gap above, and it applies to experiment F's F1 gate too.
- **An inverted U is invisible until the middle is sampled.** An intermediate
  reading here, from L = 60 and 167 alone, concluded the end-to-end gain grew
  monotonically and therefore *contradicted* the probe. Two points can always
  be joined by a line; L = 100 refuted it.

**`score_iter` said "better and cheaper" and was wrong.** `k4f10` scores 3–5%
fewer plugboards in all six cells, but the counter counts **calls** and this
decoder does 26 multiply-adds on top of the coincidence sum. On wall time at
`-R 1024` with startup subtracted, against a 1.3% self-control floor: −3.5% vs
`i4f10`, **+7.2% vs `m4f10`** — comparable within ±7% in both directions, not a
saving. Two earlier attempts at that number were worthless because at `-R 8` an
invocation costs 0.111 s of which **0.105 s is process startup**; the
`-R 0/8/64/256/1024` scaling check is the cheap diagnostic to run first.

**F. Generate MANY cheap 4-plug seeds, promote only a subset to the full
climb — MEASURED, and it LOSES.** (The design is below; the result is at the
end of this item.) Experiment D keeps the better of two seeds; this
generalises it in the direction that makes it a *search structure* rather than
a tie-break — run `k`
cap-4 climbs, rank the resulting boards, and pay for the expensive `f10`
continuation on only the best `m < k`. Nothing measured; recorded before the
code, like the rest of §2a.

**The shape has three precedents here, two of them measured wins.** `-F` is
exactly this one level up: a cheap IC climb ranks *keys* and the full climb
runs on the top `N`. `--crib-seeds` and `--self-crib-seeds` are exactly this at
the *board* level — rank the surviving deduced boards by IC, climb the top `K`
— and both independently settled on **`K = 10`**, the crib seeder measuring
19/20 recovery against the climb-everything path's 19/20 for **12.1× fewer
plugboards**. So "cheap generator, cheap ranker, expensive finisher on a
shortlist" is a pattern this codebase has already twice found to pay. What is
untested is whether it pays when the candidates come from the *same key and the
same starting board*, differing only in the pre-pass that produced them — the
crib seeders' candidates come from genuinely different deduction hypotheses,
which is a far richer source of diversity.

**Why the mechanism is better here than for any finisher.** Every finisher
(`--cascade`, `--polish`, the sacrifice probes) is Pareto-dominated by more
`-R`, and CLAUDE.md gives the reason: the hard residual is **wrong-basin**
failure, and local plug repair can complete a near board but cannot relocate a
wrong basin. Selecting among seeds *is* basin selection — it chooses which
basin to descend into before the descent is paid for. That is the one lever
aimed at the actual residual, so the finisher precedent does not transfer.

**THE TWO CLAIMS MUST BE SEPARATED OR THE RESULT IS UNREADABLE.** "Several
climbs, promote a subset" contains two independent propositions, and the
obvious experiment confounds them:

1. **Selective promotion** — ranking cheap seeds and spending the expensive
   budget on the best ones beats spending it uniformly.
2. **Model diversity** — mono, IC and the blend land on *different* 4-plug
   boards, so a portfolio over models supplies candidates that a portfolio over
   kicks does not.

Claim 1 needs no model portfolio at all: `k` seeds from **one** model under `k`
different kicks is the same structure. That is the control arm, and it must be
run — if it wins, the finding is about promotion and the models are irrelevant;
if the model portfolio beats it, that is the evidence for claim 2 and nothing
else supplies it. Run both or neither.

**The cost arithmetic, and it sets a hard bar.** From §6.10's `score_iter`
ratios a cap-4 pre-pass is ~0.41 of a restart and the `f10` continuation ~0.59
(over-attributing to the pre-pass, since an `f10` stage *after* one converges
faster than `f10` from scratch — so 0.41 is an upper bound). Cost per promoted
seed is then `0.41·(k/m) + 0.59`, which depends on the **ratio** `k/m` and
barely on `k`:

| `k/m` | cost per full climb | restarts retained |
|---:|---:|---:|
| 1 (today) | 1.00 | 100% |
| 2 | 1.41 | 71% |
| 3 | 1.82 | 55% |
| 4 | 2.23 | 45% |

At `k/m = 2` this is D's "cheap split" (72%) almost exactly, which is the
narrow window a portfolio is allowed by §6.10's rejection. **And 71% of the
restarts is not free**: interpolating the measured climb curve (`-R`
2/4/8/16 → 50/68/79/87% at L = 167) a 1.41× cut near `-R 8` costs roughly
**4pp**. So the selector must be worth more than ~4pp before anything is
gained, and `k/m ≥ 3` needs ~8pp. **`k/m = 2` is the only ratio worth
building**, and any design that generates many candidates and promotes one is
dead on arithmetic before it is measured.

**THE GATE IS SHARED WITH D, AND IT SHOULD BE RUN FIRST — cheapest, and it can
kill both.** D's crux is unresolved: *does the 4-plug seed that ranks better
predict the board that climbs higher?* If the `f10` outcome is only weakly
determined by its seed, then selecting seeds selects nothing and both
experiments are picking at random for 1.41× the price. Two sub-gates, in
order:

- **F0, diversity.** Do the three models even disagree? Measure distinct cap-4
  boards among `{m4, i4, k4}` on one key and one kick, and the correct-plug
  count of each. If they mostly agree, claim 2 is dead on the spot and only the
  kick-portfolio control survives. Then compare the pairwise board distance for
  (same kick, different model) against (different kick, same model): **if kick
  diversity is cheaper per unit of diversity, `-R` dominates by construction**
  and there is nothing to build.
- **F1, predictiveness.** Rank candidate seeds by each statistic, then measure
  the rank correlation against the score each actually reaches after `f10`.
  This is the number the whole idea turns on, and it is measured with the true
  board *never* consulted, so it is directly realizable.

**A zero-code harness exists for all of it.** `-S m4` / `-S i4` / `-S k4` are
legal terminal schedules, so `--dump-all` yields the cap-4 board of each arm;
`--soft-plug <pairs>` lays a board down and leaves it **free**, so `-c -R 0
--soft-plug <seed> -S f10` is precisely "continue the full climb from this
seed" with no kick to scatter it. Generator, promoter and both gates are
therefore buildable today, in Python, against the shipped binary. (`-R 0` is
required: `--soft-plug` is invisible to the kick, but any `-R N` would add a
fresh kick on top of the seed and measure something else.)

**The selector is a separate question from the climb model, and experiment E's
evidence bears on it MORE directly.** The AUC probe's metric is
`P(ranks a board with c+1 correct plugs above one with c)` — that is literally
a *selection* metric, not a climb metric, so the blend's measured advantage
there (+.007…+.029 over the better component, twelve cells of twelve) is
better evidence for using it as the **ranker** than for using it as the
pre-pass stage it was built for. Against that, the crib seeders both chose
**IC** as their ranker on measurement — CLAUDE.md records IC tying the fused
model (150/200 vs 144/200 top-1) and beating every other model at p ≤ 0.005 —
and IC needs no language and no table. So the ranker is a three-way question
(IC / blend / the target model `-f` itself) with real evidence on two sides,
and F1 settles it.

**Falsification, in advance.** At matched **wall time** — not matched restarts
— the portfolio must beat plain `-S <best-single>f10 -R N` at both L = 60 and
L = 167. If the *oracle* best-of-`k` wins while the realizable selector does
not, record it as **unselectable and stop**: that is precisely the GA outcome
(`archived/PERFORMANCE.md` §3.10 — the crossover material exists at ~8/10 but
board-fitness picks only ~2.5/10), and the correct response is to record the
ceiling, not to try a fourth selector until one wins.

**THE RESULT: selection by score does not pay, and the oracle says why**
(`eval/results-experiment-f.txt`, 80 000 candidates over 500 keys at L = 100,
each a `k4` cap-4 climb plus the full `f10` continuation, the split verified
byte-identical to `-S k4f10 -R 0`). Promote the best of `k` seeds by score,
spending a fixed budget either way:

| `k` | by `score_f` | oracle (correct plugs) | cost | P(break) at budget 4 |
|---:|---:|---:|---:|---:|
| — | 8.21% *(base)* | — | 1.00 | **29.01%** |
| 2 | 10.45% | 14.65% | 1.34 | 28.14% |
| 5 | 14.95% | 22.62% | 2.34 | 24.14% |
| 10 | 18.12% | 30.30% | 4.02 | 18.03% |

Selection more than doubles the per-seed success rate at `k = 10` and **still
loses at every `k` TESTED** — more independent attempts beat it there. But the
**oracle would win**: best-of-2 on true correct-plug count reaches ~37.8% at
budget 4 against 29.0%, a real **+8.8pp**. So the stop rule above fires as
written for this rule — **unselectable, recorded, not iterated on**. As AUC,
realizable scores reach ~0.69 against the oracle's ~0.83, and that 0.14 is the
whole difference. The `-f` rescore of the `k4` board is *not* a better ranker
than its own `k` score (0.687 vs 0.677) despite costing half the run.

> **"Unselectable" is right about the rule F tested and WRONG as a general
> claim, and the plot is what exposed it** (`eval/plot_cap_vs_final.py`, then
> `eval/seed_threshold.py` / `results-seed-threshold.txt`). Every cell above is
> `m = 1` — keep one seed in `k` — which is the aggressive end, and the
> aggressive end is where selection loses worst. Sweeping the **mild** end on
> the same data: keeping the **top 20 of a key's 40** seeds is **+10% breaks
> per unit compute** (95% CI [+6, +14], bootstrap over keys), and an absolute
> cut-off keeping the top 25% is **+32%** [+24, +40].
>
> **F's `k = 2` is not the same rule as keeping half**, though the ratio is
> identical: promoting the better of each *pair* measures −2%, taking the top
> half of the key's seeds +10%. Pairing wastes selection — two strong seeds in
> one pair promote only one, two weak ones promote one anyway.
>
> Two things keep this modest. The lift is steep (the top 1% of seeds break
> **90%** of the time against an 8.2% base) but **the economics invert exactly
> there**: a top-1% seed costs 100 cheap stages to find and yields −68%. And
> the absolute cut-off's extra gain is largely **triage across keys** rather
> than seed selection — pooled AUC 0.793 against a within-key 0.707, with 20%
> of the cap-score variance between keys — which is what `-F` already does one
> level up. The exploitable figure for choosing among one key's restarts is the
> **+10%**, worth about what a 10% larger budget is worth. It is an accounting
> exercise over F's existing trials under a measured cost model, **not** a
> paired run; before acting on it, run it.

**F0 (diversity) passes outright** — the three models produce the same cap-4
board from the same kick 0.0% of the time — but the more useful diversity
finding is about the **kick**, not the model. Over the 40 kicks of a key, a
4-plug kick yields only **21.9 distinct seeds of 40** against a 10-plug kick's
**36.7**, so 45% of small kicks land somewhere already visited. That collapse
is why the 10-plug kick breaks **286 of 500 messages against 219** (McNemar
z = −6.04) while having a *lower* per-trial success rate (8.21% vs 9.05%) — the
small kick piles repeat successes onto messages it has already broken, and a
repeat is worth nothing. This independently reproduces the archive's *"a small
kick (`--random 3/4`) hurts, so the kick stays the default"*, now with a
mechanism.

**Two by-products worth carrying forward.** `-M` roughly **halves** the break
rate here by *discarding correct plugs* (mean correct after `k4` falls
0.97 → 0.47), which does not contradict its documented win at matched compute
with restarts and a true-count cap, but does show the sign is regime-dependent.
And outcomes are **all-or-nothing**: successful climbs end with 9.33 correct
plugs of 9.85, failures with 0.92 of 9.24 — the failures are not over-plugging,
they are plugging *wrongly*, and there is almost nothing near the 50%
threshold, so that threshold is insensitive.

**Duplication is a 40-restart figure, and it explodes with the budget.** The
7.4% above is measured at 40 kicks; carried out to `-R 10 000` on 100 keys
(`eval/rarefy_restarts.py`), duplicate seeds reach **43.8% at `-R 1000`** and
**73.1% at `-R 10 000`** under the default kick — and the 4-plug kick
**saturates outright**, reaching only 152.7 distinct seeds from 10 000
restarts with marginal novelty at 0% by n = 4000. The final-board arm
reproduces `CLAUDE.md`'s restart ladder closely (0.425 distinct per restart at
`-R 1000` against its 0.49; 0.268 at 4000 against its 0.28 at 5000). Costed,
~28% of the budget at `-R 1000` and **~47% at `-R 10 000`** goes on re-climbing
a seed already climbed. A **seed-level** cache is therefore a different
proposition from the removed `--restart-tt`, which hashed *converged* boards
after the expensive stage had run — but it adds no new reach, only cheaper
coverage, and whether it pays end to end is unmeasured. **Now BUILT as
`--seed-dedup`** (`src/dedup.cc`, design and findings in `SEED_DEDUP.md`): a
per-key Bloom filter over the stage-0 seed with 8-byte blocks, one load per
lookup, sized by bits per item, with a pass barrier that keeps the skip
decision `-T`-independent. Verified correct and free when off — 604/604 in the
suite, long-tier bench flat, both new CI cases injection-verified.

**The compute saving is measured; the recovery gain is not.** At a fixed
restart count on 26 keys it is **8.1% of wall time at `-R 1000`** (14.6% of
seeds skipped) and **21.0% at `-R 10 000`** (40.7% skipped), answer unchanged,
against an off-vs-off floor under 1% — `eval/results-seed-dedup.txt`. The
saving is about **half** the skip rate at both budgets, because the cheap stage
runs on every seed and only the target continuation is skipped. **Nothing shows
it converts into breaks**: those runs hold `-R` fixed rather than spending the
saved time on more restarts, and the end-to-end comparison that would have
tested that was retired before it ran (`SEED_DEDUP.md` §8). So the ~+10.6%
distinct-seeds figure stays arithmetic, and this entry is a measured compute
reduction with an unmeasured effect on recovery.

**The seed pool is far larger than any budget yet run reveals.** Rarefaction
alone cannot say how much larger — the accumulation curve has not begun to
saturate, so a saturating fit is unidentifiable, and the two obvious ones
(Michaelis–Menten 2985, Weibull 3162) are refuted by the curve's own slope.
The multiplicity distribution settles that half — `eval/chao_seeds.py` and
`eval/results-seed-richness.txt` — and **because it was run at two budgets the
bound made at the smaller one could be tested against the larger**:

| `-R` (default kick) | observed | Chao1 bound | ratio | coverage |
|---:|---:|---:|---:|---:|
| 10 000 | 2 689.5 | ≥ 5 985.8 | 2.23× | 83.7% |
| 50 000 | 6 608.3 | ≥ 12 103.6 | 1.83× | 93.3% |
| **200 000** | **12 627.3** | **≥ 20 275.4** | 1.61× | 97.3% |

**Each bound was tested by the next budget and all three held** — 5 986 against
a later 6 608, 12 104 against 12 627 — and the last run's distinct count was
predicted to within 4.3% *before it ran*. The 4-plug kick is the control that
licenses reading any of this: it has closed (coverage 100.0%, Chao1 1.02×
observed, pool ~172), though note it was itself 12% short at `-R 10 000`, so
"saturated" there was a claim about slope rather than proof.

**Chao1 has not converged** — still growing as `n^0.37` — so 2.0 × 10⁴ is a
floor, not an answer; what converges is its ratio to observed. Refitting the
curve's shape with 20× more data barely moves the asymptote (9.8 → 7.3 → 6.4
× 10⁴ as data was added), which is the strongest available argument that ~6 ×
10⁴ is the right order. So: **floor ~2 × 10⁴, best estimate ~6.4 × 10⁴**, a
factor of three where it began as a decade. The useful form is the scaling:
**it now takes ~4.7× the restarts to double the distinct seeds** (`R^0.45`;
it was 3× below `-R 10 000`), so diversity gets dearer as you buy it.

**For any follow-up: save the board strings.** This run stored plug counts and
scores but not boards, so basin diversity had to be estimated from distinct
*score* values (an undercount) and no board-level question — which plugs are
found first, whether arms converge on the same optimum, whether a seed's
correct plugs are the ones the continuation keeps — can be asked of the saved
data at all.

**The reframe worth keeping in view.** The pre-pass exists to place the first
few plugs, and *scoring* is only one way to do that. Where a crib or a doubled
word exists, **deducing** those plugs is measured decisive — the self-crib
seeder beats `-R 128` at ~9× less compute (§5). The whole IC-versus-mono
question spans ~2pp. If better first plugs are the goal rather than a better
first statistic, deduction has by far the larger measured effect, and these
experiments are the smaller lever.

### 2b. The L=80 residue at a REALISTIC budget — three levers measured

Forty letters is unrealistically short and `-R 5000` is unrealistically
expensive; the regime that matters is **about 80 letters at `-R 100` or
less**, with no second message and no day key. Four cheap probes (each a
few seconds to a minute, rotor key given, 10-pair board hidden, the
recommended `k4f10 -K --polish` recipe on authentic telegraphic German) say
what the residue there is made of and close two ideas.

**What decides a trial is the truth's own score against an impostor floor
that barely depends on the message.** The best converged board decrypting
under half the letters — the impostor — lands at nearly the same per-letter
score whatever the plaintext (`eval/impostor_floor_probe.py`,
`eval/results-impostor-floor.txt`, 30 trials, `-R 300`):

| L=80 | value |
|---|---|
| impostor floor, mean (range) | −9.26 (−8.64 … −9.65) per letter |
| truth, mean over the same trials | −8.28 |
| truth below its own trial's floor | 3 of 30 |
| truth above the floor but not reached | 9 of 30 |
| corpus windows below −9.4 / −9.0, of 77 | 21 / 34 |
| of the 21, from garble-flagged messages | 8 |

The impostors are **not** letter soup and do **not** overshoot on IC
(0.0608 against their plaintexts' 0.0604 — so an IC penalty would do
nothing). They are gibberish with language-like letter statistics, which a
quadgram model cannot push much lower; the floor rises ~0.1 per letter
between `-R 8` and `-R 5000` (the lead column in
`eval/results-restart-ladder.txt` §4). The sub-floor truths split cleanly:
**8 of 21 are transcription garbles**, which no method recovers and which
inflate every "scoring failure" figure measured on this corpus, and the rest
are clean telegraphese dense in X-fenced abbreviations and names
(`XSFHXQVLQLFHXLFHXSIGXSIGXSGRWX`, `XLNKXLNKXISTXKUSOWXKUSOWX`) that a
prose-derived table cannot know. **Drop the garble-flagged messages from
the trial pool** before measuring any lever here, or the ceiling reads a
third lower than it is.

**Below `-R 100` the truth is not outscored, it is not reached.** The
re-ranker probe below puts a number on it: of 200 trials at `-R 100`, 79
break, a good board exists among the top 32 converged boards in only **10
more**, and the remaining 111 have no good board anywhere. So the binding
constraint at a realistic budget is search, and the three scoring ideas
(a counted abbreviation table, a token re-ranker, cleaner accounting) each
address a population that only grows with `-R`.

**Successive halving over restarts — checked, does not pay.** The idea: run
the cheap `k4` stage on many seeds and continue only the best to `f10`, the
shape of `-F` applied to restarts. The stage-0 score does predict — the
median truth-reaching restart sits at the 25th percentile of its trial's
stage-0 scores, and keeping the top half keeps 126 of 175 such restarts and
27 of 29 broken trials (`eval/restart_halving_check.py`,
`eval/results-restart-halving.txt`, 60 trials). But the `k4` stage is **116
µs of a 340 µs restart**, a 0.34 share, so keeping the top half lets a
budget of 100 full restarts run 147 seeds of which 72% of the hits survive:
100p → 106p, and the top third gives 105p. A ~5% gain, under what one A/B
resolves. Only a much cheaper stage 0 changes the arithmetic, and the
histogram path already made `k4` flat in length; what remains is the
climb's per-move overhead. A truth-reaching seed already carries ~29% of
the letters right out of the kick, which is what the stage-0 score picks up.

**Vocabulary-seeded climbs — MEASURED DOWN.** Sweep fourteen generic
X-fenced tokens (`XEINSX`, `XZWOX`, `XNULLX`, `XUHRX`, `XKMX`, `XDIVX`, …;
`eval/vocab-generic.cribs`, none from the corpus) with `--crib-list
--crib-seeds K -R 0`, the shape `--self-crib-seeds` wins with. Paired, 70
trials (`eval/vocab_seed_ab.py`, `eval/results-vocab-seed.txt`):

| arm | climbs | break50 | wall/trial |
|---|---:|---:|---:|
| `-R 100` | 100 | 27/70 | 0.125 s |
| seeded, K=10 / 5 / 3 | 140 / 70 / 42 | 27 / 30 / 29 | ~0.20 s |
| **`-R 300`** | 300 | **35/70** | 0.197 s |

At matched wall time plain restarts win by 5–8 breaks; the seeding costs ~3×
the compute of `-R 100` for the same result. Two facts kill it: **only 14 of
70 plaintexts contain any of the tokens** — at 80 letters X-fenced numbers
are far rarer than assumed — and on those 14 the seeding still does nothing
(8 against 8). The self-crib result does not transfer because a doubling
pins a dozen equality edges on a real occurrence, where a short crib swept
over every alignment pins a few edges that are usually in the wrong place,
and those pins survive `--polish`.

**A corpus-5-gram bonus as a RE-RANKER — the signal is as strong as a
signal gets, and there is almost nothing for it to act on.** A full 5-gram
table is out (26⁵ cells is 12 MB of uint8 against the 0.45 MB quad table
whose cache residency is a measured 20% win, and a 5-gram model derived from
quadgrams is the quadgram model at 26× the size). The real content is the
corpus's own 5-grams — 7 400 letters give 5 702 distinct, **948 in two or
more messages**, and those are the X-fenced tokens and spelled numbers,
five letters being the natural width for `XSIGX` and `XPKWX`. Applied
leave-one-message-out as a bonus over the search's top 32 converged boards
(`eval/token_rerank_probe.py`, `eval/results-token-rerank.txt`, 200 trials,
`-R 100`): a true window matches **7.6** recurring 5-grams, the impostor that
beat it **0.1**, and at every weight tried up to 8 log units per match the
re-ranker demotes no correct board. But the ceiling is the 10 trials with a
good board outranked, and it recovers 2. Worth keeping: the signal costs
nothing, is safe at any weight tried, and belongs in the finisher for
high-`-R` runs, where the outranked bucket reaches 16% of trials
(`results-restart-ladder.txt` §2). Not worth building for `-R 100`. Inside
the climb it would not help either: a board needs five consecutive correct
letters before the bonus fires, and the seeds that go on to succeed start at
29% of letters right.

**Two more search levers, both null on the same 70 trials**
(`eval/xanchor_ab.py`, `eval/results-xanchor.txt`). `--biased-random 1` at
`-R 100` — shipped and measured +9% of breaks at `-R` 1–5, never above 10 —
reads 29 against 27 of 70 on 5-against-3 discordants, i.e. nothing at this
size and consistent with its decay. **Anchoring the climb on X** — the
self-crib's 26 guesses on `steck[X]` without the doubling, run as 25 `-s`
pins plus `--no-plug X` at `-R 4` each, best by score — is exactly level at
27 of 70 with 5-and-5 discordants against 100 unanchored restarts, at the
same climb count. One correct pair, right in one run of 26, is a third of
what a truth-reaching seed already carries out of the `k4` pre-pass.

**A corpus-COUNTED table is the one lever that PAID, and it paid at
`-R 100`.** Mix each order's stock wehrmacht table with the n-gram counts
of the corpus messages in the *training* folds, at weight `w` of the
table's mass, five folds by message so no message ever scores against a
table it contributed to (`eval/counted_table_ab.py`,
`eval/results-counted-table.txt`, 400 paired trials per cell):

| cell, w = 0.2 | base | counted | discordants | z |
|---|---:|---:|---|---:|
| L=80, `-R 100`, clean messages | 156 | 185 | 47 / 18 | 3.6 |
| L=80, `-R 100`, held-out seed | 150 | 184 | 47 / 13 | 4.4 |
| L=80, `-R 100`, garbles included | 164 | 185 | 49 / 28 | 2.4 |
| L=60, `-R 8` | 23 | 32 | 18 / 9 | 1.7 |
| L=100, `-R 8` | 114 | 123 | 44 / 35 | 1.0 |
| L=167, `-R 8` | 271 | 282 | 40 / 29 | 1.3 |

**+8pp of break50 at L=80 (39% → 46–47%), replicated on a held-out seed,
and positive at every other cell** — the three `-R 8` cells pool to +29 of
1200 (z = 2.2), so it costs nothing at L=167 where a mistuned prior would
first show. With the garble-flagged messages in the pool the gain halves at
w = 0.2, as the floor probe predicted: a garble is a window no table can
lift.

**The weight curve does NOT peak — the corpus counts alone are the better
model.** Swept on the seed-59 trial set, break50 of 400 against 156:

| w | 0.01 | 0.05 | 0.2 | 0.5 | 1 | 2 | 5 | 10 | 20 | 50 | 200 | 1000 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| n | 170 | 184 | 185 | 189 | 188 | 194 | 201 | 206 | 207 | 211 | 213 | 219 |

Monotone over five orders of magnitude. At w = 1000 the stock table is
only smoothing and the ~2 900 letters of training-fold traffic *are* the
model, and that breaks **55% of messages against 39%** — sixteen points.
Held out on seed 131, w = 5 and 10 read 200 and 198 against 150, the same
+50. At the other lengths (`-R 8`, seed 211) w = 1000 reads 39/125/286
against 23/114/271 at L = 60/100/167 and w = 10 reads 26/136/279, so the
two are within noise of each other and neither is ever behind the stock
table; with the garbles left in the pool w = 1000 reads **223 against
164**. **Leakage was checked before believing this**: the corpus notes
record re-sends and duplicate copies, and a copy in another fold would put
a held-out message in its own training table — but over the 34 clean
messages the longest common substring between any two is 22 letters, one
same-day pair, and most sharing pairs share a single 12-letter token. Those
are the recurring phrases the prior exists to learn. So for this network
its own traffic, at a tenth the volume, beats Appendix C bent onto prose
German by a wide margin — which is as much a statement about how far the
`wehrmacht` tables sit from the real distribution as about the prior.

**Leaving prose German out entirely was tried, and the prose table still
earns its 0.1%.** The obvious next step — the corpus counts plus Appendix
C's Fig 17 monograms and 400 Fig 18 trigrams, no prose table at all — was
measured on the same seed-59 trials with the corpus-only table as its
control (`eval/corpus_only_table_ab.py`,
`eval/results-corpus-only-table.txt`), break50 of 400:

| arm | breaks | vs w=1000 |
|---|---:|---|
| stock `wehrmacht` | 156 | 16 / 79 |
| corpus only, floor one decade under a hapax | 147 | 13 / 85 |
| corpus only, floor ~8 decades under | 194 | 21 / 46, z = −3.0 |
| corpus + Appendix C, same floor | 198 | 32 / 53, z = −2.3 |
| corpus + stock at w = 1000 | **219** | — |

Three findings, in order of size. **The depth of the unseen penalty is the
largest term**: the same counts read 194 with the floor eight decades down
and 147 with it one decade down, no better than the stock table — a
2 900-letter table names ~2 600 quadgrams of 456 976 and is usable only
because everything else is priced as impossible, which the w = 1000
mixing got for free from the stock table's total. (The loader floors an
unseen gram at *one count*, so a raw small table cannot tell a hapax from
nothing; the scale of the counts is the knob.) **The prose ordering of the
unseen grams is worth +25 breaks**: with the floor matched, dropping the
stock table costs 194 against 219, so a wrong decrypt made of plausible
German quadgrams the fold never saw is still ranked above letter soup, and
that decides 6% of trials. **Appendix C does not replace it**: 26 letter
frequencies and 400 trigrams take the corpus table from 194 to 198 and
cannot order the quadgram space, where the prose table does its remaining
work. So w = 1000 stays the best table measured, and "prose-free" is a
real table that beats the stock one by 42 breaks while losing 21 to the
smoothed one.

**The knobs around it were then swept on the same trials, and only one
moved** (`eval/counted_table_knobs.py`,
`eval/results-counted-table-knobs.txt`), every arm against w = 1000's 219:

| question | arm | breaks | discordants | z |
|---|---|---:|---|---:|
| plateau's upper edge | w = 10⁴ / 10⁵ | 214 / 216 | 20/25, 30/33 | −0.7, −0.4 |
| per-order weight | quad 10, rest 1000 | 209 | 21/31 | −1.4 |
| | quad 1000, rest 10 | 223 | 26/22 | +0.6 |
| `-a` order weights | r = 0.3 / 1.0 | 214 / 219 | 19/24, 23/23 | −0.8, 0.0 |
| `-f` IC weight (rule: 20) | λ = 10 | **228** | 19/10 | **+1.7** |
| | λ = 40 | 204 | 18/33 | −2.1 |

The plateau runs to at least w = 10⁵, which the corpus-only result
predicts: a prose-only gram keeps its *order* against the floor at every
finite w, so the +25 breaks it is worth survive until the weight is
literally infinite. The quad order's 2 573 counts carry the gain — the
three dense orders can be weighted down 100× at no cost, the sparse one
cannot — so one weight for all four loses nothing. The order weights are a
plateau under this table as they were on the stock one. **The IC weight is
the one knob that moved, and it moved down**: 228 / 219 / 204 at λ = 10 /
20 / 40 is monotone and is the direction a sharper n-gram table predicts.
**Held out on a fresh seed with a λ = 5 arm, the halving did not hold up
and the doubling did**: seed 173 reads 243 / 242 / 238 / 222 at λ = 5 /
10 / 20 / 40, so λ = 10 against 20 is +4 there after +9 on the selecting
seed (pooled 42/29 discordants, z = +1.5, the usual winner's-curse shrink)
and λ = 5 is level with 10, while λ = 40 loses 15 and 18 on the two seeds
(pooled 37/68, **z = −3.0**). **Two more seeds on λ = 10 then made the
lower side a small, consistent gain**: +6 and +4 on seeds 227 and 281, so
all four seeds are positive (+9 / +4 / +6 / +4), pooled **+23 of 1600**
(76/53 discordants, z = +2.0; z = +1.4 on the three held-out seeds alone)
— +1.4pp of break50, about a quarter of what the selecting seed suggested.
**And it does not extend to other lengths.** Half the rule (`0.125·L`)
against the rule at L = 60 / 100 / 167, `-R 8`, 400 paired trials each,
reads 30 / 164 / 279 against 28 / 168 / 278 — discordants 6/4, 19/23,
15/14, **pooled 40/41, z = −0.1** — and the literal value 10 reads
29 / 168 / 272 (47/52 pooled, z = −0.5, leaning down only at L=167 where
it is a quarter of the rule). L=60 is a floor cell (7% break) and says
nothing. So under the counted table the surface below the rule is a
plateau at every length measured, the +1.4pp is an L=80 result no other
length repeats, and the upper edge is the only established one (λ = 40 at
L=80, z = −3.0). One confound is recorded rather than resolved: the L=80
cells ran at `-R 100` and the others at `-R 8`, and this repo records
pre-pass preferences as budget dependent. Nothing changes: the rule is
tuned for the stock table on 152 000 held-out trials, the counted table
does not ship, and whoever builds one as its own language should start
from the rule, treating `0.125·L` as an equally good setting rather than a
better one.

**This contradicts the reading two paragraphs up, and the resolution is
worth stating.** The re-ranker showed the truth is rarely *reached* at
`-R 100`, so a scoring change was expected to pay only where it is. But a
table is not a re-ranker: it reshapes the climb surface at every board, and
the discordant counts say the counted table reaches truths the stock one
never did — the same way `-f` won as "a better climb, not better
discrimination". The halving probe's doubt was about a *bonus firing on
five correct letters*; a table moves the score of every partial board.

**What it is, and is not.** The folds hold out *messages*, not the
*network*: every message is HG Nord 1941, so what transfers between folds
is that network's vocabulary and habits — `XSIGX`, `XLKWX`, the spelled
numbers, the unit designations. It is an **in-network prior**, on the same
standing as the crib library's 83% held-out coverage, and it says nothing
about another network's traffic. It is built from 34 messages.

**Do NOT ship it as the `wehrmacht` tables.** Every eval harness here
draws its trials from the same 62 messages, so a table counted from all of
them would contaminate every measurement made after it. **It ships as
`-l hgnord`** — a separate language built by `eval/build_hgnord_ngrams.py`
from a *stated* message set (all 48 clean decrypts, 5 132 letters, printed
by name when it runs), the same w = 1000 mix, with a `lang_coeffs` row
copying wehrmacht's `0.25·L` — and the evals stay on `wehrmacht`. Its use
is HG Nord traffic that was never read, which is not in the corpus and so
cannot leak. Still open: whether it transfers to a second
collection (none is in the repo), and how it composes with the day-key
levers of §3, which are the other in-network prior.

**What is left for L=80 below `-R 100`.** The restart curve (15.1% at
`-R 8`, 36.0% at 100, 52.6% at 1000) is the whole story at that budget on
the *stock* tables, and every seeding, filtering and re-ranking variant
tried here is dominated by spending the same compute on it. The counted
table is the one thing that moved it, and it did so from the scoring side.

**3. Attack several messages from ONE DAY jointly.** Every measurement in
this repo attacks a single message, but real traffic came in **day keys**: every
message on a net that day shared reflector, wheel order, ring settings and
plugboard, and differed only in the per-message start position. So `N` messages
from one day are `N` independent observations of the *same* key over a keyspace
that does **not** grow — which is the one lever that attacks the limit `-R`
cannot move.

**DEMONSTRATED ON REAL TRAFFIC — and it beat this writeup.** ALVPM and ALRHG
(09.09.1941) gave up their shared day key to an ordinary ciphertext-only attack;
`GEHRG`, unbroken for twenty years and broken elsewhere only in July 2026 with
no key published, then fell in **0.08 s on one thread** as a bare 17 576-key
**start-position** sweep, margin +6.90 sd. The argument below is that `N`
messages from one day are `N` observations of a keyspace that does not *grow*;
in practice, once the shared key is known the remaining messages collapse to
their own start position — a reduction of ~1.6e8, not a factor of `√N`. **The
value of a same-day group is front-loaded**: break one message the hard way and
the rest of the day is nearly free. That does not remove the work below (the
joint *statistic* over `N` messages, for when no single message breaks alone),
but it changes the priority — try the day's easiest message alone first.
→ `eval/MODERN_BREAKING_NOTES.md` §5j.

*Why it should be strong.* `--confidence` already supplies the arithmetic: a
break needs the true key's `z` to clear `√(2 ln K)`. Score a candidate day key
against `N` messages and the true key's signal accumulates over `N·L`
characters while `K` — and so the bar — is unchanged, i.e. `z` grows roughly as
`√N`. The measured residue at L=167 is a **5% scoring floor** plus climb
failure (`CLAUDE.md`, "The unknown-key break rate"), and the floor is exactly
what a `√N` gain erodes: two messages should beat any affordable increase in
`-R`. The plugboard is where most of it lands, since it is the expensive half
and is shared across the whole day.

*Why it is affordable.* The obvious objection is that `N` messages carry `N`
independent start positions, so the joint space looks like `shared × 26^(3N)`.
It is not: for a **fixed** shared key the best start for message *i* does not
depend on message *j*, so each message is optimised on its own and the cost is
`shared × N × 26³` — **additive in `N`, not exponential**. That is the whole
reason this is worth building.

*The subtlety to get right.* Because each message contributes a **maximum** over
its own ~17 576 starts, the joint statistic is a sum of maxima rather than a sum
of scores, and each maximum carries its own `√(2 ln 26³)` chance inflation. The
correction is a constant `N·√(2 ln 26³)` offset, not a `√(2 ln K)` over the
joint space — getting this backwards would make a joint sweep look significant
on noise. `--confidence`'s null machinery is the right place to put it.

*Is there a target? Checked — yes, but the biggest group is the doubtful one.*
Six of the 18 challenge ciphertexts are no longer unbroken (§5a), which leaves
twelve, and among those the same-day groups are:

| day | messages | letters |
|---|---|---:|
| **30 Sep 1941** | BYQMZ (167), FKQLZ (107), XFEDT (97) | **371** |
| 11 Jul 1941 | AWTZK (49), ZNLZT (69) | 118 |
| 29 Sep 1941 | QTXMA (155), SZAEJ (51) | 206 |

So the capability does have a target, and 30 Sep is a group of three sharing a
batch as well as a day. **But the J test (§5b) says FKQLZ and XFEDT are probably
not a 26-letter cipher at all** — zero J in 204 pooled letters against 7.8
expected — so a joint attack on that group would be pooling one Enigma message
with two probable non-Enigma ones, which is worse than attacking BYQMZ alone. Do
not read "three messages, 371 letters" as `√3` of signal without settling that
first. 11 Jul is clean but short (118 letters total).

**Since that survey was written the 29 Sep pair has become reachable and then
useless**: QTXMA is transcribed (it is in the challenge set), and it is
measured **not Enigma outright** — IC z = +10.9, four unused letters at
P = 8.5e-08 (§5l). SZAEJ is 51 letters and Batch C. So of the three groups
above, **not one is a clean pair of Enigma messages on a shared day key.** The
current tally is 14 unbroken of the 19 challenge records, of which 9 carry an
indicator, and the only same-day multi-message groups are the three listed.
That is the binding constraint on this item: the statistics below are sound
and there is nothing to run them on.

→ `eval/MODERN_BREAKING_NOTES.md` §5a/§5b/§5l; `CLAUDE.md` "The unknown-key
break rate", `--confidence`.

### 3a. Can the INDICATORS remove the per-message start sweep? Mostly no

The cost argument above rests on each message contributing a maximum over its
own ~17 576 starts. Nine of the fourteen unbroken messages carry an indicator,
which derives the start directly — so the obvious refinement is to replace that
sweep with a derivation and get the joint statistic for free. The idea survives
only in a narrow form, and the reasons are worth recording because three of
them are dead ends that look attractive.

**The indicators carry NO information about the plugboard.** This is
arithmetic, not a measurement. Two indicators give six machine equations, and
the rotor core (with reflector) is an involution, so each line solves for its
own start letter: `s_k = steck[core_k[steck[G_k]]]`. Pick any board at all and
both message keys follow, consistently. No board is excluded, so no rotor key
is excluded. With `N` messages it stays exactly determined — `3N` equations
introducing `3N` unknown start letters — so more messages never help. The
no-self-encryption property adds nothing either: `s_k ≠ G_k` is automatically
true of whatever the machine emits.

What the indicators *do* give is a total collapse of the start subspace
**conditional on the board**: `board × 17576^N` becomes `board × 1`. That is
information about the starts given the board, never about the board.

**Deriving the start inside the climb is worse than not using the indicator.**
The start passes three letters through the plugboard twice, so six lookups must
all be right. Probe (n = 2000 per row, random keys and boards): with a board
that is *k* of 10 plugs correct, the derived start is right 1.4% of the time at
k = 5, 18.1% at k = 8, 43.5% at k = 9, 100% at k = 10. A second probe
(n = 300 per row) shows what that does to the objective — plaintext recovered
with the start **fixed** at the truth rises smoothly 4% → 24% → 58% → 100% as
*k* goes 0 → 5 → 8 → 10, while with the start **derived** it sits flat at the
~4% noise floor until k = 6 and only breaks away at k = 9. So the derivation
converts a smooth climbable surface into a needle with no gradient leading to
it. Given that essentially every short-message failure in this repo is a
*search* failure rather than a discrimination one, flattening the surface is
the worst available trade.

**The damage from ONE wrong plug has a closed form, and it is not small.** The
start survives exactly when none of the six lookups touches a mis-mapped
letter, i.e. with probability `((26 − w)/26)^6` for `w` mis-mapped letters.
Probe, n = 20 000 per row:

| one plug wrong by… | mis-mapped | survives | ruined | `((26−w)/26)^6` |
|---|---:|---:|---:|---:|
| being **absent** (both ends self-steckered) | 2 | 62.4% | **37.6%** | 62% |
| having one **endpoint moved** | 3 | 47.6% | **52.4%** | 48% |
| being **replaced** by a spurious pair | 4 | 37.0% | **63.0%** | 37% |

Agreement with the formula to within a percent says the six lookups fail
effectively independently — there is no meaningful cancellation where two wrong
lookups undo each other, so the naive calculation can be trusted for cases not
measured here.

Two things follow. **A missing plug is much cheaper than a spurious one**:
failing to find a plug mis-maps 2 letters, inventing one mis-maps 4 and nearly
doubles the damage, so an over-plugged board hurts the indicator about twice as
much as an under-plugged one at the same distance from the truth — worth
knowing when choosing a `--score` cap for any scheme that leans on indicators.
And read as a **test** rather than a derivation the same numbers are the point
of the thing: one wrong plug is caught 38–63% of the time, two wrong plugs 82%,
five 98.6%. That is a poor oracle for "is my board nearly right" and a very
sharp one for "is my board exactly right", which is exactly the role it is
given below.

**Watching the derived score along the climb catches nothing.** If the score
spikes only at the exact board, it is useless as a gradient but might work as a
*detector* — cheap, if evaluated on accepted moves only. It does not: recording
every accepted board and comparing the best ever visited against the board at
convergence gave them **equal in 25 of 25 trials**, at every level of
correctness, not merely for the exact case. Steepest ascent walks monotonically
uphill and never transits the true board on its way somewhere else, so the
end-of-climb check captures everything a per-step check would. (Small probe:
n = 25, and a toy steepest-ascent climb with no restarts, kick, staged schedule
or `try_repair`. Monotonicity is structural to steepest ascent rather than an
artefact of the toy, but the number is thin.)

**What does survive — a per-restart confirmation.** Once a climb has converged
on message 1, derive message 2's start from its indicator, decrypt, and add the
score. Three things make it worth having:

- It is nearly free. A climb costs ~10⁴ score evaluations per key; this costs
  one 3-letter decrypt plus one message decrypt, so ~0.01% of what was already
  spent on that key. **No score threshold is needed to gate it** — the
  threshold discussed during design was solving a cost problem that does not
  exist.
- The bar does not move. Message 2 contributes its full text as evidence while
  adding zero keys, so `√(2 ln K)` is unchanged.
- The all-or-nothing behaviour is a *feature* here. A merely-close board gets
  noise from message 2, so the joint score separates "exactly right" from
  "nearly right" — which raw n-gram scores do poorly.

**Do it at every restart's convergence, not only on the final best.** Each
restart is its own monotone climb and the merge keeps the board with the best
*message 1* score, so a restart that finds the true board can be discarded in
favour of one that scores higher on message 1 — precisely the scoring-failure
case this repo measures a floor for. Checking per restart costs `R` extra
decrypts against ~10⁴·`R` for the climbs and turns message 2 from a
confirmation of the winner into a second opinion on every candidate the search
produced.

**MEASURED, and above 80 letters it is total.** `eval/joint_score_gain.py`
(600 trials per length, the real climb at `-R 8` under the recommended recipe,
true rotor key given so that scoring is isolated from search by construction;
full method and raw numbers in `eval/results-joint-score-gain.txt`):

| L | exact | search fail | **scoring fail** | of miss | rescued |
|---:|---:|---:|---:|---:|---:|
| 40 | 0.3% | 9.5% | **90.2%** | 90% | 509/541 (94.1%) |
| 60 | 4.0% | 42.3% | **53.7%** | 56% | 322/322 (**100%**) |
| 80 | 12.5% | 60.7% | **26.8%** | 31% | 161/161 (**100%**) |
| 100 | 22.8% | 68.3% | **8.8%** | 11% | 53/53 (**100%**) |

So scoring failures are **90% of misses at 40 letters, 56% at 60, and 11% by
100**, and from 60 letters up every one of them is overturned.

**BUT AT `-R 8` IT DOES NOT CONVERT INTO BREAKS, and that is the finding that
matters.**
The rescue compares the true board against the impostor — and a real search
does not have the true board to put into that comparison. Joint re-ranking can
only promote a board the search ACTUALLY PRODUCED, so it helps exactly when
some restart found the truth while a *different* board won on message 1. At
`-R 8` that population is empty (300 trials per length, same recipe); it opens
to 1–2% by `-R 1000`, measured in the next block:

| L | answer right | wrong, **truth among the restarts** | truth absent |
|---:|---:|---:|---:|
| 40 | 0.3% | **0.0%** | 99.7% |
| 60 | 1.7% | **0.3%** | 98.0% |
| 80 | 12.7% | **0.0%** | 87.3% |
| 100 | 25.3% | **0.0%** | 74.7% |

**One trial in 1200.** When the search is wrong it is not because the truth was
found and mis-ranked; the truth was never reached.

**Raising `-R` OPENS that door wide — but only past `-R 1000`, and only when a
board is judged by whether the plaintext reads rather than by an exact match.**
Both qualifications were missing from the first two attempts at this question,
and each on its own was enough to hide the effect. Measured to `-R 5000` at
four lengths, 350 paired trials per cell, a board counting as recovered at
**≥ 50% of the plaintext** (`eval/restart_ladder.py`, full numbers in
`eval/results-restart-ladder.txt`).

**Recovery is still climbing at `-R 5000`** at every length but 40 — the
1000 → 5000 step is worth +4.9pp at L = 60, +6.0pp at L = 80 and +8.9pp at
L = 100. Recovery at ≥ 50%, exact in brackets:

| `-R` | L = 40 | L = 60 | L = 80 | L = 100 |
|---:|---:|---:|---:|---:|
| 8 | 1.4% (0.3) | 6.0% (4.3) | 15.1% (13.4) | 26.6% (22.6) |
| 100 | 1.7% (0.6) | 12.9% (9.1) | 36.0% (30.0) | 55.1% (46.6) |
| 1000 | 3.7% (1.4) | 25.4% (16.6) | 52.6% (42.9) | 75.1% (64.3) |
| **5000** | 4.0% (1.4) | 30.3% (20.0) | 58.6% (48.6) | 84.0% (71.7) |

**L = 40 saturates** — flat at 1.4% exact from `-R 1000` — which is what the
98% scoring-failure share there predicts.

**The conversion population grows by more than an order of magnitude.** `conv`
= the reported answer did not clear 50% but a CONVERGED board would have:

| `-R` | L = 40 | L = 60 | L = 80 | L = 100 |
|---:|---:|---:|---:|---:|
| 8 | 0.9% | 0.3% | 0.3% | 0.0% |
| 1000 | 12.6% | 15.4% | 9.1% | 6.3% |
| 5000 | **22.6%** | **23.7%** | **15.7%** | 6.9% |

At L = 60, `-R 5000`, the search **produces a good board in 23.7% of the trials
where it reports a bad one**. The earlier "one trial in 1200", and its
successor "1.7%", were both measured at low `-R` under the exact criterion.
Neither generalises.

**But joint re-ranking mostly misses it, and the cause is the WINDOW rather
than the method.** Over the search's top-8 boards it promotes a good one only
4–38% of the time, because the good board is nowhere near the top of the
search's own ranking: mean rank on conv trials at `-R 5000` is 146/129/113/57
at L = 40/60/80/100. Share of conv trials whose good board is within rank `K`
— a *necessary* condition for a top-`K` re-rank to find it:

| L | `-R` | ≤ 8 | ≤ 32 | ≤ 128 | ≤ 512 |
|---:|---:|---:|---:|---:|---:|
| 60 | 100 | 71% | 94% | 100% | 100% |
| 60 | 5000 | 34% | 65% | 76% | 93% |
| 80 | 5000 | 33% | 55% | 78% | 93% |
| 100 | 5000 | 50% | 67% | 83% | 100% |

**MEASURED, and the projection that stood here was optimistic by ~1.6×**
(`eval/results-rerank-depth.txt`, 200 paired trials, depths 8/32/128). It
assumed the conditional rate — promoted ÷ in-window — stays at ~50% as the list
deepens. It falls: 46 → 31 → 27% at L = 60 and 53 → 47 → 40% at L = 80. A
deeper list does surface the good board, which then loses to one of the extra
competitors the same list admits. Promotion is not even monotone in `K`.

promoted@K / ceiling@K, `-R 5000`, and what that adds to recovery:

| L | conv | K=8 | K=32 | K=128 | gain@32 |
|---:|---:|---|---|---|---:|
| 40 | 22.5% | 4% / 24% | 7% / 44% | 11% / 60% | +1.6pp |
| 60 | 23.0% | 17% / 37% | 22% / 70% | 22% / 80% | **+5.1pp** |
| 80 | 18.0% | 19% / 36% | 25% / 53% | 31% / 78% | +4.5pp |
| 100 | 7.5% | 40% / 53% | 40% / 67% | 40% / 87% | +3.0pp |

**`K` = 32 is the operating point** — all of the L = 60 and L = 100 gain, most
of L = 80, at a quarter of the cost. That is the same recommendation the rank
data gave for a *different* reason: the limit is not that deeper lists lack the
board (at K = 128 they hold 78–87% of them) but that the joint score cannot
pick it out of a crowded list.

**The gain peaks in the middle, and one ratio explains it** — what a second
message is worth (~0.85 log units per letter) against the impostor's lead on
message 1, both measured in the same run:

| L | impostor lead | msg 2 worth | ratio | conditional at K = 8 |
|---:|---:|---:|---:|---:|
| 40 | 91.3 | ~35 | 0.38 | 17% |
| 60 | 69.7 | ~52 | 0.75 | 46% |
| 80 | 54.3 | ~70 | 1.29 | 53% |
| 100 | 36.6 | ~87 | 2.38 | 75% |

Monotone at every length. Below a ratio of 1 no list depth rescues the trial;
above it a shallow list already suffices. L = 40 is flat in `K` for exactly
that reason — depth was never its binding constraint. The two ends are limited
oppositely: at L = 40 the conv population is large but unconvertible, at
L = 100 nearly all of it converts but the search rarely fails in the first
place.

**What the scoring failures ARE — more restarts find better-SCORING impostors,
not NEARER ones.** Mean plugs shared with the truth, and the winner's lead over
the true board in log units over the whole message:

| `-R` | L = 40 | L = 60 | L = 80 | L = 100 |
|---:|---:|---:|---:|---:|
| 8 | 0.65 / 79.5 | 0.78 / 57.8 | 1.22 / 44.9 | 2.43 / 31.0 |
| 5000 | 0.77 / 89.9 | 0.95 / 69.6 | 1.13 / 52.6 | 2.38 / 40.3 |

**Overlap is flat across a 625× range of `-R` while the lead grows.** These are
not near-misses being closed in on — they are unrelated boards that fit the
ciphertext better than the truth does, decrypting 8–18% of the message. SEARCH
failures do the opposite and are retired: at L = 100 they fall from 236 trials
to 24 and their deficit narrows from −120.7 to −44.1 log units. So the scoring
share of the residue rises with `-R` everywhere (L = 100: 8% → 57%; L = 80:
30% → 82%; L = 40: 90% → 98%).

**The asymmetry joint scoring depends on is confirmed at scale.** An impostor
derives message 2's true start in **0.0–0.3%** of cases at every length and
every `-R` (n ≈ 300 per cell); a correct board derives it always.

**Where the TRUE board ranks is not the problem.** When the search converges on
it, it is rank 1 in 86–96% of trials at L = 60–100 and inside the top 8 in
96–100%. The deep ranks above belong to the *other* boards clearing 50%, which
are far more numerous — present in 54.0% of L = 60 trials against the truth's
22.9% — and much worse ranked.

So the honest summary is: **the discrimination property is real, the conversion
population is far larger than previously recorded, and the end-to-end gain is
+1.6 to +5.1pp — measured, at a candidate depth of 32.** It peaks at
L = 60–80: at 40 letters the conversion population is large but almost nothing
in it can be overturned, and at 100 nearly all of it converts but the search
rarely fails in the first place.

**How the search is run, exactly**, because the result is meaningless without
it: `-u B -w <true> -r <true> -g <true start1>` are all pinned, so the keyspace
holds one rotor key and only the plugboard is searched. `s_got` is the score on
the **last progress line** — what the run actually reports — with the board
parsed off the same line; `s_true` is the same binary and model with `-s <true
board>` and no `-c`. "Rescued" is a **two-way** comparison of true against that
one impostor, not a re-ranking of every candidate.

**It is not the √2 a plain joint score would give** — it is the asymmetry: the
true board derives the **correct** start for message 2 and collects a full
German decrypt, while the impostor derives a wrong one and collects noise.
Measured on the scoring failures themselves (400 trials per length):

| L | mean correct plugs in the impostor | impostor's start2 right |
|---:|---:|---:|
| 40 | 0.69 | 0.3% |
| 60 | 1.15 | 0.9% |
| 80 | 1.66 | 3.0% |
| 100 | 3.83 | 21.7% |

At 100 letters the impostor is closer and gets the right start a fifth of the
time — **and the rescue is still 53/53**. Getting the start right is not
enough: a 3.8-of-10 board decrypts message 2 only partially while the true
board decrypts it perfectly, so the truth still wins. The mechanism is
therefore sturdier than "the impostor gets noise" suggests.

> **This table and the `start2` figures above describe DIFFERENT populations,
> and the gap is the criterion, not a disagreement.** The ladder reports
> 0.0–0.3% right-start impostors at every length where this one reports 21.7%
> at L = 100. Re-running the ladder's own records under *this* table's
> definition — non-**exact** rather than non-**recovered** — reproduces it:
> n = 35, 5.06 plugs, **17.1%** at L = 100, `-R 8`, against 3.83 and 21.7%
> here. Judging at 50% moves the near-miss boards (8–9 plugs right) out of the
> failure population and into the recoveries, and those are precisely the ones
> that derive a correct start. Both numbers are right about their own
> population; quote neither without saying which.

**The rescue degrades at 40 letters, and the reason is not the one to guess.**
It is *not* impostors deriving a correct start — of 9 unrescued cases probed
separately, **zero** did; all had 0–1 correct plugs. They fail because message
2 is a **fixed quantity of evidence** and at 40 letters a scoring failure can
exceed it: those 9 impostors led on message 1 by 12.8 to 116.6 log units, where
a 40-letter German decrypt is worth only ~30–40. A longer second message, or a
third, would close them. The 90% rate at L = 40 is itself the signature of the
regime — 40 letters is ~1.6× the ~25-letter unicity distance for this traffic,
so many messages genuinely admit more than one plausible decrypt.

*Five harness errors, in the order found. Each made the result look BETTER or
SIMPLER than it was, none announced itself, and the last two came from
questions about the METHOD rather than from re-reading the code.*

1. **Scored random wrong ROTOR KEYS against the true board** — z = 9.6 at
   L = 60 against a 5.3 bar, true key first in 100% of trials, i.e. no scoring
   failures at all. A board never fitted to the ciphertext is not a competitor.
2. **Compared boards as STRINGS** while the binary normalises pair order, so
   one board spelled two ways counted as different: 40% of the L = 100
   "failures" were the true board itself, producing a tidy 100/92/57%
   falling-with-length trend with a plausible mechanism ready to explain it.
3. **Ran a bare `-q` climb** with none of `-f -S i4f10 -J --polish` — 0.5%
   exact at L = 80 against CLAUDE.md's 12.0% at L = 82. A weak climb lands far
   from the truth, making the impostor trivially easy to reject.
4. **Classified with quadgrams while the climb maximised fused** — a *biased*
   mismatch, since a climbed board is by construction competitive on fused. Read
   19% of misses at L = 60 where the truth is ~54%.
5. **Took `s_got` from the best `--dump-all` line.** `--polish` runs after all
   restarts and never appears there: the final reported score beats the best
   dumpall line in **8 of 12** runs, by up to 0.72. That understated the score
   (scoring failures undercounted) *and* used the wrong board as the impostor.

**Its limitation is the one that matters**, and the conversion table above is
the sharp form of it. A second message is a *confirmation* instrument. Two uses
survive:

- **Deciding whether a hit is real.** When the search does find the board
  (12.7% of trials at L = 80, 25.3% at L = 100), the joint score raises the
  margin while the `√(2 ln K)` bar does not move, because message 2 adds no
  keys. In the 70–110 letter band, where a single message's true-key z sits
  near the threshold (z = 2.20 at 69 letters against a bar of 6.15, but 7.59 at
  113), that can be the difference between a defensible break and an unusable
  one.
- **Testing a candidate day key across several messages at once** — the GEHRG
  pattern in §5j, cheap and it fails loudly.

A third use is worth **+1.6 to +5.1pp** and is free where it applies:
**re-ranking the search's own converged boards** at a depth of ~32, as measured
above. What none of them helps is the case that dominates short texts — **the
climb not reaching the board at all**, 55–99% of trials at every length
measured here. That is a SEARCH problem.

**At the short end the lever is a LONGER second message, not a deeper list.**
The conditional promotion rate tracks the ratio of what message 2 supplies
(~0.85 log units per letter) to the impostor's lead on message 1, and at
L = 40 that ratio is 0.38 — no candidate depth rescues a trial below 1. Two
60-letter messages convert better than two 40-letter ones, and a *third*
message is the natural extension where only short traffic exists.

**And the main finding to take away from all of this is about `-R`, not about
second messages.** The same sweep measures the lever that does work at these
lengths, and it is still paying at a thousand restarts:

| | `-R 8` | `-R 32` | `-R 100` | `-R 316` | `-R 1000` |
|---|---:|---:|---:|---:|---:|
| exact recovery, L = 60 | 4.3% | 6.9% | 9.1% | 11.7% | **16.6%** |
| exact recovery, L = 80 | 13.4% | 23.7% | 30.0% | 36.0% | **42.9%** |

**No flattening anywhere in the range.** Recovery is close to linear in log `R`
— about **+6pp per 3.16×** at L = 80 and +4pp at L = 60 — and the last step
(316 → 1000) is the **largest single step at both lengths**, +6.9pp and +4.9pp.
Whatever the ceiling is, `-R 1000` is not near it. That is consistent with
CLAUDE.md's own plugboard-tier table (12.0% at `-R 8`, 32.0% at `-R 64`,
L = 82); this harness reads a little differently because of the plaintext pool
(whole messages, some corpus-flagged garbled, against `prepass_ab.py`'s
concatenated corpus) and because its trials are a different set — the earlier
`-R 8`/`32`/`100` sweep's generator was never committed, so those cells are
re-measured here rather than reproduced.

So for a short text the order of business is: **spend on `-R`, bought with
`-T`, and spend more than feels reasonable** — a thousand restarts is still on
the steep part of the curve; then the message-key prior in §3b, which needs no
second message; and only then a second message — for confirming what you found,
plus **+1.6 to +5.1pp** from re-ranking its converged boards at depth ~32,
rather than for finding it.

**A start SWEEP degrades gracefully where the indicator does not**, which is
the inversion to remember if this is ever revisited. Scoring message 2 across
its 17 576 starts under a *partially* recovered board still favours the true
start, because that is 80+ letters of evidence rather than 3. So the route to a
genuine joint climb — one where the board sees the summed text — runs through
sweeping message 2's start against message 1's partial board, with the
indicators used afterwards as confirmation. That is more expensive than the
derivation and was not designed further.

### 3b. The message keys are NOT uniform — cillies, and a prior worth building

Checking whether two messages on a day ever share a start turned up something
bigger, and it is the one lever from this investigation that needs **no group,
no board and no indicator** — it applies to every message including the single
ones.

**The non-circular proof is the collision rate.** Among the 49 operator-chosen
starts on published rings there are **8 colliding pairs**; uniform choice over
17 576 predicts **0.067**. Under Poisson that is p ≈ 4e-14. No judgement about
which strings "look like words" enters it. Three *different* messages on
27 Sep 1941 — different lengths, different Grundstellungen, entirely different
plaintexts — were all enciphered at message key `WAS`.

On categories fixed independently of this data (keyboard geometry as
historically documented, and repeated letters), 16 of 49 = **33%**:

| | count |
|---|---:|
| keyboard column (`RFV`, `TGB`×2, `WSX`, `VFR`) | 5 |
| keyboard run (`WER`, `RTZ`, `TRE`, `YXC`) | 5 |
| repeated letter (`AFF`, `OFF`, `ALA`) | 6 |

A further ~37% are German words or names (`WAS`, `SEE`, `SAU`, `HEN`, `IDA`,
`DOR`, `GUT`, `PIK`, `KLO`…). **That figure is circular** — the word list was
assembled after looking at these very strings — and must not be quoted as a
measurement. It is recorded only to say that the 33% is a floor, not a ceiling.
Several of the 14 unclassified strings are patterns the rules simply did not
encode (`IJN` and `MKO` are columns on the Enigma keyboard rather than the
typewriter one; `OPQ` is a run).

**The two halves of the indicator differ sharply, and backwards.** The
Grundstellung — sent *in clear* — behaves as random: 0 collisions in 55, and
2 of 55 in the objective categories. The message key, the half actually
protecting the message, is the one chosen from a small mental shortlist. The
mechanism is presumably that a Grundstellung is set once and forgotten while a
message key had to be typed and then dialled up again, so it wanted to be
memorable.

*What to build.* A prior over starts, then sweep in prior order. The design
that keeps it honest is to build it **only** from sources independent of these
49 starts:

- keyboard geometry (columns, runs) — historically documented, not fitted here;
- repeated-letter patterns;
- word-likeness from `ngrams/wehrmacht_trigrams.txt`, which comes from the
  Appendix C statistics and has never seen a start position.

Then report **recall@N** against the 49 known starts. Nothing is tuned on them,
so that curve is a real estimate rather than the circular 37% above.

*Why it is worth more than throughput.* Ordering the sweep finds the true start
earlier, which is nice but only a constant. The real gain is statistical: done
as a **prior-weighted test** rather than a truncation, it lowers the effective
bar without excluding anything, and the bar is what short messages actually die
on. As a rough scale, testing 500 likely starts rather than 17 576 takes
`√(2 ln K)` on that factor from 4.42 to 3.53 — most of a sigma, which is about
what doubling the message length buys.

*The caveat to carry.* 49 starts, one network, four months, quite possibly a
handful of operators. The phenomenon is well documented historically, but the
specific shape of this distribution need not transfer — least of all to BYQMZ,
which is Batch C and may not even be the same network.

**4. Known-word and X-segmentation bonuses — MEASURED DOWN; do not add them to
the score.** The idea: after each rotor setting's climb, score the candidate
plaintext for whole known words and for the X segmentation rate, and add that
as a bonus. It is what a human reader does with a decrypt the quadgram model has
undervalued, and it looked strong — on FTNBK, the message that prompted it, the
combination lifts the true key from **z = 0.90 to 11.21**, across the 6.15 bar a
160M-key sweep sets.

*It does not survive the corpus.* Measured over all 46 authentic messages with a
known key (48 wrong keys each as a per-message null, board hidden on both arms,
`-R 32`), the median gain is +1.64 z — and that median is the wrong summary.
Split by whether the message was already breakable on quadgrams alone, it
inverts:

| | n | median gain | helped |
|---|---:|---:|---:|
| already above the bar | 25 | **+7.75** | 20 of 25 |
| **below** the bar | 21 | **−0.33** | 7 of 21 |

`corr(quad z, gain) = +0.40`. The net effect on breakability is **one message**,
25 → 26 of 46, with a flip in each direction (up FTNBK, FDTZP; down RDNAQ).

*The mechanism is what closes it, not the size of the effect.* Among the 21
below-bar messages, **18 have a word-feature z of about −0.2** — the "no words
found at all" floor. The word bonus only fires once the climb has *already*
recovered readable plaintext; where the climb fails at the true key, the
true-key decrypt is as wordless as the wrong-key ones. So this is not a
weighting problem to be tuned out: no reweighting extracts signal from a feature
that is flat across the null and the truth alike. The regressions are the
mirror — an equal-weight sum of standardised features adds two near-noise terms
to a quad z of 36, inflating the composite's own sd and *lowering* z (−5.38,
−5.26, −4.51 on the three strongest messages).

*The same denominator caveat as item 5 applies here, and it does NOT overturn
this entry.* The below-bar population these numbers are computed over is
overwhelmingly *search* failures, so "the word bonus rarely fires there" is
partly a statement about that population rather than about the feature. What
closes item 4 regardless is the **form**: an additive, standardised score term
*dilutes* a good signal when it contributes noise (the −5.38/−5.26/−4.51
regressions above), so it can lose outright. A one-sided flag cannot, which is
why item 5's variant survives in that shape and this one does not.

*FTNBK is real but narrow*, and worth knowing as a class: its climb **does**
produce readable plaintext at the true key, and the pathology is specifically
that quadgrams will not reward what it recovered. Across the corpus that shape
is one clean case plus FDTZP (already at 5.29 and needing only a nudge). A
bounded opt-in *rescue* — re-rank the top-N converged boards on known words,
cost capped, failure mode "no change" — is the only form still defensible, and
it is close to
`--crib-rerank`, which is already measured down for the same reason.

*The general lesson, worth more than the result:* for anything whose value
depends on the search having **partly succeeded**, report the split by baseline,
never the median. Such a feature is necessarily strongest in the half where it
cannot change the outcome.

→ `eval/word_segment_probe.py` (the reproducer; `summarise()` re-reads the saved
JSON so the reading can be revisited without repeating the climbs),
`eval/results-word-segment.txt` / `.json`.

**5. Repeated text with an X between — SHIPPED as `--self-crib-seeds`, and it
beats `-R`.** The seeder is now in `src/crib.cc` (see `CLAUDE.md`), which closes
the item's last open half. Two things came out of building it that the probes
could not see, and one of them is a correction to the numbers below.

*The measured sweep cost was ~10× too high, against the seeder.*
`eval/seeded_sweep.py` drove the method from Python, one process per (key,
seed). `--polish` is a **once-per-run** finisher costing ~10 700 `score_iter`,
so that rig made every key pay a full finisher, while the baseline arm swept all
676 keys in one process and paid it once. In the tool both arms pay it once. The
honest sweep numbers (`-g A..`, 676 keys, 30 trials,
`eval/self_crib_ab.py`):

| arm | mean %-correct | exact | `score_iter` | per key |
|---|---:|---:|---:|---:|
| `-R 1` | 15.2 | 3/30 | 1 543 131 | 2 283 |
| `-R 4` | 31.1 | 8/30 | 6 165 494 | 9 121 |
| `-R 8` | 40.7 | 11/30 | 12 329 190 | 18 238 |
| `-R 16` | 56.5 | 16/30 | 24 670 103 | 36 494 |
| **`--self-crib-seeds 1`** | **70.9** | **20/30** | **284 536** | **421** |
| `--self-crib-seeds 3` | 77.3 | 22/30 | 897 999 | 1 328 |
| `--self-crib-seeds 5` | 83.7 | 24/30 | 1 549 424 | 2 292 |

`K = 1` beats `-R 16` — 20/30 against 16/30 — at **87× less compute**, and is
5.4× cheaper than the *cheapest* baseline while recovering 20/30 against 3/30.
The Python rig had this at 13/20 against 4/20 with the seeded arm merely
cost-*matched*; correcting the finisher accounting turns a matched-compute win
into a nearly two-orders-of-magnitude one.

*`--self-crib-length` is a knob that only loses — the default is 4.* The floor
drops short hypotheses, and the reasoning that motivated it (an `L = 4` menu
rejects nothing) does not survive contact: per-key cost is **flat** across the
whole range (384–454 `score_iter`), because the cost is the `K` climbs and not
the deduction. Recovery at `K = 1`, 30 trials:

| `L` | 2 | **3** | **4** | 5 | 6 | 7 | 8 |
|---|---:|---:|---:|---:|---:|---:|---:|
| exact | 18/30 | **20/30** | **20/30** | 18/30 | 17/30 | 14/30 | 7/30 |

3 and 4 tie on a plateau and everything else loses. 4 is the default because it
is also the shortest signature the corpus contains (`HOCK`); the flag stays so a
caller who *knows* a network's names are long can say so, not as a tuning knob.
The weak short hypotheses cost nothing because the IC ranking already discards
them.

*The X between the copies is REQUIRED, and dropping it is viable — measured,
not built.* `--self-crib-seeds` guesses `steck[X]` and seeds `self_crib_try`
with exactly that, so the equality edges cannot start anything until an anchor
propagates the guess into the message. A doubling with **no separator at all**
— `SIEGFRIEDSIEGFRIED` — therefore forms no hypothesis and is invisible. Three
of the 66 corpus messages carry a 6+ separator-free doubling and no
X-separated one anywhere: `SIEGFRIED`, `OSTROW`, `ROSENOW`.

The algebra does not need the X. An equality edge gives
`steck[c_j] = core_j[core_i[steck[c_i]]]`, which relates two *ciphertext*
letters' plugs and mentions no plaintext; guess `steck[c_0]` instead of
`steck[X]` and the same closure runs. What is lost is edges, not grounding.
`eval/selfcrib_noanchor.py`, true key, 200 trials, 10-pair board, 6+ letters —
the middle arm is the controlled one, the same word at the same alignment with
only the assertion withheld:

| arm | survivors | cables | correct exists | rank 1 | top-5 |
|---|---:|---:|---:|---:|---:|
| `W X W`, separator asserted | 4.9 | 4.2 | 197/200 | 167 | 192 |
| `W X W`, anchor withheld | 6.6 | 3.7 | 195/200 | 142 | 182 |
| `W W`, no anchor at all | 8.7 | 3.4 | 195/200 | 117 | 168 |
| `W W` + left flank asserted | 7.2 | 3.6 | 195/200 | 136 | 182 |

**The anchor is worth sharpness, not existence.** Withholding it costs 1.3×
more survivors and half a cable; the genuinely separator-free case costs 1.8×
more survivors (8.7) and 0.8 fewer cables. What barely moves is **whether a
correct hypothesis exists at all** — 197/200 against 195/200 — so recall is
essentially intact and only the *ranking* degrades, top-5 96% → 84%. At the
shipped `K = 10` operating point 8.7 survivors are all climbed anyway, so the
extra cost is close to nothing in absolute terms.

**A tandem repeat is not anchorless in practice, and that is the design point.**
It has no separator, but it usually has an X *before* it — 4 of 4 in this
corpus, matching the 96% left-flank rate already recorded for the separated
case. Asserting that flank recovers most of the loss: top-5 goes 168 → **182**,
level with the separated word whose own anchor is withheld. So the variant
worth shipping is *tandem with flanks*, not tandem bare.

**It should be OPT-IN, and the cost decides that rather than the benefit.**
Enumerating gap 0 alongside gap 1 **doubles the hypothesis count** — 45 024 →
45 552 more, +101% over the corpus — and per-key cost tracks hypothesis count
almost linearly (2 196 hypotheses ↔ 2 428 µs, 1 328 ↔ 1 065). That would take
the seeder from ~2 428 µs per key to ~4 900, past the 2 901 µs of the `-R 16`
baseline it is measured against, i.e. it would cost the feature its headline.
The coverage bought is **3 of 66 messages, +4.5pp** (`SIEGFRIED`, `OSTROW`,
`ROSENOW`). A doubling of cost for 4.5pp is the classic opt-in profile.

Two caveats before acting on it. The `W W` pool is **4 messages**, so those rows
rest on a narrow base however many trials are drawn from them — and that is a
corpus limit, not a sampling one, so more trials cannot fix it. And this is the
**true key**: whether wrong keys also survive more — which would cost
discrimination on a sweep — is unmeasured, the same gap the crib-seeds work had
to close separately, and it needs the implementation to measure.

*The C++ closure is checked against the probe, not just against outcomes.* A
wrong deduction could still recover messages by luck, so the two are compared on
the **number of distinct surviving seeds per key** — a structural quantity —
and they agree exactly, 0 mismatches over 6 keys spanning 1 to 43 seeds.

**5. Repeated text with an X between — the REPORTER is shipped as
`--doubling-report L`; the SCORE BONUS and the SELF-CRIB FILTER are measured
down; the SIGNATURE SEEDER beats `-R` at matched compute (**at ~100 letters —
at 167 it does not; see the `--self-crib-seeds` entry in `CLAUDE.md`**) and is
SHIPPED as `--self-crib-seeds`.** The split
is
the whole story of this item. As a *confirmation signal* — report the doubling,
change no ranking — it works and is now in `src/progress.cc` as
`--doubling-report L`
(gate at `--doubling-z Z`, default 3): see the entry in `CLAUDE.md`, note
(a)/(b)
below for why that shape is the defensible one, and `tests/run_tests.sh` for
the checks. As a *score bonus* (note (e)) it
is dead: 140 genuine 17 576-key sweeps found **zero** trials where the climb
recovered the plaintext and the score still lost, so there was nothing for a
post-climb bonus to act on.

Everything else below is still `eval/` probes only — no flag and no `make bench`
number for the anchored variant, the self-crib deduction, or the score bonus.
Where this entry says "the settled setting" it means the configuration those
probes standardised on. The headline that used to sit here — *15 of 15 real
scoring failures rescued, 0 false positives in 8 928* — is the probe's number
for the DETECTOR, and it is the reason the reporter was worth building; it is
not a claim about the bonus, which the sweep settled separately.

Telegraphic German doubles important words around the X separator:
`ZANDERSXZANDERS`, `FORDXFORD`, the `LNKXLNKX` in Nr 214. The test is that two
runs are identical **to each other** — not that either is a word anyone listed
in advance — so unlike item 4 it needs no vocabulary.

*The rule, precisely* — `W` `X` `V` with `|W| = |V| = L`, **6 ≤ L ≤ 16**,
neither copy containing an X, exactly one X between them, and at most **one
position-wise substitution** between `W` and `V`. So `BERLINXBERLIM` fires and
`BERLINXBERLMM` does not. Substitutions only, not indels — which matches the
physics, since Enigma has no diffusion and a corrupted ciphertext letter
corrupts exactly one plaintext letter, so transmission garbles *are*
substitutions; an operator dropping a letter misaligns the copies and is missed.
**`MAXLEN` was 12 and silently missed the corpus's longest real doubling**
(`STUERZBAECHER`, 13, in DAFPX): a 13-letter repeat does not decompose into a
matching 12-letter one, because sliding the window puts the copies out of
alignment. 16 catches it at no null cost and saturates there.

*The text-level precondition* (`eval/doubling_probe.py`, 50 messages with a
clean recorded plaintext):

| min len | mismatches | real messages | shuffled-null rate |
|---:|---:|---:|---:|
| 4 | 0 | 17 of 50 (34%) | 0.005% |
| **6** | **≤1** | **22 of 50 (44%)** | **0.000%** |

**`len≥6` with one mismatch dominates `len≥4` exact** — more real messages at a
null rate no higher — because real traffic is garbled and an exact test discards
genuine hits (`PLYUSSA`/`PLJUSSA`, `ZANDEYS`/`ZANDERS`, `SIOBEN`/`SIEBEN`).
Never ship the exact form. The hits are `KUSOW`, `SAGOSKA`, `STARAJARUSSA`,
`OPOTSCHKA`, `TSCHEDINOVA`, `WASCHBUSCH`, `ROMANOWO`, `ZANDERS` — Russian
village names and German surnames, the operationally specific material no fixed
vocabulary carries.

*That "0.000%" is a floor, not a rate, and it was the wrong population*
(`eval/doubling_null_probe.py`). 20 000 shuffles expect **0.28** hits at this
rule, so zero was the likely outcome and bounded nothing — and shuffled real
decrypts are not what the rule would ever be applied to. **The population that
matters is decrypts at wrong rotor keys with the plugboard hill-climbed**, and
its null is:

> **≈ 5e-6 — one false hit per ~200 000 climbed candidates.**

*Where that comes from.* A window needs an X at the centre (probability `p`)
and `2L` non-X flanking letters with ≤1 mismatch, so with `A` = P(two letters
equal and neither X) and `B` = P(both non-X),

    E[hits] = Σ_L (n − 2L) · p · [ A^L + L · A^(L−1) · (B − A) ]

Each extra letter costs `B/A ≈ 16`, so the threshold `L = 6` sets the rate
almost alone, and within it the one-mismatch term dominates. On the climbed
population (`X` = **2.41%**, `A` = 0.0508) that gives **4.9e-6**.

*Why this population is SAFER than the shuffle null, not worse.* The rate is
roughly linear in the X-rate, because the rule needs an X separator. A
plugboard climb maximises an n-gram score and German prose is X-poor, so
climbing a **wrong** key drives X *down* — **2.41% against 5.58%** in true-key
decrypts and 6.84% in the shuffles. The one letter the rule depends on moves
the safe way.

*And the closed form is confirmed, not assumed.* It presumes memoryless
letters, which real German badly violates — a bigram chain fitted to the corpus
fires ~9× more often than its letter frequencies predict. That penalty does
**not** carry over, because climbed wrong-key text is nearly structureless: its
bigram IC is **1.07×** what independence predicts, against **1.48×** for real
decrypts. Fitting both an i.i.d. and a bigram-Markov generator to the climbed
population and running 1.5 M trials each gives **16 hits in 3.0 M = 5.3e-6**,
95% CI [3.0e-6, 8.7e-6] — the closed form sits inside, and the Markov/i.i.d.
gap is not significant.

The direct count over the stored climbed decrypts — **0 in 5 888** — expects
0.03 and so demonstrates nothing on its own. Neither did the "0 false positives
in 8 928" quoted below, which expects 0.04.

*What the rate allows.* Expected false hits = candidates × 4.9e-6:

| climbed keys | 10 000 | **203 000** | 10⁷ | 10⁸ |
|---|---:|---:|---:|---:|
| expected false hits | 0.05 | **1.0** | 49 | 493 |

**So it cannot run across a whole sweep.** A real unknown-key run climbs
10⁷–10⁸ keys, which is tens to hundreds of spurious hits — against *one* true
key that carries a qualifying doubling only **28% of the time** (13 of 46
true-key decrypts). Swamped on both terms. It is sound as a **confirmer on a
shortlist**, below roughly **200 000 candidates**, which is the regime the
entry proposes it for.

*The result, on the population the feature is FOR*
(`eval/scoring_failure_probe.py`): 186 trials, short excerpts of authentic
telegraphic German cut to contain a doubling, random rotor key, random 10-pair
board, `-R 256`, 48 wrong keys each as a per-trial null. Every trial is
classified by separating the climb from the score:

| outcome | n | feature fires on the true key |
|---|---:|---:|
| break (climb recovers, z > bar) | 66 | 65 of 66 (98%) |
| **SCORING failure** (climb recovers, z ≤ bar) | **15** | **15 of 15 (100%)** |
| search failure (climb does not recover) | 105 | 0 of 105 (0%) |

**Rescue rate on scoring failures: 15 of 15**, where "rescue" means it fires on
the true key and on none of that trial's wrong keys, so the true key is
identified outright. **False positives: 0 of 8928** climbed wrong-key decrypts,
consistent with the 0 of 5888 measured separately below.

> **An earlier version of this entry reported "1 of 9" and called the rescue
> application DEAD. That was the wrong denominator and the conclusion was
> wrong.** The feature targets *scoring* failures; it was scored against every
> message below the detection bar, a population that is overwhelmingly *search*
> failures — 21 of 22 in that corpus. A search failure cannot be rescued by any
> plaintext-side feature, because there is no plaintext in the decrypt to read,
> so including them measures nothing about the feature. On the target population
> it was 1 for 1 there, and 9 for 9 here.

*Shorter messages DO expose scoring failures — measured, and this also corrects
an earlier claim here.* Conditional on the climb recovering at all:

| L | climb recovers | of those, SCORING failures |
|---:|---:|---:|
| **60** | 14 of 84 | **11 (79%)** |
| 100 | 38 of 69 | 4 (11%) |
| 140 | 29 of 33 | 0 (0%) |

At 60 letters a recovered message is *usually* a scoring failure, against 11% at
100 and none at 140 — consistent with a unicity distance of ~23 characters. The
earlier
note that shortening "buries scoring failures under search failures rather than
exposing them" was wrong as stated: search failures do dominate the raw trial
count (70 of 84 at L=60), which makes harvesting expensive, but the *rate*
conditional on recovery is an order of magnitude higher, not lower. Sample short
if you want scoring failures; just expect to pay ~10 trials per usable one.

*The end-to-end number needs the coverage multiplier*, because the trials above
were **constructed** to contain a doubling. Measured over random windows of
authentic plaintext, the fraction carrying one at `len≥6, mm≤1` is **25.8% at
L=60**, 42.1% at L=100, 52.6% at L=140 and 61.4% at L=200. So operationally the
feature resolves ≈26% of scoring failures at L=60 and ≈42% at L=100 — the 100%
above is *conditional on the doubling being present*, and must not be quoted
without this factor.

*Two design questions noted, not yet measured.*

**(a) Anchor on the X's first — MEASURED, and DOMINATED. Do not build it.**
The pattern telegraphic German is supposed to write is `XPARISXPARIMX`, not
`PARISXPARIM`, so the alternative to scanning every `(i, L)` window is to split
on X and compare adjacent segments — the segmentation fixes the candidate
lengths and the length loop disappears. `eval/doubling_anchored_probe.py`
measures the three predictions this entry used to carry.

| prediction | verdict |
|---|---|
| ~100× cheaper | **true** (133×) — and irrelevant |
| shorter `L` viable | **true on the null** — nothing to spend it on |
| little or no recall lost | **false** — and this is the axis that decides it |

*1. Cost is true and does not matter.* The scan is 911 window comparisons per
message; one plugboard climb on the same 151-letter message scores **18 441
boards × 151 letters = 2.78 M operations**, and the check would run once per
*converged* board. So the scan is **0.36% of a single climb** and anchoring
takes that to 0.003%. There is nothing on this axis to win.

*2. The null does fall, but the premise was wrong.* Anchoring cuts the chance
rate ~100× where it can be measured (`L≥3`: 4.765% → 0.045%; `L≥4`: 0.495% →
0.005%). But `L ≥ 6` was never forced by the null — the settled `len≥6, mm≤1`
already measures **0.000%**, so there was no chance rate to relieve. And under
anchoring a shorter length adds nothing anyway: 6 → 5 gains **+1** message
unanchored and **+0** anchored. The binding constraint is the X-enclosure, not
the length.

*3. Recall is lost, and one-directionally.* At item 5's setting the anchored
form finds **21 of 54 against 25**; at `mm≤1` the loss runs −3 to −8 across
`L = 7…3`. The head-to-head the trade was actually about — spend the
enclosure to buy a shorter word — is **unanchored `L≥6`: 25 messages, 0.000%
null** against **anchored `L≥5`: 21 messages, 0.000% null**. Worse on recall,
no better on the null. And the anchored hit set is a strict **subset** at every
setting tried (0 only-anchored against 4–5 only-unanchored), which is
structural rather than a sample-size accident: an adjacent equal-length segment
pair *is* a window hit at that `(i, L)`, so anchoring can only ever remove
recall.

**Why, and it is the informative part: the doubled word is not always enclosed
by X.** The four messages between unanchored `L≥6` and anchored `L≥5` are all
genuine doublings, and none is an end-of-message case:

```
GEHRG  ...NULLNULLUHRIN[ROMANOVKA]X[ROMANOVKA]GKLAMMXPOLA...
MNQBH  ...BITTEANTWORTAQX[ZANDERS]X[ZANDERS]VONDORNTELEFON...
ABGUX  ...NAQMUSTERSEQSZUM[SIOBEN]X[SIEBEN]XEIXSZWOCULLNS...
ABNAQ  ...NTLLNULLGEGJNDX[WASKOWA]X[WASKTWA]EINSZWOKMSUEDWEST...
```

Operators run the doubled word together with what follows, so the boundary an
anchored rule needs is often simply not written. Measured on the corpus, a
doubling is flanked on **both** sides only **71%** of the time (24 of 34
instances at `len≥6, mm≤1`; 24% left only, 3% right only, 3% neither) — so this
entry's own summary that "the real pattern is `X W X W X`" holds for about
seven doublings in ten, and its recorded "0% neither" is stale at 3% since
GEHRG joined the corpus.

**(c) Let the SEPARATOR be garbled too — ONE instance, after a withdrawal.**
The rule requires the separator to be a literal `X`. This note originally cited
two counter-examples; **one has been withdrawn**. `HENNING(J)HENNING` in ALVPM
turned out to be *our* transcription error — the message form reads
`HENNINGXHENNING`, and the `J` came from a `b` misread as `t` (§5j of
`eval/MODERN_BREAKING_NOTES.md`). What survives is `ROMANOVKA(G)KLAMM` in GEHRG,
whose ciphertext was not transcribed here. The argument still holds on its own
terms — Enigma corrupts one letter per corrupted ciphertext letter and the
separator is just another letter, so there is no reason to privilege it — but it
now rests on **one** observation, not a rate. Get more instances before costing
the change.

**(d) Real doublings can differ in LENGTH — CONFIRMED against the form.** The
matcher takes `|W| = |V|`, which the no-diffusion argument appears to justify:
one corrupted ciphertext letter corrupts exactly one plaintext letter, so
transmission garbles are pure substitutions. ALVPM breaks that from the other
side. Its doubled surname is `SCUHNACHER` (10) against `SCHUHMACHER` (11) —
*Schumacher* against *Schuhmacher*, **the operator spelling the name two ways**.
Verified against the form: the short copy would need ciphertext `x→j` and `c→t`,
which are not plausible misreadings, and the form's stated length of 177 matches
the transcription exactly, so nothing was dropped in the ciphertext either. So
indels do occur in real doublings — just from the keyboard, not the channel,
which is the half the no-diffusion argument never covered. Length-tolerant
matching would need edit distance rather than Hamming, which is more expensive;
one confirmed instance is still not a rate.

**(b) Cost against the hillclimb — negligible, IF it runs in the right place.**
Rough arithmetic, to be confirmed on wall time: the check as designed is ~11
`score_iter`-equivalents, and one restart is ~1250 `score_iter` (inferred from
`--polish`'s measured ~6500 being 2.8–3.3% of a run at `-R 160`). So **~0.9% of
a single restart**, less if run once per key rather than per restart, and under
one `score_iter`-equivalent in the X-anchored form. Placement is what decides
it: as a **confirmation signal it would run once per converged climb** and is
noise; put it inside the climb loop, per scored board, and it becomes ~1% on
the hot
path, which this repo treats as a real regression needing a `make bench` A/B
under both compilers. Note `score_iter` would **not** count it in either case —
the same blind spot documented for `--polish`'s gain scan — so judge it on wall
time, not on the counter.

*What it is, precisely:* a **one-sided, zero-false-positive confirmation
signal**. If it fires the key is right; if it does not, nothing is learned. That
is exactly the shape item 4 identified as the only defensible one — a non-firing
cannot dilute a good score the way an additive term does. It is **not** a score
term, and it cannot help a search failure.

**(e) Fold it into the SCORE as a length-graded bonus behind a z gate —
SWEPT AND MEASURED DOWN; do not build it.** The sweep the design asked for has
been run (140 genuine 17 576-key sweeps): the constants turn out not to be the
question, because a post-climb bonus needs a trial where the climb recovered
the plaintext and the score still lost, and there were **zero** of those. See
the sweep verdict at the end of this note. The design below is kept because
its reasoning is what the sweep tested. The
confirmation signal above is one-sided: it identifies the true key when it
fires and says nothing when it does not. The alternative is to add it to the
score, so a doubling *helps the true key win* rather than merely flagging it.
Two parameters:

    gate    apply only to candidates with z > T          (T = 3 tried)
    bonus   M x [ 5.02 + 1.2*(L-6) ] decades, on the LONGEST doubling
                 ^ the MULTIPLIER form, not an additive offset -- see below,
                   that part is settled and does not depend on M

*The slope is determined, not tuned.* Measured Bayes factors over the 54
authentic decrypts against the closed-form null give a log-likelihood ratio
**linear in L at +1.2 decades per letter** — which is exactly `log10(B/A) =
log10(16.4)`, the same factor that sets the null rate. `L = 6` is worth **5.02
decades** (1e5:1) and `L = 13` worth 13.4. There is nothing to fit in the
*shape*; only the multiplier `M` and the gate `T` are free.

*Use the longest doubling, not a sum.* Overlapping windows in one doubled word
are not independent evidence — the `L` and `L-1` hits are the same fact.

*Why a multiplier is needed at all.* At `M = 1` the bonus is correct and
useless. Against the 15 recorded scoring failures (`results-scoring-failure.
json`) — of which **only 8 actually lose to a wrong key**, the other 7 being
classed as failures purely by the `√(2 ln K)` bar — the gaps run **4.8 to 69.4
decades**, median ~20, while an `L = 6` doubling is worth 5. So the honest
weight closes the smallest gap in the set and nothing else:

| `M` | scoring failures rescued (of 8) | P(a wrong key steals a win) |
|---:|---:|---|
| 1 | 1 | 1 in 1 500 000 |
| 2 | 3 | 1 in 190 000 |
| 3 | 4 | 1 in 28 000 |
| **5** | **7** | **1 in 1 000** |
| 8 | 7 | 1 in 300 |
| 14 | 8 | 1 in 35 |

at `T = 3` over a 10⁷-key sweep. **`M = 5` is the knee** — 8 buys no extra
rescue for 3× the risk, and 14 (the only value that takes HOEPG's 69-decade
gap) is plainly too hot.

*The gate is what makes any of this affordable.* Without it, `M = 5` puts 11%
of currently-successful breaks within reach of a wrong key carrying a chance
doubling. With `z > 3` a wrong key needs **three** things at once: clear the
gate (13 498 of 10⁷), carry a chance doubling (4.9e-6 of those — 0.067 per
sweep), and land within 25 decades of the truth, which sits at a median z of
10.0 with σ_total ≈ 12.6 decades.

*A MULTIPLIER is the right shape, and that is settled independently of its
value.* The obvious alternative is to keep the honest slope and add a fixed
offset — `calibrated(L) + C` — or to drop the length term entirely and use a
flat constant. The three differ only in *which lengths* they over-weight, and
the null decides between them: it falls by a factor `B/A ≈ 16` per letter, so
**94% of chance doublings are `L = 6`** and the false-positive exposure is set
almost entirely by `bonus(6)`. Hold that fixed and the forms separate:

| form | L=6 | L=8 | L=10 | rescued of 8 | risk |
|---|---:|---:|---:|---:|---|
| **`M × calibrated`, M = 5** | 25.1 | 37.1 | 49.1 | **7** | 1 in 1 038 |
| `calibrated + C`, C = 20.1 | 25.1 | 27.5 | 29.9 | 6 | 1 in 1 032 |
| flat constant 25.1 | 25.1 | 25.1 | 25.1 | 5 | 1 in 1 038 |

**The multiplier wins because its extra weight lands where the null is thin.**
A chance `L = 10` doubling is ~10⁵ times rarer than a chance `L = 6` one, so
scaling the whole curve buys a large bonus at long lengths for almost no risk;
an offset hands long and short doublings the same boost and therefore spends
its budget at the one length where chance actually competes. It matters here
because the hard cases *have* long doublings — the two gaps above 27 decades
are `L = 10` and `L = 8`, which the offset cannot reach without raising
`bonus(6)` and paying at the crowded end. (A fixed `+25` on top of the
calibrated curve does rescue 7, but at **1 in 487** — twice the risk of
`M = 5` for the same result.)

Two qualifications, both pointing the same way. It is **8 cases**, so "7 vs 6
vs 5" is one or two messages; the *mechanism* is robust and the counts are not.
And the ordering leans on the length distribution of those 8 — if real failures
at operational length carry shorter doublings, the multiplier's advantage
shrinks toward the offset's, which is the same population question the sweep
has to settle anyway.

*Both constants were swept jointly, and the sweep says do not build it — the
population it acts on does not occur.* `eval/doubling_bonus_sweep.py`, 140
genuine 17 576-key sweeps of authentic telegraphic German cut to contain a
doubling (100 at `-R 8` over L = 60–140, 40 at `-R 64` over L = 80–120), each
under `-c -f -l wehrmacht -S i4f10 -J --polish --dump-all`, so the competitors
are the **top-scoring keys of a real search** rather than the 48 random ones
the numbers above rest on. Full output in
`eval/results-doubling-bonus-sweep.txt`.

**The finding is placement, not calibration.** A bonus applied after the climb
needs a trial where the climb *recovered the plaintext* and the score still
lost. In 140 sweeps there were **zero**: 35 trials recovered ≥90% of the
letters, and in **35 of 35** the true key was already top. Every other failure
was a search failure.

That is not luck, and the mechanism is the reason the whole idea does not
work. The climb is steered by the **same score** the bonus would adjust, so a
true key that does not stand out is also a true key whose plugboard the climb
cannot find. Scoring failure therefore presents as a *search* failure first:

| oracle outcome (true board vs best wrong) | trials | climb recovered |
|---|---:|---:|
| truth wins big (< −100 dec) | 48 | 46% |
| truth wins (−100…0) | 34 | 35% |
| truth loses (0…+50) | 23 | **4%** |
| truth loses big (> +50) | 35 | **0%** |

**0 of 35.** In every trial the feature was built for, the climb never
delivers a decrypt to read a doubling out of. To help at all the evidence
would have to **steer the climb** rather than rescore its output — which is
the ~1% hot-path cost note (b) prices, on a signal that fires on almost no
board mid-climb.

**And the grid cannot choose the constants, because the cost axis is
unmeasurable at this scale.** Every cell of every grid read `−0` stolen, so
the optimiser simply runs to the largest `M` offered: it picked *gate off,
M = 14* — 45/50 on train and **46/50 held out** against a baseline of 28. That
looks like a strong validated result and is an artefact of the grid's range.
A held-out split validates only the side that has data, and here that was the
rescue side, which was never in doubt.

The risk had to be **decomposed** instead, since the coincidence itself is too
rare to observe: chance doublings per sweep (0.040 ungated, 0.010 at `z > 3`)
times the chance the truth's lead is thinner than the bonus (10% under 25
decades, 17% under 70; minimum observed lead **1.2 decades**):

| gate | M=3 | M=5 | M=8 | M=14 |
|---|---|---|---|---|
| z>2 | 1 in 369 | 1 in 246 | 1 in 184 | 1 in 148 |
| z>3 | 1 in 1475 | **1 in 983** | 1 in 738 | 1 in 590 |

So `z > 3, M = 5` was the defensible cell — close to what was proposed — had
there been anything for it to rescue.

Three subsidiary results worth keeping:

- **Requirement 4, the independence assumption: mildly violated, not
  catastrophically.** 5 chance doublings in ~471 000 genuine competitors =
  1.1e-5, about **2×** the 4.9e-6 operational null. Run A's 4 hits all sat
  above `z = +2`; run B's single hit did not, so the enrichment is real in
  direction and weak in size. See the false-positive table below.
- **`margin > 0` is the wrong shape for a gate.** It subtracts `√(2 ln K)`, so
  it means `z > 4.42` on a 17 576-key sweep and `z > 5.68` on a 10⁷ one, while
  the true key's z does not grow with `K` (median 3.76 at L=80, 7.59 at L=100).
  A keyspace-scaled gate closes hardest exactly where the feature was wanted.
- **The scoring ceiling gets LOWER as the search gets stronger.** At L = 100
  the median oracle gap moved from −34.8 decades at `-R 8` to +3.2 at `-R 64`:
  extra restarts help the true key's climb, but they also let all 17 575 wrong
  keys overfit their plugboards harder, and there are far more of them. The two
  runs draw different instances so this is directional, not a paired number.

*Where the false positives would have come from, had it been built.* Two
knobs move them, and they are not equally priced. Per full 230 M-key rotor
sweep (`-r A..`, wheels I–V, one reflector), with the measured **0.559%** of
keys clearing `z > 3` — not the 0.135% a Gaussian gives, since the real upper
tail is fatter:

| gate | keys above gate | FP at `L ≥ 6` | FP at `L ≥ 7` | rescues at `M = 5` |
|---|---:|---:|---:|---|
| `z > 3` | 1.3 M | 93 | **6** | +10 / +6 |
| `z > 2` | 7.8 M | 370 | 23 | +10 / +6 |
| `z > 1` | 35.5 M | 470 | 29 | +10 / +6 |
| `z > 0` | ~100 M | ~800 | ~50 | +10 / +6 |
| off | 230 M | ~1 100 | ~70 | +10 / +6 |

(rescues are run A of 100 / run B of 40. Counts are exact for `z ≥ 1`, where
each sweep's complete top-3000 slice covers the whole above-gate population;
the two loose rows are bounds from the independent 4.9e-6 null.)

**Two things fall out, and both say the proposed settings were already
right.** The rescue column is **flat at `M ≤ 5`** — `z > 3` recovers exactly
the same trials as no gate at all, for a fifth of the false positives — so
loosening buys literally nothing at the multiplier one would want. It pays
only at `M ≥ 8`, which is also where the bonus is large enough to be stolen;
gain and risk arrive together, which is why the grid ran to `M = 14`. The
reason is visible in the true key's z: once the climb has recovered the
plaintext z is 7–16, nowhere near the gate, and the trials below `z = 3` are
the ones where the climb failed and there is no doubling to find.

And the growth is concentrated between 3 and 2 (a 4× step); below `z > 2` the
count barely moves, because all five observed doublings sit between `z = 1.85`
and `3.57`. So the **length floor is the cheap lever and the gate is not**:
each extra letter is another **16×** (the null falls by `B/A ≈ 16.4` per
letter, so ~94% of chance doublings are `L = 6`), and it costs the true key
almost nothing, since a real doubled word is a whole word — `ROMANOWO` is 8,
`KOCHLING` 8, `SCHUHMACHER` 11. Tightening the gate throws the true key out
along with the chaff; raising the floor does not.

*A measurement trap this sweep walked into, worth the warning.* Double stepping
makes two grundstellungen the **same key**: with the middle wheel on its notch
the first keypress steps the middle *and* left wheels, so `(g₀, N, g₂)` and
`(g₀+1, N+1, g₂)` agree for the whole message (it fails if the right wheel is
also on its notch). Such a start is not a competitor — it is the true key under
another name — and it fires on ~7% of trials. Left in the candidate list it
ties the true key's score exactly, so a strict `>` test scored a **loss** on
trials the search got right, and it carried the plaintext's **real** doubling,
which was then counted as a **chance** doubling among the wrong keys. Three of
the first seven "chance doublings" were this. Uncorrected, the doubling rate
appeared to climb steeply with z and peak in the tail — which reads as the gate
*concentrating* false positives rather than excluding them, the exact opposite
of the truth. `alias_starts()` in the harness; verified against an exhaustive
17 576-start search, 0 mismatches.

*The SELF-CRIB DEDUCTION — BUILT AS A PROBE AND MEASURED DOWN AS A FILTER.*
`eval/selfcrib_probe.py`, results in `eval/results-selfcrib.txt`. The algebra
below is correct and the deduction works; what fails is the sweep, and the
reason is worth recording because it is the same trap §4.2a describes.

**The measurement.** Per-alignment rejection on wrong keys looks strong — 0.32
bare, 0.36 with the separator, 0.68 adding the left flank, **0.89** with both
flanks. Extrapolating `(1-p)^950` over the unknown alignment gives ~0 survivors,
i.e. a filter that rejects everything wrong. **That extrapolation is worthless
and the direct measurement says so: 0 of 160 wrong keys were rejected**, on four
messages with 1 000–2 000 hypotheses each. The true key survived every time, as
it must.

**Why.** The per-hypothesis rate is strongly length-dependent, and a sweep is
dominated by its *weakest* hypotheses, not its strongest:

| L | `sep` | `sep+L` | `sep+L+R` |
|---:|---:|---:|---:|
| 6 | **0.030** | 0.203 | 0.528 |
| 9 | 0.253 | 0.672 | 0.930 |
| 12 | 0.609 | 0.924 | 0.995 |

A key is rejected only if **every** hypothesis contradicts, and ~1 200 of 2 855
survive per wrong key — consistently ~42%. The 0.89 that looks decisive is only
available at the true alignment, the true length and the true flanks, which is
exactly what a sweep does not know. Measuring at the true alignment is a
selection effect on the measurement itself; that is why the swept number had to
be taken directly.

**Two things the probe corrected in this note's own reasoning.** The claim that
a distinct-letter doubling is a rejection-free forest is **wrong** — the bare
menu rejects 31.6% per alignment, because the diagonal board makes disjoint
edges interact through the matching constraint, the same mechanism recorded at
`archived/cribs.md` §4.1 (a loop-free 12-letter menu rejects 88%, against 0%
without the board). And the flanking X's are a **hypothesis, not a fact**: they
hold 93% (left) and 63% (both) of the time here, so a sweep must enumerate them,
which multiplies the alignment count — the first version of the probe asserted
them unconditionally and rejected the true key on 3 of 40 messages
(`ROMANOVKA` is flanked by `N` and `G`).

*The TERMINAL SIGNATURE variant — measured too, and also down.* Half the
corpus's doublings are a signed surname closing the message (`RENNER`,
`MATHIAT`, `STEINECKE`, `STUERZBAECHER`, `HENNING` after `GEZ`): **10 of 66
decrypts end with one**, always with 0 or 1 trailing letters. That pins the
alignment, which is the only thing that killed the swept version — the
hypothesis set falls from ~2 800 to **~19**, the word's length being the only
unknown.

It still does not work, for a different reason each time you look:

- **The short members are unfalsifiable.** `L = 4` and `L = 5` have 6–7 edges
  and reject **0.000** of wrong keys, against 1.000 at `L ≥ 8`. A key survives
  if *any* hypothesis does, so the weakest member sets the floor and it is
  zero. 12–16 of 18 hypotheses reject on every key; never all 18.
- **Raising the floor does not fix it, because rejection is
  message-dependent.** At `minL = 7` the aggregate is still 89% kept, and the
  spread across messages is enormous — 18%, 38%, 92% on three messages with
  the same setting. Whether a menu has the collisions that create
  contradictions is a property of *that ciphertext*, not of `L`: on one message
  the `L = 9` hypothesis rejects 1.00, on another 0.27, and one weak member
  admits everything.
- **The premise costs nothing because it buys nothing.** The true key survives
  10/10 on messages that do end with a doubling — as it must — and **8/8 on
  messages that do not**, where the hypothesis is false. A filter too weak to
  reject the true key on a false premise is too weak to reject wrong keys on a
  true one.

And the comparison that settles it: if you are willing to assume the message
ends with a doubled surname, `--crib-list` with a name list is strictly better
— a 7-letter crib at a *known* position rejects 99.9%. The self-crib's whole
advantage was needing no vocabulary, and it buys a keyspace reduction between
1.1× and 5.5× depending on the message. Not worth building.

*The SWEPT SEEDER — measured, and down.* Rejection
being dead does not by itself kill seeding: `--crib`'s hybrid pins deduced plugs
and lets the climb find the rest (92% of letters recovered against 8%
unseeded), and that needs only the true hypothesis to *rank highly* among the
~2 800, not to be the sole survivor. But the requirement is sharper than it
looks, because **a wrongly pinned plug is worse than no pin at all** — the climb
cannot undo it, and `--crib`'s pins deliberately survive `--polish`. So the
number that matters is the *precision* of the top-ranked seeds, not the recall
of the true one.

Ranking the surviving `(hypothesis, guess)` seeds at the TRUE key by **plugs
deduced**, which is the ranking this note proposed:

| n | seeds | rank of first correct seed | top-5 plugs (correct) | precision |
|---:|---:|---:|---|---:|
| 48 | 2 091 | 12 | 20(0) 18(0) 18(0) 18(0) 18(0) | **0.00** |
| 101 | 2 946 | 157 | 22(2) 20(1) 20(0) 19(0) 19(0) | 0.03 |
| 172 | 6 084 | 17 | 21(0) 21(0) 20(0) 20(0) 19(0) | **0.00** |
| 111 | 2 804 | 3 | 20(2) 20(0) 20(0) 19(19) 19(19) | 0.41 |

The seeds deducing the *most* plugs are the ones deducing them *wrongly* — a
hypothesis that forces 20 assignments is over-constrained by a false premise,
not close to the truth. Seeding from the top five would pin ~20 wrong plugs.

A second ranking, **menu selectivity**, fails too. At the true key the true menu
survives with exactly 1 guess of 26 — but the *median false* menu survives with
**0**, so 60–87% of false menus are more selective than the true one, and
~30–40% still survive, leaving thousands of candidates. The deduction's own
outputs do not identify which hypothesis is real.

*The SIGNATURE SEEDER — measured UP, and this is the open half of item 5.* The
paragraph above used to end by closing the item, on the argument that scoring
~2 000 seeds costs about what one extra `-R` restart costs, and restarts are
measured to deliver. That argument is right about the *swept* seeder and wrong
about this one, because **pinning the alignment to the end of the message
changes the seed count by two orders of magnitude**. Half the corpus's doublings
are a signed surname closing the message (`… X RENNER X RENNER`), so the
alignment is not unknown — only the name's *length* is, which leaves ~19
hypotheses rather than ~2 800, and ~28 surviving seeds rather than ~2 000.
Scoring 28 decrypts is not one restart; it is a rounding error.

Measured over 200 trials (the 10 corpus messages that end with a doubling × 20
fresh keys and 10-pair boards, `eval/selfcrib_probe.py`):

- **Recall is perfect: 200/200 trials have exactly one fully correct seed** —
  every assignment it makes agrees with the true board. It pins 12.7
  assignments on average (4–24), of which 5.4 (1–10) are actual cables; the
  rest are deduced *no*-cable findings, which `--crib`'s hybrid pins too.
- **It can be found without knowing the truth.** Ranking the ~28 seeds by their
  decrypt's score puts the correct one **first in 150 of 200 trials** under the
  index of coincidence, and in the top three 168 times.

Ranking by every scoring model, paired over the same 200 trials (`vs -i` counts
trials where only IC ranked it first / only that model did):

| signal | top-1 | top-3 | mean rank | vs `-i` | McNemar |
|---|---:|---:|---:|---:|---:|
| **`-i`** | **150/200** | **168/200** | **2.0** | — | — |
| `-m` | 138/200 | 162/200 | 2.5 | 28 / 16 | p = 0.096 |
| `-b` | 118/200 | 143/200 | 3.9 | 47 / 15 | p = 0.0001 |
| `-t` | 128/200 | 150/200 | 3.2 | 37 / 15 | p = 0.003 |
| `-q` | 129/200 | 154/200 | 3.1 | 36 / 15 | p = 0.005 |
| `-a` | 128/200 | 153/200 | 3.0 | 38 / 16 | p = 0.004 |
| `-f` | 144/200 | 165/200 | 2.2 | 22 / 16 | p = 0.42 |

**The index of coincidence ties the fused model and beats every other one** —
significantly for bi/tri/quad/weighted, marginally for mono. That is worth more
than the small margin suggests, because IC is the one model that needs no
language and no n-gram table at all: the seed ranking can be free and
language-independent even when the search's target model is not. The mechanism
is the same one that makes `-F`'s tier 1 an IC climb rather than an n-gram scan
— a partially-correct board yields a *partially* unscrambled decrypt, where
"the letter distribution is no longer flat" is answerable and "does this read as
German" is not yet.

The `eval/` scorers used for the table are anchored against the binary
(`--check-scorers`): all seven agree to ≤0.04, the size of the uint8
quantisation (the step is `(vmax − vmin)/255` for that table, so at most about
±0.016 per gram on the widest one), and IC — which is not quantised — to 4
decimals.

*The matched-compute A/B against `-R` — the seeder WINS, and it is the first
thing in this repo to do so.* `-R` has beaten every challenger it has been put
against (`--cascade`, `--polish`, `-F`, SA, the GA precondition), so this was
the measurement that decided the item. 300 paired trials (the 10 corpus messages
that end with a doubling × 30 fresh keys and 10-pair boards), recommended recipe
`-c -f -l wehrmacht -S i4f10 -J --polish`, true rotor key pinned, board hidden
(`eval/seeder_vs_restarts.py`, `eval/results-seeder-vs-restarts.txt`):

| arm | mean %-correct | exact | `score_iter` | cost vs B |
|---|---:|---:|---:|---:|
| baseline `-R 8` | 53.6 | 130/300 | 28 156 | 4.9× |
| baseline `-R 32` | 68.9 | 178/300 | 79 883 | 13.9× |
| baseline `-R 64` | 74.9 | 197/300 | 150 954 | 26.2× |
| baseline `-R 128` | 78.3 | 207/300 | 294 592 | 51.1× |
| baseline `-R 256` | 83.6 | 223/300 | 582 450 | 101× |
| **B** seeded, IC-top, `-R 8` | 74.2 | 204/300 | **5 767** | 1× |
| **B3** best-by-score, top 3 seeds | **85.3** | **238/300** | 24 997 | 4.3× |
| *O* oracle-correct seed | *97.3* | *275/300* | *6 152* | *1.1×* |

- **B3 beats the `-R 256` baseline on both metrics at 1/23 of its
  `score_iter`** — 85.3 against 83.6 mean, 238 against 223 exact — and it costs
  *less than the `-R 8` baseline*. Against that baseline it is +31.7pp (95% CI
  [+26.1, +37.3] per trial, [+15.7, +44.9] clustered on the messages) and +108
  exact recoveries, McNemar p < 0.0001. (B3 here runs each of its three seeds at
  `-R 8`; the hedge-curve section below drops that to `-R 0` and raises `k`,
  which is strictly better — read the recommendation from there.)
- **B alone matches `-R 64`'s mean at 26× less compute** and beats its exact
  rate (204 against 197). So even the single-seed form is worth ~26× of `-R`.
- **Equal `-R` is NOT equal compute here, which is why the baseline is swept.**
  Pinning k letters removes them from the 325-toggle scan and from the set the
  climb must converge, so a seeded restart is ~5× cheaper than a bare one.
  Matching on `-R` would have handed the seeded arm most of the budget.

**Where the remaining gap is, and it is not the seeding.** The oracle arm —
the same thing seeded with the *correct* seed whatever the ranking said — scores
97.3 / 275, beating the 101×-cost baseline by 13.7pp and 52 recoveries. The
whole distance between B and O is the ranking, and splitting on it is stark:

| | trials | baseline `-R 8` | B | B3 | O |
|---|---:|---:|---:|---:|---:|
| ranking right | 215 | 57.2 | **99.2** | 99.2 | 99.2 |
| ranking WRONG | 85 | 44.5 | **10.9** | 50.3 | 92.6 |

**A wrong seed is worse than no seed** — 10.9 against the baseline's 44.5 —
because `-s` pins and the climb cannot undo a pin. That is the single most
important practical fact here, and it is what B3 exists to hedge: the correct
seed is in the top three in **253/300** trials, so running three seeded climbs
and keeping the best *by score* recovers most of the loss (50.3) while still
costing less than `-R 8`. Ranking by the converged score is much sharper than
the IC pre-ranking because by then each seed's climb has actually run.

*The soft seed was built as the better fix, and it is NOT one — my prediction
here was wrong.* This entry used to argue that `-s` pinning was the problem and
that a **soft** seed — a starting board the climb may modify — "would likely
land near the oracle without needing three runs". `--soft-plug` now exists (see
`CLAUDE.md`), and measured over the same 300 trials it does not:

| arm | mean %-correct | exact | `score_iter` |
|---|---:|---:|---:|
| **B** hard seed, `-R 8` | 74.2 | **204/300** | 5 767 |
| **Bm** hard seed, `-R 24` | 74.2 | 204/300 | 13 041 |
| **S** soft seed, `-R 8` | 74.6 | 188/300 | 17 358 |
| **B3** hedged, top 3 hard | **85.3** | **238/300** | 24 997 |
| *O* hard oracle seed | *97.3* | *275/300* | *6 152* |
| *SO* soft oracle seed | *87.7* | *228/300* | *16 143* |

At matched compute the soft seed is **+0.4pp of mean and −16 exact recoveries**
against the hard seed, for 3× the `score_iter`. The half of the prediction that
held is the failure mode, and it held strongly — split on whether the ranking
picked the correct seed, soft is **+21.5pp** where hard collapses (32.4 against
10.9). What sank it is the other half, which the prediction did not consider at
all: **soft loses 7.9pp where the seed is RIGHT** (91.3 against 99.2), and the
seed is right 72% of the time. The oracle pair says the same thing without the
ranking in the way — a *correct* seed is worth 97.3 pinned and only 87.7 soft.

The mechanism is the thing to keep. **Pinning is not merely a commitment, it is
a search-space reduction**: `-s` takes 14 letters out of the 325-toggle scan, so
the climb solves a 12-letter residual instead of a 26-letter one. Unpinned, the
climb re-searches everything and, at 100–170 letters, the score signal is not
sharp enough to hold correct plugs in place — so it wanders off them. Two
corollaries fall out:

- **Hard seeding saturates at essentially ZERO restarts.** Arm Bm at `-R 24` is
  *identical* to arm B at `-R 8` — 74.2 / 204 on both — and sweeping downward
  shows the plateau reaches all the way to a single unkicked climb. The hard arm
  had run at the recipe's defaults throughout while only the soft arm was ever
  tuned, so this is the grid it should have had (300 trials, same set):

  | restarts × kick | mean %-correct | exact | `score_iter` |
  |---|---:|---:|---:|
  | **`-R 0`, no kick** | 73.6 | **201/300** | **2 734** |
  | `-R 1 --random 3` | 73.2 | 200/300 | 2 866 |
  | `-R 2 --random 10` | 74.0 | 203/300 | 3 317 |
  | `-R 4 --random 3` | 74.1 | **204/300** | 3 690 |
  | `-R 8 --random 3` | 74.1 | 204/300 | 5 157 |
  | `-R 8 --random 10` | 74.2 | 204/300 | 5 767 |

  **One unkicked climb gets 201 of the 204 exact recoveries at 2.1× less
  compute** (McNemar p = 0.25), and `-R 4 --random 3` matches 204 at 1.56× less.
  Kick size is worth nothing on this arm either — and structurally so, because
  the pins leave only ~8 free letters, so `--random 10` is clamped to ~4 pairs
  and is barely distinguishable from `--random 3` to begin with. Every
  difference in the grid is nested (no cell ever recovers a trial `-R 8
  --random 10` misses), which is what a plateau looks like from below.

  Extra restarts on a hard-seeded climb therefore buy almost nothing; that
  compute belongs on more hypotheses instead. **Following that through is what
  produced the recommendation below**, since a `-R 0` climb makes the hedge
  ~2× cheaper and testing more than three hypotheses affordable.

*The hedge curve, and the recommendation.* With each seed costing one unkicked
climb, run the top `k` and keep the best **by converged score** (a far sharper
judge than the IC pre-ranking, since by then each climb has run). Every `k` is
read off the same runs — 300 trials, the whole seed list climbed once:

| k | mean %-correct | exact | right / WRONG | `score_iter` |
|---:|---:|---:|---|---:|
| 1 | 73.6 | 201/300 | 98.4 / 11.1 | 2 734 |
| 2 | 81.3 | 225/300 | 98.4 / 38.1 | 7 797 |
| 3 | 84.4 | 234/300 | 98.4 / 49.1 | 13 161 |
| **5** | **88.4** | **245/300** | 97.7 / 64.9 | **23 983** |
| 10 | 91.3 | 254/300 | 97.7 / 75.2 | 50 587 |
| all (~27) | 93.8 | 264/300 | 97.7 / 83.9 | 169 371 |

Against the baselines (`-R 8` = 53.6 / 130 at 28 156; `-R 64` = 74.9 / 197 at
150 954; `-R 256` = 83.6 / 223 at 582 450):

- **`k = 5` is the recommendation: 245/300 for 23 983 `score_iter`** — *less*
  than a bare `-R 8`, which recovers 130. It also beats a bare `-R 256` by 22
  recoveries at **1/24 of its compute**.
- **`k = 10` (254/300 at 50 587) beats `-R 256` by 31 at 1/11.5**, and climbing
  *every* seed (264/300 at 169 371) beats it by 41 at 1/3.4. There is no `k` in
  the range where more hypotheses stop paying, which is the opposite of what
  `-R` does on this problem.
- **The gain is entirely in the failure mode `k` is aimed at.** The `right`
  column barely moves (98.4 → 97.7) while `WRONG` goes 11.1 → 83.9: raising `k`
  does nothing for messages the ranking already got right and almost everything
  for the ones it did not.

**The residual is the scoring floor, not the ranking.** A correct seed exists in
**300/300** trials and is in the top 5 in 268 and the top 10 in 281, yet
climbing *all* of them still recovers only 264 — so in ~36 trials the correct
seed's converged board does not score highest. That is the same information
limit `-a`/`-f` were measured against and no amount of seeding or searching
crosses it; the oracle arm's 275/300 is the same statement from the other side.
- **The right hedge tests hypotheses, it does not soften one.** B3 beats every
  soft variant because it spends its budget asking *which* seed is right rather
  than hedging against a single seed being wrong.

*Tuning the kick does not rescue it, and an earlier claim here was wrong.* The
obvious suspicion is that the soft arm is handicapped by the default
`--random 10`, which is sized for an empty board and would scatter a good seed.
A 60-trial exploration said exactly that — 72.7 → **79.0** at `--random 3` — and
that number went into `CLAUDE.md` and `CHANGELOG.md`. **It does not survive 300
trials.** The full sweep, same trial set as the table above:

| kick | mean %-correct | exact | right / WRONG | `score_iter` |
|---|---:|---:|---|---:|
| `--random 10` | 73.0 | 183/300 | 90.4 / 29.1 | 18 010 |
| `--random 5` | 74.3 | 186/300 | 91.5 / 30.7 | 17 821 |
| `--random 3` | 74.6 | 188/300 | 91.3 / 32.4 | 17 358 |
| `--random 2` | 74.1 | 187/300 | 91.0 / 31.5 | 16 934 |
| `--random 1` | 74.1 | 187/300 | 91.8 / 29.2 | 16 623 |
| **no kick (`-R 0`)** | 72.5 | 185/300 | 90.0 / 28.3 | **11 409** |

The whole range spans **1.6pp** end to end, and `r3` against `r10` is 188
against 183 exact — McNemar p = 0.40, nothing. So the kick was never the
soft arm's problem; the 6.3pp was small-sample noise. Two things the sweep does
establish:

- **No kick at all is the cheapest sensible setting**: `-R 0` (one climb
  straight from the seed — `--random 0` would make every restart identical,
  since the kick is the only per-restart randomness) costs ~2pp of mean for
  **35% less compute**, 11 409 `score_iter` against ~17 000.
- **The kick is not what separates soft from hard.** Even the best soft cell
  (74.6 / 188 at 17 358) loses to the hard seed's 74.2 / **204** at **5 767** —
  the same mean, 16 more exact recoveries, at a third of the compute. Nothing in
  the `--random` range closes a gap that comes from the search-space reduction
  pinning provides.

`--soft-plug` is kept: it is a small, tested, off-by-default option, it is the
natural way to express a guess, and its measured behaviour (graceful when
wrong, weaker when right, insensitive to the kick) is the useful
characterisation of a whole class of seeding ideas. It is simply not the
recommendation here.

*The unknown-rotor-key sweep — measured, and the seeder wins there too.* Every
table above hides only the plugboard, which is the tier this repo tunes on and
the seeder's *best* case: a sweep pays the deduction and `k` climbs at **every**
key, multiplying across the keyspace in the opposite direction from the win. The
smallest honest test is `-g A..` with wheels, reflector and ring fixed — 676
start positions, so the true key must outscore 675 competitors. 20 trials, same
10 messages, `eval/seeded_sweep.py`:

| arm | mean % | exact | `score_iter` | per key | true-key rank |
|---|---:|---:|---:|---:|---|
| baseline `-R 1` | 20.0 | 2/20 | 1 548 342 | 2 290 | — |
| baseline `-R 2` | 29.2 | 4/20 | 3 091 517 | 4 573 | — |
| baseline `-R 4` | 43.2 | 7/20 | 6 168 615 | 9 125 | — |
| baseline `-R 8` | 43.8 | 8/20 | 12 318 051 | 18 222 | — |
| **seeded k=1** | **71.8** | **13/20** | 3 316 286 | 4 906 | 1st in 14/20 |
| seeded k=3 | 81.3 | 15/20 | 10 423 853 | 15 420 | 1st in 16/20 |
| seeded k=5 | **85.6** | **16/20** | 17 655 464 | 26 118 | 1st in 17/20 |

- **At genuinely matched compute, `k = 1` more than triples exact recovery**:
  3 316 286 `score_iter` against `-R 2`'s 3 091 517 (0.93×, so the seeded arm is
  the *cheaper* one) for **13/20 against 4/20** and +42.6pp mean, McNemar
  p = 0.012.
- **It also beats `-R 8` at 3.7× less compute** — 13 against 8 recoveries for
  3.3M against 12.3M — and the baseline has already saturated by then (`-R 4` →
  `-R 8` buys one recovery for double the compute, while `k` 1 → 3 → 5 buys
  13 → 15 → 16).
- **The per-key cost multiplier is real but small: 2.14×** (4 906 against
  2 290 `score_iter`). That is the number the worry was about, and it is
  keyspace-independent, so the trade should not change shape as `K` grows.

**The discrimination worry was the right one to have, and it resolved the good
way.** A wrong key's deduction pins *wrong* plugs, which could either depress
its score (helping) or flatter it (fatal, and invisible at a pinned key). It
depresses: the true key's rank under seeding is **median 1**, first outright in
14/20, 16/20 and 17/20 as `k` rises. Seeding is acting as a weak filter as well
as a seed — which is what the self-crib *filter* failed to do on its own, and it
arrives here for free.

Two caveats on this table. `K` = 676 is small, and the bar a true key must clear
grows as `√(2 ln K)`, so discrimination at 10⁵–10⁸ keys is extrapolation rather
than measurement; the per-key *cost* ratio is not, since it is a property of one
key. And the CI is per-trial over 20 trials drawn from 10 distinct messages, so
it is optimistic in the same way the pinned-key tables' per-trial intervals are.

**What still bounds the result.** It applies only to messages ending in a
doubled word, which is
**10 of the corpus's 66 messages — 15%**. (An earlier version of this sentence
said "10 of the 18 corpus messages carrying a doubling", which reads as a
66-message corpus being 18 messages long. 18 is the count carrying a doubling of
6+ letters, i.e. the probe's working set, not the corpus. The ~15% was right by
arithmetic — 10/66 — but the denominator it was attached to was not.) The rates
in full, over all 66:

| minimum doubling length | carry one | **end with one** |
|---:|---:|---:|
| 4 | 20 (30%) | **10 (15%)** |
| 5 | 18 (27%) | 9 (14%) |
| 6 | 18 (27%) | 8 (12%) |
| 7 | 16 (24%) | 7 (11%) |
| 8 | 13 (20%) | 4 (6%) |

The trial set is the `minlen = 4` row, and nothing is lost to the probe's
`≥6` pre-filter: measured directly on all 66, the count ending with a doubling
of 4+ letters is 10, the same 10 the filtered set yields. Wall time is
reported in the results file but says nothing at this size: a run is ~0.1 s of
which ~0.05 s is the one-off n-gram load, and B3 pays that three times because
it is three processes.

The algebra, for the record. It sidesteps the failure above entirely, because it
works on the **ciphertext** and needs no correct decrypt at all.

Decryption is `p_i = steck[core_i[steck[c_i]]]`, with `core_i` the involution
`setup_mapping()` already tabulates as `rows[i]`. A classic crib knows `p_i` and
rearranges to `steck[p_i] = core_i[steck[c_i]]`. A self-crib knows only that two
positions carry the *same* letter, `p_i = p_j`. Substituting and cancelling
`steck` from both sides (it is an involution):

    core_i[steck[c_i]] = core_j[steck[c_j]]

**The plaintext letter has vanished from the equation** — that is the whole
idea. Since `core_j` is an involution it rearranges to a propagation rule with
`σ = core_j ∘ core_i`, computable from the rotor key alone:

    steck[c_j] = σ(steck[c_i])

Guess `steck[c_i]` and `steck[c_j]` follows: two plug assertions, which the
diagonal board doubles (`steck[x]=y ⟺ steck[y]=x`, no shared partners).

*Why it is weaker than it looks, and this is the part to internalise before
building anything.* Rejection power comes **only from loops** in the menu. A
tree is always satisfiable — guess the root, propagate, never contradict — while
a loop imposes `σ_loop(x) = x`, which fails unless σ_loop has a fixed point. If
the `2L` ciphertext letters of a length-`L` doubling are distinct, the menu is
`L` **disjoint edges**: a forest, zero loops, **zero rejection power**. Loops
appear only when ciphertext letters repeat among those positions or a deduced
endpoint collides with another menu letter — a birthday trickle, not a designed
structure. Same lesson as `archived/cribs.md` §4.1 from the other side: the
diagonal board does the work, not menu length.

*What rescues it: the flanking X is REAL known plaintext.* Measured on the
corpus (`doubling_probe.py`), the pattern is not `W X W` but **`X W X W X`** —
**96% carry an X immediately left and 71% on both sides**, 0% neither. Those
X's are crib letters, and all of them share a left-hand side:

    steck[X] = core_{i-1}[steck[c_{i-1}]]
             = core_{i+L}[steck[c_{i+L}]]
             = core_{i+2L+1}[steck[c_{i+2L+1}]]

So guessing `steck[X]` (26 ways) deduces three plugs at once and **anchors** the
otherwise-floating equality edges. The hypothesis is really a 3-letter crib plus
`L` equality constraints — a menu with anchors rather than a forest. Two prunes
come free from self-encryption: any alignment with `c_{i+L} = X` is impossible
outright, and if `c_{i+t} = c_{j+t}` then `core_i[a] = core_j[a]` must hold,
satisfiable only at a fixed point of σ.

*The obstacle that decides it — measure this FIRST.* The alignment is unknown,
so for a 150-letter message with `L` ∈ 6..12 it is ~950 hypotheses, and a key is
rejected only if **every** one is contradictory. Rejections multiply, so what
matters is `∏ p_h`: even at a per-hypothesis rejection of 0.99, `0.99^950 ≈
7e-5`, i.e. essentially nothing rejected. This is not speculation — it is the
documented compounding that takes a 12-letter crib from 99.9% pinned to **5.3%**
swept, where the product of the measured per-alignment rates predicted 5.2%
against 5.3% observed (`archived/cribs.md` §4.2a). **The per-hypothesis
rejection rate has to be extraordinarily close to 1**, far higher than an
ordinary crib needs, purely because there are so many alignments. It is
unmeasured; do not estimate it, measure it.

*If the sweep fails, two fallbacks.* Use it as a **seeder rather than a filter**
— `--crib`'s hybrid already pins deduced plugs and lets the climb find the rest,
measured 92% of letters recovered against 8% unseeded; 950 climbs per key is
impossible, but ranking hypotheses by plugs deduced and seeding from the top few
is not. And note the **cost regime**: ~950 alignments × 26 guesses is roughly a
plugboard climb's worth of work per key — negligible beside a `-c` climb, but
~1000× the cost of a scanned key, so it cannot ride along on a plain scan.

*Reusable artifact:* `eval/results-doubling-climb-texts.json` holds every
decrypt from the run (46 true-key + 5888 wrong-key, climbed with the board
hidden). Item 4's probe threw its texts away and had to be re-run from scratch
to ask one new question of the same data; this one should not. `REUSE=1` re-runs
the analysis without re-climbing.

→ `eval/doubling_probe.py`, `eval/doubling_climb_probe.py`,
`eval/doubling_null_probe.py` (the null, three ways),
`eval/doubling_anchored_probe.py` (note (a), measured down),
`eval/results-doubling.txt`, `eval/results-doubling-climb.txt`; item 4 above;
`archived/cribs.md` §4.2a.

### 3c. Operator habits on the corpus — checked, recorded, NOT pursued

Three of the classical operator-habit priors were checked against the 1941
corpus in one afternoon (`eval/operator_habits.py`,
`eval/results-operator-habits.txt`; read-only, seconds). Recorded so nobody
re-derives them, and deliberately **left here**: every one of them needs a
*day key* — a broken neighbour message or a known key sheet — and the work
this file is about is breaking a message on its own. Length is the lever
that matters, and the 80-letter regime is where the effort belongs.

- **The Herivel tip holds.** The clear Grundstellung sits within ±1 of the
  Ringstellung on all three wheels in **4 of 54** messages against 0.08
  expected under uniform (13/54 on the left wheel alone against 6.2). As a
  prior it restricts ring ∈ Grund±1 per wheel, a 27-cell ring space in place
  of 17 576, i.e. a ~9.5 M-key sweep for a 7% chance the tip applies — but
  only with the *indicator* in hand, which is the day-key dependence.
- **Wheel orders do not repeat a slot on consecutive days**: 0 same-slot
  repeats over 8 consecutive-day pairs against 4.8 expected, which is the
  documented key-sheet rule. It cuts 60 wheel orders to 32 *if a neighbouring
  day is broken*, and does nothing otherwise.
- **The end-of-previous-message cilli is absent** (0 of 32 consecutive
  same-day pairs start where the previous message ended, or within ±1), and
  the plug sheets show no adjacent-letter or repeat-pair rule (20 adjacent of
  360 against 27.7 expected; 2 repeated pairs against 2.5).

## Keyspace reductions

The two-notch collapse that used to head this section has **shipped** and is
no longer an issue: `CLAUDE.md` "Two-notch wheels" and the CHANGELOG carry it.

**6. Does the middle-wheel collapse's saving convert?** The §7.12 reduction is
3–5× at short lengths and the compute is saved; whether spending it on `-R`
raises recovery is untested. The same question was asked of `--ring-stride` and
answered "a wash". → `archived/IMPROVEMENTS.md` §2.

**7. A `--ring-stride` for the middle wheel — BUILT as `--mid-stride K`,
replicated on a held-out seed, RECOMMENDED at K=2 when ring1 and start1 are
open.**
Striding `ring1` costs 3.1% (K=2) / 5.1% (K=3) of the true `offset1`, roughly
competitive with the right-wheel stride, and the two compose multiplicatively.
**Read the failed attempt first**: striding `ring1` directly measured 2.4×
*worse than not striding*, because thinning `ring1` switches off §7.12's exact
4.86× collapse. The sound axis is to thin the *representatives* §7.12 already
produces — which the measured numbers do **not** cover. →
`archived/IMPROVEMENTS.md` §2.

**Screened at operational length, and the obvious stride on the sound axis
is ruled out too** (`eval/mid_stride_screen.py`,
`eval/results-mid-stride-screen.txt`; seed 173, 200 trials per length, true
rotor key, 10-pair board hidden, `-S k4f10 -K --polish -f -R 8`). Group the 26
`start1` values (ring1 holding the true offset) by their exact stepping
events, order the classes by the left wheel's first step, keep every K-th,
and when the true class is dropped climb at the nearest kept ones. Breaks
(≥ 50% of letters) against the true key's own climb:

| L | true key | stride 2 | stride 3 | keep-last 2 | keep-last 3 |
|---:|---:|---:|---:|---:|---:|
| 80 | 50 | 47 (1.68×) | 23 (2.51×) | 48 (1.66×) | 46 (1.68×) |
| 107 | 86 | 47 (1.98×) | 18 (2.95×) | 81 (1.51×) | 79 (2.02×) |
| 167 | 155 | 142 (1.91×) | 119 (2.79×) | 153 (1.68×) | 146 (2.10×) |

(the factor is keys saved). A neighbouring class decodes with the left
wheel's offset one off for ~26 letters — median 14–21 wrong with the true
board — and at 80–170 letters that is enough to sink a `-R 8` climb far more
often than the archived L=439 figure suggested. **But the true class is the
LAST one — the start1 values whose middle wheel never reaches its notch — in
73–84% of trials**, so a stride that always keeps it and thins only the firing
classes rarely touches the true key: keep-last stride 2 loses 2 / 5 / 2 breaks
(1–6%) for 1.5–1.7× fewer keys. Whether that beats spending the same compute
on `-R` is not measured: the screen gives the true key's climb, not a sweep
in which a neighbour's lower score must still beat every wrong key, and the
refinement that would re-open the dropped classes around the winner is not
built.

**Built: `--mid-stride K`.** The sweep keeps the never-firing class and every
K-th firing one; `refine_mid_stride()` (`src/refine.cc`) then re-checks every
dropped class at ring1 and wheel 0's offset DERIVED from the step-count
difference to the winner, as the `--ring-stride` refinement does. It also
walks start2, holding the winner's right offset, when ring2 and start2 are
both open — the winner can sit at a right-wheel phase other than the true
key's, its middle offset compensating, and then the true class is dropped in
a row the winner does not share. That walk was found by an M4 fixture that
failed without it. **With the board given the refinement loses nothing**: 0
of 300 randomized trials at L = 80/107/167 across standard, Norway and M4,
at K = 2 and 3, against the unstrided search.

**Measured end to end at matched wall time** (`eval/mid_stride_ab.py`,
`eval/results-mid-stride-ab.txt`; seed 31, 1000 paired trials per length,
10-pair board hidden, `-S k4f10 -K --polish -f`, a sweep over ring1 × start1
with everything else given, baseline `-R 8`, each stride at the `-R` its
measured wall-time ratio buys). break50 against the baseline's 183 / 426 /
872:

| L | stride 2 | z | stride 3 | z | `-R` bought (2 / 3) |
|---:|---:|---:|---:|---:|---:|
| 80 | 194 | +1.32 | **210** | **+3.94** | 13 / 12 |
| 107 | 438 | +1.46 | 430 | +0.37 | 12 / 14 |
| 167 | 880 | +1.11 | 884 | +1.38 | 14 / 16 |

**Pooled: stride 2 +31 of 3000 (z = +2.25), stride 3 +43 (z = +2.77)** —
about +1pp, the size of `--gated-cap` and `--stage-cut`. All six cells are
positive and only one resolves alone. At the SAME `-R` both lose clearly
(pooled z = −9.4 and −10.2), so this is a restarts-for-coverage trade like
those two, not a free reduction.

**It was not recommended on that one seed** — this file records a
single-seed z = −3.08 that did not replicate — **and the held-out seed then
came in STRONGER** (`eval/results-mid-stride-ab-seed59.txt`; seed 59, the
same design and binary behaviour, matched-time arms only). break50 against
the baseline's 168 / 410 / 861:

| L | stride 2 | z | stride 3 | z | `-R` bought (2 / 3) |
|---:|---:|---:|---:|---:|---:|
| 80 | 201 | +4.09 | 199 | +3.73 | 13 / 13 |
| 107 | 446 | +3.60 | 436 | +2.17 | 12 / 15 |
| 167 | 883 | +2.84 | 875 | +1.53 | 13 / 16 |

**Pooled over both seeds: stride 2 +122 of 6000 (z = +6.00), stride 3 +114
(z = +4.91).** All twelve matched-time cells are positive, and the
replicating seed is the larger one, so no winner's curse is visible. That is
about +2pp of break50 — twice what `--gated-cap` and `--stage-cut` each
measured.

**K=2 is the operating point.** The two strides gain about the same, but
stride 2 resolves at every length on the held-out seed where stride 3 does
not, and it drops fewer classes, so it leans less on the refinement's
approximation.

**One scope limit stands.** The sweep is SMALL — the right wheel given, a few
hundred keys — while the stride's failure mode is a wrong winner, which a
full sweep supplies more of, and the A/B never exercised the start2 walk. A
full sweep at these trial counts costs ~26× as much per trial; until one is
run, the recommendation rests on the ring1 × start1 sweep.

**Stride 2 loses more at the same `-R` than stride 3, and that is not a
bug.** 23 of stride 2's 33 losses at L=80 have the true class KEPT. In the
cases reproduced, the true class is the never-firing one and its own climb
failed in both arms; the baseline broke through the class with the LATEST
first step, whose decode differs from the truth's only after that step, so
climbing it was in effect extra restarts on the true decode. At five classes
stride 2 keeps ranks 0, 2, 4 and drops that class (rank 3); stride 3 keeps
0, 3, 4. A stride anchored to keep the latest-firing class too is the
obvious variant, and is unmeasured.

**8. Read the right wheel's phase off one decrypt instead of searching it —
CLOSED: the rescue it proposed IS the phase scan, and the scan now skips
duplicate phases instead (exact, ~−21% of a `--tune-phase` run).** Shifting the
right wheel's phase (ring2 and start2 together by `δ`) leaves `offset2` and so
the whole substitution untouched; only the notch timing moves, displacing the
middle wheel by exactly one step on a contiguous cyclic block of columns that
repeats with period 26. The same columns are corrupt in every 26-letter window.
So the phase could in principle be *derived* — fold the per-position score by `i
mod 26`, find the low-scoring block, and its boundary is the notch position — in
O(1) decrypts, where `--tune-phase` spends O(676) scorings on a frozen board.

Probed with the board known and the offsets correct, the best case
(`eval/turnover_localise_probe.py`):

- **The physics holds exactly.** `δ=1` and `δ=25` both give a 1-column block,
  `δ=13` gives 13 — so the block width is `min(δ, 26−δ) ∈ [1,13]`.
- **The signal is real**: corrupt columns score **0.6–0.8 log10/char** below
  clean ones.
- **But the fit overfits.** Over 26 starts × 13 lengths against 26 noisy
  columns, the best-separating block beats the true one — at L=167, **1.02
  against 0.68** at the truth. Exact block recovery is **0% at L=167**, 8% at
  L=400, 25% at L=900. ~6 periods is not enough for a two-parameter fit.
- **A confound the idea does not account for: the left wheel.** Displacing the
  middle wheel also moves when *it* passes its own notch, so the left wheel
  steps elsewhere and everything after is corrupt, breaking the mod-26
  periodicity the method assumes.

**The untested refinement is the interesting one.** Scoring a block only asks
"is this region bad". In the corrupt block the middle wheel is off by *exactly
one*, so re-decrypting that stretch with the middle wheel stepped ±1 should turn
it into clean German — a **verification** rather than a ranking, which cannot
overfit the way a two-parameter score fit does. That is where this should be
picked up if it is picked up at all. → `eval/turnover_localise_probe.py`.

**Picked up, and it dissolves.** Re-decrypting a candidate block with the
middle wheel stepped one is exactly decrypting at the candidate phase that
corrupts that block, so verifying every block *is* scoring every phase — which
is `--tune-phase`'s 26 × 26 scan with the board frozen. There is no O(1) route:
localising by score overfits, and verifying is the scan. Nor would the idea
help where `--tune-phase` is weak, since its failures are climbs at a too-wrong
starting phase that never recover a usable board, and both the scan and any
localisation need that board.

**What it turned up instead is that the scan is expensive.** Timed per work
item with temporary counters (one fixture, `-S k4f10 -K -f`, `-R 2`), it was
**37% of a `--tune-phase` run at L=200 and 45% at L=400**, the re-climbs it
triggers another 19%. Many of its 676 pairs decode identically — with the
offsets held a pair reaches the decode only through where the middle and left
wheels step, and the left wheel's timing has only ~L/26 classes — so the scan
now **skips a pair whose step events match one already scored** that round.
Exact: output byte-identical to the unskipped scan on 12 cells (L = 60–400,
single- and two-notch wheels, Norway, M4), `-T`-independent, and the suite
check comparing the two paths fails when the signature is weakened. It cuts
13–20% of all plugboards scored and **21% of the wall time at L = 107 and 200,
6% at L = 400** (`eval/tune_phase_dedup_ab.py`,
`eval/results-tune-phase-dedup.txt`; one fixture per length).

## Cribs

Detail for all three: `archived/cribs.md` §13 — which also carries the
X-separator variant, dropped here for want of confidence in the premise
that word-boundary positions are any easier to come by than a phrase.

**9. Crib supply at network scale.** The library covers 83% of held-out
messages, but on a 58-message corpus, and 47 of the 57 hits are 8–11 letters —
seed-only lengths. Whether a real network yields *long* cribs is the question
the whole feature rests on, and no larger corpus is available.

**10. Reject or rank?** The deduction rejects a rotor setting outright. Ranking
would tolerate a slightly-wrong crib — which matters, because garbling is real
(two of five `SIEGFRIED` messages are corrupted) and exact matching cannot see
through it.

**11. Menu reuse across alignments.** Shifting a crib by one position changes
every edge, so probably not — but worth checking before assuming the alignment
sweep pays full price each time.

**12. IC-rank the surviving hypotheses, as `--self-crib-seeds` does — BUILT,
as `--crib-seeds K`.** `crib_unit()` used to run a **full plugboard climb on
every surviving (alignment, hypothesis) pair**, which is what the self-crib path
did before ranking. It now dedupes, ranks by the index of coincidence of the
decrypt under the deduced partial board, and climbs the top `K`; `0` is off and
leaves the old path byte-identical. It is length-agnostic: any crib the tool
already accepts (2 letters and up) can be seeded, and nothing filters by
length — the table below is what to expect at each, not a restriction.

**On the sweep — the number that decides it** (`eval/crib_seeds_ab.py`, 20
trials, 10-letter crib, board hidden, 676-key sweep): `K=10` recovers **19/20
against the unseeded 19/20 with zero discordant trials, for 12.1× fewer
plugboards**. `K=3` gives up 3 breaks for 43.6×, `K=1` gives up 4 for 138×. So
**`K=10`** — the same operating point `--self-crib-seeds` reached, arrived at
independently.

The ranking measurement that predicted it, at the true key, 40 trials per
length, 10-pair board, alignment swept (`eval/crib_ic_rank.py`):

| crib | surviving hyps | rank 1 | top-10 | median rank |
|---:|---:|---:|---:|---:|
| 8 | 438.6 | 15/40 | **23/40** | 6 |
| 10 | 90.7 | 25/40 | **37/40** | 1 |
| 12 | 8.3 | 40/40 | 40/40 | 1 |
| 14 | 1.5 | 40/40 | 40/40 | 1 |

**The window is ~10 letters, and it is bounded on both sides.** At 12+ the
deduction already rejects nearly everything and there is no population left to
rank — 8 hypotheses, then 1.5. At 8 the population explodes to ~440 and IC
degrades with it: the top 10 keeps only 57% of correct hypotheses, so a 44×
cut costs 42% of them. Only at **10 letters** are both true at once — 91
hypotheses, top-10 keeps 92.5%, a **9× cut for ~7% loss**.

That is worth having, because it is the regime the swept crib is currently
locked out of ("16 letters is the swept floor"), and short cribs are the ones
most likely to be *present* (93% of messages carry an 8-letter crib, 3% a
20-letter one).

Both cautions raised before building it were addressed. The true-key figures
above could not see the sweep, where wrong keys are also ranked and cut — hence
the end-to-end A/B, which is what `K=10` rests on. And the dedupe is keyed on
the (board, pinned-letter-set) pair as the self-crib path is, since two
hypotheses can agree on cables while one additionally proves a letter carries
none.

**Building it also turned up a crash that predates it.** `--crib` with `-s`
could deduce `A–D` while `-s` said `A–B`, overwrite `steck[A]`, and leave a
board that was not an involution — which then smashed the stack in
`format_plugboard`, sized for the 13 pairs an involution can have. The
deduction now starts from what `-s` and `--no-plug` already fix, so a
contradicting hypothesis is rejected rather than silently applied.

> A caution on the measurement itself: a 12-trial pilot at a different seed
> read L=8 as 12/12 in the top 10 with median rank 1, and the 40-trial run
> above reads 23/40 and median 6. The pilot was not wrong about 10 and 12; it
> was wrong about the length where the population is largest and the ranking
> hardest, which is the one the decision turns on. A hypothesis deducing no
> cable at all is not scored correct — it is consistent with any board and
> would inflate every figure here.

## Measurement gaps

The **null distribution of every scoring model is now measured**, and
`--confidence N` reports it per run. Random text scores a well-defined mean with
sd falling as `1/√L`, so signal separation grows as `√L`; the best of `K` wrong
keys sits at `μ + σ·√(2 ln K)`, matched to within 0.01 for quad and fused over
12 signal-free sweeps. Detection needs roughly **`L ≳ 0.92·ln K`** characters —
~9 for a start-position sweep, ~19 for the full rotor keyspace, ~49 once the
plugboard is included, which is where the documented scoring-failure floor sits.
Two things fell out: quad and fused separate signal from noise **equally well**
(21.4σ against 21.7σ at L=200), independently confirming that `-f`'s gain is a
better climb rather than better discrimination; and IC's null is right-skewed,
so the Gaussian tail understates its best-of-K (6.1σ observed, 4.4 predicted).



**12. `--tune-phase` — MEASURED at three lengths and below saturation;
CLOSED.** The open half was whether the L=200 trade (more breaks, lower mean
%-correct) survives at operational lengths. It does at **L=300** — 74/80 exact
against 65/80, McNemar p = 0.049, mean −4.2pp with CI [−8.9, +0.6] — and is gone
by **L=450**, where the two arms are indistinguishable (100.0/100.0 mean, 39/40
against 38/40, one discordant pair). The catastrophic misses fall 12/80 → 4/80 →
0/40 as the capture radius predicts, but the exhaustive arm's hit zero *first*
(at L=300), so the trade dissolves because the problem stops being hard for
either arm, not because the flag pulls ahead. Bucketing by distance from the
true ring to the nearest starting phase explains the *rate* but not *which*
trials fail, so raising `N` is not the indicated fix. → `CLAUDE.md` "How the
split moves with length".

*Now answered, and it pays outright.* Matched compute stops discriminating once
both arms saturate, so the useful question was how far **below** the exhaustive
sweep's cost `--tune-phase` can go. Swept over the same 40 instances at L=450
(`eval/tune_phase_budget.py`): `-R 8` matches the exhaustive arm's **38/40 for
23.4 s against 171.5 s — 7.3× cheaper** — and saturates there, `-R 16` being an
identical outcome for double the time; `-R 4` gives up one break for 14.5×. So
at operational lengths the flag is not a trade: it is the same result for a
seventh of the compute, at a *low* restart count nowhere near the `-R 42`
matched compute forced. Two of the three residual misses are flat across every
`-R`, so the residual is not budget-limited either. → `CLAUDE.md` "How the split
moves with length".

**13. `--ring-stride` with a hidden plugboard at K=13.** The one cell where
anything moved: 4 losses in 69 trials against 0 in 72 for a paired given-board
control, direction consistent across two seeds but **p ≈ 0.13 — suggestive, not
established**, and only at a stride already outside the recommended K≤3.
Settling it needs ~200 trials (~3–4 h) and buys nothing operational. →
`archived/PERFORMANCE.md` §7.11; `eval/ring_stride_scope_probe.py`.

**14. Report a CLOSE-MATCH rate beside the mean and the exact rate.** Every
harness here reports two numbers: mean %-of-letters-correct (graded, low
variance) and exact recovery (coarse, the operator's metric). Neither says how
often a run lands *recognisably close* — enough of the plaintext to read as
language, and plausibly resolvable to the exact answer by a local
re-optimisation afterwards. That is a third, operationally distinct outcome, and
it is the population `--polish` exists to convert, so a rate for it would
measure the finisher's target directly instead of by its effect.

*Use **50%** — half the letters — and do not agonise.* Pooling every non-exact
outcome from the three `--tune-phase` A/B runs (both arms, n=70): 22 sit at or
under 10%, 41 at or above 90%, and **three** in between (59.3, 66.7, 75.7).
Nothing at all lands between 10% and 50%, so any cut from ~20% to ~55%
classifies this data identically. 50% is the round number inside that
insensitive band; 60% is where trials start to move (it is the first cut that
clips the 59.3 case). The bimodality is structural on this problem — a wrong
*offset* scrambles everything, while a right key with a few wrong plugs keeps
most letters — so the threshold is not where the care is needed. Report how many
outcomes fall in the band beside the rate: a threshold is only interesting when
something sits near it.

*Where it should actually bite is the plugboard-recovery tier* — `make
crackquality`, rotor key given, board hidden — whose failures are partial plug
recoveries rather than all-or-nothing, so intermediate scores are genuinely
populated there (its documented means run 24.7% to 91.1%). That is where a
close-match rate would add information the existing two metrics do not already
carry, and where the "resolve it to exact afterwards" follow-up is testable:
take the close-but-wrong boards and measure what fraction a finishing pass
converts. `tests/crack_quality.py` and
`eval/tune_phase_vs_restarts_report.py` are the two places to add it.

**19. `try_repair` at short lengths — MEASURED; it stays always-on, and the
GPU's 16.9% does not transfer.** The GPU probes put `try_repair` plus the
outer loop at 16.9% of a natural climb at L≈105
(`eval/results-gpu-ablation-m1.txt` run 2), against the "~zero cost" reasoning
in `CLAUDE.md`'s `--no-repair` entry, which was the reason to run the A/B the
flag exists for. Run: 2000 paired trials per length at L = 40/60/80/100,
rotor key given, ten plugs hidden, the recommended recipe, judged on
`break50` (`eval/repair_ab.py`, `eval/results-repair-ab.txt`):

| L | on | off | matched-R | matched-wall |
|---:|---:|---:|---:|---:|
| 40 | 26/2000 | 22/2000 | p = 0.424 | p = 0.424 |
| 60 | 154/2000 | 150/2000 | p = 0.627 | p = 0.053 *(artefact)* |
| 80 | 423/2000 | 381/2000 | **p = 0.000** | **p = 0.000** |
| 100 | 738/2000 | 684/2000 | **p = 0.000** | p = 0.135 |

**No change**: the re-pair earns its keep decisively from L=80 up (62 on-only
discordants against 20, then 87 against 33) and loses at no length, so it is
not length-gated. At L=40 nothing resolves — 1.3% of trials break at all,
the documented floor effect rather than evidence of absence. **On the CPU it
costs 3.3 / 4.6 / 7.2% of a climb** at L = 40/80/100, so a lane and a core
price a convergence scan about 3× apart, exactly the cross-hardware caveat.

**One thing the run also settled about itself.** The one significant
matched-time cell was called as contaminated *before* the recovery table was
read — L=60's cost ratio of 1.337 sat between neighbours at 1.033 and 1.046
with an `on` cost exceeding L=80's and L=100's, backwards for a climb linear
in `L`, while the `off` column was cleanly monotone; re-timing the identical
fixtures gives 1.069 and 1.099.

**The VALUE half — blocked at `-R 8` because restarts are integers — is now
measured at `-R 64`, and the answer is the same.** A 3–7% saving cannot buy
an integer restart out of 8, so at L=40 and L=80 the matched-time arm ran the
identical command to the matched-restart arm; at 64 it can, and `off+` was
given 76–84 restarts against `on`'s 64 (`eval/results-repair-ab-r64.txt`):

| L | on | off | off+ | matched-R | matched-wall |
|---:|---:|---:|---:|---:|---:|
| 40 | 54/2000 | 51/2000 | 59/2000 | p = 0.607 | p = 0.383 |
| 60 | 334/2000 | 313/2000 | 333/2000 | **p = 0.028** | p = 1.000 |
| 80 | 803/2000 | 745/2000 | 775/2000 | **p = 0.000** | **p = 0.017** |
| 100 | 1223/2000 | 1161/2000 | 1215/2000 | **p = 0.000** | p = 0.560 |

**`off+` never wins.** `on` takes L=80 outright at matched wall time and ties
at L=60 and L=100; L=40 leans `off+` and does not resolve, in a cell where
2.7% of trials break at all. And **the verdict is robust to the cost ratio
being wrong**, which matters because it probably is (below): the arm was built
on the *higher* of two disagreeing pilots, so `off+` holds more restarts than a
1.05 ratio would justify — ~67 rather than 76–84 — and fewer restarts can only
weaken it. The uncertainty runs in the safe direction.

**Its value GROWS with restarts, where `--polish`'s fades — and that is
structural, not luck.** Matched restarts, `on` minus `off`: L=60 goes 4 (ns)
→ 21 (p = 0.028), L=80 42 → 58, L=100 54 → 62 across the eightfold budget
step. The finisher fires **once** on the best board after all restarts, so more
restarts dilute its share and subsume the near-solution boards it targets;
`try_repair` fires at **every convergence inside every restart**, so its
contribution scales with the budget rather than against it. A finisher and a
barrier-cross do not answer to the same budget argument.

**What is left open is the COST RATIO, not the decision.** Two pilots on the
identical fixtures disagree — 1.03–1.07 against 1.19–1.31 — and both cannot be
right: run 2 is the better-*formed* (both columns monotone in `L`, where run
1's `on` column was not), yet every absolute time in it is 20–50% higher and a
min-of-5 cannot exceed a min-of-2 on the same work, so the box was slower
rather than the statistic noisier (the container had restarted between them).
Quote the range, 1.03–1.31, until one is reproduced on a quiet box. The
recovery arms are untouched: they are paired and deterministic, so machine
speed cannot change which trials break. The pilot also times `on` first in
both arms, which biases the ratio **up** — alternating the arm order per rep is
the fix if it is re-measured. → `CLAUDE.md` `--no-repair`,
`metal/DESIGN.md` §17.8.

**20. The GPU port on Apple silicon — MEASURED and CLOSED; the open question
is CUDA.** Every layer of the lane-per-climb kernel is measured on a kernel
that exists and checks bit-exact against the tool (`metal/DESIGN.md` §17.6 (ii),
`eval/results-gpu-probe-m1.txt`): scorer in registers 101M probes/s, the scan
loop 49M, the climb as it runs ~19M — a ceiling of 1.5× today's and 0.28× the
M1's CPU. The §17.4 redesign measured 0.49–0.94× of the shape it was to
replace. There is no unmeasured lever left on this hardware. The absolute rate
scales with resident lanes × clock, so the same kernel projects to parity or a
small multiple on a discrete CUDA card against a desktop CPU — arithmetic, with
§12's record as the warning. **The first step there is the probe, not the
port**: the body is behind three macros so the same microkernel can run on a
CUDA card and give the number before any port work is spent.

**One named gap survives the close-out, and it is a gap in how the ladder
searched rather than in what it found** (`metal/DESIGN.md` §17.9). Every arm
attacked the problem with more parallel *units* — lane-per-restart,
simdgroup-per-climb at K = 8/16/32, packed registers for occupancy — and not
one gave a single lane more independent work to overlap. The GPU body is
rolled, one character and its 3-deep chain per iteration, where the CPU
scorers are unrolled 4× for a measured −18.7% / −13.7% on arm64. So **ILP
inside a lane was never tested**, though it is the CPU's largest scorer win.
It cannot flip the verdict — 2× on 0.28× is still 0.56× — and it is bounded
against the register budget that occupancy already depends on, which is why
it stays a gap rather than a task. It matters most for whoever runs the probe
on a CUDA card, where that budget differs.

**21. `-a`/`-f` coefficients tuned on `wehrmacht` — DONE. The order weights
did not move; `-f`'s lambda is now `0.25·L`, uncapped.** The four log-linear
weights were fitted across four *prose* languages in PR #106 and had never
been retuned for telegraphic German, so the prose fit sat underneath the
recommended recipe for real traffic as an assumption rather than a result.
Swept end to end on authentic HG Nord decrypts, paired `break50`, plugboard
tier, both arms from one binary via `$ENIGMA_AW` / `$ENIGMA_IC_BLEND`
(`eval/weight_sweep.py`).

**The order weights are a PLATEAU and were left alone.** At 0.025 resolution
over `(1, r, r², r³)`, every cell from **r = 0.35 to 1.2 lands within ±10
breaks of 1000** — a 3.4× range — with the shipping row on the plateau rather
than at a peak. Turning the mixture off entirely costs 34 breaks of 6000
(p = 0.105) on a held-out seed. **The pre-registered prediction that
wehrmacht would want higher low-order weights FAILED** — recorded because the
hypothesis behind it (that `-a` compensates for a defective quad table) is
otherwise well supported, and this was its sharpest test.

**`-f`'s lambda was the real find, and nobody had looked for it.** A baked
constant cannot suit every length, since IC's spread falls as ~`1/L` while the
per-symbol n-gram score's falls as ~`1/√L`. Held out on **three seeds and
152 000 paired trials**:

| band | effect | z |
|---|---:|---:|
| L ≤ 70 | **+586 breaks of 64 000** | **+10.95** |
| L ≥ 80 | +3 of 88 000 | +0.04 |

6.54% → 7.46% of short messages broken, **+14% relative**, for a different
constant and nothing else. Shipped as `lang_coeffs` in `src/scoring.cc`; every
other language keeps a flat 30 and is byte-identical.

**Four things worth carrying forward.**

- **The pooled column would have given the wrong answer**, reading a shallow
  peak at lambda 15 (p = 0.059) because it averages +76 at L=60 against −100
  at L=167. Per-length reporting is what found this; a pooled optimum smears a
  length-dependent one away.
- **The winner's curse ate two nominal optima**, exactly as pre-registered.
  The stage-1 and stage-2 grid winners read +10 and +7 per 1000 and re-measured
  at +2.5 and +1.8 on a fresh seed — a ~4× shrink from selecting a maximum
  over 49 and 13 cells. Without the `confirm` stage both would have shipped.
- **A fitted line was fitting a plateau.** An earlier `0.18·L` came from three
  per-length peaks, two of them weak; the full ladder shows the short-band
  optimum is flat from lambda 4 to 16, so the constant is a *choice* (err low —
  at L=100 lambda 140 costs −178 per 1000, 14× the win being chased) and not a
  measurement.
- **`-f` over `-a` is REAL on wehrmacht, and this list said the opposite
  first.** Against the shipped λ rule on a fresh seed, `-a` loses **292 breaks
  of 32 000** (z = −6.68), concentrated entirely at operational length: −134
  at L=100 and −152 at L=167, against −2 and −4 at L=40 and 60 (z = −0.2
  each). The retracted claim was "+6 breaks of 6000, p = 0.824", and it
  compounded two failures this repo already documents — a **mistuned
  baseline** (the flat λ=30 the rule then replaced, so `-a` was measured
  against a handicapped `-f` at two of its three lengths) and **pooling over
  lengths that disagree**, the same failure the bullet above records for the λ
  grid. Its mechanism — `k4` is mono+IC, so the pre-pass already supplies IC —
  is independently true and still explains the short cells, where the rule
  sets λ to 6.8 and 10.2 and the baseline is near `-a` anyway. That is what
  made the wrong conclusion persuasive enough to write down twice: **beware a
  result that arrives with its own explanation attached.**

**The cap was measured wrong and has been REMOVED — the shipped rule is now
`0.25·L`, uncapped.** At L=200 and the operating budget (`-R 8`, 6000 paired
trials) lambda 45 and 65 beat the capped 30 by +32 and +37 breaks of 6000
(z = 2.67, 2.97) — ~+0.6pp of break50. The L=167 grid's faint hint
(lambda 40 at z = +1.2, ns) was real. **Across the whole band the cap bound
in** — L = 177/190/215/240, 8000 paired trials each — lambda 45 beat it by
**+107 of 32 000** (z = +3.89) and 65 by +79 (z = +2.48); and the
length-scaled replacement **won held out**, `0.25·L` beating
`min(0.17·L, 30)` by **+65 of 32 000** (z = +2.35, all four lengths positive)
on a seed that had no hand in choosing 0.25 — at **half** the size that seed
implied, the winner's curse again. §12, §13, §14.

**The SHAPE question was run and came back NULL — and the band cannot answer
it.** A flat lambda 50 against the shipped `0.25·L`, third held-out seed,
32 000 paired trials: **−2 breaks, z = −0.11**, CI ±37 breaks (±0.12pp). §15.
The rule spans only 44.25…60 across L = 177…240 — a 1.36× range against a
plateau several-fold wide — so a null is what the plateau *predicts*; the
discordant count (350 pairs against 755 and 765 in the two runs above) says
the arms mostly decide each trial alike. Below ~177 the old rule already
scaled and above ~250 `-R 8` saturates, so the shape is **not resolvable at
the operating budget**, which is weaker than "measured null".

**Two things follow.** §14's +65 is attributable to **removing the cap**, not
to length-scaling — if flat 50 ties the rule across the band, raising lambda
into the ~50 region is what did the work, which is what §14's own flat
per-length deltas were already hinting. And the rule stands on evidence from
**outside** the band: a flat 50 cannot be right at L=40, where the optimum is
near 10, so lambda must scale somewhere and 177…240 is too narrow a window to
see it. The plateau midpoints (≈10 at L≈65, ≈20 at L=100, ≈55 at L=200) imply
an exponent near 1.5, steeper than the linear rule and than the `1.1·√L`
sd-ratio argument (predicts 33 at L=200) — three midpoints being the same
evidence shape that produced the withdrawn `0.18·L` above, so not acted on.

**Still open:** the rule is unbounded with nothing measured at the operating
budget above L=240 (it asks for 100 at L=400); it ships that way because the
cap is exactly what was measured wrong, and re-imposing one at an unmeasured
height would be a fresh guess. Not `-R 0` — a single-trajectory climb
overshoots the optimum by 1.5–2× (it peaks near lambda 90 at L=200, where the
real budget reads 90 as nothing). `-R 8` saturates above L≈250 and >300 is out
of scope, so closing it would need a different budget rather than more trials.
`eval/results-weight-sweep.txt` §12–§14.

L=110 reads −4.9 per 1000 (z = −1.57, ns) with flat cells either side, most
likely scatter. And every cell here measures the plugboard tier with the rotor
key given, so none of it establishes the coefficients are right for a full
unknown-key sweep — where `-a`'s gain being climb-surface rather than
discrimination means they could differ. → `CLAUDE.md`, the `-a` and `-f`
entries.

**22. Caching the climb's pre-exit decrypt — BUILT, byte-identical, and
MEASURED DOWN; the code was removed.** Under a quad-shaped target (`-q`,
`-a`, `-f`) every probe of the plugboard climb re-decodes the whole message
as `steck[rows[i][steck[ct[i]]]]`, a four-deep dependent load chain, and
`eval/results-scoreloop-insns.txt` found that loop bound by loads rather
than instructions. The inner half, `q_i = rows[i][steck[ct[i]]]`, moves only
where `ct_i` is one of the 2–4 letters a toggle rewires, so a climb can keep
`q` for its board, and a probe patches those positions, scores with
`steck'[q_i]`, and patches them back. PR #297 built it that way.

- **Correctness was never the issue.** The climb was byte-identical to
  `score_iter`: the `--dump-all` boards and the plugboards-scored counter
  agreed across 13 suite checks covering all three move loops, `-q`/`-a`/`-f`,
  `--int`, `-M`, `-s`, `--no-plug`, Norway and M4, and two injected bugs
  failed 10 and 2 of them. One real bug turned up and is worth knowing for
  anything similar: `num_ciphertext` is filled in `main()` after
  `show_settings()`, **not** in `readciphertext()`, so position lists built
  next to the other ciphertext-dependent setup are all zeros — and the
  symptom is a steepest climb that never converges, not a wrong answer.
- **The premise holds and the design does not pay.** Isolated
  (`eval/proto_qcache_mb.cc`, x86, ns per 4-letter probe), the loop over `q`
  is ~20% cheaper than decoding, but the patch and restore write ~2 × 4/26 of
  the positions scattered and give most of it back: g++ −5…−8%, clang
  0…−12%. The patch scales with `L` exactly as the saving does, so length
  does not rescue it. A letter-sorted layout that makes the patch a
  contiguous copy is worse — the loop then reads `q` through an index array,
  and that load costs what the copy saves.
- **End to end the sign depends on the CPU**, `make bench LONG=1`, long tier:

  | | `hillclimb` (`-q`) | `fused` (`-f`) |
  |---|---:|---:|
  | x86, dev container | ≈0 | ≈0 |
  | Linux arm64 CI, g++ | −7.8% | −7.5% |
  | Linux arm64 CI, clang | +5.1% | −10.9% |
  | **Apple silicon, clang** | **+17.7%** | **+12.7%** |

  The Apple run's quick tier agrees (+25.2% / +14.6%) and its three
  non-climbing tiers sit within ±0.4%, so it is a per-iteration cost and not
  noise or startup.
- **Why it was removed rather than left off by default.** The machine the
  long real sweeps run on is the one where it loses most, and an
  off-by-default path would still carry a second scorer, a maintenance
  contract on `q`, and 13 suite checks no default run uses.
- **The lesson for the next scorer change: the Linux arm64 CI cells are not
  a proxy for Apple silicon.** `CLAUDE.md` names them as the instrument for
  scorer work because they are quiet, and they are — but here they read the
  opposite sign on `fused` from an M-series Mac. Quiet is not representative;
  a hot-path change aimed at speed needs a run on Apple silicon before it
  ships.

**23. Pruning keys after the first passes — MEASURED DOWN, not built.** The
sweep is restart-major, so after P passes every key has a best score. The idea
was to keep only the top fraction f of keys there and spend the rest of the
same budget on them, each survivor getting `P + (B − P)/f` restarts instead of
`B`. It rested on the true key needing only to beat a fraction `1 − f` of
wrong keys to survive — ~2.3 sd at f = 1% against the ~6 sd a find needs — so
that a climb which had recovered part of the board would survive where it
could not yet win. `-F` was the earlier version, with a cheap capped IC climb
as its first tier; this used the full recipe.

Measured without a sweep (`eval/key_prune_probe.py`,
`eval/results-key-prune.txt`): 60 synthetic trials per length on authentic
HG Nord plaintext, 10-pair board hidden, `-S k4f10 -K -l wehrmacht`, `B = 16`,
`K = 2.47M`. Each arm is judged against its own find bar, since survivors
climbed deeper also raise the best wrong key's score. Breaks of 60:

| L | even | best cut (P = 8) | worst cut (P = 1, f = 1%) |
|---:|---:|---:|---:|
| 80 | 12 | 14, z = +0.82 | 3, z = −2.71 |
| 107 | 30 | 29, z = −0.33 | 11, z = −3.96 |
| 167 | 51 | 55, z = +1.63 | 20, z = −5.40 |

- **Pruning never wins.** 17 of the 18 cells cutting after 1 or 2 passes lose
  at |z| > 2. After 4 passes it still loses or ties. Only after 8 — half the
  budget already spent evenly — does it reach a tie, and no cell resolves in
  its favour.
- **The premise failed.** The true key survives a cut about as often as its
  climb has already recovered the board. At L = 80 after one pass it survives
  12 of 60 at f = 10%, against the 6 chance alone keeps. A failed climb at the
  true key does not leave a half-right board scoring above most wrong keys; it
  scores like one of them. So a cut keeps the messages that were solved anyway
  and discards the slow ones that more restarts would rescue.
- **This also closes the reading that `-F` failed only because of its cheap
  first tier.** The recommended climb's partial results carry no rankable
  signal either, which matches item 2b's finding that below `-R 100` the
  truth is not outscored but not reached.

**24. Where a restart's probes go — COUNTED; nearly half the expensive ones only
certify that the climb has converged, and cutting them does not pay.** A probe
is one scoring of one candidate plugboard move. In the target stage (`f10` of
`-S k4f10`) each is a full decode of the message; in the `k4` pre-pass it is an
O(26) histogram update, roughly ten times cheaper. So the target stage is where
a restart's time goes. Counted with an instrumented build
(`eval/probe_count.patch`, `eval/probe_count.py`,
`eval/results-probe-count.txt`; 4 fixtures per length, 676 wrong keys at `-R 2`
plus the true key at `-R 100`), target stage under the recommended `-K`:

| per sweep | L = 80 | L = 107 | L = 167 | share |
|---|---:|---:|---:|---:|
| live: up to the last accepted move | 300 | 287 | 275 | 41–43% |
| **tail: after it, certifying** | 315 | 316 | 315 | **45–47%** |
| `try_repair` at convergence | 83 | 82 | 82 | 12% |
| IC ordering, O(26), no decode | 323 | 323 | 323 | — |

About 1.2 sweeps per restart (one, plus one more after each successful
re-pair), so ~840 decoding probes per restart, with 7–8 moves accepted per
sweep. Wrong keys and the true key give the same split, at every length.
Under `-J` the ordering scan is itself ~324 decodes per sweep and the target
stage does 1.29× as many decoding probes as under `-K` (5.78M against 4.49M
at L = 107) — consistent with `-K`'s measured 4–16% wall-time saving.

- **The tail is the convergence certificate, and nothing found removes it
  exactly.** Proving that no single move improves takes one full pass over
  the 325 moves on the final board. Only approximations remain, and both
  change the climb's path, so both need a `break50` A/B at matched wall time:
- **(a) Cap the failed-probe run at `k`.** What a cap would forfeit is
  measured: of the moves accepted in the target stage, **12.3% arrived after
  100 or more consecutive failures and ~6% after 200 or more** (the same at
  all three lengths). Out of ~685 decoding probes per sweep, a cap at 100
  would save up to ~215 (~31%) and a cap at 200 ~115 (~17%), before counting
  the later moves it also prevents.
- **(b) Re-rank the remaining moves after each accepted one.** Under `-K` the
  IC order is computed once at the start of the climb and the cursor then
  walks circularly; re-ranking costs ~325 O(26) updates per acceptance and
  targets the live probes (~42%) rather than the tail, keeping the exact
  certificate. Untested.
- **Both were then MEASURED, and neither pays** (`eval/climb_cut.patch`,
  `eval/climb_cut_ab.py`, `eval/results-climb-cut.txt`: 1000 paired trials
  per length, rotor key given, baseline `-R 16`, each arm also run at the
  restart count its measured cost buys). McNemar z against the baseline's
  275 / 535 / 915 breaks of 1000 at L = 80 / 107 / 167:

  | arm | cost/restart | same R, L = 80 / 107 / 167 | matched time |
  |---|---:|---|---|
  | cap 100 | 0.64–0.71 | −2.96 / −3.71 / −0.82 | −0.79 / +0.69 / +1.81 |
  | cap 200 | 0.74–0.89 | −3.12 / −3.39 / −0.94 | −2.02 / +0.24 / +2.41 |
  | re-rank | 1.54–1.99 | +0.09 / +0.53 / −1.21 | −5.13 / −4.30 / −6.18 |

- **Re-ranking is measured down.** Each restart is as good as before and
  costs 1.5–2× as much: re-scoring 325 moves after each of the ~7 accepted
  moves costs about what the decodes it could save do.
- **The cap is a wash.** It costs quality per restart at the short lengths,
  and the ~30% cheaper restart buys about that back. The sign follows length
  (behind at 80, level at 107, ahead at 167), and the one matched-time cell
  past z = 2 — cap 200 at L = 167, +13 of 1000 on a 91.5% base — is one of
  six on one seed.
- **That cell REPLICATED on a held-out seed** (`eval/results-climb-cut-
  replicate.txt`: 3000 paired trials, seed 41, cost calibrated on 24
  fixtures instead of 8). The cap costs a restart quality (−35 breaks at the
  same `-R 16`, z = −4.28) and pays it back with interest at matched time:
  calibrated at **0.766**, `-R 21` breaks **2761 against 2729, z = +2.97**,
  and the earlier cell's `-R 22` replayed as-is reads +41, z = +3.67. Pooled
  with the first seed the matched-time cell is 95 against 50 discordants,
  **z = +3.74, about +1.1pp on a 91% base**.
- **What that does NOT yet establish, before anything is built:**
  - **The short end.** L = 80 read −2.02 at matched time, but its
    calibration said 0.891 and gave the cap only `-R 18`; if the cost ratio
    there is really ~0.77, as at L = 167 on two calibrations, that cell was
    run two or three restarts short. L = 80 and 107 need re-running with the
    24-fixture calibration before the sign there can be read.
  - **Wrong keys.** Every cost ratio here was timed at the TRUE key, which is
    the plugboard tier's regime. A real sweep spends nearly all its climbs on
    wrong keys, whose stale runs may be longer or shorter; the ratio has to be
    re-measured there before the cap can be priced for a sweep.
- **So the certificate is worth slightly LESS than it costs at L = 167**, by
  ~1pp of break50 at matched compute.
- **(c) Don't-look bits, and both open questions answered**
  (`eval/results-dontlook.txt`, seed 59, 3000 paired trials per length,
  24-fixture calibration). The exact form of "only re-probe what the last
  move could have changed" prunes almost nothing: a toggle rewires 2–4
  letters, which touch ~28% of positions directly and, through the
  quadgram windows, ~90% of the score — and `-f`'s IC term couples every
  move to every other. The approximate form is the travelling-salesman
  heuristic: a flag per letter, set on the letters an accepted move
  rewired (both ends and both old partners), cleared once all 25 of a
  letter's moves have failed since; probe only moves with a flagged
  letter, stop when none is. `ENIGMA_DONTLOOK=1` in the same patch.
  Matched-time McNemar z against the baseline's 823 / 1613 / 2711 breaks:

  | arm | cost, true key | cost, wrong keys | L = 80 / 107 / 167 |
  |---|---:|---:|---|
  | cap 200 | 0.77–0.80 | 0.75–0.82 | +0.30 / **+2.61** / **+3.40** |
  | don't-look | 0.86 | 0.80–0.90 | +0.86 / **+2.70** / +1.71 |

  - **The cap's short-end loss was the calibration.** At 24 fixtures its
    cost reads 0.80 at L = 80 rather than 0.89, so it gets `-R 20` rather
    than 18, and the −2.02 becomes +0.30. Nothing at L = 80, a gain from
    107 up: +39 breaks of 3000 at L = 107 and +36 at 167, ~+1.2pp.
  - **At L = 167 the cap is now three seeds deep**: 169 against 88
    discordants pooled, **z = +5.05**.
  - **Don't-look bits do not beat the cap.** They lose less per restart
    (z −2.8 to −4.3 against the cap's −4.5 to −4.7) but save less, and at
    matched time tie it at 80 and 107 and trail it at 167. The targeted
    rule buys nothing over the blunt one.
  - **The saving carries to wrong keys** (`eval/results-climb-cut-
    wrongkey.txt`, 676-key sweeps under a wrong wheel order): the cap costs
    0.75–0.82 of a restart there, as at the true key, so the matched-time
    gains should hold in a sweep. That last step is arithmetic, not a
    measured break rate.
- **So a stale cap of ~200 is a small real win from ~100 letters up**: about
  20% off every restart, worth ~+1.2pp of break50 at matched compute. Not
  yet built as an option; 200 was the only value tried at this care, and
  cap 100 lost per restart by more.
- **(d) Three more stop rules, screened from a trace and then A/B'd**
  (`ENIGMA_TRACE` in the patch; `eval/stop_rules_probe.py`,
  `eval/results-stop-rules.txt`; then `eval/results-stop-gate.txt`, seed 67,
  3000 paired trials per length).
  - **Stopping on small gains is out on the trace alone.** Small gains come
    throughout a climb, not at its end: stopping after two in a row under the
    10th-percentile gain saves only ~6% of probes, the 25th saves ~29% but
    forfeits ~0.5 points of score in a third of sweeps, and it saves the same
    share on the true key as on wrong keys, so it does not discriminate.
  - **An IC-rank cut is a wash.** Visiting only the top 250 of `-K`'s order
    loses little per restart (z −3.21 / −1.41 / +0.24 at the same `-R 16`)
    but saves only 3–6% on wrong keys (`eval/results-stop-gate-
    wrongkey.txt`), less than the trace's rank shares suggested. At the
    `-R 17` that saving buys: −0.26 / +1.41 / +1.22.
  - **Gating the cap on score did not do what the trace predicted.** The
    trace said a gate at the 90% point of wrong-key scores would leave ~95%
    of the true key's winning climbs uncapped. But the gate also skipped
    `try_repair` below it, which the trace did not model, and the same-`R`
    loss came out **worse** than the plain cap's — z −5.54 / −8.02 / −5.51
    against −4.70 / −4.54 / −4.56. The repair is what rescues a true-key
    climb sitting low at convergence. It is cheaper on wrong keys (0.67–0.77
    against the cap's 0.80–0.84), and at the restart count that buys —
    `-R` 21 / 23 / 24 — it reads **+1.19 / +2.84 / +4.28**, against the
    plain cap's +0.30 / +2.61 / +3.40 on another seed. Not a paired
    comparison, so not shown better than the plain cap.
  - **Gating the cap ALONE, keeping the repair, is the first stop rule that
    beats the plain cap head to head** (`ENIGMA_GATE_KEEP_REPAIR=1`;
    `eval/results-gatecap.txt`, seed 101, 3000 paired trials per length).
    It costs 0.77–0.86 of a restart on wrong keys against the plain cap's
    0.75–0.83 (`eval/results-gatecap-wrongkey.txt`), so both get the same
    sweep-matched `-R` 19 / 19 / 21, and on the same trials:

    | L | gate vs baseline | plain cap vs baseline | gate vs plain cap |
    |---:|---:|---:|---:|
    | 80 | +21, z = +1.89 | −1, z = −0.08 | 41 / 19, **z = +2.84** |
    | 107 | +34, z = +2.98 | −7, z = −0.50 | 62 / 21, **z = +4.50** |
    | 167 | +42, z = +4.64 | +16, z = +1.50 | 38 / 12, **z = +3.68** |

    Breaks of 3000; ~+0.7 / +1.1 / +1.4pp over the baseline. The gate
    keeps the full convergence check for the climbs that could win and
    halves the cap's loss per restart (z −2.7 to −4.1 at the same `-R 16`
    against −4.7 to −5.6), at nearly the same wrong-key saving.
  - **The plain cap read weaker here than in (c)** — −0.08 / −0.50 / +1.50
    against +0.30 / +2.61 / +3.40 — because its wrong-key cost measured
    0.825 / 0.834 this time and so bought `-R 19` rather than 20 at the two
    short lengths. Its result is sensitive to a restart or two of matching;
    the gate's lead over it is not, since it holds at the same `-R` too.
  - **What a build would still need: a rule for the gate.** The values
    here (−9.774 / −9.982 / −9.999 per letter) were read off a trace on
    other messages for `-f -l wehrmacht` with the shipped λ; they depend on
    the model, the language and the length. Setting it from the run itself
    — e.g. the 90% point of the first restart pass's scores at the cap,
    after the pass barrier so it stays `-T`-independent — is the obvious
    shape and is untested.
  - **BUILT as `--gated-cap N`, with the gate calibrated per run** — but
    not from the first restart pass, which fails exactly where the plugboard
    tier lives: with the rotor key given the pass holds only true-key climbs,
    and a gate at their 90th percentile would cap most of them. Instead 256
    plain climbs on WRONG keys are sampled before the sweep, from the
    resolved wheel orders at uniform rings and starts (the precomputed table
    serves every offset, so this costs no extra table), each capped
    unconditionally, and the 90th percentile of the score where the cap first
    ends a sweep becomes the gate. On the corpus it lands ~0.03 below the
    trace's gates — medians −9.80 / −10.01 / −10.03 over six messages per
    length — on the conservative side.
  - **The calibrated gate is confirmed** (`eval/results-gated-cap-confirm.
    txt`, seed 127, 3000 paired trials per length, plain build). On wrong
    keys a restart costs 0.826 / 0.849 / 0.774 of a plain one; at the `-R`
    19 / 19 / 21 that buys, the option breaks 856 / 1685 / 2737 against no
    cap's 825 / 1642 / 2713 — **z = +2.80 / +3.25 / +2.75**, every length
    past 2.7 on a seed that played no part in choosing anything. At the same
    `-R 16` it reads −1.07 / −3.88 / −2.65, against the ungated cap's
    −4.5 to −5.6 across the earlier seeds.
  - **Tuned: 200 and the 90th percentile stay**
    (`eval/results-gated-cap-tune.txt`; wrong-key costs seed 137, 3000
    paired trials per length seed 139, every setting at its cost-matched
    `-R`). Against the shipped setting on the same trials, pooled over
    L = 80 / 107 / 167: cap 150 ties it (93 against 77 discordants,
    z = +1.23), cap 250 and 300 lose (z = −4.40, −7.74) — a larger cap
    costs 0.87–0.98 of a restart and buys too few extra restarts. The
    gate percentile does not resolve: 80% and 95% read z = −4.97 and
    −3.87, but their wrong-key costs (0.83–0.87 and 0.79–0.84) sit inside
    the ±0.03 timing scatter of the 90% setting's, so each landed a
    restart or two short at some lengths and the pooled loss is mostly
    that. Where the restart counts happen to match (L = 80, all at
    `-R 19`) they read +2.18 and −1.67. The shipped setting also beat no
    cap on this third seed at every length: +34 / +77 / +53 breaks of
    3000, z = +3.08 / +5.76 / +5.38.

**25. Link-time and profile-guided optimisation — MEASURED DOWN for the
climb; PGO speeds the g++ rotor scan by ~10% and nothing else.** Since the
split into modules under `src/`, the climb calls `score_iter()` across a
file boundary, and the Makefile builds with plain `-O3` — no LTO, no PGO —
so both were untried. Four builds per compiler (plain, `-flto`, PGO, both)
were timed against a byte-identical copy of the plain build as the noise
control, on the `tests/bench.sh` quick tiers plus the recommended recipe
(`-c -S k4f10 -K --polish -f`, `-R 2`). The PGO training run uses German
prose and different keys, so the profile is not fitted to the benchmark
inputs. All variants print byte-identical output. Tooling:
`eval/lto_pgo_build.sh` and `eval/lto_pgo_ab.py`; numbers in
`eval/results-lto-pgo.txt`. Min of 30 interleaved reps on an x86-64 Xeon,
two independent runs per compiler; each cell is run 1 / run 2, in % against
the plain build of the same compiler:

| tier | g++ LTO | g++ PGO | g++ both |
|---|---:|---:|---:|
| control | max ±2.4 / ±2.1 | | |
| search | −0.7 / −0.6 | **−11.1 / −10.4** | **−11.5 / −9.7** |
| icscan | −1.3 / −1.8 | **−12.9 / −10.2** | **−10.6 / −13.4** |
| hillclimb | +2.3 / +0.7 | +1.2 / −1.6 | +1.0 / −0.1 |
| fused | −0.9 / −0.6 | +3.6 / −0.5 | −1.9 / −2.4 |
| crib | −1.9 / −0.1 | −3.7 / −1.0 | −2.2 / −0.5 |
| recipe | +2.6 / +1.6 | −0.0 / −3.4 | +1.2 / +1.6 |

| tier | clang LTO | clang PGO | clang both |
|---|---:|---:|---:|
| control | max ±1.4 / ±1.3 | | |
| search | −3.7 / −0.0 | −3.0 / +0.9 | −1.6 / +0.4 |
| icscan | −1.9 / −3.0 | −0.9 / −0.3 | −1.7 / −2.6 |
| hillclimb | −3.5 / +0.5 | −5.1 / +1.1 | −1.9 / +3.8 |
| fused | −0.3 / −0.7 | −2.0 / −1.3 | −2.4 / −3.0 |
| crib | −1.4 / +2.5 | −1.4 / +1.3 | −2.2 / −7.0 |
| recipe | −0.6 / −2.7 | +0.2 / −4.2 | −3.2 / −5.5 |

- **LTO does nothing on either compiler.** The cross-module call is once
  per probe, not per character, and a probe is a whole-message decode, so
  there is no call overhead worth inlining away.
- **The climb does not move under g++, and on clang nothing replicates
  but one borderline cell.** `hillclimb`, `fused` and the recipe stay
  inside the control under every g++ flag. Clang's cells mostly flip sign
  between runs; the exception is LTO+PGO on the recipe, −3.2 / −5.5, about
  the size of the climb tier's known ±4.5% noise floor (`CLAUDE.md`,
  "Build & run"), so unresolved rather than a finding. The climb is where
  every recommended command line spends its time, and it is
  gather-latency-bound (`CLAUDE.md`, "Performance notes"), which neither
  code layout nor inlining changes.
- **g++ PGO buys ~10% on the plain rotor scan (`search`, `icscan`) and
  replicates.** But clang's plain build already runs those tiers 8–12%
  faster than g++'s (`search` 0.426–0.439 s against 0.474–0.485 s; separate
  runs, not interleaved), and clang PGO adds nothing, so the gain is g++
  catching up to clang's default code, not a new speed. It helps only runs
  without `-c`.
- **Not shipped.** A PGO build needs a training run inside `make`, a
  workload to keep current, and a profile that goes stale as the code
  changes — for a gain confined to scan-only runs under one compiler. If
  the g++ scan gap matters, the cheaper route is to find which loop g++
  lays out worse and fix it in the source.
- **Measure with many reps here.** On this shared box one binary's single
  runs spread 0.52–1.32 s; at 9 reps the control read +15% on `search`,
  and only at 30 did it settle to ±2.4%.

**26. Cutting hopeless restarts between `k4` and `f10` — BUILT as `--stage-cut
P` and CONFIRMED end to end; recommended at 30 beside `--gated-cap 200` for
telegraphic rotor-key sweeps.** After a restart's cheap `k4` stage, skip its
`f10` stage when the stage-0 score falls below a gate set from WRONG keys on the
same ciphertext — `--gated-cap`'s calibration applied at the stage boundary.
This differs from 2b's successive halving, which ranked one trial's restarts
against each other and found ~5%: a sweep's restarts are nearly all on wrong
keys, and a gate at their 30th percentile drops only 3–5% of the restarts that
reach the truth. Zero-code screen (`eval/stage_cut_screen.py`,
`eval/results-stage-cut.txt`, seed 149): 600 trials per length, 100 restarts
each, rotor key given, 10-pair board hidden. On wrong keys `k4` is 26–37% of a
restart (`eval/results-stage-cut-cost.txt`), so cutting 30% of them buys ~20
restarts for the price of 16. At a budget of 16, breaks with the cut at the 30th
percentile, against `-S k4f10 -K --gated-cap 200`:

| L | base | cut | z |
|---:|---:|---:|---:|
| 80 | 161 | 175 | +2.75 |
| 107 | 320 | 328 | +1.46 |
| 167 | 525 | 537 | +3.00 |

Pooled +53 / −19, z ≈ +4.0; about the same against the plain climb. Gates
from the 20th to the 50th percentile all read positive, and from the 80th
up they lose (too many good restarts cut). At a budget of 32 the gain
shrinks, and L = 107 reads 0.0. The percentile was chosen on the same
trials that score it, so it was then **replicated with everything fixed in
advance** (`eval/results-stage-cut-rep.txt`, seed 151, same design, the
screen's cost shares): +15 / −5, +21 / −10, +14 / −3 at L = 80 / 107 /
167, pooled **+50 / −18, z = +3.88**, against the screen's +53 / −19. All
twelve cells are positive (both baselines, budgets 16 and 32). Still a
simulation — "break" is a converged restart at ≥ 50% before `--polish`,
the cost share is a separate noisy timing, and the gate comes from one
wrong wheel order rather than the sweep's — so the next step is to build
it, calibrate the gate per run as `--gated-cap` does, and A/B end to end
at matched wall time.

**Built and confirmed.** `--stage-cut P` calibrates its gate per run from
512 wrong-key first stages and never cuts a key's first restart, so a run
always keeps a candidate. On wrong keys a restart costs 0.84 / 0.73 / 0.83
of a `--gated-cap 200` one at L = 80 / 107 / 167
(`eval/results-stage-cut-wrongkey.txt`; L = 107 timed twice, 0.716 and
0.743). End to end, seed 163, 3000 paired trials per length, rotor key
given, the real binary with `--polish`, against `--gated-cap 200 -R 16`
at the matched `-R` (`eval/results-stage-cut-ab.txt`):

| L | `--gated-cap` | with the cut | `-R` | +/− | z |
|---:|---:|---:|---:|---:|---:|
| 80 | 792 | 820 | 19 | +63 / −35 | +2.83 |
| 107 | 1521 | 1605 | 21 | +130 / −46 | +6.33 |
| 167 | 2710 | 2725 | 19 | +38 / −23 | +1.92 |

Pooled **+231 / −104, z = +6.94**: +0.9 / +2.8 / +0.5pp of break50.
L = 107 was first run at `-R 22` off the lower timing (1622, z = +7.35)
and re-run at the conservative 21; the baseline arms reproduced exactly.
**One end-to-end seed**, with the two simulation seeds behind it; the
percentile 30 comes from the screen and was not tuned end to end. Not for a
known-key plugboard run, where the saving it buys is mostly absent (the
same reason as `--gated-cap`); unmeasured on `-l hgnord` and on prose.

## Maintainability and packaging

All 🟢, none urgent. → `archived/IMPROVEMENTS.md` §2.

**15. `-Wconversion` (~52 warnings) deliberately deferred.** 43 are `int →
unsigned char` narrowings in the hottest loops; that many casts clutter the hot
path for a low-value nit on deliberately C-style code. A future ratchet, not a
bug.

**16. No `install` target**, and the n-gram files are not declared as build/run
dependencies. Fine for development; add if the tool is packaged.

**17. Single-file distribution.** Embedding the tables was declined once, but
the shipped uint8 tables are ~4× smaller than the float tables that analysis
assumed, so a blob is much cheaper now. Keep `-d` / `$ENIGMA_DATA` as the
override.

**18. The `Scoring:` line can exceed 79 columns** when the `-d` path is long.
Path length is unbounded and cannot be shortened without hiding it; every other
status line is guaranteed to fit.

---

## Before changing search or scoring code

Read `archived/IMPROVEMENTS.md` §4 — **"Measured down — do not re-attempt"** —
and §5, the pitfalls. Between them they record what has already been built and
lost, and the traps that produced confident wrong answers here: benchmark deltas
that were really startup costs, byte-counting width checks, regression tests
that passed against the buggy binary, harnesses whose corpus moved underneath
them, and equality checks that compared everything except the thing that
changed.
