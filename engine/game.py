
import json
from pathlib import Path

from .board import Board
from .ship import Ship
from .ship_placement import place_ships_randomly


class Game:
    def __init__(
        self,
        ai_place_ships_fn=None,
        manual_player_placement=False
    ):
        # Setting up a new match, creates new boards.
        self.player_board = Board()
        self.ai_board = Board()

        # Allow manual player ship placement when requested.
        if not manual_player_placement:
            place_ships_randomly(self.player_board)

        # Use a custom AI ship-placement function if provided.
        if ai_place_ships_fn:
            ai_place_ships_fn(self.ai_board)
        else:
            place_ships_randomly(self.ai_board)

        # Player goes first.
        self.current_turn = "PLAYER"
        self.game_over = False
        self.winner = None

    # Checks who just did their turn and switches to the opponent.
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

        # Only valid hits, misses, and sunk ships consume a turn.
        # Check whether the attack ended the game and determine the winner.
        if result in ("HIT", "MISS", "SUNK"):
            if target_board.is_all_sunk():
                self.game_over = True
                self.winner = self.current_turn
            else:
                self.switch_turn()

        return result

    @staticmethod
    def serialize_ships(ships):
        # Store each ship's details so its state can be restored later.
        return [
            {
                "name": ship.name,
                "length": ship.length,
                "coordinates": [
                    [x, y] for x, y in ship.coordinates
                ],
                "hits": ship.hits
            }
            for ship in ships
        ]

    @staticmethod
    def deserialize_ships(ship_list):
        # Recreate ship objects from the saved data.
        ships = []

        for item in ship_list:
            ship = Ship(item["name"], item["length"])

            ship.coordinates = [
                (x, y) for x, y in item["coordinates"]
            ]

            ship.hits = item.get("hits", 0)
            ships.append(ship)

        return ships

    # Saving game file.
    def save_game(self, filename="game_save.json"):
        project_root = Path(__file__).resolve().parent.parent
        save_path = project_root / filename

        save_data = {
            "current_turn": self.current_turn,
            "game_over": self.game_over,
            "winner": self.winner,
            "player_grid": self.player_board.grid,
            "ai_grid": self.ai_board.grid,
            "player_ships": self.serialize_ships(
                self.player_board.ships
            ),
            "ai_ships": self.serialize_ships(
                self.ai_board.ships
            )
        }

        with open(save_path, "w", encoding="utf-8") as file:
            json.dump(save_data, file, indent=4)

        print(f"Game saved successfully to {save_path}!")

    # Loading game file.
    def load_game(self, filename="game_save.json"):
        project_root = Path(__file__).resolve().parent.parent
        save_path = project_root / filename

        try:
            with open(save_path, "r", encoding="utf-8") as file:
                save_data = json.load(file)

            self.current_turn = save_data["current_turn"]
            self.game_over = save_data["game_over"]
            self.winner = save_data["winner"]
            self.player_board.grid = save_data["player_grid"]
            self.ai_board.grid = save_data["ai_grid"]

            # Restore the ships along with their coordinates and hit counts.
            self.player_board.ships = self.deserialize_ships(
                save_data.get("player_ships", [])
            )
            self.ai_board.ships = self.deserialize_ships(
                save_data.get("ai_ships", [])
            )

            print(f"Game loaded successfully from {save_path}!")
            return True

        except FileNotFoundError:
            print(f"No save file found at {save_path}.")
            return False

        except (KeyError, TypeError, ValueError, json.JSONDecodeError) as error:
            print(f"Could not load saved game: {error}")
            return False


# TEST 3: Check if game works for a single move.
# STATUS: PASS
if __name__ == "__main__":
    game = Game()
    print("New Game Started!")
    print(f"Current turn: {game.current_turn}")

    result = game.play_turn(0, 0)
    print(f"Player shot at (0, 0): {result}")
    print(f"Current Turn after shot: {game.current_turn}")

    game.save_game("test_save.json")
