"""
Headless simulations used to MEASURE the AI (no GUI, no human needed).

The adaptive AI claims to exploit a particular human's habits, so to test
that claim we need humans with known habits. `PROFILES` defines synthetic
players - each has a placement style and a shooting style - and the helpers
below let every AI strategy play against them.

Experiments (see benchmark.py):
    1. shots_to_sink      - how fast does each AI sink this player's fleet?
    2. shots_needed_by_player - how long does the player take to sink an
                           AI fleet placed randomly vs adaptively?
    3. play_full_match    - complete turn-based games, win rate.
"""

import random

import config
from engine.board import Board
from engine.game import Game
from engine.ship import Ship
from engine.ship_placement import can_place_ship, place_ship, place_ships_randomly
from ai.strategies import make_strategy


# ------------------------------------------------------------------ profiles
def _centre_weight(x, y):
    """Higher towards the middle of the board."""
    c = (config.GRID_SIZE - 1) / 2
    return 1.0 + 6.0 * (1 - (abs(x - c) + abs(y - c)) / (2 * c))


def _edge_weight(x, y):
    last = config.GRID_SIZE - 1
    return 6.0 if x in (0, last) or y in (0, last) else 1.0


def _top_left_weight(x, y):
    return 1.0 + 6.0 * (1 - (x + y) / (2 * (config.GRID_SIZE - 1)))


def _flat(x, y):
    return 1.0


# name -> (placement cell weight, P(horizontal), shooting cell weight)
PROFILES = {
    # No habits at all: the adaptive AI should NOT do worse than baseline.
    "uniform": (_flat, 0.5, _flat),
    # Hides ships along the edges, opens by shooting the middle.
    "edge_hider": (_edge_weight, 0.5, _centre_weight),
    # Hides ships in the middle, shoots from the top-left corner outward,
    # mostly horizontal ships.
    "centre_hider": (_centre_weight, 0.85, _top_left_weight),
    # Top-left, horizontal ships; opens by shooting the middle.
    "corner_horizontal": (_top_left_weight, 0.9, _centre_weight),
}


# --------------------------------------------------------- synthetic player
def biased_placement(board, cell_weight, p_horizontal):
    """Place a full fleet, picking each ship's spot with weights."""
    for name, length in sorted(config.FLEET.items(), key=lambda i: -i[1]):
        options, weights = [], []
        for orientation in ("H", "V"):
            if length == 1 and orientation == "V":
                continue
            o_weight = p_horizontal if orientation == "H" else 1 - p_horizontal
            for y in range(config.GRID_SIZE):
                for x in range(config.GRID_SIZE):
                    if not can_place_ship(board, length, x, y, orientation):
                        continue
                    cells = (
                        [(x + i, y) for i in range(length)]
                        if orientation == "H"
                        else [(x, y + i) for i in range(length)]
                    )
                    w = sum(cell_weight(cx, cy) for cx, cy in cells) / length
                    options.append((x, y, orientation))
                    weights.append(w * max(o_weight, 0.01))
        x, y, orientation = random.choices(options, weights=weights, k=1)[0]
        place_ship(board, Ship(name, length), x, y, orientation)


def biased_shot(view, cell_weight):
    """
    A human-like shooter: favours certain areas, and once it has a hit it
    mostly shoots the cells next to it (target mode).
    """
    n = config.GRID_SIZE
    cells, weights = [], []
    for y in range(n):
        for x in range(n):
            if view[y][x] != config.EMPTY:
                continue
            w = cell_weight(x, y)
            for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if 0 <= nx < n and 0 <= ny < n and view[ny][nx] == config.HIT:
                    w *= 8
                    break
            cells.append((x, y))
            weights.append(w)
    return random.choices(cells, weights=weights, k=1)[0]


def place_profile_fleet(board, profile):
    place_w, p_h, _ = PROFILES[profile]
    biased_placement(board, place_w, p_h)


# ------------------------------------------------------------ history maker
def generate_history(profile, n_matches, seed=None):
    """
    Records of `n_matches` games the synthetic player has 'already played',
    in exactly the format ai/adaptive/player_history.py saves.
    """
    if seed is not None:
        random.seed(seed)
    _, _, shoot_w = PROFILES[profile]
    history = []

    for _ in range(n_matches):
        own = Board()
        place_profile_fleet(own, profile)

        target = Board()
        place_ships_randomly(target)
        attacks = []
        while not target.is_all_sunk():
            x, y = biased_shot(target.get_hidden_board_view(), shoot_w)
            target.receive_attack(x, y)
            attacks.append({"x": x, "y": y})

        history.append({
            "player_attacks": attacks,
            "player_ships": [
                {
                    "name": s.name,
                    "length": s.length,
                    "coordinates": [[x, y] for x, y in s.coordinates],
                }
                for s in own.ships
            ],
        })
    return history


# -------------------------------------------------------------- experiments
def shots_to_sink(strategy_name, profile, history, seed):
    """Shots `strategy_name` needs to sink a fleet hidden by `profile`."""
    random.seed(seed)
    board = Board()
    place_profile_fleet(board, profile)
    strategy = make_strategy(strategy_name, history=history)

    shots = 0
    while not board.is_all_sunk():
        x, y = strategy(board)
        result = board.receive_attack(x, y)
        assert result != "ALREADY_ATTACKED", "strategy repeated a shot"
        shots += 1
    return shots


def shots_needed_by_player(profile, history, adaptive_placement, seed):
    """Shots the synthetic player needs to sink the AI's fleet (more = better AI)."""
    random.seed(seed)
    _, _, shoot_w = PROFILES[profile]
    board = Board()
    if adaptive_placement:
        make_strategy("adaptive", history=history).place_ships(board)
    else:
        place_ships_randomly(board)

    shots = 0
    while not board.is_all_sunk():
        x, y = biased_shot(board.get_hidden_board_view(), shoot_w)
        board.receive_attack(x, y)
        shots += 1
    return shots


def play_full_match(strategy_name, profile, history, seed):
    """
    One complete turn-based game: synthetic player (moves first) vs the AI.
    Returns (winner, total_turns).
    """
    random.seed(seed)
    _, _, shoot_w = PROFILES[profile]
    strategy = make_strategy(strategy_name, history=history)

    game = Game(
        ai_place_ships_fn=strategy.place_ships,
        manual_player_placement=True,
    )
    place_profile_fleet(game.player_board, profile)

    turns = 0
    while not game.game_over:
        if game.current_turn == "PLAYER":
            x, y = biased_shot(game.ai_board.get_hidden_board_view(), shoot_w)
        else:
            x, y = strategy(game.player_board)
        game.play_turn(x, y)
        turns += 1
    return game.winner, turns
