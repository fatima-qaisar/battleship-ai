"""
Show what the adaptive AI has learned about the player.

    python -m ai.adaptive.report

Handy in the viva: it makes the opponent model visible instead of abstract.
"""

import config
from .opponent_model import build_opponent_model

SHADES = " .:-=+*#%@"


def _ascii_heatmap(heat):
    lines = ["    " + " ".join(chr(ord("A") + x) for x in range(config.GRID_SIZE))]
    for y, row in enumerate(heat):
        cells = " ".join(SHADES[min(int(v * (len(SHADES) - 1) + 0.5), len(SHADES) - 1)] for v in row)
        lines.append(f"{y + 1:>2}  {cells}")
    return "\n".join(lines)


def describe(model):
    bias = model["placement_bias"]
    base = bias["baselines"]
    out = [
        f"Matches analysed : {model['matches_analyzed']}",
        f"Confidence       : {model['confidence']:.0%}  (reaches 100% after 5 matches)",
        "",
        "Where you HIDE ships (what the AI shoots at):",
        _ascii_heatmap(bias["heatmap"]),
        "",
        "Where you SHOOT (what the AI hides its ships away from):",
        _ascii_heatmap(model["attack_heatmap"]),
        "",
        "Habits compared with a player who places ships at random:",
        f"  ship cells on the border : {bias['edge_bias']:.0%}   (random: {base['edge_bias']:.0%})",
        f"  ship cells in the centre : {bias['center_bias']:.0%}   (random: {base['center_bias']:.0%})",
        f"  horizontal ships         : {bias['horizontal_bias']:.0%}   (random: {base['horizontal_bias']:.0%})",
    ]
    return "\n".join(out)


if __name__ == "__main__":
    model = build_opponent_model()
    if model["matches_analyzed"] == 0:
        print("No saved matches yet - play a game first (data/history/player_history.json).")
    else:
        print(describe(model))
