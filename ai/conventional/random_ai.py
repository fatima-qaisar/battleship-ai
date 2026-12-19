
import random
import config


class RandomAI:

    def choose_shot(self, board_view):
        # Store all cells that have not been attacked yet.
        available_cells = []

        # Traverse the board row by row.
        for y in range(config.GRID_SIZE):
            for x in range(config.GRID_SIZE):

                # EMPTY cells are valid targets because they are un attacked.
                if board_view[y][x] == config.EMPTY:
                    available_cells.append((x, y))

        # Return None if no valid targets remain.
        if not available_cells:
            return None

        # Randomly choose one of the available coordinates.
        return random.choice(available_cells)


if __name__ == "__main__":
    # Create a board and randomly place ships for testing.
    from engine.board import Board
    from engine.ship_placement import place_ships_randomly

    board = Board()
    place_ships_randomly(board)

    ai = RandomAI()

    # Keep track of coordinates already attacked by the AI.
    shots_taken = set()

    # Continue firing until every cell has been attacked.
    while len(shots_taken) < config.GRID_SIZE ** 2:

        # Get the board view without revealing unhit ships.
        board_view = board.get_hidden_board_view()

        # Ask the AI to select its next target.
        shot = ai.choose_shot(board_view)

        # The AI should not stop while un attacked cells remain.
        if shot is None:
            print("TEST FAILED: AI stopped before board exhaustion.")
            break

        # Ensure the AI never selects the same coordinate twice.
        if shot in shots_taken:
            print("TEST FAILED: Repeated shot:", shot)
            break

        # Record the shot and apply it to the board.
        shots_taken.add(shot)
        result = board.receive_attack(*shot)

    else:
        # The loop completed without encountering a failure.
        print("TEST PASSED!")
        print("Total unique shots:", len(shots_taken))
        print(
            "All cells attacked:",
            len(shots_taken) == config.GRID_SIZE ** 2
        )
