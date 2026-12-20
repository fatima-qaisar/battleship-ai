"""Run repeatable experiments comparing the Battleship AI strategies.

Examples (run from the project root):
    python -m evaluation.benchmark
    python -m evaluation.benchmark --only shooting --games 30
    python -m evaluation.benchmark --games 100 --history 10 --save

The benchmark uses synthetic player profiles. Results describe performance
against those profiles, not guaranteed performance against real people.
"""

import argparse
import csv
from datetime import datetime, timezone
from pathlib import Path

from evaluation.metrics import paired_difference, summarize, win_rate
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
        profile: generate_history(profile, n_matches, seed=seed + i * 7919)
        for i, profile in enumerate(PROFILES)
    }


def _format_stats(values):
    stats = summarize(values)
    if stats["n"] < 2:
        return f"{stats['mean']:.1f} (n=1; CI unavailable)"
    return (
        f"{stats['mean']:.1f} +/- {stats['ci95']:.1f}"
        f" (median {stats['median']:.1f}, SD {stats['sd']:.1f})"
    )


def _table(title, header, rows, note=None):
    """Print an aligned table and retain the same data for export."""
    widths = [len(str(value)) for value in header]
    for row in rows:
        for index, value in enumerate(row):
            widths[index] = max(widths[index], len(str(value)))

    def render(row):
        return " | ".join(str(value).ljust(widths[i]) for i, value in enumerate(row))

    print(f"\n{title}")
    print("-" * min(sum(widths) + 3 * (len(widths) - 1), 110))
    print(render(header))
    print("-+-".join("-" * width for width in widths))
    for row in rows:
        print(render(row))
    if note:
        print(f"Note: {note}")
    return {"title": title, "header": header, "rows": rows, "note": note or ""}


def run_shooting(games, hist_matches, seed):
    histories = _histories(hist_matches, seed)
    rows, raw = [], {}
    for profile in PROFILES:
        raw[profile] = {
            strategy: [
                shots_to_sink(strategy, profile, histories[profile], seed + 100_000 + game)
                for game in range(games)
            ]
            for strategy in STRATEGY_NAMES
        }
        rows.append([profile] + [_format_stats(raw[profile][strategy]) for strategy in STRATEGY_NAMES])

    result = _table(
        f"SHOOTING | Shots required to sink the player's fleet (n={games}; lower is better)",
        ["Player profile"] + list(STRATEGY_NAMES), rows,
        note=f"Each strategy is evaluated against the same profile definition; model history size={hist_matches}.",
    )

    diff_rows = []
    for profile in PROFILES:
        # Positive means adaptive used fewer shots than probability.
        saved, ci = paired_difference(raw[profile]["probability"], raw[profile]["adaptive"])
        diff_rows.append([
            profile, f"{saved:+.2f}",
            f"+/- {ci:.2f}" if games > 1 else "unavailable (n=1)",
            ("CI excludes zero" if abs(saved) > ci else "CI includes zero") if games > 1 else "descriptive only",
        ])
    comparison = _table(
        "PAIRED COMPARISON | Shots saved by adaptive vs probability",
        ["Player profile", "Mean shots saved", "95% CI half-width", "Interpretation"],
        diff_rows,
        note="Positive values favour adaptive. The interval is a normal-approximation 95% CI for paired differences.",
    )
    return [result, comparison]


def run_placement(games, hist_matches, seed):
    histories = _histories(hist_matches, seed)
    rows = []
    for profile in PROFILES:
        history = histories[profile]
        random_results = [
            shots_needed_by_player(profile, history, False, seed + 200_000 + game)
            for game in range(games)
        ]
        adaptive_results = [
            shots_needed_by_player(profile, history, True, seed + 200_000 + game)
            for game in range(games)
        ]
        difference, ci = paired_difference(adaptive_results, random_results)
        rows.append([
            profile, _format_stats(random_results), _format_stats(adaptive_results),
            f"{difference:+.2f} +/- {ci:.2f}",
        ])
    return [_table(
        f"PLACEMENT | Player shots needed to sink the AI fleet (n={games}; higher is better)",
        ["Player profile", "Random placement", "Adaptive placement", "Adaptive - random (95% CI)"],
        rows,
        note="Positive differences mean the player's task took more shots against adaptive placement.",
    )]


