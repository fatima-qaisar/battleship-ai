"""
Public information an attacker is allowed to know about a board.

In real Battleship the attacker never sees where unhit ships are, but
IS told (a) which shots hit/missed and (b) when a ship has been sunk.
These helpers expose exactly that and nothing more, so every AI strategy
stays "fair" (no peeking at hidden SHIP cells).

Coordinates are (x, y) = (column, row); grids are indexed grid[y][x].
"""

import config


def remaining_lengths(board):
    """Lengths of the enemy ships that are not sunk yet."""
    ships = getattr(board, "ships", [])
    if not ships:
        return list(config.FLEET.values())
    return [ship.length for ship in ships if not ship.is_sunk()]


def sunk_cells(board):
    """Every cell that belongs to a ship that has already been sunk."""
    cells = set()
    for ship in getattr(board, "ships", []):
        if ship.is_sunk():
            cells.update(ship.coordinates)
    return cells


def active_hits(board, view):
    """HIT cells belonging to ships that are NOT sunk yet (still worth chasing)."""
    sunk = sunk_cells(board)
    return {
        (x, y)
        for y in range(config.GRID_SIZE)
        for x in range(config.GRID_SIZE)
        if view[y][x] == config.HIT and (x, y) not in sunk
    }
