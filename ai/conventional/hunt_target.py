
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
        # Collect un attacked cells directly adjacent to active hits.
        target_cells = set()

        for x, y in self.active_hits:

            # Check the four orthogonal neighboring cells.
            neighbors = [
                (x + 1, y),
                (x - 1, y),
                (x, y + 1),
                (x, y - 1)
            ]

            for nx, ny in neighbors:

                # Ignore coordinates outside the board.
                if not (0 <= nx < config.GRID_SIZE):
                    continue

                if not (0 <= ny < config.GRID_SIZE):
                    continue

                # Only add cells that have not already been attacked.
                if board_view[ny][nx] == config.EMPTY:
                    target_cells.add((nx, ny))

        return list(target_cells)

    def record_result(self, result):
        # Update the AI's knowledge using the result of its previous shot.
        if self.last_shot is None:
            return

        if result == "HIT":
            self.active_hits.add(self.last_shot)

        elif result == "SUNK":
            # Include the final hit before clearing the sunk ship's hits.
            self.active_hits.add(self.last_shot)

            # Find all connected hits belonging to this ship.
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
