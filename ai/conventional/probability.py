
import random
import config


def uniform_prior(ship_length, cells, orientation):
    """
    Assigns a prior weight to a possible ship placement.

    A uniform prior assumes that every legal placement is equally
    likely before considering the shots already taken.

    Returns:
        float: A weight of 1.0 for every placement.

    Why do we need this?
        Keeping the prior as a separate function allows us to replace
        this uniform assumption with a learned opponent model later.
    """

    return 1.0


def enumerate_placements(ship_length, grid_size):
    """
    Generates every possible horizontal and vertical placement
    of a ship that fits within the board boundaries.

    Args:
        ship_length: Number of cells occupied by the ship.
        grid_size: Width and height of the square board.

    Yields:
        A tuple containing the orientation and the list of
        coordinates occupied by that placement.

    Why do we need this?
        The AI does not know where the ships are. By enumerating
        every legal placement, it can evaluate all possible locations.
    """

    # Ships longer than one cell can be placed in two orientations.
    # A length-one ship has only one unique orientation.
    orientations = ("H", "V") if ship_length > 1 else ("H",)

    # Try every coordinate as a potential starting position.
    for orientation in orientations:
        for y in range(grid_size):
            for x in range(grid_size):

                if orientation == "H":

                    # A horizontal ship extends along the x-axis.
                    # Reject it if its final cell would exceed the board.
                    if x + ship_length > grid_size:
                        continue

                    # Generate all coordinates occupied by the ship.
                    cells = [
                        (x + i, y)
                        for i in range(ship_length)
                    ]

                else:

                    # A vertical ship extends along the y-axis.
                    # Reject it if its final cell would exceed the board.
                    if y + ship_length > grid_size:
                        continue

                    # Generate all coordinates occupied by the ship.
                    cells = [
                        (x, y + i)
                        for i in range(ship_length)
                    ]

                # Yield one legal placement at a time instead of
                # storing every possible placement in memory.
                yield orientation, cells


def placement_weight(board_view, ship_length, cells, orientation,
                     sunk_cells, prior, hit_boost):
    """
    Calculates the unnormalized probability weight of a placement.

    Weight = Prior * Likelihood

    A placement receives zero weight if it conflicts with known
    information. Otherwise, its weight depends on its prior and
    how many known hits it covers.

    Args:
        board_view: The board information visible to the AI.
        ship_length: Length of the ship being evaluated.
        cells: Coordinates occupied by the proposed placement.
        orientation: Horizontal or vertical orientation.
        sunk_cells: Coordinates occupied by already-sunk ships.
        prior: Function that assigns a prior weight to a placement.
        hit_boost: Factor used to reward placements covering hits.

    Returns:
        float: Unnormalized weight of the proposed placement.
    """

    # Count how many previously discovered hits this placement covers.
    hits_covered = 0

    for cx, cy in cells:

        # A previous MISS proves that this cell cannot contain a ship.
        # Therefore, this entire placement is impossible.
        if board_view[cy][cx] == config.MISS:
            return 0.0

        # Cells belonging to already-sunk ships cannot be occupied
        # by any of the remaining ships.
        if (cx, cy) in sunk_cells:
            return 0.0

        # A HIT provides evidence that a ship occupies this cell.
        # Count it so placements covering hits receive higher weights.
        if board_view[cy][cx] == config.HIT:
            hits_covered += 1

    # Increase the likelihood weight for placements covering hits.
    # More covered hits result in a larger weight.
    likelihood = hit_boost ** hits_covered

    # Combine the prior assumption with the evidence from previous shots.
    return prior(ship_length, cells, orientation) * likelihood


