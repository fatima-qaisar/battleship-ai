
import random
import config


class HuntTargetAI:

    def __init__(self):
        # Store coordinates of hits belonging to ships not yet sunk.
        self.active_hits = set()

        # Remember the most recent shot so its result can be processed.
        self.last_shot = None

    def choose_shot(self, board_view):
        # First, try to find an un attacked neighbor of an existing hit.
        target_cells = self._get_target_cells(board_view)

        if target_cells:
            self.last_shot = random.choice(target_cells)
            return self.last_shot

        # If there are no active hits, enter hunt mode.
        hunt_cells = []

        for y in range(config.GRID_SIZE):
            for x in range(config.GRID_SIZE):

                # Only consider cells that have not been attacked.
                if board_view[y][x] == config.EMPTY:

                    # Checkerboard pattern improves the chance of
                    # encountering ships during the hunt phase.
                    if (x + y) % 2 == 0:
                        hunt_cells.append((x, y))

        # If no checkerboard cells remain, consider all un attacked cells.
        if not hunt_cells:
            for y in range(config.GRID_SIZE):
                for x in range(config.GRID_SIZE):
                    if board_view[y][x] == config.EMPTY:
                        hunt_cells.append((x, y))

        # No valid targets remain.
        if not hunt_cells:
            self.last_shot = None
            return None

        self.last_shot = random.choice(hunt_cells)
        return self.last_shot

    def _get_target_cells(self, board_view):
        # Ships are straight lines. Once two hits sit next to each other,
        # the ship must continue along that line, so only the two cells at
        # the ends of the run are worth firing at.
        line_cells = self._line_extension_cells(board_view)
        if line_cells:
            return list(line_cells)

        # Otherwise (a single isolated hit) try all four neighbours.
        target_cells = set()

        for x, y in self.active_hits:
            for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if self._is_unshot(board_view, nx, ny):
                    target_cells.add((nx, ny))

        return list(target_cells)

    @staticmethod
    def _is_unshot(board_view, x, y):
        return (
            0 <= x < config.GRID_SIZE
            and 0 <= y < config.GRID_SIZE
            and board_view[y][x] == config.EMPTY
        )

    def _line_extension_cells(self, board_view):
        """Unshot cells at both ends of every straight run of 2+ active hits."""
        cells = set()

        for dx, dy in ((1, 0), (0, 1)):
            for x, y in self.active_hits:
                # Only start from the first hit of a run.
                if (x - dx, y - dy) in self.active_hits:
                    continue
                if (x + dx, y + dy) not in self.active_hits:
                    continue

                ex, ey = x, y
                while (ex + dx, ey + dy) in self.active_hits:
                    ex, ey = ex + dx, ey + dy

                for cx, cy in ((x - dx, y - dy), (ex + dx, ey + dy)):
                    if self._is_unshot(board_view, cx, cy):
                        cells.add((cx, cy))

        return cells

    def record_result(self, result, sunk_cells=None):
        # Update the AI's knowledge using the result of its previous shot.
        if self.last_shot is None:
            return

        if result == "HIT":
            self.active_hits.add(self.last_shot)

        elif result == "SUNK":
            # Include the final hit before clearing the sunk ship's hits.
            self.active_hits.add(self.last_shot)

            # If the game told us exactly which cells sank, use that.
            # (Flood-filling can wrongly remove the hits of a DIFFERENT
            # ship that happens to touch the sunk one.)
            if sunk_cells is not None:
                self.active_hits.difference_update(sunk_cells)
                self.last_shot = None
                return

            # Fallback: find all connected hits belonging to this ship.
            sunk_cells = {self.last_shot}
            pending = [self.last_shot]

            while pending:
                x, y = pending.pop()

                for hx, hy in list(self.active_hits):
                    if abs(hx - x) + abs(hy - y) == 1:
                        if (hx, hy) not in sunk_cells:
                            sunk_cells.add((hx, hy))
                            pending.append((hx, hy))

            # Remove the sunk ship's hits from the active target list.
            self.active_hits.difference_update(sunk_cells)

        # MISS does not create an active target.
        self.last_shot = None
