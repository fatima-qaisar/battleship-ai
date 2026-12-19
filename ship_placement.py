
import random
import config


class Ship:
    def __init__(self, name, length):
        self.name = name
        self.length = length
        self.coordinates = []
        self.hits = 0

    def is_sunk(self):
        return self.hits >= self.length


def can_place_ship(board, length, x, y, orientation):
    if orientation not in ("H", "V"):
        return False

    for i in range(length):
        if orientation == "H":
            check_x = x + i
            check_y = y
        else:
            check_x = x
            check_y = y + i

        if not board.is_valid_coord(check_x, check_y):
            return False

        if board.grid[check_y][check_x] != config.EMPTY:
            return False

    return True


def place_ship(board, ship, x, y, orientation):
    if not can_place_ship(
        board,
        ship.length,
        x,
        y,
        orientation
    ):
        return False

    ship.coordinates = []

    for i in range(ship.length):
        if orientation == "H":
            place_x = x + i
            place_y = y
        else:
            place_x = x
            place_y = y + i

        board.grid[place_y][place_x] = config.SHIP
        ship.coordinates.append((place_x, place_y))

    board.ships.append(ship)
    return True


def place_ships_randomly(board):
    for ship_name, length in config.FLEET.items():
        placed = False

        while not placed:
            x = random.randint(0, config.GRID_SIZE - 1)
            y = random.randint(0, config.GRID_SIZE - 1)
            orientation = random.choice(("H", "V"))

            if can_place_ship(
                board,
                length,
                x,
                y,
                orientation
            ):
                new_ship = Ship(ship_name, length)

                placed = place_ship(
                    board,
                    new_ship,
                    x,
                    y,
                    orientation
                )


if __name__ == "__main__":
    from board import Board

    test_board = Board()
    place_ships_randomly(test_board)

    print("Random placement completed.")
    print("Ships placed:", len(test_board.ships))

    for ship in test_board.ships:
        print(
            f"{ship.name} (length {ship.length}): "
            f"{ship.coordinates}"
        )
