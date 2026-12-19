"""
opponent_model.py
Analyzes the human player's saved match history to find habits.

It reads the records produced by player_history.py:
    player_attacks: [{"x": 2, "y": 4}, ...]          (shots at the AI's board)
    player_ships:   [{"name", "length", "coordinates": [[x, y], ...]}, ...]

Coordinate convention (same as the rest of the project):
    a cell is (x, y) = (column, row) and heatmaps are indexed heatmap[y][x],
    exactly like Board.grid[y][x].

Every value returned here is between 0.0 and 1.0.
With no usable history the maps are all 0.0 ("nothing learned yet"), which
adaptive_ai.py treats as "no preference", so a new player never breaks the AI.
"""

import config
from player_history import load_historical_data

# How many saved matches before we fully trust what we learned.
# With 1 match the habits are mostly noise, so the AI leans on them only a
# little; the influence grows linearly until this many matches are saved.
CONFIDENCE_MATCHES = 5

# What a player who hides ships completely at random would score on each
# placement metric. Exposed so callers can tell "bias" from "chance".
_N = config.GRID_SIZE
_CENTER_MARGIN = (_N * 3) // 10  # 3 on a 10x10 board -> central 4x4 block
RANDOM_EDGE_SHARE = (_N * _N - (_N - 2) ** 2) / (_N * _N)               # 0.36
RANDOM_CENTER_SHARE = ((_N - 2 * _CENTER_MARGIN) ** 2) / (_N * _N)       # 0.16
RANDOM_HORIZONTAL_SHARE = 0.5


# ---------------------------------------------------------------- helpers

def _empty_grid():
    return [[0.0] * config.GRID_SIZE for _ in range(config.GRID_SIZE)]


def _normalize_by_max(grid):
    """Scale so the most frequent cell becomes 1.0. All-zero grids stay 0."""
    peak = max(max(row) for row in grid)
    if peak <= 0:
        return grid
    return [[value / peak for value in row] for row in grid]


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _parse_cell(x, y):
    """Return (x, y) if both are ints inside the board, else None."""
    if _is_int(x) and _is_int(y) and 0 <= x < config.GRID_SIZE and 0 <= y < config.GRID_SIZE:
        return (x, y)
    return None


def _prepare_history(history, max_matches):
    """Load history from disk if not given, and keep only the last N matches."""
    if history is None:
        history = load_historical_data()
    history = [record for record in history if isinstance(record, dict)]
    if max_matches is not None and max_matches > 0:
        history = history[-max_matches:]
    return history


def _is_edge(x, y):
    last = config.GRID_SIZE - 1
    return x in (0, last) or y in (0, last)


def _is_center(x, y):
    low, high = _CENTER_MARGIN, config.GRID_SIZE - _CENTER_MARGIN
    return low <= x < high and low <= y < high


# ------------------------------------------------------------ public API

def get_player_attack_heatmap(history=None, max_matches=None):
    """
    Frequency map of the cells the player shoots at most often.

    Parameters:
        history:     list of match records. None -> load from player_history.json.
        max_matches: only use the most recent N matches (None = all). Useful
                     because players change habits over time.

    Returns:
        10x10 list, heatmap[y][x], scaled so the most-shot cell is 1.0 and a
        never-shot cell is 0.0. All zeros if there is no attack data.
    """
    counts = _empty_grid()
    for record in _prepare_history(history, max_matches):
        for attack in record.get("player_attacks", []):
            if not isinstance(attack, dict):
                continue
            cell = _parse_cell(attack.get("x"), attack.get("y"))
            if cell:
                counts[cell[1]][cell[0]] += 1
    return _normalize_by_max(counts)