def run_learning(games, seed, sizes=(0, 1, 3, 5, 10, 20)):
    rows = []
    for profile in PROFILES:
        row = [profile]
        for size in sizes:
            history = generate_history(profile, size, seed=seed + 31 * size) if size else []
            shots = [
                shots_to_sink("adaptive", profile, history, seed + 300_000 + game)
                for game in range(games)
            ]
            row.append(_format_stats(shots))
        rows.append(row)
    return [_table(
        f"LEARNING | Adaptive shots required by training-history size (n={games}; lower is better)",
        ["Player profile"] + [f"{size} matches" for size in sizes], rows,
        note="Each column uses a separately generated synthetic history; this is a controlled simulation, not live-user learning.",
    )]


def run_matches(games, hist_matches, seed):
    histories = _histories(hist_matches, seed)
    rows = []
    for profile in PROFILES:
        row = [profile]
        for strategy in STRATEGY_NAMES:
            wins = sum(
                play_full_match(strategy, profile, histories[profile], seed + 400_000 + game)[0] == "AI"
                for game in range(games)
            )
            rate, half_width = win_rate(wins, games)
            interval = f" +/- {half_width:.1%}" if games > 1 else " (CI unavailable)"
            row.append(f"{rate:.1%}{interval} ({wins}/{games})")
        rows.append(row)
    return [_table(
        f"FULL MATCHES | AI win rate (n={games}; synthetic player moves first)",
        ["Player profile"] + list(STRATEGY_NAMES), rows,
        note="Win-rate intervals use a normal approximation; small samples can make this estimate imprecise.",
    )]


def save(results, path, games, history, seed):
    """Export every displayed table, including paired comparisons and run metadata."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file)
        writer.writerow(["Battleship AI benchmark"])
        writer.writerow(["Generated (UTC)", datetime.now(timezone.utc).isoformat(timespec="seconds")])
        writer.writerow(["Games per experiment", games])
        writer.writerow(["Training history matches", history])
        writer.writerow(["Random seed", seed])
        writer.writerow(["Scope", "Synthetic player profiles; results are not guarantees for real players"])
        writer.writerow([])
        for result in results:
            writer.writerow([result["title"]])
            writer.writerow(result["header"])
            writer.writerows(result["rows"])
            if result["note"]:
                writer.writerow(["Note", result["note"]])
            writer.writerow([])
    print(f"\nFull benchmark tables saved to: {path}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--games", type=int, default=200, help="games per experiment cell (default: 200)")
    parser.add_argument("--history", type=int, default=10, help="synthetic matches used to train the model (default: 10)")
    parser.add_argument("--seed", type=int, default=2026, help="random seed for repeatable runs")
    parser.add_argument("--only", choices=["shooting", "placement", "learning", "matches"])
    parser.add_argument("--save", action="store_true", help="save all displayed tables to evaluation/results/")
    parser.add_argument("--output", type=Path, help="custom CSV output path (also enables saving)")
    args = parser.parse_args()

    if args.games < 1:
        parser.error("--games must be at least 1")
    if args.history < 0:
        parser.error("--history cannot be negative")

    print("=" * 76)
    print("BATTLESHIP AI | EXPERIMENTAL BENCHMARK")
    print(f"Games per cell: {args.games} | Training history: {args.history} | Seed: {args.seed}")
    print("Profiles: " + ", ".join(PROFILES))
    print("=" * 76)

    jobs = {
        "shooting": lambda: run_shooting(args.games, args.history, args.seed),
        "placement": lambda: run_placement(args.games, args.history, args.seed),
        "learning": lambda: run_learning(args.games, args.seed),
        "matches": lambda: run_matches(args.games, args.history, args.seed),
    }
    selected = [name for name in jobs if args.only in (None, name)]
    results = []
    for name in selected:
        print(f"\nRunning experiment: {name} ...")
        results.extend(jobs[name]())

    if args.save or args.output:
        output = args.output or RESULTS_DIR / f"benchmark_{args.only or 'all'}.csv"
        save(results, output, args.games, args.history, args.seed)

    print("\nBenchmark complete.")


if __name__ == "__main__":
    main()
