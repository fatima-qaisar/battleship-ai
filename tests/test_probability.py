"""
Unit tests for the fleet-consistent probability-density Battleship AI.

These tests protect seven things:
    1. Placement enumeration  - every legal ship position is generated once.
    2. Heat map mathematics   - values, total mass and normalization.
    3. Evidence handling      - misses, sunk ships and hits change the
                                probabilities in the correct direction.
    4. Fleet consistency      - ships never overlap, and every unresolved
                                hit must be explained by a remaining ship.
    5. Exactness              - the exact search matches an independent
                                brute-force calculation, including priors,
                                equal-length ships and sunk ships.
    6. Sampling mode          - the bounded approximation keeps every hard
                                guarantee and stays close to the exact answer.
    7. Fallback + interface   - inconsistent boards still yield a move, and
                                the public interface (prior, hit_boost,
                                max_nodes, max_samples, rng) works.

Board coordinates:
    Boards are indexed board[y][x]; shots and cells are (x, y) tuples.

Assumption:
    config.GRID_SIZE is 10, as in the original tests (several expected
    values below are worked out by hand for a 10x10 board).

How to run (from the project root, so that the imports resolve):
    python -m unittest -v
"""

import itertools
import random
import unittest

from ai.conventional.probability import (
    enumerate_placements,
    get_probability_heatmap,
    ProbabilityAI,
)
from config import GRID_SIZE, EMPTY, MISS, HIT


STANDARD_FLEET = [5, 4, 3, 3, 2]

# Passing this as max_nodes makes exact enumeration exceed its budget
# immediately, which forces the sampling approximation.
FORCE_SAMPLING = 1
# A budget large enough that exact enumeration always finishes.
FORCE_EXACT = 10 ** 9


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def create_empty_board():
    """Create a board with every cell initially un-attacked."""
    return [[EMPTY for _ in range(GRID_SIZE)] for _ in range(GRID_SIZE)]


def board_with_open_cells(open_cells):
    """Create a board where every cell is a MISS except `open_cells`."""
    board = [[MISS for _ in range(GRID_SIZE)] for _ in range(GRID_SIZE)]
    for x, y in open_cells:
        board[y][x] = EMPTY
    return board


def total_mass(heatmap):
    """Return the sum of every value in a heat map."""
    return sum(sum(row) for row in heatmap)


def max_abs_difference(a, b):
    """Largest absolute difference between two heat maps."""
    return max(
        abs(a[y][x] - b[y][x])
        for y in range(GRID_SIZE)
        for x in range(GRID_SIZE)
    )


def uniform(ship_length, cells, orientation):
    return 1.0


def brute_force_heatmap(board, ships, sunk_cells=(), prior=uniform):
    """
    Independent oracle: tries every ordered combination of placements.

    It shares no code with the implementation under test. Ships of equal
    length are counted in both orders, which scales every arrangement by
    the same factor and therefore does not change the normalized result.
    """
    sunk = set(sunk_cells)

    hits = {
        (x, y)
        for y in range(GRID_SIZE)
        for x in range(GRID_SIZE)
        if board[y][x] == HIT and (x, y) not in sunk
    }

    options = []
    for length in ships:
        legal = []
        for orientation, cells in enumerate_placements(length, GRID_SIZE):
            if any(board[cy][cx] == MISS or (cx, cy) in sunk
                   for cx, cy in cells):
                continue
            weight = prior(length, cells, orientation)
            if weight > 0:
                legal.append((cells, weight))
        options.append(legal)

    heatmap = [[0.0] * GRID_SIZE for _ in range(GRID_SIZE)]
    total = 0.0

    for combo in itertools.product(*options):
        occupied = set()
        overlap = False
        for cells, _ in combo:
            for c in cells:
                if c in occupied:
                    overlap = True
                    break
                occupied.add(c)
            if overlap:
                break
        if overlap or not hits <= occupied:
            continue

        weight = 1.0
        for _, w in combo:
            weight *= w
        total += weight
        for cells, _ in combo:
            for cx, cy in cells:
                if board[cy][cx] == EMPTY:
                    heatmap[cy][cx] += weight

    if total > 0:
        heatmap = [[v / total for v in row] for row in heatmap]
    return heatmap


