import json

from .board import Board
from .ship_placement import place_ships_randomly
from pathlib import Path

class Game:
    def __init__ (self):
        # Setting up a new match, creates new boards
        self.player_board = Board()
        self.ai_board = Board()

        place_ships_randomly(self.player_board)
        place_ships_randomly(self.ai_board)

        # player goes first
        self.current_turn = "PLAYER"
        self.game_over = False
        self.winner = None

    # checks who just did their turn and switches to the opponent
    def switch_turn(self):
        if self.current_turn == "PLAYER":
            self.current_turn = "AI"
        else:
            self.current_turn = "PLAYER"

    # Handles a shot.
    def play_turn(self, x, y):
        if self.game_over:
            return "GAME_OVER"

        if self.current_turn == "PLAYER":
            target_board = self.ai_board
        else:
            target_board = self.player_board

        result = target_board.receive_attack(x, y)

        # attacks and checks if game over and winner
        if result in ["HIT", "MISS", "SUNK"]:
            if target_board.is_all_sunk():
                self.game_over = True
                self.winner = self.current_turn
            else:
                self.switch_turn()

        return result

    # Saving game file
    def save_game(self, filename="game_save.json"):
        project_root = Path(__file__).resolve().parent.parent
        save_path = project_root / filename

        save_data = {
            "current_turn": self.current_turn,
            "game_over": self.game_over,
            "winner": self.winner,
            "player_grid": self.player_board.grid,
            "ai_grid": self.ai_board.grid,
        }

        with open(save_path, "w") as f:
            json.dump(save_data, f, indent=4)

        print(f"Game saved successfully to {save_path}!")

    # Loading game file
    def load_game(self, filename="game_save.json"):
        project_root = Path(__file__).resolve().parent.parent
        save_path = project_root / filename

        try:
            with open(save_path, "r") as f:
                save_data = json.load(f)

            self.current_turn = save_data["current_turn"]
            self.game_over = save_data["game_over"]
            self.winner = save_data["winner"]
            self.player_board.grid = save_data["player_grid"]
            self.ai_board.grid = save_data["ai_grid"]

            print(f"Game loaded successfully from {save_path}!")
            return True

        except FileNotFoundError:
            print(f"No save file found at {save_path}.")
            return False

# TEST 3: Check if game works for a single move.
# STATUS: PASS
if __name__ == "__main__":
    game = Game()
    print("New Game Started!")
    print(f"Current turn: {game.current_turn}")

    result = game.play_turn(0, 0)
    print(f"Player shot at (0, 0): {result})")
    print(f"Current Turn after shot: {game.current_turn}")

    game.save_game("test_save.json")