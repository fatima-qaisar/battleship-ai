
import tkinter as tk

import config
from engine.ship_placement import can_place_ship
from . import styles


class BoardView:

    CELL = 38
    LEFT = 32
    TOP = 30

    def __init__(self, ui):
        self.ui = ui
        self.canvases = {}
        self.hovered_cells = {}

    def create_grid(self, parent, board_type):
        size = self.CELL * config.GRID_SIZE

        canvas = tk.Canvas(
            parent,
            width=size + self.LEFT + 8,
            height=size + self.TOP + 8,
            bg=styles.PANEL,
            highlightthickness=0,
            cursor="crosshair"
        )

        canvas.pack(padx=8, pady=8)

        self.canvases[board_type] = canvas
        self.hovered_cells[board_type] = None

        canvas.bind(
            "<Button-1>",
            lambda event, kind=board_type:
                self._on_click(event, kind)
        )

        canvas.bind(
            "<Motion>",
            lambda event, kind=board_type:
                self._on_motion(event, kind)
        )

        canvas.bind(
            "<Leave>",
            lambda event, kind=board_type:
                self._on_leave(kind)
        )

        return canvas

    def _cell_from_event(self, event):
        x = (event.x - self.LEFT) // self.CELL
        y = (event.y - self.TOP) // self.CELL

        if (
            0 <= x < config.GRID_SIZE
            and 0 <= y < config.GRID_SIZE
        ):
            return x, y

        return None

    def _on_click(self, event, board_type):
        cell = self._cell_from_event(event)

        if cell is None:
            return

        x, y = cell

        if board_type == "PLAYER":
            self.ui.on_player_board_click(x, y)
        else:
            self.ui.on_player_click(x, y)

    def _on_motion(self, event, board_type):
        cell = self._cell_from_event(event)

        if self.hovered_cells[board_type] == cell:
            return

        self.hovered_cells[board_type] = cell
        self.refresh()

    def _on_leave(self, board_type):
        self.hovered_cells[board_type] = None
        self.refresh()

    def _cell_bounds(self, x, y):
        x0 = self.LEFT + x * self.CELL
        y0 = self.TOP + y * self.CELL

        return (
            x0,
            y0,
            x0 + self.CELL,
            y0 + self.CELL
        )

    def _draw_base(self, canvas):
        canvas.delete("all")

        # Column labels.
        for x in range(config.GRID_SIZE):
            cx = self.LEFT + x * self.CELL + self.CELL / 2

            canvas.create_text(
                cx,
                15,
                text=chr(ord("A") + x),
                fill=styles.TEXT,
                font=("Arial", 9, "bold")
            )

        # Row labels.
        for y in range(config.GRID_SIZE):
            cy = self.TOP + y * self.CELL + self.CELL / 2

            canvas.create_text(
                15,
                cy,
                text=str(y + 1),
                fill=styles.TEXT,
                font=("Arial", 9, "bold")
            )

        # Water cells.
        for y in range(config.GRID_SIZE):
            for x in range(config.GRID_SIZE):
                x0, y0, x1, y1 = self._cell_bounds(x, y)

                fill = (
                    styles.WATER
                    if (x + y) % 2 == 0
                    else styles.WATER_ALT
                )

                canvas.create_rectangle(
                    x0 + 1,
                    y0 + 1,
                    x1 - 1,
                    y1 - 1,
                    fill=fill,
                    outline=styles.WATER_LINE,
                    width=1
                )

    def _draw_ship_cell(self, canvas, x, y):
        x0, y0, x1, y1 = self._cell_bounds(x, y)

        canvas.create_rectangle(
            x0 + 3,
            y0 + 3,
            x1 - 3,
            y1 - 3,
            fill=styles.SHIP,
            outline=styles.SHIP_EDGE,
            width=2
        )

    def _draw_marker(self, canvas, x, y, result):
        x0, y0, x1, y1 = self._cell_bounds(x, y)

        if result == "HIT":
            canvas.create_rectangle(
                x0 + 2, y0 + 2,
                x1 - 2, y1 - 2,
                fill=styles.HIT_CELL,
                outline="#FFFFFF",
                width=1
            )

        elif result == "MISS":
            canvas.create_rectangle(
                x0 + 2, y0 + 2,
                x1 - 2, y1 - 2,
                fill=styles.MISS_CELL,
                outline=styles.WATER_LINE,
                width=1
            )

            cx = (x0 + x1) / 2
            cy = (y0 + y1) / 2

            canvas.create_oval(
                cx - 3, cy - 3,
                cx + 3, cy + 3,
                fill=styles.MISS_DOT,
                outline=""
            )

    def _draw_placement_preview(self, canvas):
        if not self.ui.placing_ships:
            return

        cell = self.hovered_cells["PLAYER"]

        if cell is None:
            return

        if self.ui.current_ship_index >= len(self.ui.ships_to_place):
            return

        x, y = cell

        name, length = self.ui.ships_to_place[
            self.ui.current_ship_index
        ]

        orientation = self.ui.placement_orientation

        valid = can_place_ship(
            self.ui.game.player_board,
            length,
            x,
            y,
            orientation
        )

        preview_color = (
            styles.VALID if valid else styles.INVALID
        )

        for i in range(length):
            px = x + i if orientation == "H" else x
            py = y if orientation == "H" else y + i

            if not (
                0 <= px < config.GRID_SIZE
                and 0 <= py < config.GRID_SIZE
            ):
                continue

            x0, y0, x1, y1 = self._cell_bounds(px, py)

            canvas.create_rectangle(
                x0 + 3,
                y0 + 3,
                x1 - 3,
                y1 - 3,
                fill=preview_color,
                outline=styles.PANEL,
                width=2
            )

    def _draw_board(self, board_type):
        canvas = self.canvases[board_type]
        self._draw_base(canvas)

        if board_type == "PLAYER":
            board = self.ui.game.player_board
            shots = self.ui.ai_shots
        else:
            board = self.ui.game.ai_board
            shots = self.ui.player_shots

        # Find every coordinate belonging to a sunk ship.
        sunk_cells = {
            (x, y)
            for ship in board.ships
            if ship.is_sunk()
            for x, y in ship.coordinates
        }

        # Draw visible ships.
        for ship in board.ships:
            if board_type == "PLAYER" or ship.is_sunk():

                for x, y in ship.coordinates:

                    x0, y0, x1, y1 = self._cell_bounds(x, y)

                    if ship.is_sunk():
                        fill = styles.SUNK_CELL
                        outline = styles.SUNK_EDGE
                    else:
                        fill = styles.SHIP
                        outline = styles.SHIP_EDGE

                    canvas.create_rectangle(
                        x0 + 3, y0 + 3,
                        x1 - 3, y1 - 3,
                        fill=fill,
                        outline=outline,
                        width=2
                    )

        # Draw attack results.
        for (x, y), result in shots.items():

            # The whole sunk ship is already maroon.
            if (x, y) in sunk_cells:
                continue

            self._draw_marker(canvas, x, y, result)

        # Keep the placement preview on top.
        if board_type == "PLAYER":
            self._draw_placement_preview(canvas)

    def refresh(self):
        for board_type in self.canvases:
            self._draw_board(board_type)

        player_remaining = sum(
            1 for ship in self.ui.game.player_board.ships
            if not ship.is_sunk()
        )

        ai_remaining = sum(
            1 for ship in self.ui.game.ai_board.ships
            if not ship.is_sunk()
        )

        self.ui.ships_label.config(
            text=(
                f"Your Ships Remaining: {player_remaining}  |  "
                f"Enemy Ships Remaining: {ai_remaining}"
            )
        )


