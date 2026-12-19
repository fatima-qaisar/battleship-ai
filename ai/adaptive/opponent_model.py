
import config
from .player_history import load_historical_data


CONFIDENCE_MATCHES = 5

N = config.GRID_SIZE

CENTER_MARGIN = (N * 3) // 10

RANDOM_EDGE_SHARE = (
    N * N - (N - 2) ** 2
) / (N * N)

RANDOM_CENTER_SHARE = (
    (N - 2 * CENTER_MARGIN) ** 2
) / (N * N)

RANDOM_HORIZONTAL_SHARE = 0.5


# ---------------------------------------------------------
# Helper functions
# ---------------------------------------------------------

def _empty_grid():
    return [
        [0.0 for _ in range(N)]
        for _ in range(N)
    ]


def _normalize_by_max(grid):
    peak = max(max(row) for row in grid)

    if peak <= 0:
        return grid

    return [
        [value / peak for value in row]
        for row in grid
    ]


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _parse_cell(x, y):
    if (
        _is_int(x)
        and _is_int(y)
        and 0 <= x < N
        and 0 <= y < N
    ):
        return x, y

    return None


def _prepare_history(history, max_matches):
    if history is None:
        history = load_historical_data()

    history = [
        record
        for record in history
        if isinstance(record, dict)
    ]

    if max_matches is not None and max_matches > 0:
        history = history[-max_matches:]

    return history


def _is_edge(x, y):
    last = N - 1

    return (
        x in (0, last)
        or y in (0, last)
    )


def _is_center(x, y):
    low = CENTER_MARGIN
    high = N - CENTER_MARGIN

    return (
        low <= x < high
        and low <= y < high
    )


# ---------------------------------------------------------
# Attack heatmap
# ---------------------------------------------------------

def get_player_attack_heatmap(history=None, max_matches=None):
    """
    Calculates how frequently the player attacks each cell.

    Returns:
        A normalized 10x10 heatmap.
        heatmap[y][x] represents the frequency of attacks.
    """

    counts = _empty_grid()

    for record in _prepare_history(history, max_matches):
        for attack in record.get("player_attacks", []):

            if not isinstance(attack, dict):
                continue

            cell = _parse_cell(
                attack.get("x"),
                attack.get("y")
            )

            if cell is not None:
                x, y = cell
                counts[y][x] += 1

    return _normalize_by_max(counts)


# ---------------------------------------------------------
# Ship placement bias
# ---------------------------------------------------------

def get_player_placement_bias(history=None, max_matches=None):
    """
    Analyzes the player's ship-placement habits.

    Returns:
        heatmap
        edge_bias
        center_bias
        horizontal_bias
        baselines
        ship_cells_analyzed
    """

    counts = _empty_grid()

    total = 0
    edge = 0
    center = 0

    horizontal = 0
    vertical = 0

    for record in _prepare_history(history, max_matches):

        for ship in record.get("player_ships", []):

            if not isinstance(ship, dict):
                continue

            cells = []

            for coordinate in ship.get("coordinates", []):

                if (
                    isinstance(coordinate, (list, tuple))
                    and len(coordinate) == 2
                ):
                    cell = _parse_cell(
                        coordinate[0],
                        coordinate[1]
                    )

                    if cell is not None:
                        cells.append(cell)

            for x, y in cells:
                counts[y][x] += 1

                total += 1
                edge += int(_is_edge(x, y))
                center += int(_is_center(x, y))

            # Single-cell ships have no orientation.
            if len(cells) >= 2:

                if len({y for _, y in cells}) == 1:
                    horizontal += 1

                elif len({x for x, _ in cells}) == 1:
                    vertical += 1

    oriented = horizontal + vertical

    return {
        "heatmap": _normalize_by_max(counts),

        "edge_bias": (
            edge / total
            if total
            else RANDOM_EDGE_SHARE
        ),

        "center_bias": (
            center / total
            if total
            else RANDOM_CENTER_SHARE
        ),

        "horizontal_bias": (
            horizontal / oriented
            if oriented
            else RANDOM_HORIZONTAL_SHARE
        ),

        "baselines": {
            "edge_bias": RANDOM_EDGE_SHARE,
            "center_bias": RANDOM_CENTER_SHARE,
            "horizontal_bias": RANDOM_HORIZONTAL_SHARE
        },

        "ship_cells_analyzed": total
    }


# ---------------------------------------------------------
# Build complete opponent model
# ---------------------------------------------------------

def build_opponent_model(history=None, max_matches=None):
    """
    Combines attack and placement patterns into one model.

    Confidence increases with the number of saved matches.
    Full confidence is reached after five matches.
    """

    records = _prepare_history(history, max_matches)

    matches = len(records)

    return {
        "attack_heatmap": get_player_attack_heatmap(records),

        "placement_bias": get_player_placement_bias(records),

        "matches_analyzed": matches,

        "confidence": min(
            1.0,
            matches / CONFIDENCE_MATCHES
        )
    }


# ---------------------------------------------------------
# Tests
# ---------------------------------------------------------

if __name__ == "__main__":

    fake_history = [
        {
            "player_attacks": [
                {"x": 0, "y": 0},
                {"x": 0, "y": 0},
                {"x": 1, "y": 0},
                {"x": 5, "y": 5}
            ],

            "player_ships": [
                {
                    "name": "Carrier",
                    "length": 5,
                    "coordinates": [
                        [0, 0],
                        [1, 0],
                        [2, 0],
                        [3, 0],
                        [4, 0]
                    ]
                },

                {
                    "name": "Cruiser",
                    "length": 3,
                    "coordinates": [
                        [9, 4],
                        [9, 5],
                        [9, 6]
                    ]
                },

                {
                    "name": "Destroyer",
                    "length": 1,
                    "coordinates": [
                        [5, 5]
                    ]
                }
            ]
        }
    ]

    attack_map = get_player_attack_heatmap(fake_history)

    assert attack_map[0][0] == 1.0
    assert attack_map[0][1] == 0.5
    assert attack_map[5][5] == 0.5
    assert attack_map[9][9] == 0.0

    bias = get_player_placement_bias(fake_history)

    assert bias["horizontal_bias"] == 0.5
    assert bias["edge_bias"] == 8 / 9
    assert bias["center_bias"] == 1 / 9
    assert bias["ship_cells_analyzed"] == 9

    neutral = build_opponent_model([])

    assert neutral["confidence"] == 0.0

    assert max(
        max(row)
        for row in neutral["attack_heatmap"]
    ) == 0.0

    model = build_opponent_model(fake_history)

    assert model["matches_analyzed"] == 1
    assert model["confidence"] == 1 / CONFIDENCE_MATCHES

    print("opponent_model tests passed.")

    print(
        "Edge share:",
        round(bias["edge_bias"], 2)
    )

    print(
        "Center share:",
        round(bias["center_bias"], 2)
    )