def get_probability_heatmap(board_view, remaining_ships, sunk_cells=None,
                            prior=uniform_prior, hit_boost=10.0,
                            normalize=False):
    """
    Constructs a probability-density heat map for the board.

    Each remaining ship is evaluated independently.

    For each ship:
        1. Generate all possible placements.
        2. Calculate the weight of each placement.
        3. Discard placements with zero weight.
        4. Normalize the remaining placement weights.
        5. Distribute each placement's probability across its cells.

    The resulting heat map represents the sum of probability
    contributions from all remaining ships.

    Args:
        board_view: Board information available to the AI.
        remaining_ships: Lengths of ships that have not sunk.
        sunk_cells: Coordinates of already-sunk ships.
        prior: Prior-weight function for possible placements.
        hit_boost: Weight multiplier for each covered hit.
        normalize: Whether to normalize the final heat map to sum to 1.

    Returns:
        A 2D matrix containing the probability-density scores.

    Note:
        Without final normalization, the sum of the scores across
        unshot cells represents the expected number of remaining
        ship cells that occupy unshot positions under this model.
    """

    n = config.GRID_SIZE

    # Use an empty set when no sunk ship coordinates are provided.
    sunk_cells = set(sunk_cells or ())

    # Initialize the heat map with zero probability contributions.
    density = [
        [0.0] * n
        for _ in range(n)
    ]

    # Evaluate every ship that is still in play.
    for length in remaining_ships:

        # Store valid placements and their weights for this ship.
        weighted = []

        # Sum of all valid placement weights.
        # This will be used to normalize their probabilities.
        total = 0.0

        # Enumerate every possible orientation and position.
        for orientation, cells in enumerate_placements(length, n):

            # Calculate how compatible this placement is with
            # the information obtained from previous attacks.
            w = placement_weight(
                board_view,
                length,
                cells,
                orientation,
                sunk_cells,
                prior,
                hit_boost
            )

            # Only placements with positive weights are possible
            # according to the current model.
            if w > 0.0:
                weighted.append((cells, w))
                total += w

        # If no valid placements exist, skip this ship.
        if total == 0.0:
            continue

        # Convert each valid placement's weight into a probability.
        for cells, w in weighted:

            # Normalize the placement weight so that the probabilities
            # of all valid placements for this ship sum to 1.
            p = w / total

            # Add this placement's probability contribution to
            # every unshot cell that the placement occupies.
            for cx, cy in cells:

                # Already attacked cells are not candidates for
                # another shot, so they do not receive density scores.
                if board_view[cy][cx] == config.EMPTY:
                    density[cy][cx] += p

    # Optional normalization:
    # Convert the combined density values into a distribution
    # over all currently unshot cells.
    if normalize:

        # Calculate the total density across the entire board.
        s = sum(sum(row) for row in density)

        # Avoid division by zero if no valid placements remain.
        if s > 0:
            density = [
                [v / s for v in row]
                for row in density
            ]

    return density


class ProbabilityAI:

    def __init__(self, prior=uniform_prior, hit_boost=10.0):
        """
        Initialize the probability-based AI.

        Args:
            prior: Function used to assign prior placement weights.
            hit_boost: Multiplier applied for each known hit covered.

        Keeping these values configurable allows the AI to use
        different placement assumptions without changing its algorithm.
        """

        # Store the prior function so a learned opponent model
        # can replace the uniform prior in the future.
        self.prior = prior

        # Store the multiplier used when evaluating known hits.
        self.hit_boost = hit_boost

    def choose_shot(self, board_view, remaining_ships, sunk_cells=None):
        """
        Select the next attack coordinate using probability density.

        The AI chooses an unshot cell with the highest heat-map score.
        If multiple cells have the same highest score, it selects
        randomly among them.
        """

        # Generate the heat map using the current board information
        # and the lengths of the remaining ships.
        density = get_probability_heatmap(
            board_view,
            remaining_ships,
            sunk_cells,
            prior=self.prior,
            hit_boost=self.hit_boost
        )

        # Track the highest score and all cells that achieve it.
        best = 0.0
        best_cells = []

        # Examine every coordinate on the board.
        for y in range(config.GRID_SIZE):
            for x in range(config.GRID_SIZE):

                # Never select a cell that has already been attacked.
                if board_view[y][x] != config.EMPTY:
                    continue

                v = density[y][x]

                # A strictly higher score replaces the current candidates.
                if v > best + 1e-9:
                    best = v
                    best_cells = [(x, y)]

                # Keep equally scoring cells as alternative candidates.
                # A small tolerance handles floating-point precision.
                elif abs(v - best) <= 1e-9 and v > 0:
                    best_cells.append((x, y))

        # Randomly break ties between the highest-scoring cells.
        # Return None if no valid target has a positive score.
        return random.choice(best_cells) if best_cells else None
