"""
The Hard difficulty AI.

It adapts to the human player in two ways:
1. Placement: hides its ships where the player has historically shot least.
2. Attacking: takes the base probability heatmap (Member 2) and nudges it
   toward cells where this player tends to hide ships.

Both use the "opponent_model" dict built by opponent_model.build_opponent_model().
Coordinates: (x, y) = (column, row); grids are indexed grid[y][x] like Board.grid.
"""

import random
import warnings
import config
from engine.ship import Ship
from engine.ship_placement import can_place_ship, place_ship
from .opponent_model import build_opponent_model


# ------------------------------------------------------------- tuning knobs
# Placement: a candidate position is weighted by (1 - avg attack heat) ** SHARPNESS.
# Higher = sticks harder to rarely-shot areas, but is more predictable.
PLACEMENT_SHARPNESS = 3
PLACEMENT_MIN_WEIGHT = 0.01  # keeps every legal position possible (never weight 0)

# Shooting: final score = base_probability * (1 + strength * placement_heat).
# With strength 1.0 a cell the player always hides ships in is worth up to 2x.
MAX_BIAS_STRENGTH = 1.0

# Name Member 2 should give their heatmap function in probability.py:
#   get_probability_heatmap(board, remaining_ships) -> 10x10 list, heatmap[y][x]
BASE_HEATMAP_FUNCTION_NAME = "get_probability_heatmap"

# Built-in fallback heatmap: a window covering an unsunk hit counts 10x per hit.
_HIT_WINDOW_BOOST = 10


# -------------------------------------------------------------- helpers
def _ship_length(ship):
    """Accept an int length, a Ship object, or a dict with 'length'."""
    if isinstance(ship, int):
        return ship
    if isinstance(ship, dict):
        return ship["length"]
    return ship.length


def _remaining_lengths(board):
    """Lengths of the ships on this board that are not sunk yet."""
    ships = getattr(board, "ships", [])
    if not ships:
        return list(config.FLEET.values())
    return [ship.length for ship in ships if not ship.is_sunk()]


def _sunk_cells(board):
    cells = set()
    for ship in getattr(board, "ships", []):
        if ship.is_sunk():
            cells.update(ship.coordinates)
    return cells


def _active_hits(board, view):
    """HIT cells that belong to a ship that is not sunk yet (still worth chasing)."""
    sunk = _sunk_cells(board)
    return {
        (x, y)
        for y in range(config.GRID_SIZE)
        for x in range(config.GRID_SIZE)
        if view[y][x] == config.HIT and (x, y) not in sunk
    }


def _neutral_model():
    return build_opponent_model([])


def _window(x, y, length, orientation):
    if orientation == "H":
        return [(x + i, y) for i in range(length)]
    return [(x, y + i) for i in range(length)]


# ---------------------------------------------------- fallback base heatmap
def _fallback_base_heatmap(board, remaining_ships):
    """
    Classic Battleship density map, used until/unless Member 2's probability.py
    provides its own.

    For every remaining ship, every position that still fits (no MISS, no sunk
    ship in the way) adds 1 to each unshot cell it covers; positions overlapping
    an unsunk hit count 10x per hit, which makes the AI finish off ships it has
    found.
    """
    n = config.GRID_SIZE
    view = board.get_hidden_board_view()
    sunk = _sunk_cells(board)
    heat = [[0.0] * n for _ in range(n)]

    for ship in remaining_ships:
        length = _ship_length(ship)
        for orientation in ("H", "V"):
            if length == 1 and orientation == "V":
                continue  # a 1-cell ship is the same either way; don't double count
            for y in range(n):
                for x in range(n):
                    cells = _window(x, y, length, orientation)
                    if any(not (0 <= cx < n and 0 <= cy < n) for cx, cy in cells):
                        continue
                    if any(view[cy][cx] == config.MISS or (cx, cy) in sunk for cx, cy in cells):
                        continue
                    hits = sum(1 for cx, cy in cells if view[cy][cx] == config.HIT)
                    weight = _HIT_WINDOW_BOOST ** hits
                    for cx, cy in cells:
                        if view[cy][cx] == config.EMPTY:
                            heat[cy][cx] += weight
    return heat