def board_with_scattered_misses(hits=(), stride=(7, 3, 9)):
    """A reproducible board with some misses and the given hits."""
    a, b, m = stride
    board = create_empty_board()
    for y in range(GRID_SIZE):
        for x in range(GRID_SIZE):
            if (x * a + y * b) % m == 0:
                board[y][x] = MISS
    for x, y in hits:
        board[y][x] = HIT
    return board


# ---------------------------------------------------------------------------
# 1. Placement enumeration
# ---------------------------------------------------------------------------

class TestPlacementEnumeration(unittest.TestCase):
    """Tests for enumerate_placements()."""

    def test_placement_count(self):
        """A length-5 ship has 2 * 6 * 10 = 120 legal placements."""
        placements = list(enumerate_placements(5, GRID_SIZE))
        self.assertEqual(len(placements), 120)

    def test_single_cell_ship_placement_count(self):
        """A length-1 ship has exactly 100 placements, not 200."""
        placements = list(enumerate_placements(1, GRID_SIZE))
        self.assertEqual(len(placements), 100)

    def test_all_placements_stay_inside_the_board(self):
        """No placement may include a coordinate outside the board."""
        for length in STANDARD_FLEET:
            for _, cells in enumerate_placements(length, GRID_SIZE):
                self.assertEqual(len(cells), length)
                for x, y in cells:
                    self.assertTrue(0 <= x < GRID_SIZE)
                    self.assertTrue(0 <= y < GRID_SIZE)


# ---------------------------------------------------------------------------
# 2. Heat map mathematics
# ---------------------------------------------------------------------------

class TestHeatmapMathematics(unittest.TestCase):

    def test_heatmap_on_empty_board_single_ship(self):
        """
        With one ship and a uniform prior, a cell's value is
        (placements covering the cell) / (all placements).
        """
        heatmap = get_probability_heatmap(create_empty_board(), [5])

        self.assertAlmostEqual(heatmap[0][0], 2 / 120)
        self.assertAlmostEqual(heatmap[4][4], 10 / 120)
        self.assertAlmostEqual(total_mass(heatmap), 5.0)

    def test_total_mass_equals_total_ship_length_exact(self):
        """Exact mode: mass equals the sum of remaining ship lengths."""
        heatmap = get_probability_heatmap(
            create_empty_board(), [3, 2], max_nodes=FORCE_EXACT
        )
        self.assertAlmostEqual(total_mass(heatmap), 5.0)

    def test_total_mass_equals_total_ship_length_full_fleet(self):
        """
        Full fleet on an empty board (which uses the sampler): every
        sampled fleet places 17 cells, so the mass is still exactly 17.
        """
        heatmap = get_probability_heatmap(
            create_empty_board(), STANDARD_FLEET, rng=random.Random(0)
        )
        self.assertAlmostEqual(total_mass(heatmap), sum(STANDARD_FLEET))

    def test_normalized_heatmap_sums_to_one(self):
        """A normalized heat map is a probability distribution."""
        heatmap = get_probability_heatmap(
            create_empty_board(), [5], normalize=True
        )
        self.assertAlmostEqual(total_mass(heatmap), 1.0)

    def test_no_remaining_ships_gives_empty_heatmap(self):
        """With no ships left, nothing can be hiding anywhere."""
        heatmap = get_probability_heatmap(create_empty_board(), [])
        self.assertEqual(total_mass(heatmap), 0.0)

    def test_heatmap_is_symmetric_on_empty_board(self):
        """An empty board has the symmetry of the square (exact mode)."""
        heatmap = get_probability_heatmap(
            create_empty_board(), [4, 2], max_nodes=FORCE_EXACT
        )
        last = GRID_SIZE - 1
        for y in range(GRID_SIZE):
            for x in range(GRID_SIZE):
                self.assertAlmostEqual(heatmap[y][x], heatmap[x][y])
                self.assertAlmostEqual(heatmap[y][x], heatmap[last - y][x])
                self.assertAlmostEqual(heatmap[y][x], heatmap[y][last - x])


