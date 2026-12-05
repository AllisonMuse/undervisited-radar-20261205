"""Undervisited Radar: rank the Roblox games under 25k visits most likely
to pass 100k visits within the next 30 days.

Method (fitted on the 12 public practice snapshots):
- Per game, take the log-linear (OLS) slope of its daily visits over the
  14-day window and its recent level (mean of the last 3 days).
- Project 30 days forward with exponentially decaying growth
  (slope capped at 0.15/day, decay tau 10 days) and rank by projected
  final visits.  Growth that is really a one-day spike is filtered out:
  a game is dropped when its biggest day is over 2x its second biggest,
  or when its last day has already fallen under 70% of its last-7-day
  peak (the spike has faded).
- Week type is read from the platform: drift = total daily visits in
  the second half of the window over the first half.  A week with
  drift under 1.07 and fewer than 25 strong growers is a dead week:
  answer with the empty list (the only way to pass a no-breakout week).
- How many to pick adapts to the week: count the strong growers
  (slope >= 0.08, no spike, still rising).  40+ means a viral week,
  pick 10; 25+ means a normal week, pick 6; otherwise pick the games
  whose projected final is at least 70,000 (at least 2, at most 10).

File I/O: reads every /input/*.in snapshot and writes the matching
/output/*.out answer as {"ranked": [...]}.  With two arguments
(input output) it runs on one explicit pair instead (local testing).
Deterministic: no randomness, ties broken by game id.
Pure Python 3.13 standard library; runs in milliseconds per snapshot.
"""

import glob
import json
import math
import os
import sys

CAP = 0.15          # fastest daily log-growth trusted
TAU = 10.0          # growth decays with this time constant (days)
EMPTY_DRIFT = 1.07  # platform drift below this + few growers = dead week
STRONG_N = 25       # strong-grower count that marks a live week
PROJ_MIN = 70000    # projected final visits that earns a pick
ELIGIBLE = 25000    # a game may be picked only under this many visits
BREAKOUT = 100000   # visits a game must reach to break out


def ols_slope(d):
    """Log-linear slope of daily visits over the nonzero days."""
    xs, ys = [], []
    for i, v in enumerate(d):
        if v > 0:
            xs.append(i)
            ys.append(math.log(v))
    if len(xs) < 2:
        return 0.0
    mx = sum(xs) / len(xs)
    my = sum(ys) / len(ys)
    den = sum((x - mx) ** 2 for x in xs)
    if den == 0:
        return 0.0
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / den


def project(g):
    """Projected final visits, or None when the game is spike-shaped.

    Returns (projected_final, raw_slope).  The level is the mean of the
    last 3 days; growth is the OLS slope, capped, decaying with TAU.
    """
    d = g["daily_visits"]
    if not d:
        return None
    s = sorted(d, reverse=True)
    spike = s[0] / max(1, s[1]) if len(s) > 1 else 1.0
    peak = max(d[-7:])
    lastfrac = d[-1] / max(1, peak)
    if spike > 2.0 or lastfrac < 0.7:
        return None
    r = ols_slope(d)
    s_capped = min(max(r, -0.2), CAP)
    lvl = sum(d[-3:]) / 3.0
    tot = 0.0
    for t in range(1, 31):
        lvl *= math.exp(s_capped * math.exp(-t / TAU))
        tot += lvl
    return g["visits"] + tot, r


def solve(snap):
    games = snap["games"]
    elig = [g for g in games if g["visits"] < ELIGIBLE]
    # Platform drift: second half of the window over the first half,
    # summed over every game in the snapshot (big games included).
    n = max((len(g["daily_visits"]) for g in games), default=0)
    h = n // 2
    first = sum(sum(g["daily_visits"][:h]) for g in games)
    second = sum(sum(g["daily_visits"][h:]) for g in games)
    drift = second / max(1, first)
    scored = []
    nstrong = 0
    for g in elig:
        p = project(g)
        if p is None:
            continue
        proj, raw_slope = p
        scored.append((proj, g["id"]))
        if raw_slope >= 0.08:
            nstrong += 1
    scored.sort(key=lambda x: (-x[0], x[1]))
    if drift < EMPTY_DRIFT and nstrong < STRONG_N:
        return []
    if nstrong >= 40:
        k = 10
    elif nstrong >= STRONG_N:
        k = 6
    else:
        k = sum(1 for v, _ in scored if v >= PROJ_MIN)
        k = max(2, min(10, k))
    return [gid for _, gid in scored[:k]]


def main():
    if len(sys.argv) >= 3:
        pairs = [(sys.argv[1], sys.argv[2])]
    else:
        os.makedirs("/output", exist_ok=True)
        ins = sorted(glob.glob("/input/*.in"))
        pairs = [(p, "/output/" + os.path.basename(p)[:-3] + ".out")
                 for p in ins]
    for inp, outp in pairs:
        with open(inp, encoding="utf-8") as f:
            snap = json.load(f)
        ranked = solve(snap)
        d = os.path.dirname(outp)
        if d:
            os.makedirs(d, exist_ok=True)
        with open(outp, "w", encoding="utf-8") as f:
            f.write(json.dumps({"ranked": ranked}))


if __name__ == "__main__":
    main()
