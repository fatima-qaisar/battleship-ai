"""
Unit tests for the probability-density Battleship AI.

These tests protect four things:
    1. Placement enumeration  - every legal ship position is generated once.
    2. Heat map mathematics   - values, total mass, and normalization are exact.
    3. Evidence handling      - misses, sunk ships, and hits change the
                                probabilities in the correct direction.
    4. Extension points       - the `prior` and `hit_boost` parameters, which
                                the opponent model will rely on, really work.

Board coordinates:
    Boards are indexed board[y][x]; shots and cells are (x, y) tuples.

How to run (from the project root, so that the imports resolve):
    python -m unittest -v
"""

import unittest

from ai.conventional.probability import (
    enumerate_placements,
    get_probability_heatmap,
    ProbabilityAI
)
from config import GRID_SIZE, EMPTY, MISS, HIT


# The standard fleet used for multi-ship tests.
# Update this list if your config.FLEET uses different ship lengths.
STANDARD_FLEET = [5, 4, 3, 3, 2]


def create_empty_board():
    """Create a board with every cell initially un-attacked."""
    return [
        [EMPTY for _ in range(GRID_SIZE)]
        for _ in range(GRID_SIZE)
    ]


def total_mass(heatmap):
    """Return the sum of every value in a heat map."""
    return sum(sum(row) for row in heatmap)


class TestPlacementEnumeration(unittest.TestCase):
    """Tests for enumerate_placements()."""

    def test_placement_count(self):
        """
        A length-5 ship has 120 legal placements on a 10x10 board.

        Each orientation allows 6 starting positions along the ship's axis
        and 10 along the other axis: 2 * 6 * 10 = 120.
        """
        placements = list(enumerate_placements(5, GRID_SIZE))
        self.assertEqual(len(placements), 120)

    def test_single_cell_ship_placement_count(self):
        """
        A length-1 ship has exactly 100 placements.

        Horizontal and vertical placements of a one-cell ship are the same
        placement, so only one orientation may be generated. Counting both
        would double the probability of every cell.
        """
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


class TestHeatmapMathematics(unittest.TestCase):
    """Tests for the exact numerical values produced by the heat map."""

    def test_heatmap_on_empty_board(self):
        """
        Check the expected probability values on an untouched board.

        With a uniform prior, a cell's value is simply
        (placements covering the cell) / (all placements).
        """
        board = create_empty_board()

        heatmap = get_probability_heatmap(board, [5])

        # A corner belongs to only 2 of the 120 legal placements
        # (one horizontal, one vertical).
        self.assertAlmostEqual(heatmap[0][0], 2 / 120)

        # One of the four central cells, (4, 4), belongs to 10 of the
        # 120 legal placements (5 horizontal, 5 vertical).
        self.assertAlmostEqual(heatmap[4][4], 10 / 120)

        # Each placement distributes `length` cells of probability, so the
        # total mass should equal the ship's length.
        self.assertAlmostEqual(total_mass(heatmap), 5.0)

    def test_total_mass_equals_total_ship_length(self):
        """
        The total mass equals the sum of all remaining ship lengths.

        Using the whole fleet also confirms that ships with the same
        length (two 3-cell ships) are each counted separately.
        """
        board = create_empty_board()

        heatmap = get_probability_heatmap(board, STANDARD_FLEET)

        self.assertAlmostEqual(total_mass(heatmap), sum(STANDARD_FLEET))

    def test_normalized_heatmap_sums_to_one(self):
        """A normalized heat map is a probability distribution over shots."""
        board = create_empty_board()

        heatmap = get_probability_heatmap(
            board, [5], normalize=True
        )

        self.assertAlmostEqual(total_mass(heatmap), 1.0)