# ---------------------------------------------------------------------------
# 3. Evidence handling
# ---------------------------------------------------------------------------

class TestEvidenceHandling(unittest.TestCase):

    def test_miss_eliminates_placements(self):
        """
        After a miss at (0, 0), 118 of 120 placements remain. Cell (1, 0)
        was covered by 3 placements; the one through (0, 0) is discarded,
        leaving 2 of 118.
        """
        board = create_empty_board()
        board[0][0] = MISS

        heatmap = get_probability_heatmap(board, [5])

        self.assertEqual(heatmap[0][0], 0.0)
        self.assertAlmostEqual(heatmap[0][1], 2 / 118)

    def test_sunk_cells_are_excluded(self):
        """Already-sunk ship cells must not be used by new placements."""
        heatmap = get_probability_heatmap(
            create_empty_board(), [5], sunk_cells={(0, 0)}
        )
        self.assertEqual(heatmap[0][0], 0.0)

    def test_sunk_hits_do_not_attract_shots(self):
        """Hits of a sunk ship must not boost their neighbours."""
        board = create_empty_board()
        board[4][4] = HIT

        unsunk = get_probability_heatmap(board, [5])
        sunk = get_probability_heatmap(board, [5], sunk_cells={(4, 4)})

        self.assertLess(sunk[4][3], unsunk[4][3])

    def test_sunk_hit_is_not_an_unresolved_hit(self):
        """
        A HIT inside sunk_cells needs no explanation. The mass must be
        the full remaining length, not the length minus one.
        """
        board = create_empty_board()
        board[4][4] = HIT

        heatmap = get_probability_heatmap(
            board, [3, 2], sunk_cells={(4, 4)}, max_nodes=FORCE_EXACT
        )
        self.assertAlmostEqual(total_mass(heatmap), 5.0)

    def test_hit_increases_neighbour_probability(self):
        """Placements covering an existing hit are the only ones left."""
        board = create_empty_board()
        baseline = get_probability_heatmap(board, [5])

        board[4][4] = HIT
        updated = get_probability_heatmap(board, [5])

        self.assertGreater(updated[4][3], baseline[4][3])

    def test_hit_is_a_hard_constraint_for_a_single_ship(self):
        """
        One ship and one unresolved hit at (4, 4): the ship must cover it,
        which leaves 10 placements (5 horizontal, 5 vertical).

            (3, 4): 4 of 10 (horizontal starts 0..3)
            (4, 3): 4 of 10 (vertical starts 0..3)
            (0, 4): 1 of 10 (horizontal start 0 only)
            (0, 0): impossible
        """
        board = create_empty_board()
        board[4][4] = HIT

        heatmap = get_probability_heatmap(board, [5])

        self.assertAlmostEqual(heatmap[4][3], 4 / 10)
        self.assertAlmostEqual(heatmap[3][4], 4 / 10)
        self.assertAlmostEqual(heatmap[4][0], 1 / 10)
        self.assertEqual(heatmap[0][0], 0.0)
        # The hit cell is already attacked, so it gets no density.
        self.assertEqual(heatmap[4][4], 0.0)

    def test_unresolved_hit_reduces_mass_by_one(self):
        """
        Every valid fleet covers the hit, so one cell of each fleet is
        already attacked. The mass over unshot cells is length - 1.
        """
        board = create_empty_board()
        board[4][4] = HIT

        heatmap = get_probability_heatmap(
            board, STANDARD_FLEET, rng=random.Random(0)
        )
        self.assertAlmostEqual(total_mass(heatmap), sum(STANDARD_FLEET) - 1)


