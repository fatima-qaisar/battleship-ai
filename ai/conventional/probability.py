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
    """

    # A length-one ship has only one unique orientation.
    orientations = ("H", "V") if ship_length > 1 else ("H",)

    for orientation in orientations:
        for y in range(grid_size):
            for x in range(grid_size):

                if orientation == "H":
                    if x + ship_length > grid_size:
                        continue
                    cells = [(x + i, y) for i in range(ship_length)]
                else:
                    if y + ship_length > grid_size:
                        continue
                    cells = [(x, y + i) for i in range(ship_length)]

                yield orientation, cells


def placement_weight(board_view, ship_length, cells, orientation,
                     sunk_cells, prior, hit_boost):
    """
    Calculates the unnormalized probability weight of a placement
    when ships are considered independently.

    Weight = Prior * Likelihood

    A placement receives zero weight if it conflicts with known
    information (a MISS or a sunk-ship cell). Otherwise its weight
    depends on its prior and on how many known hits it covers.

    This is still used for single-ship scoring and as a fallback when
    no fleet-consistent arrangement can be found.
    """

    hits_covered = 0

    for cx, cy in cells:

        # A previous MISS proves this cell cannot contain a ship.
        if board_view[cy][cx] == config.MISS:
            return 0.0

        # Cells of already-sunk ships cannot hold any remaining ship.
        if (cx, cy) in sunk_cells:
            return 0.0

        if board_view[cy][cx] == config.HIT:
            hits_covered += 1

    likelihood = hit_boost ** hits_covered
    return prior(ship_length, cells, orientation) * likelihood


# ---------------------------------------------------------------------------
# Fleet-consistent model
# ---------------------------------------------------------------------------

class _BudgetExceeded(Exception):
    """Raised when exact enumeration exceeds its node budget."""


def _popcount(x):
    return bin(x).count("1")


def _legal_placements(length, n, board_view, sunk_cells, prior):
    """
    Returns every placement of one ship that does not conflict with a
    MISS or a sunk cell, as (bitmask, cells, prior_weight) tuples.

    Cells are packed into a bitmask (bit = y * n + x) so overlap and
    hit-coverage checks become single integer operations.
    """

    result = []

    for orientation, cells in enumerate_placements(length, n):
        legal = True
        mask = 0

        for cx, cy in cells:
            if board_view[cy][cx] == config.MISS or (cx, cy) in sunk_cells:
                legal = False
                break
            mask |= 1 << (cy * n + cx)

        if not legal:
            continue

        w = prior(length, cells, orientation)
        if w > 0.0:
            result.append((mask, cells, w))

    return result


def _exact_fleet_density(lengths, options, hit_mask, n, max_nodes):
    """
    Exhaustively enumerates all non-overlapping fleets that cover every
    unresolved hit. Raises _BudgetExceeded if the search is too large.

    Ships of equal length are interchangeable, so they are forced to use
    increasing placement indices; this counts each arrangement once.

    Returns (density_by_cell dict, total_weight, fleet_count).
    """

    k = len(lengths)

    # suffix_union[i] / suffix_len[i]: cells reachable / cells available
    # to ships i..k-1. Used to prune fleets that can no longer cover hits.
    suffix_union = [0] * (k + 1)
    suffix_len = [0] * (k + 1)
    for i in range(k - 1, -1, -1):
        union = 0
        for mask, _, _ in options[i]:
            union |= mask
        suffix_union[i] = suffix_union[i + 1] | union
        suffix_len[i] = suffix_len[i + 1] + lengths[i]

    density = {}
    state = {"total": 0.0, "fleets": 0, "nodes": 0}
    chosen = [None] * k

    def search(i, occupied, weight, start):
        state["nodes"] += 1
        if state["nodes"] > max_nodes:
            raise _BudgetExceeded

        uncovered = hit_mask & ~occupied

        if i == k:
            if uncovered == 0:
                state["total"] += weight
                state["fleets"] += 1
                for _, cells, _ in chosen:
                    for c in cells:
                        density[c] = density.get(c, 0.0) + weight
            return

        # Prune: remaining ships cannot reach or cover the open hits.
        if uncovered & ~suffix_union[i]:
            return
        if _popcount(uncovered) > suffix_len[i]:
            return

        opts = options[i]

        for idx in range(start, len(opts)):
            mask, cells, w = opts[idx]
            if mask & occupied:
                continue
            chosen[i] = opts[idx]
            next_start = idx + 1 if (i + 1 < k and lengths[i + 1] == lengths[i]) else 0
            search(i + 1, occupied | mask, weight * w, next_start)

    search(0, 0, 1.0, 0)
    return density, state["total"], state["fleets"]


def _sampled_fleet_density(lengths, options, hit_mask, max_samples, rng,
                           max_attempts=None):
    """
    Bounded approximation using sequential importance sampling.

    Ships are placed one at a time. At each step the next placement is
    drawn UNIFORMLY from the candidates that
        - do not overlap ships already placed, and
        - still allow every unresolved hit to be covered by the ships
          that remain.
    If m_i candidates were available at step i, the chance of drawing
    that fleet was 1 / (m_0 * m_1 * ... ). The fleet is therefore given
    the weight

        prior_product * m_0 * m_1 * ...

    i.e. its target weight divided by its proposal probability. This
    cancels the bias of the proposal: fleets that are easy to reach get
    smaller weights, hard-to-reach fleets get larger ones. The candidate
    filter only removes placements that cannot belong to any valid
    fleet, so every valid fleet still has a chance of being drawn.

    The result is a self-normalized estimate: consistent as the number
    of samples grows, but still an approximation (not an exact
    posterior) at any finite sample size. Dead-end draws are discarded.

    Returns (density_by_cell dict, total_weight, valid_sample_count,
    effective_sample_size). A low effective sample size (ESS) means a
    few fleets dominate and the estimate is noisy.
    """

    k = len(lengths)

    suffix_union = [0] * (k + 1)
    suffix_len = [0] * (k + 1)
    for i in range(k - 1, -1, -1):
        union = 0
        for mask, _, _ in options[i]:
            union |= mask
        suffix_union[i] = suffix_union[i + 1] | union
        suffix_len[i] = suffix_len[i + 1] + lengths[i]

    check_hits = hit_mask != 0

    density = {}
    total = 0.0
    total_sq = 0.0
    valid = 0

    if max_attempts is None:
        max_attempts = max_samples * 4

    attempts = 0
    while valid < max_samples and attempts < max_attempts:
        attempts += 1

        occupied = 0
        weight = 1.0
        picked = []
        dead_end = False

        for i in range(k):
            candidates = []

            for opt in options[i]:
                mask = opt[0]
                if mask & occupied:
                    continue

                if check_hits:
                    uncovered = hit_mask & ~(occupied | mask)
                    if uncovered & ~suffix_union[i + 1]:
                        continue
                    if _popcount(uncovered) > suffix_len[i + 1]:
                        continue

                candidates.append(opt)

            if not candidates:
                dead_end = True
                break

            mask, cells, w = rng.choice(candidates)
            weight *= w * len(candidates)
            occupied |= mask
            picked.append(cells)

        if dead_end or (hit_mask & ~occupied):
            continue

        valid += 1
        total += weight
        total_sq += weight * weight
        for cells in picked:
            for c in cells:
                density[c] = density.get(c, 0.0) + weight

    ess = (total * total / total_sq) if total_sq > 0 else 0.0
    return density, total, valid, ess


def _independent_heatmap(board_view, remaining_ships, sunk_cells, prior,
                         hit_boost):
    """
    Original model: each ship is scored on its own, ignoring overlap
    between ships. Kept as a fallback for inconsistent board states.
    """

    n = config.GRID_SIZE
    density = [[0.0] * n for _ in range(n)]

    for length in remaining_ships:
        weighted = []
        total = 0.0

        for orientation, cells in enumerate_placements(length, n):
            w = placement_weight(board_view, length, cells, orientation,
                                 sunk_cells, prior, hit_boost)
            if w > 0.0:
                weighted.append((cells, w))
                total += w

        if total == 0.0:
            continue

        for cells, w in weighted:
            p = w / total
            for cx, cy in cells:
                if board_view[cy][cx] == config.EMPTY:
                    density[cy][cx] += p

    return density


def get_probability_heatmap(board_view, remaining_ships, sunk_cells=None,
                            prior=uniform_prior, hit_boost=10.0,
                            normalize=False, max_nodes=60000,
                            max_samples=500, rng=None):
    """
    Constructs a probability-density heat map over complete fleets.

    Instead of scoring ships independently, this considers whole,
    non-overlapping fleet arrangements:

        1. Generate legal placements for each remaining ship
           (no misses, no sunk cells).
        2. Combine placements only if they do not overlap.
        3. Keep only fleets that cover every unresolved hit
           (a HIT that is not part of a sunk ship).
        4. Weight each fleet by the product of its placement priors.
        5. Each unshot cell's score is the weighted fraction of valid
           fleets that occupy it.

    If the number of fleets is small enough, the search is exact. If it
    exceeds `max_nodes` search steps, it switches to bounded importance
    sampling of up to `max_samples` valid fleets (weighted to correct
    the sampler's bias; still an approximation, not an exact posterior). If no consistent fleet
    can be found at all (for example, the board view contradicts
    `remaining_ships`), it falls back to the original independent model.

    Args:
        board_view: Board information available to the AI.
        remaining_ships: Lengths of ships that have not sunk.
        sunk_cells: Coordinates of already-sunk ships.
        prior: Prior-weight function for possible placements.
        hit_boost: Only used by the independent fallback model; in the
            fleet model hit coverage is a hard constraint.
        normalize: Whether to normalize the final heat map to sum to 1.
        max_nodes: Exact-search budget before sampling is used.
        max_samples: Number of fleets to sample in approximate mode.
        rng: Optional random.Random for reproducible sampling.

    Returns:
        A 2D matrix containing the probability-density scores.

    Note:
        Without normalization, the sum of the scores across unshot
        cells is the expected number of remaining ship cells that lie
        on unshot positions.
    """

    n = config.GRID_SIZE
    sunk_cells = set(sunk_cells or ())
    rng = rng or random

    ships = sorted(remaining_ships, reverse=True)

    if not ships:
        return [[0.0] * n for _ in range(n)]

    # Unresolved hits that some remaining ship must cover.
    hit_mask = 0
    for y in range(n):
        for x in range(n):
            if board_view[y][x] == config.HIT and (x, y) not in sunk_cells:
                hit_mask |= 1 << (y * n + x)

    # Legal placements, computed once per distinct length.
    per_length = {}
    for length in set(ships):
        per_length[length] = _legal_placements(
            length, n, board_view, sunk_cells, prior
        )

    options = [per_length[length] for length in ships]

    cell_density = {}
    total = 0.0

    if all(options):
        try:
            cell_density, total, _ = _exact_fleet_density(
                ships, options, hit_mask, n, max_nodes
            )
        except _BudgetExceeded:
            cell_density, total, _, _ = _sampled_fleet_density(
                ships, options, hit_mask, max_samples, rng
            )

    # No consistent fleet: fall back so the AI always has a move.
    if total <= 0.0:
        density = _independent_heatmap(
            board_view, remaining_ships, sunk_cells, prior, hit_boost
        )
    else:
        density = [[0.0] * n for _ in range(n)]
        for (cx, cy), v in cell_density.items():
            # Already attacked cells are not candidates for a shot.
            if board_view[cy][cx] == config.EMPTY:
                density[cy][cx] = v / total

    if normalize:
        s = sum(sum(row) for row in density)
        if s > 0:
            density = [[v / s for v in row] for row in density]

    return density


class ProbabilityAI:

    def __init__(self, prior=uniform_prior, hit_boost=10.0,
                 max_nodes=60000, max_samples=500, rng=None):
        """
        Initialize the probability-based AI.

        Args:
            prior: Function used to assign prior placement weights.
            hit_boost: Used only by the independent fallback model.
            max_nodes: Exact-enumeration budget per shot.
            max_samples: Fleets sampled when enumeration is too large.
            rng: Optional random.Random for reproducible behavior.
        """

        self.prior = prior
        self.hit_boost = hit_boost
        self.max_nodes = max_nodes
        self.max_samples = max_samples
        self.rng = rng or random

    def choose_shot(self, board_view, remaining_ships, sunk_cells=None):
        """
        Select the next attack coordinate using fleet-consistent
        probability density.

        The AI chooses an unshot cell with the highest heat-map score.
        Ties are broken randomly. Returns None if no unshot cell has a
        positive score.
        """

        density = get_probability_heatmap(
            board_view,
            remaining_ships,
            sunk_cells,
            prior=self.prior,
            hit_boost=self.hit_boost,
            max_nodes=self.max_nodes,
            max_samples=self.max_samples,
            rng=self.rng,
        )

        best = 0.0
        best_cells = []

        for y in range(config.GRID_SIZE):
            for x in range(config.GRID_SIZE):

                if board_view[y][x] != config.EMPTY:
                    continue

                v = density[y][x]

                if v > best + 1e-9:
                    best = v
                    best_cells = [(x, y)]
                elif abs(v - best) <= 1e-9 and v > 0:
                    best_cells.append((x, y))

        return self.rng.choice(best_cells) if best_cells else None