def _resolve_base_heatmap_fn():
    """Here probability function is required when Fatima uploads."""
    try:
        from ai.conventional import probability
    except ModuleNotFoundError as error:
        if error.name != "probability":
            raise  # probability.py exists but is broken: don't hide that
        return _fallback_base_heatmap

    function = getattr(probability, BASE_HEATMAP_FUNCTION_NAME, None)
    if function is None:
        warnings.warn(
            f"probability.py has no {BASE_HEATMAP_FUNCTION_NAME}(); "
            "using the built-in fallback heatmap instead."
        )
        return _fallback_base_heatmap
    return function


# -------------------------------------------------------------- placement
def adaptive_ship_placement(board, opponent_model=None):
    """
    Place the AI's whole fleet on `board`, preferring areas the player attacks least.

    Works on an empty Board (uses Board.grid / Board.ships the same way
    ship_placement.place_ships_randomly does).

    Each ship (longest first, since they have the fewest legal spots) picks
    among ALL legal positions with probability proportional to
    (1 - average attack heat under it) ** PLACEMENT_SHARPNESS. The pick is
    random-weighted, not "always the safest spot", so the player cannot simply
    learn "the AI always hides in the same corner".

    With no history every position has equal weight = plain random placement.
    """
    model = opponent_model or _neutral_model()
    heat = model["attack_heatmap"]
    confidence = model["confidence"]

    for name, length in sorted(config.FLEET.items(), key=lambda item: -item[1]):
        options, weights = [], []
        for orientation in ("H", "V"):
            if length == 1 and orientation == "V":
                continue
            for y in range(config.GRID_SIZE):
                for x in range(config.GRID_SIZE):
                    if not can_place_ship(board, length, x, y, orientation):
                        continue
                    cells = _window(x, y, length, orientation)
                    avg_heat = sum(heat[cy][cx] for cx, cy in cells) / length
                    avoid = 1.0 - avg_heat * confidence
                    options.append((x, y, orientation))
                    weights.append(max(avoid, 0.0) ** PLACEMENT_SHARPNESS + PLACEMENT_MIN_WEIGHT)

        if not options:
            raise RuntimeError(f"No legal position left for {name}.")
        x, y, orientation = random.choices(options, weights=weights, k=1)[0]
        place_ship(board, Ship(name, length), x, y, orientation)


# ---------------------------------------------------------------- shooting
def get_hard_ai_shot(board, remaining_ships, opponent_model=None, base_heatmap_fn=None):
    """
    Choose the AI's next shot at `board` (the HUMAN's board).

    Parameters:
        board: the human's Board. Only get_hidden_board_view() and the
            sunk/unsunk status of ships are used (no peeking at SHIP cells).
        remaining_ships: ships the AI still has to sink (lengths, Ship objects,
            or dicts).
        opponent_model: dict from build_opponent_model(); None = neutral.
        base_heatmap_fn: optional override for tests; default is Member 2's
            probability.get_probability_heatmap, else the fallback.

    How the score for each unshot cell is built:
        base probability (where ships can fit / continue a hit)
          x (1 + strength * how often this player hides ships here)
          x orientation factor next to an unsunk hit (does this player favour H or V?)

    The base map decides WHAT is plausible; the player model only breaks ties
    and tilts choices between similarly plausible cells. Both adjustments scale
    with opponent_model["confidence"], so they start weak and strengthen as
    more matches are saved.

    Returns:
        (x, y) of an unshot cell. Never repeats a shot.
    """
    model = opponent_model or _neutral_model()
    n = config.GRID_SIZE
    view = board.get_hidden_board_view()
    candidates = [(x, y) for y in range(n) for x in range(n) if view[y][x] == config.EMPTY]
    if not candidates:
        raise ValueError("No unshot cells left to target.")

    base_fn = base_heatmap_fn or _resolve_base_heatmap_fn()
    base = base_fn(board, remaining_ships)
    if len(base) != n or any(len(row) != n for row in base):
        raise ValueError(f"Base heatmap must be {n}x{n}, indexed heatmap[y][x].")

    peak = max(max(row) for row in base)
    base_scale = peak if peak > 0 else 1.0

    confidence = model["confidence"]
    bias = model["placement_bias"]
    placement_heat = bias["heatmap"]
    strength = MAX_BIAS_STRENGTH * confidence
    horizontal_factor = 1.0 + confidence * (bias["horizontal_bias"] - 0.5)
    vertical_factor = 1.0 + confidence * (0.5 - bias["horizontal_bias"])
    hits = _active_hits(board, view)

    scores = {}
    for x, y in candidates:
        score = (base[y][x] / base_scale) * (1.0 + strength * placement_heat[y][x])
        if (x - 1, y) in hits or (x + 1, y) in hits:
            score *= horizontal_factor
        if (x, y - 1) in hits or (x, y + 1) in hits:
            score *= vertical_factor
        scores[(x, y)] = score

    best = max(scores.values())
    if best <= 0:
        # base map gave nothing usable: shoot anywhere legal
        return random.choice(candidates)
    top = [cell for cell, score in scores.items() if score >= best - 1e-9]
    return random.choice(top)