# ---------------------------------------------------------------------------
# 4. Fleet consistency
# ---------------------------------------------------------------------------

class TestFleetConsistency(unittest.TestCase):
    """Behaviour that the old per-ship model could not produce."""

    def test_ships_cannot_overlap_in_a_tight_box(self):
        """
        Two length-2 ships in a 2x2 box can only be two horizontal or two
        vertical ships, so every cell is occupied in every valid fleet.
        Independent scoring would give each cell about 0.5 per ship.
        """
        box = [(0, 0), (1, 0), (0, 1), (1, 1)]
        board = board_with_open_cells(box)

        heatmap = get_probability_heatmap(board, [2, 2])

        for x, y in box:
            self.assertAlmostEqual(heatmap[y][x], 1.0)
        self.assertAlmostEqual(total_mass(heatmap), 4.0)

    def test_overlapping_arrangements_are_rejected(self):
        """
        A ship of length 3 and one of length 2 in a row of five cells.
        Only two fleets are valid (3 left + 2 right, or 2 left + 3 right);
        placing the 3-ship in the middle leaves no room for the 2-ship.
        Every cell is therefore occupied in every valid fleet.
        """
        row = [(x, 0) for x in range(5)]
        board = board_with_open_cells(row)

        heatmap = get_probability_heatmap(board, [3, 2])

        for x, y in row:
            self.assertAlmostEqual(heatmap[y][x], 1.0)

    def test_two_far_apart_hits_need_two_ships(self):
        """
        Hits at (0, 0) and (5, 5) with ships [2, 2]: each hit must be
        covered by a different ship, giving 2 * 4 = 8 distinct fleets.

            (1, 0) and (0, 1): 1/2 each (the two ways to cover (0, 0))
            neighbours of (5, 5): 1/4 each (the four ways to cover it)
            all other cells: impossible
        """
        board = create_empty_board()
        board[0][0] = HIT
        board[5][5] = HIT

        heatmap = get_probability_heatmap(board, [2, 2])

        self.assertAlmostEqual(heatmap[0][1], 1 / 2)
        self.assertAlmostEqual(heatmap[1][0], 1 / 2)
        for x, y in [(4, 5), (6, 5), (5, 4), (5, 6)]:
            self.assertAlmostEqual(heatmap[y][x], 1 / 4)
        self.assertEqual(heatmap[9][9], 0.0)
        self.assertAlmostEqual(total_mass(heatmap), 2.0)

    def test_collinear_hits_extend_the_line(self):
        """
        Hits at (4, 4) and (5, 4) with one length-5 ship: it must be
        horizontal, with starts 1..4. The cells just beyond the line,
        (3, 4) and (6, 4), are the most likely (3 of 4 placements).
        """
        board = create_empty_board()
        board[4][4] = HIT
        board[4][5] = HIT

        heatmap = get_probability_heatmap(board, [5])

        self.assertAlmostEqual(heatmap[4][3], 3 / 4)
        self.assertAlmostEqual(heatmap[4][6], 3 / 4)
        self.assertAlmostEqual(heatmap[4][2], 2 / 4)
        self.assertEqual(heatmap[3][4], 0.0)

    def test_ai_extends_a_line_of_hits(self):
        """After two collinear hits the AI shoots at an end of the line."""
        board = create_empty_board()
        board[4][4] = HIT
        board[4][5] = HIT

        shot = ProbabilityAI(rng=random.Random(0)).choose_shot(board, [5])

        self.assertIn(shot, [(3, 4), (6, 4)])


# ---------------------------------------------------------------------------
# 5. Exactness against an independent oracle
# ---------------------------------------------------------------------------

