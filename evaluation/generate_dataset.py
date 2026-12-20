import csv
import random
from pathlib import Path
import config
from engine.game import Game

def simulate_random_shot(already_shot):
    """Picks a random (x, y) coordinate that hasn't been shot yet."""
    while True:
        x = random.randint(0, config.GRID_SIZE - 1)
        y = random.randint(0, config.GRID_SIZE - 1)
        if (x, y) not in already_shot:
            already_shot.add((x, y))
            return x, y

DEFAULT_FILE = Path(__file__).resolve().parent.parent / "data" / "battleship_dataset.csv"


def generate_game_dataset(filename=DEFAULT_FILE, num_games=200):
    """Simulates Battleship matches and saves turn-by-turn logs to a CSV file."""
    all_rows = []
    for game_id in range(1, num_games + 1):
        game = Game()
        player_shots = set()
        ai_shots = set()
        turn_number = 0
        game_logs = []
        while not game.game_over:
            turn_number += 1
            attacker = game.current_turn
            if attacker == "PLAYER":
                x, y = simulate_random_shot(player_shots)
            else:
                x, y = simulate_random_shot(ai_shots)
            result = game.play_turn(x, y)
            game_logs.append([game_id, turn_number, attacker, x, y, result])

            # Once the game ends, attach the final winner to every row from this match
        for row in game_logs:
            row.append(game.winner)
            all_rows.append(row)

        # Write everything to CSV
    Path(filename).parent.mkdir(parents=True, exist_ok=True)
    with open(filename, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["game_id", "turn_number", "attacker", "shot_x", "shot_y", "result", "winner"])
        writer.writerows(all_rows)

    print(f"Done! Generated {len(all_rows)} rows across {num_games} games in '{filename}'.")


if __name__ == "__main__":
    # python -m evaluation.generate_dataset
    generate_game_dataset()