class HardAI:
    """
    Adaptive AI wrapper for the Battleship game.

    Supports:
    - Adaptive ship placement
    - Adaptive shooting
    - Refreshing the model using saved match history
    """

    def __init__(self, history=None):
        if history is None:
            history = self._load_history()

        self.opponent_model = build_opponent_model(history)

    @staticmethod
    def _load_history():
        try:
            from .player_history import load_historical_data
            return load_historical_data()
        except (ImportError, AttributeError):
            return []

    def refresh(self, history=None):
        if history is None:
            history = self._load_history()

        self.opponent_model = build_opponent_model(history)

    def place_ships(self, board):
        adaptive_ship_placement(
            board,
            self.opponent_model
        )

    def __call__(self, board):
        remaining_ships = _remaining_lengths(board)

        return get_hard_ai_shot(
            board,
            remaining_ships,
            self.opponent_model
        )



# Test 5: Adaptive placement avoids the player's hot zone, and shots never repeat.
# Status: run this file directly to check.
if __name__ == "__main__":
    from engine.board import Board

    # Fake player who always shoots the top half (rows 0-4).
    hot_zone = [{"x": x, "y": y} for y in range(5) for x in range(config.GRID_SIZE)]
    history = [{"player_attacks": hot_zone, "player_ships": []} for _ in range(5)]
    model = build_opponent_model(history)

    def hot_share(boards):
        cells = [c for b in boards for s in b.ships for c in s.coordinates]
        return sum(1 for _, y in cells if y < 5) / len(cells)

    adaptive_boards, neutral_boards = [], []
    for _ in range(200):
        b1, b2 = Board(), Board()
        adaptive_ship_placement(b1, model)
        adaptive_ship_placement(b2, None)
        adaptive_boards.append(b1)
        neutral_boards.append(b2)

    adaptive_share, neutral_share = hot_share(adaptive_boards), hot_share(neutral_boards)
    print(f"Ship cells in the player's hot zone: adaptive {adaptive_share:.0%} vs random {neutral_share:.0%}")
    assert adaptive_share < neutral_share - 0.15
    assert all(
        sum(len(s.coordinates) for s in b.ships) == sum(config.FLEET.values())
        for b in adaptive_boards
    ), "all ships must be fully placed"

    # Play out one whole board: every shot must be new and the game must finish.
    from engine.ship_placement import place_ships_randomly

    target = Board()
    place_ships_randomly(target)
    ai = HardAI()
    seen = set()
    while not target.is_all_sunk():
        x, y = ai(target)
        assert (x, y) not in seen, "AI repeated a shot"
        seen.add((x, y))
        assert target.receive_attack(x, y) in ("HIT", "MISS", "SUNK")

    print(f"Hard AI sank a full fleet in {len(seen)} shots with no repeats.")
    print("adaptive_ai tests passed.")
