import config

class Board:
    def __init__(self):
        # self is attached to give access of this grid to all functions.
        # it is used to refer to this specific instance of the class Board.
        # eg. in the game, there will be the human board and AI board.
        # # At human's turn, self means human's board and at AI's turn, self means AI's board.
        self.grid = []

        # create a grid of 10 x 10 and assign them all 0(which means EMPTY)
        for row in range(config.GRID_SIZE):
                new_row = []
                for col in range(config.GRID_SIZE):
                    new_row.append(config.EMPTY)
                self.grid.append(new_row)

        # List for storing ships
        self.ships = []

    # Method for checking if coordinates(x, y) are from 0 - 9(fall within the grid size)
    @staticmethod
    def is_valid_coord(x, y):
        if 0 <= x < config.GRID_SIZE and 0 <= y < config.GRID_SIZE:
            return True
        else:
            return False

    # What happens when a block is attacked.
    # First, check if coordinate is valid. Then decide on HIT and MISS.
    def receive_attack(self, x, y):
        if not self.is_valid_coord(x, y):
            return "INVALID"

        # Python grids are structured (row, columns). The row number is chosen first, then the column.
        current_square = self.grid[y][x]

        if current_square == config.SHIP:
            self.grid[y][x] = config.HIT

            for ship in self.ships:
                if (x, y) in ship.coordinates:
                    ship.hits += 1

                    if ship.is_sunk():
                        return "SUNK"

                    return "HIT"
                
        elif current_square == config.EMPTY:
            self.grid[y][x] = config.MISS
            return "MISS"
        else:
            return "ALREADY_ATTACKED"

    # Another grid that covers our original grid so opponent can't see where our ships are.
    #
    def get_hidden_board_view(self):
        hidden_grid = []

        # Copy the original grid into a new grid.
        for row in range(config.GRID_SIZE):
            new_row = []
            for col in range(config.GRID_SIZE):
                square = self.grid[row][col]

                # If there is a SHIP in original grid, pretend it's EMPTY In new grid.
                if square == config.SHIP:
                    new_row.append(config.EMPTY)
                else:
                    new_row.append(square)
            hidden_grid.append(new_row)
        return hidden_grid

    # Iterate through the entire grid and look for a block that has SHIP. If even one SHIP exists, the method returns false.
    def is_all_sunk(self):
        for row in range(config.GRID_SIZE):
            for col in range(config.GRID_SIZE):
                if self.grid[row][col] == config.SHIP:
                    return False
        return True


# Test 1: Board created.
#Status: Pass.
if __name__ == "__main__":
    board = Board()
    print("Board created successfully. Total rows:", (len(board.grid)))