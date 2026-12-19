
import config


class Board:
    def __init__(self):
        self.grid = [
            [config.EMPTY for _ in range(config.GRID_SIZE)]
            for _ in range(config.GRID_SIZE)
        ]
        self.ships = []

    @staticmethod
    def is_valid_coord(x, y):
        return (
            0 <= x < config.GRID_SIZE
            and 0 <= y < config.GRID_SIZE
        )

    def receive_attack(self, x, y):
        if not self.is_valid_coord(x, y):
            return "INVALID"

        current_square = self.grid[y][x]

        if current_square == config.SHIP:
            self.grid[y][x] = config.HIT

            for ship in self.ships:
                if (x, y) in ship.coordinates:
                    ship.hits += 1

                    if ship.is_sunk():
                        return "SUNK"

                    break

            return "HIT"

        elif current_square == config.EMPTY:
            self.grid[y][x] = config.MISS
            return "MISS"

        return "ALREADY_ATTACKED"

    def get_hidden_board_view(self):
        hidden_grid = []

        for row in self.grid:
            hidden_row = []

            for square in row:
                if square == config.SHIP:
                    hidden_row.append(config.EMPTY)
                else:
                    hidden_row.append(square)

            hidden_grid.append(hidden_row)

        return hidden_grid

    def is_all_sunk(self):
        return not any(
            square == config.SHIP
            for row in self.grid
            for square in row
        )


if __name__ == "__main__":
    board = Board()
    print("Board created successfully.")
    print("Total rows:", len(board.grid))
    print("Total columns:", len(board.grid[0]))