def get_player_placement_bias(history=None, max_matches=None):
    """
    Infer where and how the player likes to hide ships, from the final ship
    positions saved after each match.

    Returns a dict:
        "heatmap":         10x10 map (heatmap[y][x]) of how often ship cells
                           appeared there, max-scaled to 0.0-1.0.
        "edge_bias":       share of ship cells on the outer ring (0.0-1.0).
        "center_bias":     share of ship cells in the central block (0.0-1.0).
        "horizontal_bias": share of multi-cell ships laid horizontally
                           (0.0 = always vertical, 1.0 = always horizontal).
        "baselines":       the values a fully random player would score, so
                           edge_bias 0.60 vs baseline 0.36 means a real edge habit.
        "ship_cells_analyzed": how many ship cells the numbers rest on.

    With no data the shares fall back to the random baselines and the
    heatmap is all zeros, i.e. "looks like a random player".
    """
    counts = _empty_grid()
    total = edge = center = 0
    horizontal = vertical = 0

    for record in _prepare_history(history, max_matches):
        for ship in record.get("player_ships", []):
            if not isinstance(ship, dict):
                continue
            cells = []
            for coordinate in ship.get("coordinates", []):
                if isinstance(coordinate, (list, tuple)) and len(coordinate) == 2:
                    cell = _parse_cell(coordinate[0], coordinate[1])
                    if cell:
                        cells.append(cell)

            for x, y in cells:
                counts[y][x] += 1
                total += 1
                edge += _is_edge(x, y)
                center += _is_center(x, y)

            # A 1-cell ship (our Destroyer) has no orientation; skip it.
            if len(cells) >= 2:
                if len({y for _, y in cells}) == 1:
                    horizontal += 1
                elif len({x for x, _ in cells}) == 1:
                    vertical += 1

    oriented = horizontal + vertical
    return {
        "heatmap": _normalize_by_max(counts),
        "edge_bias": edge / total if total else RANDOM_EDGE_SHARE,
        "center_bias": center / total if total else RANDOM_CENTER_SHARE,
        "horizontal_bias": horizontal / oriented if oriented else RANDOM_HORIZONTAL_SHARE,
        "baselines": {
            "edge_bias": RANDOM_EDGE_SHARE,
            "center_bias": RANDOM_CENTER_SHARE,
            "horizontal_bias": RANDOM_HORIZONTAL_SHARE,
        },
        "ship_cells_analyzed": total,
    }


def build_opponent_model(history=None, max_matches=None):
    """
    Bundle everything adaptive_ai.py needs into one dict (the "opponent_model"):
        "attack_heatmap":  from get_player_attack_heatmap()
        "placement_bias":  from get_player_placement_bias()
        "matches_analyzed": number of matches used
        "confidence":      0.0-1.0, how much to trust the above (grows with matches)

    Pass history=[] to get a neutral model (no preferences, confidence 0.0).
    """
    records = _prepare_history(history, max_matches)
    matches = len(records)
    return {
        "attack_heatmap": get_player_attack_heatmap(records),
        "placement_bias": get_player_placement_bias(records),
        "matches_analyzed": matches,
        "confidence": min(1.0, matches / CONFIDENCE_MATCHES),
    }


# Test 4: Opponent model learns from a small fake history.
# Status: run this file directly to check.
if __name__ == "__main__":
    fake_history = [
        {
            "player_attacks": [{"x": 0, "y": 0}, {"x": 0, "y": 0}, {"x": 1, "y": 0}, {"x": 5, "y": 5}],
            "player_ships": [
                {"name": "Carrier", "length": 5, "coordinates": [[0, 0], [1, 0], [2, 0], [3, 0], [4, 0]]},
                {"name": "Cruiser", "length": 3, "coordinates": [[9, 4], [9, 5], [9, 6]]},
                {"name": "Destroyer", "length": 1, "coordinates": [[5, 5]]},
            ],
        }
    ]

    attack_map = get_player_attack_heatmap(fake_history)
    assert attack_map[0][0] == 1.0, "most-shot cell must be 1.0"
    assert attack_map[0][1] == 0.5 and attack_map[5][5] == 0.5
    assert attack_map[9][9] == 0.0

    bias = get_player_placement_bias(fake_history)
    assert bias["horizontal_bias"] == 0.5          # 1 horizontal, 1 vertical, Destroyer ignored
    assert bias["edge_bias"] == 8 / 9              # only the centre Destroyer is off the edge
    assert bias["center_bias"] == 1 / 9
    assert bias["ship_cells_analyzed"] == 9

    neutral = build_opponent_model([])
    assert neutral["confidence"] == 0.0
    assert max(max(row) for row in neutral["attack_heatmap"]) == 0.0
    assert neutral["placement_bias"]["edge_bias"] == RANDOM_EDGE_SHARE

    model = build_opponent_model(fake_history)
    assert model["matches_analyzed"] == 1 and model["confidence"] == 1 / CONFIDENCE_MATCHES

    print("opponent_model tests passed.")
    print("Edge share:", round(bias["edge_bias"], 2), "(random player ~", RANDOM_EDGE_SHARE, ")")
