import tkinter as tk
from tkinter import messagebox

import config
from engine.game import Game
from engine.ship import Ship
from engine.ship_placement import (
    place_ships_randomly,
    can_place_ship,
    place_ship
)
from ai.conventional.random_ai import RandomAI
from ai.adaptive.player_history import save_match_data
from ai.strategies import STRATEGY_LABELS, STRATEGY_NAMES, make_strategy
from .board_view import BoardView
from .components import StyledButton
from .placement_view import PlacementView


class BattleshipUI:

    def __init__(self, root, ai_move_fn=None):
        self.root = root
        self._set_title(ai_move_fn)

        # Use RandomAI by default. A supplied AI can be used instead.
        self.ai = RandomAI()
        self.ai_move_fn = ai_move_fn

        ai_place_fn = getattr(ai_move_fn, "place_ships", None)

        # Set up a new game with manual player ship placement.
        self.game = Game(
            ai_place_ships_fn=ai_place_fn,
            manual_player_placement=True
        )

        self.player_shots = {}
        self.ai_shots = {}

        # Ship placement state.
        self.placing_ships = True
        self.current_ship_index = 0
        self.placement_orientation = "H"
        self.ships_to_place = list(config.FLEET.items())

        # Prevent recording the same completed match twice.
        self.match_recorded = False

        # -------------------- Opponent selection --------------------

        name = getattr(ai_move_fn, "name", None)
        self.opponent_name = name if name in STRATEGY_LABELS else None

        opponent_frame = tk.Frame(root)
        opponent_frame.pack(pady=(10, 0))

        tk.Label(
            opponent_frame,
            text="Opponent:",
            font=("Arial", 10, "bold")
        ).pack(side=tk.LEFT, padx=(0, 6))

        self.opponent_var = tk.StringVar(
            value=STRATEGY_LABELS.get(self.opponent_name, "Custom")
        )

        self.opponent_menu = tk.OptionMenu(
            opponent_frame,
            self.opponent_var,
            *[STRATEGY_LABELS[n] for n in STRATEGY_NAMES],
            command=self.on_opponent_selected
        )
        self.opponent_menu.config(width=24)
        self.opponent_menu.pack(side=tk.LEFT)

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

        self.board_view = BoardView(self)

        self.player_buttons = self._create_grid(
            player_frame, "PLAYER"
        )
        self.ai_buttons = self._create_grid(
            ai_frame, "AI"
        )

        # -------------------- Placement Controls --------------------

        self.placement_view = PlacementView(root, self)
        self.placement_view.pack(pady=10)

        # The rotate button says "(R)", so the key has to work.
        self.root.bind("<KeyPress-r>", lambda event: self.toggle_orientation())
        self.root.bind("<KeyPress-R>", lambda event: self.toggle_orientation())

        # -------------------- Game Controls --------------------

        controls = tk.Frame(root, bg="#E8F1EC")
        controls.pack(pady=12)

        StyledButton(
            controls,
            text="New Game",
            command=self.reset_game,
            width=135,
            height=44,
            fill="#168C91",
            hover_fill="#0F737A"
        ).pack(side=tk.LEFT, padx=8)

        StyledButton(
            controls,
            text="Save Game",
            command=self.save_game,
            width=135,
            height=44,
            fill="#35A982",
            hover_fill="#248866"
        ).pack(side=tk.LEFT, padx=8)

        StyledButton(
            controls,
            text="Load Game",
            command=self.load_game,
            width=135,
            height=44,
            fill="#F0B83F",
            hover_fill="#D99B1F",
            text_color="#294C50"
        ).pack(side=tk.LEFT, padx=8)

    # =========================================================
    # OPPONENT SELECTION
    # =========================================================

    def _set_title(self, strategy):
        label = getattr(strategy, "label", "Random")
        self.root.title(f"Battleship AI - {label}")

    def _game_in_progress(self):
        return (
            not self.placing_ships
            and not self.game.game_over
            and bool(self.player_shots or self.ai_shots)
        )

    def on_opponent_selected(self, label):
        name = next(
            (n for n, text in STRATEGY_LABELS.items() if text == label),
            None
        )

        if name is None or name == self.opponent_name:
            return

        # Switching starts a fresh game, so ask before abandoning one.
        if self._game_in_progress() and not messagebox.askyesno(
            "Change opponent",
            "Changing the opponent abandons the current game. Continue?"
        ):
            self.opponent_var.set(
                STRATEGY_LABELS.get(self.opponent_name, "Custom")
            )
            return

        self.opponent_name = name
        self.ai_move_fn = make_strategy(name)
        self._set_title(self.ai_move_fn)
        self.reset_game()

    # =========================================================
    # GRID CREATION
    # =========================================================

    def _create_grid(self, parent, board_type):
        return self.board_view.create_grid(parent, board_type)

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

        self.placement_view.set_orientation(orientation)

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
                text=f"Place your {name} (size {length}, {orientation})"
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

        # Clear the existing player fleet.
        self.game.player_board.grid = [
            [config.EMPTY for _ in range(config.GRID_SIZE)]
            for _ in range(config.GRID_SIZE)
        ]
        self.game.player_board.ships.clear()

        # Place the complete fleet randomly.
        place_ships_randomly(self.game.player_board)

        self.current_ship_index = len(self.ships_to_place)
        self.finish_placement()

    def finish_placement(self):

        self.placing_ships = False

        self.placement_view.set_enabled(False)

        self.status_label.config(
            text="All ships placed! Your turn. Click Enemy Waters to fire."
        )

        self.refresh_boards()

    # =========================================================
    # PLAYER ATTACK
    # =========================================================

    def on_player_click(self, x, y):

        if self.placing_ships or self.game.game_over:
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

        if self.ai_move_fn is None:
            # RandomAI receives only the hidden board view.
            board_view = self.game.player_board.get_hidden_board_view()
            shot = self.ai.choose_shot(board_view)

            if shot is None:
                self.status_label.config(
                    text="AI has no available moves."
                )
                return

            x, y = shot

        else:
            # Existing callable AI interface, retained for integration.
            shot = self.ai_move_fn(self.game.player_board)

            if shot is None:
                self.status_label.config(
                    text="AI has no available moves."
                )
                return

            x, y = shot

        # Validate the AI's selected coordinate. A buggy strategy must never
        # freeze the game, so fall back to a random legal shot instead.
        if (
            not isinstance(x, int)
            or not isinstance(y, int)
            or not (0 <= x < config.GRID_SIZE)
            or not (0 <= y < config.GRID_SIZE)
            or (x, y) in self.ai_shots
        ):
            fallback = self.ai.choose_shot(
                self.game.player_board.get_hidden_board_view()
            )

            if fallback is None:
                self.status_label.config(text="AI has no available moves.")
                return

            x, y = fallback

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
    # GAME COMPLETION AND HISTORY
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
                        [x, y] for x, y in ship.coordinates
                    ]
                }
                for ship in self.game.player_board.ships
            ]
        }

        save_match_data(match_record)
        self.match_recorded = True

        # Rebuild the opponent model so the AI uses this match immediately
        # (New Game), instead of only after the program is restarted.
        refresh = getattr(self.ai_move_fn, "refresh", None)
        if callable(refresh):
            refresh()

    # =========================================================
    # BOARD REFRESH
    # =========================================================

    def refresh_boards(self):
        self.board_view.refresh()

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

        self.placement_view.set_orientation("Horizontal")
        self.placement_view.set_enabled(True)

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

            self.placement_view.set_enabled(False)

            self.status_label.config(
                text=f"Game loaded! Current turn: {self.game.current_turn}"
            )

            self.refresh_boards()

            # If the save was made while the AI was about to move, resume.
            if (
                not self.game.game_over
                and self.game.current_turn == "AI"
            ):
                self.root.after(300, self.run_ai_turn)

        else:

            messagebox.showwarning(
                "Load Failed",
                "No saved game found."
            )