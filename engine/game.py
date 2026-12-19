import json

from engine.board import Board
from ship_placement import place_ships_randomly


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
        if result in ["HIT", "MISS"]:
            if target_board.is_all_sunk():
                self.game_over = True
                self.winner = self.current_turn
            else:
                self.switch_turn()

        return result

    # aving game file
    def save_game(self, filename="game_save.json"):
        save_date = {
            "current_turn": self.current_turn,
            "game_over": self.game_over,
            "winner": self.winner,
            "player_grid": self.player_board.grid,
            "ai_grid": self.ai_board.grid,
        }

        with open(filename, "w") as f:
            json.dump(save_date, f, indent=4)
        print(f"Game saved successfully to {filename}!")

    # loading game file
    def load_game(self, filename="game_save.json"):
        try:
            with open(filename, "r") as f:
                save_date = json.load(f)

            self.current_turn = save_date["current_turn"]
            self.game_over = save_date["game_over"]
            self.winner = save_date["winner"]
            self.player_board.grid = save_date["player_grid"]
            self.ai_board.grid = save_date["ai_board_grid"]
            print(f"Game loaded successfully from {filename}!")
            return True
        except FileNotFoundError:
            print(f"No save file found at {filename}.")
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