class TestExactAgainstBruteForce(unittest.TestCase):

    def assert_matches_oracle(self, board, ships, **kwargs):
        expected = brute_force_heatmap(
            board, ships,
            sunk_cells=kwargs.get("sunk_cells", ()),
            prior=kwargs.get("prior", uniform),
        )
        actual = get_probability_heatmap(
            board, ships, max_nodes=FORCE_EXACT, **kwargs
        )
        # The oracle is normalized per fleet; compare mass-weighted maps.
        self.assertLess(max_abs_difference(actual, expected), 1e-9)

    def test_matches_oracle_with_misses(self):
        board = board_with_scattered_misses()
        self.assert_matches_oracle(board, [3, 2])

    def test_matches_oracle_with_a_hit(self):
        board = board_with_scattered_misses(hits=[(3, 2)])
        self.assert_matches_oracle(board, [3, 2])

    def test_matches_oracle_with_equal_length_ships(self):
        """Interchangeable ships must not be double counted."""
        board = board_with_scattered_misses(hits=[(2, 2), (7, 6)])
        self.assert_matches_oracle(board, [2, 2])

    def test_matches_oracle_with_sunk_ship(self):
        """Sunk cells are blocked, and their HITs need no explanation."""
        board = board_with_scattered_misses(hits=[(4, 4), (5, 4)])
        self.assert_matches_oracle(
            board, [3, 2], sunk_cells={(4, 4), (5, 4)}
        )

    def test_matches_oracle_with_non_uniform_prior(self):
        """A prior must weight whole fleets by the product of placements."""

        def prefers_top_row(ship_length, cells, orientation):
            return 3.0 if any(y == 0 for _, y in cells) else 1.0

        board = board_with_scattered_misses()
        self.assert_matches_oracle(board, [3, 2], prior=prefers_top_row)

    def test_custom_prior_is_used(self):
        """
        A prior that forbids vertical ships leaves only the 60 horizontal
        placements of a length-5 ship.
        """

        def horizontal_only(ship_length, cells, orientation):
            return 1.0 if orientation == "H" else 0.0

        heatmap = get_probability_heatmap(
            create_empty_board(), [5], prior=horizontal_only
        )

        self.assertAlmostEqual(heatmap[0][0], 1 / 60)
        self.assertAlmostEqual(total_mass(heatmap), 5.0)

    def test_prior_applies_in_a_multi_ship_fleet(self):
        """
        A prior that forbids vertical ships must hold for every ship of a
        fleet that also has to cover a hit. Checked against the oracle.
        """

        def horizontal_only(ship_length, cells, orientation):
            return 1.0 if orientation == "H" else 0.0

        board = create_empty_board()
        board[4][4] = HIT

        self.assert_matches_oracle(board, [3, 2], prior=horizontal_only)

        # Directly: with horizontal ships only, nothing can be occupied
        # above or below the hit unless the second ship sits there.
        heatmap = get_probability_heatmap(
            board, [3, 2], prior=horizontal_only, max_nodes=FORCE_EXACT
        )
        self.assertAlmostEqual(total_mass(heatmap), 4.0)


# ---------------------------------------------------------------------------
# 6. Sampling mode
# ---------------------------------------------------------------------------

