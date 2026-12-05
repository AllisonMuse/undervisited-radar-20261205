#!/usr/bin/env python3
"""Undervisited Radar — rank the next Roblox breakout.

Reads one snapshot of game records and writes a ranked shortlist of at
most 10 eligible game ids (under 25,000 total visits) — the games most
likely to reach 100,000 visits within the 30 days after the snapshot.

Usage:
    python3 main.py                  # reads /input/<id>.in, writes /output/<id>.out
    python3 main.py in.json out.json # one explicit pair (local testing)

Method, in brief: for each eligible game, fit the log-linear slope of its
14 daily counts and take its recent level (mean of the last 3 days), then
project 30 days forward with growth decaying over time; drop spike-shaped
games; answer empty on a dead week; let the pick count follow the number
of strong growers so a quiet week is not diluted by too many picks.
"""

import json
import math
import os
import sys

INPUT_DIR = "/input"
OUTPUT_DIR = "/output"

ELIGIBLE_VISITS = 25000
MAX_PICKS = 10
FORECAST_DAYS = 30

# Slope of daily log-visits, per day. Capped so a short burst cannot
# project a runaway; floored so a fading game cannot project a crash.
SLOPE_CAP = 0.15
SLOPE_FLOOR = -0.2

# Growth decays with this time constant (days): a riser keeps some of
# its slope for a while, then levels off.
DECAY_TAU = 10.0

# A spike is a biggest day over 2x the second biggest, or a last day
# already under 70% of the last week's peak.
SPIKE_RATIO = 2.0
FADE_RATIO = 0.7

# A week is dead when the whole platform is flat (drift under 1.07)
# and few games are growing strongly (under 25 strong growers).
DRIFT_DEAD = 1.07
STRONG_DEAD = 25

# A strong grower: slope at least 0.08 a day, no spike, still rising.
STRONG_SLOPE = 0.08

# On a week that is not viral or normal, take the games projecting at
# least this many final visits (at least 2 picks, at most 10).
PROJECT_FLOOR = 70000


def log_slope(daily):
    """OLS slope of log daily visits over the days with visits > 0."""
    xs = []
    ys = []
    for i, value in enumerate(daily):
        if value > 0:
            xs.append(float(i))
            ys.append(math.log(value))
    n = len(xs)
    if n < 2:
        return 0.0
    mean_x = sum(xs) / n
    mean_y = sum(ys) / n
    num = 0.0
    den = 0.0
    for x, y in zip(xs, ys):
        num += (x - mean_x) * (y - mean_y)
        den += (x - mean_x) * (x - mean_x)
    if den == 0.0:
        return 0.0
    slope = num / den
    if slope > SLOPE_CAP:
        return SLOPE_CAP
    if slope < SLOPE_FLOOR:
        return SLOPE_FLOOR
    return slope


def is_spike(daily):
    """True when the shape is a one-day spike or a rise already fading."""
    ordered = sorted(daily, reverse=True)
    biggest = ordered[0]
    second = ordered[1] if len(ordered) > 1 else 0
    if biggest <= 0:
        return True
    if second <= 0:
        return True
    if biggest > SPIKE_RATIO * second:
        return True
    recent_peak = max(daily[-7:])
    if recent_peak > 0 and daily[-1] < FADE_RATIO * recent_peak:
        return True
    return False


def projected_final(visits, daily, slope):
    """Visits after 30 days: recent level, growing with decaying slope."""
    window = daily[-3:]
    level = sum(window) / len(window)
    if level <= 0.0 or slope <= 0.0:
        return float(visits)
    total = float(visits)
    for day in range(1, FORECAST_DAYS + 1):
        grown = slope * DECAY_TAU * (1.0 - math.exp(-day / DECAY_TAU))
        total += level * math.exp(grown)
    return total


def platform_drift(games):
    """All games' daily visits, second half of the window over the first."""
    first = 0
    second = 0
    for game in games:
        daily = game["daily_visits"]
        half = len(daily) // 2
        first += sum(daily[:half])
        second += sum(daily[half:])
    if first <= 0:
        return 1.0
    return second / first


def rank_games(games):
    """Return (ranked, strong_count): ids by projected final visits."""
    scored = []
    strong = 0
    for game in games:
        visits = game["visits"]
        if visits >= ELIGIBLE_VISITS:
            continue
        daily = [int(v) for v in game["daily_visits"]]
        slope = log_slope(daily)
        spike = is_spike(daily)
        if not spike and slope >= STRONG_SLOPE:
            strong += 1
        if spike:
            continue
        final = projected_final(visits, daily, slope)
        scored.append((final, game["id"]))
    scored.sort(key=lambda item: (-item[0], item[1]))
    return scored, strong


def choose_picks(scored, strong, drift):
    """Pick count follows the week's shape; dead weeks get nothing."""
    if drift < DRIFT_DEAD and strong < STRONG_DEAD:
        return []
    if strong >= 40:
        return [gid for _, gid in scored[:MAX_PICKS]]
    if strong >= 25:
        return [gid for _, gid in scored[:6]]
    picks = [gid for final, gid in scored if final >= PROJECT_FLOOR]
    picks = picks[:MAX_PICKS]
    if len(picks) < 2:
        picks = [gid for _, gid in scored[:2]]
    return picks


def find_input():
    """The single snapshot file under /input, or None."""
    try:
        names = sorted(name for name in os.listdir(INPUT_DIR)
                       if name.endswith(".in"))
    except FileNotFoundError:
        return None
    if not names:
        return None
    return names[0]


def main(argv):
    if len(argv) >= 3:
        in_path = argv[1]
        out_path = argv[2]
    else:
        name = find_input()
        if name is None:
            return 1
        in_path = os.path.join(INPUT_DIR, name)
        out_path = os.path.join(OUTPUT_DIR, name[:-3] + ".out")

    with open(in_path, "r", encoding="utf-8") as handle:
        snapshot = json.load(handle)
    games = snapshot.get("games", [])

    scored, strong = rank_games(games)
    drift = platform_drift(games)
    picks = choose_picks(scored, strong, drift)

    out_dir = os.path.dirname(out_path)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as handle:
        json.dump({"ranked": picks}, handle)
        handle.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
