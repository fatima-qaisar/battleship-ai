
import random
import config

from .ship import Ship


# Checks if a ship can be placed on a specific block.
def can_place_ship(board, length, x, y, orientation):

    # Make sure the orientation is valid.
    if orientation not in ("H", "V"):
        return False

    for i in range(length):

        # If ship is placed horizontally, we add its length to its starting position x.
        if orientation == "H":
            check_x = x + i
            check_y = y
        else:
            # If vertical, we add its length to y.
            check_x = x
            check_y = y + i

        # Check if the chosen blocks are within the grid.
        if not board.is_valid_coord(check_x, check_y):
            return False

        # Check if there is already a ship at that coordinate.
        if board.grid[check_y][check_x] != config.EMPTY:
            return False

    # Ship can be placed.
    return True


def place_ship(board, ship, x, y, orientation):

    # Validate placement before modifying the board.
    if not can_place_ship(
        board,
        ship.length,
        x,
        y,
        orientation
    ):
        return False

    # Reset coordinates before placing the ship.
    ship.coordinates = []

    for i in range(ship.length):
        if orientation == "H":
            place_x = x + i
            place_y = y
        else:
            place_x = x
            place_y = y + i

        # Mark EMPTY as having a SHIP.
        board.grid[place_y][place_x] = config.SHIP

        # Store the coordinates occupied by the ship.
        ship.coordinates.append((place_x, place_y))

    # Add the placed ship to the board's ship list.
    board.ships.append(ship)

    # Return True if placement was successful.
    return True


def place_ships_randomly(board):

    # Loop through FLEET in config and place ships randomly on the grid.
    for ship_name, length in config.FLEET.items():
        placed = False

        while not placed:

            # Pick random rows, columns and orientation.
            x = random.randint(0, config.GRID_SIZE - 1)
            y = random.randint(0, config.GRID_SIZE - 1)
            orientation = random.choice(("H", "V"))

            # Check if the ship can be placed there.
            if can_place_ship(board, length, x, y, orientation):
                new_ship = Ship(ship_name, length)

                # Place the ship and update the status.
                placed = place_ship(
                    board,
                    new_ship,
                    x,
                    y,
                    orientation
                )
