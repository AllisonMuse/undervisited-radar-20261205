# Undervisited Radar — rank the next Roblox breakout

![make.fun](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4.svg)
![rank](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/AllisonMuse/undervisited-radar-20261205/rank.svg)
![reward](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/AllisonMuse/undervisited-radar-20261205/reward.svg)

Entry for [Undervisited Radar: Rank the Next Roblox Breakout](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4) ($500, Make.fun).

`main.py` (Python 3.13, standard library only) reads one snapshot of Roblox game records from `/input/<id>.in` and writes a ranked shortlist of at most 10 eligible game ids (under 25,000 visits) to `/output/<id>.out` as `{"ranked": [...]}`.

## How it ranks

1. **Projected final visits.** For each eligible game, take the log-linear (OLS) slope of its 14 daily visit counts and its recent level (mean of the last 3 days), then project 30 days forward with exponentially decaying growth (slope capped at 0.15/day, decay tau 10 days). Rank by projected final visits.
2. **Spike filter.** A game is dropped when its biggest day is over 2x its second biggest, or when its last day has already fallen under 70% of its last-7-day peak — a one-day spike that is already fading never breaks out.
3. **Dead-week detection.** Platform drift (all games' daily visits, second half of the window over the first half) under 1.07 together with fewer than 25 strong growers means nothing will break out: answer with the empty list, the only way to pass a no-breakout week.
4. **Adaptive pick count.** Count the strong growers (slope ≥ 0.08, no spike, still rising): 40+ is a viral week, pick 10; 25+ is a normal week, pick 6; otherwise pick the games whose projected final is at least 70,000 (at least 2, at most 10). Picking too many on a quiet week dilutes the DCG score below the bar, so the count matters as much as the ranking.

## Results on the 12 public practice snapshots

House checker scores (dev bar 0.4): ex1 1.000, p01 0.613, p02 0.613, p03 0.442, p04 0.433, p05 0.454, p06 0.429, p07 0.519, p08 0.778, p09 0.332 (fails 0.4, passes 0.2), p10–p12 1.000 (empty weeks, correctly answered empty). Pass counts: 13/13 at bar 0.2, 12/13 at 0.4, 6/12 practice snapshots at 0.6. Dev points 92/100.

Deterministic (byte-identical on re-run). Runs well inside the 2-second cap per snapshot.

## Run it

```
python3 main.py                  # reads /input/*.in, writes /output/*.out
python3 main.py in.json out.json # one explicit pair (local testing)
```
