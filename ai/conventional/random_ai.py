import random
import config


class RandomAI:

    def choose_shot(self, board_view):
        available_cells = []

        # Find all cells that haven't been attacked yet.
        for y in range(config.GRID_SIZE):
            for x in range(config.GRID_SIZE):
                if board_view[y][x] == config.EMPTY:
                    available_cells.append((x, y))

        # No available cells left.
        if not available_cells:
            return None

        # Randomly select one available coordinate.
        return random.choice(available_cells)


if __name__ == "__main__":
    from engine.board import Board
    from engine.ship_placement import place_ships_randomly

    board = Board()
    place_ships_randomly(board)

    ai = RandomAI()
    shots_taken = set()

    # Keep firing until every cell has been attacked
    while len(shots_taken) < config.GRID_SIZE ** 2:
        board_view = board.get_hidden_board_view()
        shot = ai.choose_shot(board_view)

        if shot is None:
            print("TEST FAILED: AI stopped before board exhaustion.")
            break

        if shot in shots_taken:
            print("TEST FAILED: Repeated shot:", shot)
            break

        shots_taken.add(shot)

        result = board.receive_attack(*shot)


    else:
        print("TEST PASSED!")
        print("Total unique shots:", len(shots_taken))
        print("All cells attacked:", len(shots_taken) == config.GRID_SIZE ** 2)