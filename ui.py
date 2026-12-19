import tkinter as tk
from tkinter import messagebox
import random

import config
from game import Game
from player_history import save_match_data
from ship_placement import Ship, place_ships_randomly, can_place_ship, place_ship


class BattleshipUI:

    def __init__(self, root, ai_move_fn=None):
        self.root = root
        self.root.title("Battleship AI")

        self.ai_move_fn = ai_move_fn
        ai_place_fn = getattr(ai_move_fn, "place_ships", None)

        # Game setup
        self.game = Game(
            ai_place_ships_fn=ai_place_fn,
            manual_player_placement=True
        )

        self.player_shots = {}
        self.ai_shots = {}

        # Placement state
        self.placing_ships = True
        self.current_ship_index = 0
        self.placement_orientation = "H"

        self.ships_to_place = list(config.FLEET.items())

        # Prevent saving the same completed match more than once
        self.match_recorded = False

        # -------------------- Status --------------------

        self.status_label = tk.Label(
            root,
            text="Place your ships on Your Fleet.",
            font=("Arial", 12, "bold")
        )
        self.status_label.pack(pady=10)

        self.ships_label = tk.Label(
            root,
            text="Your Ships: 5 | Enemy Ships: 5",
            font=("Arial", 10, "bold")
        )
        self.ships_label.pack(pady=5)

        # -------------------- Boards --------------------

        boards_frame = tk.Frame(root)
        boards_frame.pack(padx=15, pady=5)

        player_frame = tk.LabelFrame(
            boards_frame,
            text="Your Fleet",
            font=("Arial", 10, "bold")
        )
        player_frame.grid(row=0, column=0, padx=15)

        ai_frame = tk.LabelFrame(
            boards_frame,
            text="Enemy Waters",
            font=("Arial", 10, "bold")
        )
        ai_frame.grid(row=0, column=1, padx=15)

        self.player_buttons = self._create_grid(
            player_frame,
            "PLAYER"
        )

        self.ai_buttons = self._create_grid(
            ai_frame,
            "AI"
        )

        # -------------------- Placement Controls --------------------

        placement_controls = tk.Frame(root)
        placement_controls.pack(pady=5)

        self.rotate_btn = tk.Button(
            placement_controls,
            text="Orientation: Horizontal (R)",
            command=self.toggle_orientation,
            width=24
        )
        self.rotate_btn.pack(side=tk.LEFT, padx=5)

        self.random_btn = tk.Button(
            placement_controls,
            text="Randomize My Ships",
            command=self.randomize_player_ships,
            width=18
        )
        self.random_btn.pack(side=tk.LEFT, padx=5)

        self.root.bind(
            "<r>",
            lambda event: self.toggle_orientation()
        )
        self.root.bind(
            "<R>",
            lambda event: self.toggle_orientation()
        )

        # -------------------- Game Controls --------------------

        controls = tk.Frame(root)
        controls.pack(pady=10)

        tk.Button(
            controls,
            text="New Game",
            command=self.reset_game,
            width=12
        ).pack(side=tk.LEFT, padx=5)

        tk.Button(
            controls,
            text="Save Game",
            command=self.save_game,
            width=12
        ).pack(side=tk.LEFT, padx=5)

        tk.Button(
            controls,
            text="Load Game",
            command=self.load_game,
            width=12
        ).pack(side=tk.LEFT, padx=5)

        self.update_placement_status()
        self.refresh_boards()

    # =========================================================
    # GRID CREATION
    # =========================================================

    def _create_grid(self, parent, board_type):

        buttons = []

        for y in range(config.GRID_SIZE):
            row_buttons = []

            for x in range(config.GRID_SIZE):

                if board_type == "PLAYER":
                    command = (
                        lambda cx=x, cy=y:
                        self.on_player_board_click(cx, cy)
                    )
                else:
                    command = (
                        lambda cx=x, cy=y:
                        self.on_player_click(cx, cy)
                    )

                btn = tk.Button(
                    parent,
                    text="",
                    width=3,
                    height=1,
                    bg="lightblue",
                    command=command
                )

                btn.grid(
                    row=y,
                    column=x,
                    padx=1,
                    pady=1
                )

                row_buttons.append(btn)

            buttons.append(row_buttons)

        return buttons

    # =========================================================
    # SHIP PLACEMENT
    # =========================================================

    def toggle_orientation(self):

        if not self.placing_ships:
            return

        if self.current_ship_index >= len(self.ships_to_place):
            return

        self.placement_orientation = (
            "V" if self.placement_orientation == "H" else "H"
        )

        orientation = (
            "Horizontal"
            if self.placement_orientation == "H"
            else "Vertical"
        )

        self.rotate_btn.config(
            text=f"Orientation: {orientation} (R)"
        )

        self.update_placement_status()

    def update_placement_status(self):

        if not self.placing_ships:
            return

        if self.current_ship_index < len(self.ships_to_place):

            name, length = self.ships_to_place[
                self.current_ship_index
            ]

            orientation = (
                "Horizontal"
                if self.placement_orientation == "H"
                else "Vertical"
            )

            self.status_label.config(
                text=(
                    f"Place your {name} "
                    f"(size {length}, {orientation})"
                )
            )

    def on_player_board_click(self, x, y):

        if not self.placing_ships:
            return

        if self.current_ship_index >= len(self.ships_to_place):
            return

        name, length = self.ships_to_place[
            self.current_ship_index
        ]

        if not can_place_ship(
            self.game.player_board,
            length,
            x,
            y,
            self.placement_orientation
        ):
            self.status_label.config(
                text=f"Cannot place {name} there. Try another position."
            )
            return

        ship = Ship(name, length)

        place_ship(
            self.game.player_board,
            ship,
            x,
            y,
            self.placement_orientation
        )

        self.current_ship_index += 1

        if self.current_ship_index == len(self.ships_to_place):
            self.finish_placement()
        else:
            self.update_placement_status()
            self.refresh_boards()

    def randomize_player_ships(self):

        if not self.placing_ships:
            return

        # Clear the existing player fleet
        self.game.player_board.grid = [
            [config.EMPTY for _ in range(config.GRID_SIZE)]
            for _ in range(config.GRID_SIZE)
        ]

        self.game.player_board.ships.clear()

        # Place the complete fleet randomly
        place_ships_randomly(self.game.player_board)

        self.current_ship_index = len(self.ships_to_place)

        self.finish_placement()

    def finish_placement(self):

        self.placing_ships = False

        self.rotate_btn.config(state=tk.DISABLED)
        self.random_btn.config(state=tk.DISABLED)

        self.status_label.config(
            text="All ships placed! Your turn. Click Enemy Waters to fire."
        )

        self.refresh_boards()

    # =========================================================
    # PLAYER ATTACK
    # =========================================================

    def on_player_click(self, x, y):

        if self.placing_ships:
            return

        if self.game.game_over:
            return

        if self.game.current_turn != "PLAYER":
            return

        result = self.game.play_turn(x, y)

        if result in ("ALREADY_ATTACKED", "INVALID"):
            self.status_label.config(
                text="You have already fired there. Choose another square."
            )
            return

        self.player_shots[(x, y)] = result

        self.refresh_boards()

        if self.game.game_over:
            self.finish_game()
            return

        self.status_label.config(
            text=f"You fired at ({x}, {y}): {result}. AI is thinking..."
        )

        self.root.after(300, self.run_ai_turn)

    # =========================================================
    # AI ATTACK
    # =========================================================

    def run_ai_turn(self):

        if self.game.game_over:
            return

        if self.game.current_turn != "AI":
            return

        if self.ai_move_fn:

            x, y = self.ai_move_fn(self.game.player_board)

        else:

            # Random fallback AI
            available = [
                (x, y)
                for y in range(config.GRID_SIZE)
                for x in range(config.GRID_SIZE)
                if (x, y) not in self.ai_shots
            ]

            if not available:
                return

            x, y = random.choice(available)

        # Safety check against invalid or repeated AI shots
        if (
            not isinstance(x, int)
            or not isinstance(y, int)
            or not (0 <= x < config.GRID_SIZE)
            or not (0 <= y < config.GRID_SIZE)
            or (x, y) in self.ai_shots
        ):
            self.status_label.config(
                text="AI selected an invalid position."
            )
            return

        result = self.game.play_turn(x, y)

        if result in ("ALREADY_ATTACKED", "INVALID"):
            self.status_label.config(
                text="AI selected an invalid or previously attacked position."
            )
            return

        self.ai_shots[(x, y)] = result

        self.refresh_boards()

        if self.game.game_over:
            self.finish_game()
            return

        self.status_label.config(
            text=f"AI fired at ({x}, {y}): {result}. Your turn!"
        )

    # =========================================================
    # GAME COMPLETION
    # =========================================================

    def finish_game(self):

        self.status_label.config(
            text=f"Game Over! Winner: {self.game.winner}"
        )

        self.record_completed_match()

        messagebox.showinfo(
            "Game Over",
            f"{self.game.winner} wins!"
        )

    def record_completed_match(self):

        if self.match_recorded:
            return

        match_record = {
            "player_attacks": [
                {"x": x, "y": y}
                for x, y in self.player_shots
            ],

            "player_ships": [
                {
                    "name": ship.name,
                    "length": ship.length,
                    "coordinates": [
                        [x, y]
                        for x, y in ship.coordinates
                    ]
                }
                for ship in self.game.player_board.ships
            ]
        }

        save_match_data(match_record)

        self.match_recorded = True

        # Do not call ai_move_fn.refresh() without checking its
        # implementation: some versions reset the model to empty history.

    # =========================================================
    # BOARD REFRESH
    # =========================================================

    def refresh_boards(self):

        for y in range(config.GRID_SIZE):
            for x in range(config.GRID_SIZE):

                # ---------------- Player Board ----------------

                player_button = self.player_buttons[y][x]

                if (x, y) in self.ai_shots:

                    result = self.ai_shots[(x, y)]

                    if result in ("HIT", "SUNK"):
                        player_button.config(
                            bg="red",
                            text="X",
                            state=tk.DISABLED
                        )
                    else:
                        player_button.config(
                            bg="gray",
                            text="•",
                            state=tk.DISABLED
                        )

                elif self.game.player_board.grid[y][x] == config.SHIP:

                    player_button.config(
                        bg="darkgray",
                        text="S",
                        state=(
                            tk.NORMAL
                            if self.placing_ships
                            else tk.DISABLED
                        )
                    )

                else:

                    player_button.config(
                        bg="lightblue",
                        text="",
                        state=(
                            tk.NORMAL
                            if self.placing_ships
                            else tk.DISABLED
                        )
                    )

                # ---------------- Enemy Board ----------------

                ai_button = self.ai_buttons[y][x]

                if (x, y) in self.player_shots:

                    result = self.player_shots[(x, y)]

                    if result in ("HIT", "SUNK"):
                        ai_button.config(
                            bg="red",
                            text="X",
                            state=tk.DISABLED
                        )
                    else:
                        ai_button.config(
                            bg="gray",
                            text="•",
                            state=tk.DISABLED
                        )

                else:

                    ai_button.config(
                        bg="lightblue",
                        text="",
                        state=(
                            tk.NORMAL
                            if (
                                not self.placing_ships
                                and not self.game.game_over
                                and self.game.current_turn == "PLAYER"
                            )
                            else tk.DISABLED
                        )
                    )

        # ---------------- Remaining Ships ----------------

        player_remaining = sum(
            1
            for ship in self.game.player_board.ships
            if not ship.is_sunk()
        )

        ai_remaining = sum(
            1
            for ship in self.game.ai_board.ships
            if not ship.is_sunk()
        )

        self.ships_label.config(
            text=(
                f"Your Ships Remaining: {player_remaining} | "
                f"Enemy Ships Remaining: {ai_remaining}"
            )
        )

    # =========================================================
    # RESET GAME
    # =========================================================

    def reset_game(self):

        ai_place_fn = getattr(self.ai_move_fn, "place_ships", None)

        self.game = Game(
            ai_place_ships_fn=ai_place_fn,
            manual_player_placement=True
        )

        self.player_shots.clear()
        self.ai_shots.clear()

        self.placing_ships = True
        self.current_ship_index = 0
        self.placement_orientation = "H"
        self.match_recorded = False

        self.rotate_btn.config(
            text="Orientation: Horizontal (R)",
            state=tk.NORMAL
        )

        self.random_btn.config(state=tk.NORMAL)

        self.update_placement_status()
        self.refresh_boards()

    # =========================================================
    # SAVE GAME
    # =========================================================

    def save_game(self):

        if self.placing_ships:
            messagebox.showwarning(
                "Finish Placement",
                "Place all your ships before saving the game."
            )
            return

        self.game.save_game()

        self.status_label.config(text="Game saved!")

    # =========================================================
    # REBUILD SHOT HISTORY
    # =========================================================

    def rebuild_shots_from_grid(self, grid):

        shots = {}

        for y in range(config.GRID_SIZE):
            for x in range(config.GRID_SIZE):

                if grid[y][x] == config.HIT:
                    shots[(x, y)] = "HIT"

                elif grid[y][x] == config.MISS:
                    shots[(x, y)] = "MISS"

        return shots

    # =========================================================
    # LOAD GAME
    # =========================================================

    def load_game(self):

        if self.game.load_game():

            self.player_shots = self.rebuild_shots_from_grid(
                self.game.ai_board.grid
            )

            self.ai_shots = self.rebuild_shots_from_grid(
                self.game.player_board.grid
            )

            self.placing_ships = False
            self.current_ship_index = len(self.ships_to_place)

            self.match_recorded = False

            self.rotate_btn.config(state=tk.DISABLED)
            self.random_btn.config(state=tk.DISABLED)

            self.status_label.config(
                text=f"Game loaded! Current turn: {self.game.current_turn}"
            )

            self.refresh_boards()

        else:

            messagebox.showwarning(
                "Load Failed",
                "No saved game found."
            )