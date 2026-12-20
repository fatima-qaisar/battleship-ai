"""
One common interface for every AI strategy in the project.

Why this file exists
--------------------
The four strategies were written separately and had four different calling
conventions (RandomAI.choose_shot(view), HuntTargetAI.choose_shot(view) +
record_result(), ProbabilityAI.choose_shot(view, remaining, sunk), and
HardAI.__call__(board)). That made them impossible to swap in the game or to
compare fairly in the benchmark.

Every strategy here is a callable:

    strategy(player_board) -> (x, y)      # the next shot
    strategy.place_ships(ai_board)        # how this AI hides its own fleet
    strategy.refresh(history=None)        # re-learn from saved matches

The game only needs those three things. `make_strategy("adaptive")` builds any
of them by name.

Difficulty ladder (also the order of increasing "intelligence"):
    random       - fires at any unshot cell
    hunt_target  - random until a hit, then finishes the ship off
    probability  - Bayesian-style heat map of where ships can still fit
    adaptive     - probability AI + opponent model of THIS human player
"""

from ai.board_info import remaining_lengths, sunk_cells, active_hits
from ai.conventional.hunt_target import HuntTargetAI
from ai.conventional.probability import ProbabilityAI
from ai.conventional.random_ai import RandomAI
from engine.ship_placement import place_ships_randomly


class Strategy:
    """Base class: random fleet placement, subclasses supply choose_shot."""

    name = "base"
    label = "Base"
    description = ""

    def choose_shot(self, board):
        raise NotImplementedError

    def place_ships(self, board):
        place_ships_randomly(board)

    def refresh(self, history=None):
        """Only the adaptive strategy learns; the others ignore this."""

    def __call__(self, board):
        return self.choose_shot(board)


class RandomStrategy(Strategy):
    name = "random"
    label = "Easy (Random)"
    description = "Fires at a uniformly random unshot cell."

    def __init__(self):
        self._ai = RandomAI()

    def choose_shot(self, board):
        return self._ai.choose_shot(board.get_hidden_board_view())


class HuntTargetStrategy(Strategy):
    name = "hunt_target"
    label = "Medium (Hunt & Target)"
    description = (
        "Checkerboard search until it hits, then extends along the hit "
        "line until the ship sinks."
    )

    def __init__(self):
        self._ai = HuntTargetAI()

    def choose_shot(self, board):
        view = board.get_hidden_board_view()
        # Rebuild the "chase list" from public information every turn
        # instead of trusting remembered state (see HuntTargetAI notes).
        self._ai.active_hits = active_hits(board, view)
        return self._ai.choose_shot(view)


class ProbabilityStrategy(Strategy):
    name = "probability"
    label = "Hard (Probability)"
    description = (
        "Scores every cell by how many ways the remaining ships could "
        "still cover it, and fires at the best cell."
    )

    def __init__(self, hit_boost=10.0):
        self._ai = ProbabilityAI(hit_boost=hit_boost)

    def choose_shot(self, board):
        view = board.get_hidden_board_view()
        return self._ai.choose_shot(
            view, remaining_lengths(board), sunk_cells(board)
        )


def _adaptive_class():
    # Imported lazily: adaptive_ai imports this module's helpers.
    from ai.adaptive.adaptive_ai import HardAI
    return HardAI


STRATEGY_NAMES = ("random", "hunt_target", "probability", "adaptive")

_SIMPLE = {
    "random": RandomStrategy,
    "hunt_target": HuntTargetStrategy,
    "probability": ProbabilityStrategy,
}


# Menu text for the UI, in difficulty order (HardAI.label must match "adaptive").
STRATEGY_LABELS = {
    "random": RandomStrategy.label,
    "hunt_target": HuntTargetStrategy.label,
    "probability": ProbabilityStrategy.label,
    "adaptive": "Expert (Adaptive)",
}


# One-line explanations shown on the start screen.
STRATEGY_DESCRIPTIONS = {
    "random": "Fires at random cells. A relaxed warm-up game.",
    "hunt_target": (
        "Searches in a checkerboard pattern, then follows up every hit "
        "until the ship sinks."
    ),
    "probability": (
        "Works out where the remaining ships can still fit and always "
        "fires at the most likely cell."
    ),
    "adaptive": (
        "The probability AI plus a model of YOU: it learns where you hide "
        "ships and where you like to shoot, and gets sharper every match."
    ),
}


def make_strategy(name, history=None):
    """Build a strategy by name. `history` only matters for 'adaptive'."""
    name = name.lower().replace("-", "_")
    if name in ("adaptive", "hard_ai", "expert"):
        return _adaptive_class()(history=history)
    if name in _SIMPLE:
        return _SIMPLE[name]()
    raise ValueError(
        f"Unknown strategy '{name}'. Choose from: {', '.join(STRATEGY_NAMES)}"
    )