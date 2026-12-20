"""Human-readable report of the adaptive AI's learned player model.

Run from the project root:
    python -m ai.adaptive.report
"""

import argparse
from pathlib import Path

import config
from .opponent_model import build_opponent_model
from .player_history import load_historical_data

SHADES = " .:-=+*#%@"


def _ascii_heatmap(heat):
    """Render a normalized grid with coordinates and a compact legend."""
    size = config.GRID_SIZE
    lines = ["       " + "  ".join(chr(ord("A") + x) for x in range(size))]
    for y, row in enumerate(heat):
        cells = "  ".join(
            SHADES[min(int(value * (len(SHADES) - 1) + 0.5), len(SHADES) - 1)]
            for value in row
        )
        lines.append(f"  {y + 1:>2}   {cells}")
    lines.append("       " + "  ".join("-" for _ in range(size)))
    lines.append("       low " + " " * max(1, size - 7) + "high")
    return "\n".join(lines)


def _confidence_label(matches, confidence):
    """Describe the project's match-count heuristic without overstating it."""
    if matches == 0:
        return "No evidence yet"
    if matches < 3:
        return "Early signal"
    if matches < 5:
        return "Developing pattern"
    return "Match-count threshold reached"


def _percentage_comparison(label, observed, baseline):
    difference = (observed - baseline) * 100
    direction = "above" if difference > 0 else "below" if difference < 0 else "equal to"
    return (
        f"{label:<25} {observed:>6.1%}   baseline {baseline:>6.1%}   "
        f"({abs(difference):.1f} percentage points {direction})"
    )


def describe(model):
    """Build a readable report from a model returned by build_opponent_model."""
    bias = model["placement_bias"]
    baseline = bias["baselines"]
    matches = model["matches_analyzed"]
    confidence = model["confidence"]

    lines = [
        "=" * 68,
        "                 ADAPTIVE AI | PLAYER LEARNING REPORT",
        "=" * 68,
        f"Matches analysed : {matches}",
        f"Model confidence : {confidence:.0%}  ({_confidence_label(matches, confidence)})",
        "Confidence note  : match-count progress indicator, not prediction accuracy.",
        "",
        "1. SHIP PLACEMENT PATTERN",
        "   Cells show relative frequency across observed matches.",
        _ascii_heatmap(bias["heatmap"]),
        "",
        "2. PLAYER ATTACK PATTERN",
        "   Cells show relative frequency of the player's recorded shots.",
        _ascii_heatmap(model["attack_heatmap"]),
        "",
        "3. PLACEMENT HABITS VS RANDOM BASELINE",
        _percentage_comparison("Ship cells on border", bias["edge_bias"], baseline["edge_bias"]),
        _percentage_comparison("Ship cells in centre", bias["center_bias"], baseline["center_bias"]),
        _percentage_comparison("Horizontal orientation", bias["horizontal_bias"], baseline["horizontal_bias"]),
        f"Ship cells analysed       : {bias['ship_cells_analyzed']}",
        "",
        "4. HOW TO READ THIS REPORT",
        "- Darker heatmap cells indicate locations observed more frequently.",
        "- Heatmaps are normalized independently; compare patterns, not darkness between maps.",
        "- Baselines are theoretical random-placement proportions, not results from a control group.",
        "- A small match history can produce unstable patterns. Treat these as observations, not proof.",
        "=" * 68,
    ]

    if matches == 0:
        lines[4:4] = ["Status           : No completed matches are available."]
    if bias["ship_cells_analyzed"] == 0:
        lines.insert(-1, "Note: no valid ship coordinates were found in the saved history.")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--history", type=str, default=None,
        help="optional path to a player_history.json file",
    )
    parser.add_argument(
        "--output", type=Path, default=None,
        help="optional path to save the report as a UTF-8 text file",
    )
    args = parser.parse_args()

    history = load_historical_data(args.history) if args.history else load_historical_data()
    model = build_opponent_model(history=history)
    report = describe(model)
    print(report)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(report + "\n", encoding="utf-8")
        print(f"\nReport saved to: {args.output}")


if __name__ == "__main__":
    main()
