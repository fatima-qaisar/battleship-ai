import tkinter as tk
from tkinter import messagebox
import config
from engine.game import Game
from ai.conventional.random_ai import RandomAI

class BattleshipUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Battleship AI")
        self.ai = RandomAI()

        self.game = Game()
        self.player_shots = {} # Tracks (x, y) -> "HIT" or "MISS" on AI board
        self.ai_shots = {} # Tracks (x, y) -> "HIT" or "MISS" on Player board

        # Status label at the top
        self.status_label = tk.Label( root, text="Your Turn: Click Enemy Waters to fire!", font=("Arial", 12, "bold") )
        self.status_label.pack(pady=10) # Container for both boards side-by-side

        # Ships remaining counter
        self.ships_label = tk.Label( root, text="Your Ships: 5 | Enemy Ships: 5", font=("Arial", 10, "bold") )
        self.ships_label.pack(pady=5)

        boards_frame = tk.Frame(root)
        boards_frame.pack(padx=15, pady=5)

        # Left: Player Board (shows your ships + AI's shots)
        player_frame = tk.LabelFrame(boards_frame, text="Your Fleet", font=("Arial", 10, "bold"))
        player_frame.grid(row=0, column=0, padx=15)
        self.player_buttons = self._create_grid(player_frame, clickable=False)

        # Right: AI Board (clickable to attack)
        ai_frame = tk.LabelFrame(boards_frame, text="Enemy Waters", font=("Arial", 10, "bold"))
        ai_frame.grid(row=0, column=1, padx=15)
        self.ai_buttons = self._create_grid(ai_frame, clickable=True)

        # Control buttons at the bottom
        controls = tk.Frame(root)
        controls.pack(pady=10)
        tk.Button(controls, text="New Game", command=self.reset_game, width=12).pack(side=tk.LEFT, padx=5)
        tk.Button(controls, text="Save Game", command=self.save_game, width=12).pack(side=tk.LEFT, padx=5)
        tk.Button(controls, text="Load Game", command=self.load_game, width=12).pack(side=tk.LEFT, padx=5)

        self.refresh_boards()

    def _create_grid(self, parent, clickable):
        """Builds a 10x10 grid of buttons."""
        buttons = []
        for y in range(config.GRID_SIZE):
            row_btns = []
            for x in range(config.GRID_SIZE):
                cmd = (lambda cx=x, cy=y: self.on_player_click(cx, cy)) if clickable else None
                btn = tk.Button( parent, text="", width=3, height=1, bg="lightblue", command=cmd, state=tk.NORMAL if clickable else tk.DISABLED)
                btn.grid(row=y, column=x, padx=1, pady=1)

                row_btns.append(btn)
            buttons.append(row_btns)
        return buttons

    def on_player_click(self, x, y):
        """Handles the player clicking a cell on Enemy Waters."""
        if self.game.game_over or self.game.current_turn != "PLAYER":
            return

        result = self.game.play_turn(x, y)

        if result in ["ALREADY_ATTACKED", "INVALID"]:
            self.status_label.config(text="Already fired there! Pick another square.")
            return

        self.player_shots[(x, y)] = result
        self.refresh_boards()

        if self.game.game_over:
            self.status_label.config(text=f"Game Over! Winner: {self.game.winner}")
            messagebox.showinfo("Game Over", f"{self.game.winner} wins!")
            return

        # Trigger AI turn after a short 300ms pause so the UI feels responsive
        self.status_label.config(text=f"You got a {result}! AI is thinking...")
        self.root.after(300, self.run_ai_turn)

    def run_ai_turn(self):
        """Gets a move from RandomAI and executes it."""

        if self.game.game_over or self.game.current_turn != "AI":
            return

        # Give AI only the information visible to an opponent.
        board_view = self.game.player_board.get_hidden_board_view()

        # Ask RandomAI to choose a coordinate.
        shot = self.ai.choose_shot(board_view)

        if shot is None:
            self.status_label.config(text="AI has no available moves.")
            return

        x, y = shot

        # Game processes the attack.
        result = self.game.play_turn(x, y)

        self.ai_shots[(x, y)] = result
        self.refresh_boards()

        if self.game.game_over:
            self.status_label.config(text=f"Game Over! Winner: {self.game.winner}")
            messagebox.showinfo("Game Over", f"{self.game.winner} wins!")
        else:
            self.status_label.config(
                text=f"AI fired at ({x}, {y}): {result}. Your turn!"
            )

    def refresh_boards(self):
        """Updates cell colors based on ships, hits, and misses."""
        for y in range(config.GRID_SIZE):
            for x in range(config.GRID_SIZE):
            # Update Player Board
                p_btn = self.player_buttons[y][x]
                if (x, y) in self.ai_shots:
                    is_hit = self.ai_shots[(x, y)] in ("HIT", "SUNK")
                    p_btn.config(bg="red" if is_hit else "gray", text="X" if is_hit else "•")
                elif self.game.player_board.grid[y][x] == config.SHIP:
                    p_btn.config(bg="darkgray", text="S")
                else: p_btn.config(bg="lightblue", text="")

                # Update AI Board (keep unhit enemy ships hidden!)
                a_btn = self.ai_buttons[y][x]
                if (x, y) in self.player_shots:
                    is_hit = self.player_shots[(x, y)] in ("HIT", "SUNK")
                    a_btn.config(bg="red" if is_hit else "gray", text="X" if is_hit else "•", state = tk.DISABLED )
                else:
                    a_btn.config(bg="lightblue", text="", state=tk.NORMAL)

        # Count unsunk ships on both boards
        player_remaining = sum(1 for ship in self.game.player_board.ships if not ship.is_sunk())
        ai_remaining = sum(1 for ship in self.game.ai_board.ships if not ship.is_sunk())
        self.ships_label.config( text=f"Your Ships Remaining: {player_remaining} | Enemy Ships Remaining: {ai_remaining}" )

    def reset_game(self):
        self.game = Game()
        self.player_shots.clear()
        self.ai_shots.clear()
        self.status_label.config(text="New Game! Click Enemy Waters to fire.")
        self.refresh_boards()

    def save_game(self):
        self.game.save_game()
        self.status_label.config(text="Game saved!")

    def load_game(self):
        if self.game.load_game():
            self.status_label.config(text=f"Game loaded! Current turn: {self.game.current_turn}")
            self.refresh_boards()
        else:
            messagebox.showwarning("Load Failed", "No saved game found.")