class TestEvidenceHandling(unittest.TestCase):
    """Tests that shots already taken change the probabilities correctly."""

    def test_miss_eliminates_placements(self):
        """
        A ship placement cannot cover a cell where a shot missed.

        Checking that the missed cell itself is zero is not enough, because
        attacked cells never receive density anyway. Instead, we check a
        neighbouring cell whose probability only changes if the
        placements through the miss are really discarded.
        """
        board = create_empty_board()
        board[0][0] = MISS

        heatmap = get_probability_heatmap(board, [5])

        # The attacked cell itself is never a candidate.
        self.assertEqual(heatmap[0][0], 0.0)

        # Before the miss, 2 of the 120 placements covered (0, 0), so
        # 118 placements remain. The cell at x=1, y=0 was covered by 3
        # placements (2 horizontal, 1 vertical); one horizontal placement
        # also covered (0, 0) and is discarded, leaving 2 of 118.
        self.assertAlmostEqual(heatmap[0][1], 2 / 118)

    def test_sunk_cells_are_excluded(self):
        """Already-sunk ship cells must not be considered for new placements."""
        board = create_empty_board()
        sunk_cells = {(0, 0)}

        heatmap = get_probability_heatmap(
            board, [5], sunk_cells=sunk_cells
        )

        self.assertEqual(heatmap[0][0], 0.0)

    def test_sunk_hits_do_not_attract_shots(self):
        """
        Hits belonging to a sunk ship must not boost neighbouring cells.

        In a real game a sunk ship's cells are marked HIT on the board.
        Without the `sunk_cells` information, the AI would believe that
        another ship is hiding next to them.
        """
        board = create_empty_board()
        board[4][4] = HIT

        # Treating the hit as an unsunk hit boosts its neighbours...
        unsunk = get_probability_heatmap(board, [5])

        # ...but treating it as part of a sunk ship must not.
        sunk = get_probability_heatmap(board, [5], sunk_cells={(4, 4)})

        self.assertLess(sunk[4][3], unsunk[4][3])

    def test_hit_increases_neighbour_probability(self):
        """Placements covering an existing hit receive a higher weight."""
        board = create_empty_board()

        baseline = get_probability_heatmap(board, [5])

        # Mark the cell at x=4, y=4 as a hit.
        board[4][4] = HIT

        updated = get_probability_heatmap(board, [5])

        # A neighbouring cell should become more likely to contain a ship.
        self.assertGreater(updated[4][3], baseline[4][3])

    def test_hit_boost_of_one_has_no_effect(self):
        """
        With hit_boost = 1.0, a hit gives no extra weight to placements.

        The result should then match an empty board for any unshot cell.
        This isolates the boost multiplier from the rest of the logic.
        """
        board = create_empty_board()
        board[4][4] = HIT

        flat = get_probability_heatmap(board, [5], hit_boost=1.0)

        # The cell at x=3, y=4 is covered by 9 of the 120 placements
        # (4 horizontal, 5 vertical), and none of them are discarded.
        self.assertAlmostEqual(flat[4][3], 9 / 120)


class TestPriorHook(unittest.TestCase):
    """Tests for the extension point used by opponent modeling."""

    def test_custom_prior_is_used(self):
        """
        A custom prior must change the heat map.

        The opponent model will work by supplying its own prior function,
        so this test protects that interface. Here the prior forbids
        vertical ships, leaving only the 60 horizontal placements.
        """

        def horizontal_only(ship_length, cells, orientation):
            return 1.0 if orientation == "H" else 0.0

        board = create_empty_board()

        heatmap = get_probability_heatmap(
            board, [5], prior=horizontal_only
        )

        # A corner is covered by only 1 of the 60 horizontal placements.
        self.assertAlmostEqual(heatmap[0][0], 1 / 60)

        # Probability mass must still equal the ship's length.
        self.assertAlmostEqual(total_mass(heatmap), 5.0)


class TestShotSelection(unittest.TestCase):
    """Tests for ProbabilityAI.choose_shot()."""

    def test_ai_selects_an_unattacked_cell(self):
        """The AI must never select a cell that has already been attacked."""
        board = create_empty_board()
        board[0][0] = MISS
        board[0][1] = HIT

        ai = ProbabilityAI()
        shot = ai.choose_shot(board, [5])

        self.assertIsNotNone(shot)

        x, y = shot
        self.assertEqual(board[y][x], EMPTY)

    def test_ai_selects_a_highest_probability_cell(self):
        """
        The AI should choose a cell with the maximum heat map value.

        Many cells tie on an empty board, so this checks the selection
        rule only; test_ai_targets_next_to_a_hit checks the behaviour.
        """
        board = create_empty_board()

        ai = ProbabilityAI()
        shot = ai.choose_shot(board, [5])

        heatmap = get_probability_heatmap(board, [5])
        x, y = shot

        maximum = max(max(row) for row in heatmap)

        self.assertAlmostEqual(heatmap[y][x], maximum)

    def test_ai_targets_next_to_a_hit(self):
        """
        After a hit, the AI should shoot at one of the hit's neighbours.

        This confirms that hunt mode becomes target mode through the
        hit boost, with no separate targeting code.
        """
        board = create_empty_board()
        board[4][4] = HIT

        x, y = ProbabilityAI().choose_shot(board, [5])

        # Manhattan distance 1 means directly above, below, left, or right.
        self.assertEqual(abs(x - 4) + abs(y - 4), 1)

    def test_no_valid_target_returns_none(self):
        """When every cell has been attacked, no shot can be chosen."""
        board = [[MISS] * GRID_SIZE for _ in range(GRID_SIZE)]

        self.assertIsNone(ProbabilityAI().choose_shot(board, [5]))


if __name__ == "__main__":
    unittest.main()