"""
Benchmark: does each AI strategy - and the opponent model - actually work?

Run from the project root:

    python -m evaluation.benchmark                 # everything
    python -m evaluation.benchmark --only shooting # one experiment
    python -m evaluation.benchmark --games 100     # faster, noisier

Experiments
    shooting   shots each strategy needs to sink a profile's fleet (lower = better)
    placement  shots the profile needs to sink the AI's fleet, random vs adaptive
               placement (higher = better)
    learning   adaptive shooting vs number of matches the model has seen
    matches    full games: win rate of each strategy vs each profile

Everything is seeded, so the same command prints the same numbers.
"""

import argparse
import csv
from pathlib import Path

from evaluation.metrics import fmt, paired_difference, summarize, win_rate
from evaluation.simulate_matches import (
    PROFILES,
    generate_history,
    play_full_match,
    shots_needed_by_player,
    shots_to_sink,
)
from ai.strategies import STRATEGY_NAMES

RESULTS_DIR = Path(__file__).resolve().parent / "results"


def _histories(n_matches, seed):
    return {
        p: generate_history(p, n_matches, seed=seed + i * 7919)
        for i, p in enumerate(PROFILES)
    }


def _table(title, header, rows):
    print(f"\n### {title}\n")
    print("| " + " | ".join(header) + " |")
    print("|" + "|".join("---" for _ in header) + "|")
    for row in rows:
        print("| " + " | ".join(str(c) for c in row) + " |")
    return {"title": title, "header": header, "rows": rows}


def run_shooting(games, hist_matches, seed):
    histories = _histories(hist_matches, seed)
    rows, raw = [], {}
    for profile in PROFILES:
        raw[profile] = {
            s: [shots_to_sink(s, profile, histories[profile], seed + 100_000 + g)
                for g in range(games)]
            for s in STRATEGY_NAMES
        }
        rows.append([profile] + [fmt(summarize(raw[profile][s])) for s in STRATEGY_NAMES])

    result = _table(
        f"Shots to sink the player's fleet (lower is better; {games} games, "
        f"model trained on {hist_matches} matches)",
        ["player profile"] + list(STRATEGY_NAMES), rows)

    diff_rows = []
    for profile in PROFILES:
        d, ci = paired_difference(raw[profile]["probability"], raw[profile]["adaptive"])
        diff_rows.append([profile, f"{d:+.1f} ± {ci:.1f}",
                          "yes" if abs(d) > ci else "no (within noise)"])
    _table("Shots saved by adaptive vs plain probability AI (paired, same fleets)",
           ["player profile", "shots saved ± 95% CI", "significant?"], diff_rows)
    return result


def run_placement(games, hist_matches, seed):
    histories = _histories(hist_matches, seed)
    rows = []
    for profile in PROFILES:
        h = histories[profile]
        rand = [shots_needed_by_player(profile, h, False, seed + 200_000 + g) for g in range(games)]
        adap = [shots_needed_by_player(profile, h, True, seed + 200_000 + g) for g in range(games)]
        d, ci = paired_difference(adap, rand)
        rows.append([profile, fmt(summarize(rand)), fmt(summarize(adap)), f"{d:+.1f} ± {ci:.1f}"])
    return _table(
        f"Shots the player needs to sink the AI's fleet (higher is better for the AI; {games} games)",
        ["player profile", "random placement", "adaptive placement", "difference ± 95% CI"], rows)


def run_learning(games, seed, sizes=(0, 1, 3, 5, 10, 20)):
    rows = []
    for profile in PROFILES:
        row = [profile]
        for size in sizes:
            h = generate_history(profile, size, seed=seed + 31 * size) if size else []
            shots = [shots_to_sink("adaptive", profile, h, seed + 300_000 + g) for g in range(games)]
            row.append(fmt(summarize(shots)))
        rows.append(row)
    return _table(
        f"Adaptive AI: shots to sink vs matches seen by the model (lower is better; {games} games)",
        ["player profile"] + [f"{s} matches" for s in sizes], rows)


def run_matches(games, hist_matches, seed):
    histories = _histories(hist_matches, seed)
    rows = []
    for profile in PROFILES:
        row = [profile]
        for s in STRATEGY_NAMES:
            wins = sum(
                play_full_match(s, profile, histories[profile], seed + 400_000 + g)[0] == "AI"
                for g in range(games))
            p, half = win_rate(wins, games)
            row.append(f"{p:.0%} ± {half:.0%}")
        rows.append(row)
    return _table(
        f"AI win rate in full games (human moves first; {games} games)",
        ["player profile"] + list(STRATEGY_NAMES), rows)


def save(results, path):
    RESULTS_DIR.mkdir(exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        for r in results:
            w.writerow([r["title"]])
            w.writerow(r["header"])
            w.writerows(r["rows"])
            w.writerow([])
    print(f"\nSaved tables to {path}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--games", type=int, default=200, help="games per cell (default 200)")
    ap.add_argument("--history", type=int, default=10, help="matches the adaptive model has seen")
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--only", choices=["shooting", "placement", "learning", "matches"])
    ap.add_argument("--save", action="store_true", help="write tables to evaluation/results/")
    a = ap.parse_args()

    jobs = {
        "shooting": lambda: run_shooting(a.games, a.history, a.seed),
        "placement": lambda: run_placement(a.games, a.history, a.seed),
        "learning": lambda: run_learning(a.games, a.seed),
        "matches": lambda: run_matches(a.games, a.history, a.seed),
    }
    results = [job() for name, job in jobs.items() if a.only in (None, name)]
    if a.save:
        save(results, RESULTS_DIR / ("benchmark_%s.csv" % (a.only or "all")))


if __name__ == "__main__":
    main()