class TestSamplingMode(unittest.TestCase):
    """Tests for the bounded approximation (forced with max_nodes=1)."""

    def test_sampling_is_reproducible_with_a_seed(self):
        board = board_with_scattered_misses(hits=[(3, 2)])

        first = get_probability_heatmap(
            board, [4, 3, 2], max_nodes=FORCE_SAMPLING,
            rng=random.Random(42),
        )
        second = get_probability_heatmap(
            board, [4, 3, 2], max_nodes=FORCE_SAMPLING,
            rng=random.Random(42),
        )
        self.assertEqual(first, second)

    def test_sampling_keeps_the_mass_invariant(self):
        """Each valid sample places every ship, so the mass is exact."""
        board = create_empty_board()
        board[4][4] = HIT

        heatmap = get_probability_heatmap(
            board, STANDARD_FLEET, max_nodes=FORCE_SAMPLING,
            rng=random.Random(1),
        )
        self.assertAlmostEqual(total_mass(heatmap), sum(STANDARD_FLEET) - 1)

    def test_sampling_never_scores_attacked_cells(self):
        board = board_with_scattered_misses(hits=[(3, 2)])

        heatmap = get_probability_heatmap(
            board, [4, 3, 2], max_nodes=FORCE_SAMPLING,
            rng=random.Random(3),
        )

        for y in range(GRID_SIZE):
            for x in range(GRID_SIZE):
                if board[y][x] != EMPTY:
                    self.assertEqual(heatmap[y][x], 0.0)

    def test_sampling_respects_hit_coverage(self):
        """
        With a single ship, a sampled fleet is just one placement. It must
        cover the hit, so cells that no covering placement reaches stay 0.
        """
        board = create_empty_board()
        board[4][4] = HIT

        heatmap = get_probability_heatmap(
            board, [3], max_nodes=FORCE_SAMPLING, rng=random.Random(5)
        )

        self.assertEqual(heatmap[0][0], 0.0)
        self.assertEqual(heatmap[4][8], 0.0)   # too far from (4, 4)
        self.assertAlmostEqual(total_mass(heatmap), 2.0)

    def test_sampling_stays_close_to_the_exact_answer(self):
        """
        With many samples and a fixed seed, the importance-sampled map
        must agree with the exact map. The tolerance is generous: it
        guards against systematic bias, not against ordinary noise.
        """
        board = board_with_scattered_misses(hits=[(3, 2)])
        ships = [4, 3, 2]

        exact = get_probability_heatmap(
            board, ships, max_nodes=FORCE_EXACT
        )
        sampled = get_probability_heatmap(
            board, ships, max_nodes=FORCE_SAMPLING, max_samples=4000,
            rng=random.Random(7),
        )

        self.assertLess(max_abs_difference(sampled, exact), 0.06)

    def test_sampling_has_no_systematic_bias(self):
        """
        Averaging several independent sampled maps must converge on the
        exact map more tightly than any single run is guaranteed to.
        This is the property that distinguishes importance sampling from
        taking the first valid fleet a random search happens to find.
        """
        board = board_with_scattered_misses(hits=[(3, 2)])
        ships = [4, 3, 2]

        exact = get_probability_heatmap(
            board, ships, max_nodes=FORCE_EXACT
        )

        runs = 30
        average = [[0.0] * GRID_SIZE for _ in range(GRID_SIZE)]
        for seed in range(runs):
            sampled = get_probability_heatmap(
                board, ships, max_nodes=FORCE_SAMPLING, max_samples=300,
                rng=random.Random(100 + seed),
            )
            for y in range(GRID_SIZE):
                for x in range(GRID_SIZE):
                    average[y][x] += sampled[y][x] / runs

        self.assertLess(max_abs_difference(average, exact), 0.04)


# ---------------------------------------------------------------------------
# 7. Fallback and interface
# ---------------------------------------------------------------------------

