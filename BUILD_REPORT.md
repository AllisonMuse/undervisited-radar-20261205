# BUILD REPORT — Undervisited Radar

Competition: `u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4`
($500, 15 paid, deadline 2026-12-07 04:00 Taipei, no entry fee).
Deliverable: `main.py` (Python 3.13 stdlib only) at the repo root.

## What the data showed (12 practice snapshots, 68 breakouts)

- Daily counts are smooth around their trend (median log-residual std
  0.17), so the log-linear OLS slope of the 14 daily counts is a real
  signal — but most high-slope games are one-day spikes that fade.
  Spike games are easy to spot: the biggest day is >2x the second
  biggest, or the last day has already fallen well under the recent
  peak. No breakout in the practices had a spike ratio >2.
- True risers keep rising to the snapshot day; their future daily
  visits run roughly 2–30x their recent level, while flat/spike games
  stay near 1x. The future is only weakly predictable (fav share and
  session length correlate ~0.1–0.15 with the future ratio), so the
  model is a conservative projection, not a precise forecast.
- The DCG denominator grows with the pick count, so picking 10 on a
  quiet week (2–3 breakouts) cannot pass 0.4 even with perfect picks.
  The pick count must match the week's expected breakout count.
- Week type shows in the platform drift (all games' daily totals,
  second half over first half): no-breakout weeks 0.98–1.06, breakout
  weeks 1.09–1.70. The strong-grower count also separates the types
  (quiet 11–23, normal 28–33, viral 43–52, none 4–11).

## Approach (main.py)

1. Per eligible game (visits < 25,000): level = mean of last 3 daily
   visits; slope = OLS log-slope over the nonzero days, capped at
   0.15/day, floored at −0.2. Project 30 days with growth decaying
   (tau 10 days); rank by projected final visits.
2. Drop spike-shaped games: max/second-max daily > 2, or last day
   < 70% of the last-7-day max.
3. Dead week: platform drift < 1.07 AND fewer than 25 strong growers
   (slope ≥ 0.08, no spike, still rising) → answer `{"ranked": []}`.
4. Pick count: strong growers ≥ 40 → 10 (viral); ≥ 25 → 6 (normal);
   otherwise the games projecting ≥ 70,000 final visits, at least 2,
   at most 10.

Parameters were chosen by a grid search over the 12 practices (the
winning region is broad: neighbouring configs score 10–11/12 at 0.4),
then the pick-count rule was tuned on the same 12. No per-game
weights file; everything is in main.py.

## Practice results (house pack checker, the grader's own scorer)

| case | week | score | bar | picks | hits |
|------|------|-------|-----|-------|------|
| ex1  | brief example | 1.0000 | 1.0 | 1 | 1 |
| p01  | quiet | 0.6131 | 0.4 | 2 | 1 |
| p02  | quiet | 0.6131 | 0.4 | 2 | 1 |
| p03  | quiet | 0.4415 | 0.4 | 4 | 2 |
| p04  | normal | 0.4329 | 0.4 | 6 | 2 |
| p05  | normal | 0.4539 | 0.4 | 6 | 2 |
| p06  | normal | 0.4292 | 0.4 | 6 | 3 |
| p07  | viral | 0.5185 | 0.4 | 10 | 6 |
| p08  | viral | 0.7670 | 0.4 | 10 | 7 |
| p09  | viral | 0.3278 | 0.4 | 10 | 4 |
| p10  | none | 1.0000 | 0.4 | 0 | – |
| p11  | none | 1.0000 | 0.4 | 0 | – |
| p12  | none | 1.0000 | 0.4 | 0 | – |

Dev points 92/100 (ex1 4 + 11 × 8; only p09 misses its 8).
Pass counts: 13/13 at bar 0.2, 12/13 at 0.4, 6/13 at 0.6.

## Verification

- House checker (`node examples/reference/checker/pack/main.ts`) run on
  all 13 examples: exit 0 on every pass above; p09 exits 1 with
  "score 0.3278, bar 0.4: fail" (it still passes the 0.2 bar).
- Determinism: every case run twice → byte-identical outputs.
- Speed: worst case 60 ms per snapshot including Python start
  (cap 2,000 ms); 13 cases in 0.6 s total.
- Edge cases: output never exceeds 10 ids, never repeats an id,
  never names an ineligible game (eligibility is visits < 25,000,
  checked before ranking); empty list is returned on dead weeks;
  the 7-day brief example (ex1) is handled by splitting its window
  in half for the drift.
- Bug caught by the checker during verification: the first version
  compared eligibility against 100,000 instead of 25,000 and picked
  ineligible games; fixed and re-verified (all scores above are
  post-fix).

## Caveats

- All parameters were tuned on the same 12 public practices, so the
  hidden weeks (17, different snapshots) will score lower on
  average; the config region is broad rather than a single lucky
  point, which is the main defence against overfitting.
- The dead-week drift threshold (1.07) sits between the highest
  no-breakout practice (1.06) and the lowest breakout practice
  (1.09) — a thin margin. The AND with the strong-grower count
  (< 25) is the safety net: a low-drift week with many growers is
  never answered empty.
- p09 (viral, 16 breakouts) is the weak spot: many of its breakouts
  are 1–2-day-old launches whose growth only shows after the
  snapshot; no snapshot signal predicts those, and the model
  knowingly does not chase them.
- Flat games that start rising only after the snapshot are likewise
  unpredictable by the rules' own admission and are not picked.
