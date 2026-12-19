import random
import config

class Ship:
    def __init__(self, name, length):
        self.name = name
        self.length = length
        self.coordinates = []
        self.hits = 0

    # A ship sinks if it has taken as many hits as its length.
    def is_sunk(self):
        return self.hits >= self.length


# Checks is a ship can be placed on a specific block
def can_place_ship(board, length, x, y, orientation):
    for i in range(length):
        # If ship is placed horizontally, we add its length to its starting position x
        if orientation == 'H':
            check_x = x + i
            check_y = y
        else:
            # if vertical, we add its length to y
            check_x = x
            check_y = y + i

        # Check if the chosen blocks is a within the grid
        if not board.is_valid_coord(check_x, check_y):
            return False

        # check if there is already a ship at that coordinate
        if board.grid[check_y][check_x] != config.EMPTY:
            return False

    # Ship can be placed.
    return True

def place_ship(board, ship, x, y, orientation):
    for i in range(ship.length):
        if orientation == 'H':
            place_x = x + i
            place_y = y
        else:
            place_x = x
            place_y = y + i

        # Mark EMPTY as having a SHIP
        board.grid[place_y][place_x] = config.SHIP

        ship.coordinates.append((place_x, place_y))

    board.ships.append(ship)

def place_ships_randomly(board):
    # loop through FLEET in config and places them randomly on the grid
    for ship_name, length in config.FLEET.items():
        placed = False

        while not placed:
            # picking random rows, columns and orientation and checking if they are valid coordinates for ship placement.
            x = random.randint(0, config.GRID_SIZE - 1)
            y = random.randint(0, config.GRID_SIZE - 1)
            orientation = random.choice(['H', 'V'])

            # checking if ship can be placed there
            if can_place_ship(board, length, x, y, orientation):
                new_ship = Ship(ship_name, length)
                # if true, places the ship there
                place_ship(board, new_ship, x, y, orientation)
                placed = True # loop breaks

# Test 2: Ship Placed.
# Status: Pass.
if __name__ == "__main__":
    from engine.board import Board

    test_board = Board()
    place_ships_randomly(test_board)

    print("Random placement completed. Ships placed:", len(test_board.ships))
    for s in test_board.ships:
        print(f" - {s.name} (length{s.length}) at {s.coordinates}")