class TestFallbackAndInterface(unittest.TestCase):

    def test_impossible_hit_combination_still_gives_a_heatmap(self):
        """
        Hits at opposite corners cannot both belong to one length-2 ship.
        There is no consistent fleet, so the AI must fall back to the
        independent model instead of returning an empty map.
        """
        board = create_empty_board()
        board[0][0] = HIT
        board[9][9] = HIT

        heatmap = get_probability_heatmap(board, [2])

        self.assertGreater(total_mass(heatmap), 0.0)

    def test_fallback_still_picks_a_legal_shot(self):
        board = create_empty_board()
        board[0][0] = HIT
        board[9][9] = HIT

        shot = ProbabilityAI(rng=random.Random(0)).choose_shot(board, [2])

        self.assertIsNotNone(shot)
        x, y = shot
        self.assertEqual(board[y][x], EMPTY)

    def test_ship_that_cannot_be_placed_does_not_block_the_others(self):
        """
        A length-5 ship has no room in a 2x2 box, which makes the fleet
        impossible. The fallback must still score the length-2 ship.
        """
        box = [(0, 0), (1, 0), (0, 1), (1, 1)]
        board = board_with_open_cells(box)

        shot = ProbabilityAI(rng=random.Random(0)).choose_shot(board, [5, 2])

        self.assertIn(shot, box)

    def test_hit_boost_only_matters_in_the_fallback(self):
        """
        In the fleet model hit coverage is a hard constraint, so
        hit_boost has no effect on a consistent board.
        """
        board = create_empty_board()
        board[4][4] = HIT

        low = get_probability_heatmap(board, [5], hit_boost=1.0)
        high = get_probability_heatmap(board, [5], hit_boost=50.0)

        self.assertEqual(low, high)

    def test_hit_boost_still_works_in_the_fallback(self):
        """On an inconsistent board the old boost is used, so it matters."""
        board = create_empty_board()
        board[0][0] = HIT
        board[9][9] = HIT

        low = get_probability_heatmap(board, [2], hit_boost=1.0)
        high = get_probability_heatmap(board, [2], hit_boost=10.0)

        self.assertGreater(high[0][1], low[0][1])

    def test_constructor_accepts_the_new_options(self):
        ai = ProbabilityAI(
            prior=uniform, hit_boost=5.0, max_nodes=1000,
            max_samples=50, rng=random.Random(0),
        )
        shot = ai.choose_shot(create_empty_board(), STANDARD_FLEET)
        self.assertIsNotNone(shot)

    def test_same_seed_gives_the_same_shot(self):
        board = create_empty_board()
        board[4][4] = HIT

        first = ProbabilityAI(rng=random.Random(9)).choose_shot(
            board, STANDARD_FLEET
        )
        second = ProbabilityAI(rng=random.Random(9)).choose_shot(
            board, STANDARD_FLEET
        )
        self.assertEqual(first, second)


# ---------------------------------------------------------------------------
# Shot selection
# ---------------------------------------------------------------------------

class TestShotSelection(unittest.TestCase):

    def test_ai_selects_an_unattacked_cell(self):
        board = create_empty_board()
        board[0][0] = MISS
        board[0][1] = HIT

        shot = ProbabilityAI(rng=random.Random(0)).choose_shot(board, [5])

        self.assertIsNotNone(shot)
        x, y = shot
        self.assertEqual(board[y][x], EMPTY)

    def test_ai_selects_a_highest_probability_cell(self):
        board = create_empty_board()

        shot = ProbabilityAI(rng=random.Random(0)).choose_shot(board, [5])

        heatmap = get_probability_heatmap(board, [5])
        x, y = shot
        self.assertAlmostEqual(heatmap[y][x], max(max(r) for r in heatmap))

    def test_ai_targets_next_to_a_hit(self):
        """After a hit, the AI shoots at one of its four neighbours."""
        board = create_empty_board()
        board[4][4] = HIT

        x, y = ProbabilityAI(rng=random.Random(0)).choose_shot(board, [5])

        self.assertEqual(abs(x - 4) + abs(y - 4), 1)

    def test_ai_targets_next_to_a_hit_with_a_full_fleet(self):
        """The same holds when the heat map comes from the sampler."""
        board = create_empty_board()
        board[4][4] = HIT

        x, y = ProbabilityAI(rng=random.Random(0)).choose_shot(
            board, STANDARD_FLEET
        )

        self.assertEqual(abs(x - 4) + abs(y - 4), 1)

    def test_no_valid_target_returns_none(self):
        board = [[MISS] * GRID_SIZE for _ in range(GRID_SIZE)]
        self.assertIsNone(ProbabilityAI().choose_shot(board, [5]))

    def test_no_remaining_ships_returns_none(self):
        self.assertIsNone(ProbabilityAI().choose_shot(create_empty_board(), []))


if __name__ == "__main__":
    unittest.main()