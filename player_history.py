"""
player_history.py
Stores and retrieves completed Battleship match records.

Each match record contains:
1. player_attacks: coordinates the human attacked on the AI's board.
2. player_ships: the human player's final ship positions.

The opponent_model module will use these records to learn the human
player's attacking and ship-placement habits.

The history is stored as a JSON list in player_history.json, alongside
this Python file by default.
"""

import json
from datetime import datetime
from pathlib import Path

# Keep the history file beside this module so the location does not depend
# on which folder the program was launched from.
HISTORY_FILE = Path(__file__).with_name("player_history.json")


def load_historical_data(history_file=HISTORY_FILE):
    """
    Load all previously saved match records.

    Parameters:
        history_file: Optional path to a JSON history file. The default is
                      player_history.json beside this module.

    Returns:
        A list of match dictionaries. If the file does not exist yet,
        an empty list is returned.

    Raises:
        ValueError: If the JSON file exists but is damaged or does not
                    contain a list of match records.
    """
    history_path = Path(history_file)

    # The first time the game runs, there may not be a history file.
    # An empty list means there are no previous matches to learn from.
    if not history_path.exists():
        return []

    try:
        with history_path.open("r", encoding="utf-8") as file:
            match_records = json.load(file)
    except json.JSONDecodeError as error:
        # Do not silently replace a damaged history file with an empty one:
        # that could cause the player's previous data to be lost.
        raise ValueError(
            f"History file contains invalid JSON: {history_path}"
        ) from error

    if not isinstance(match_records, list):
        raise ValueError("The history file must contain a JSON list.")

    return match_records


def save_match_data(match_record, history_file=HISTORY_FILE):
    """
    Append one completed match to the player's history.

    Expected match_record structure:
        {
            "player_attacks": [{"x": 2, "y": 4}, ...],
            "player_ships": [
                {
                    "name": "Carrier",
                    "length": 5,
                    "coordinates": [[0, 0], [1, 0], ...]
                },
                ...
            ]
        }

    The played_at timestamp is added automatically if it is not supplied.

    Parameters:
        match_record: Dictionary containing the completed match information.
        history_file: Optional path to the JSON history file.

    Returns:
        The total number of match records saved after this operation.

    Raises:
        TypeError: If match_record is not a dictionary.
        ValueError: If required match information is missing or malformed.
    """
    if not isinstance(match_record, dict):
        raise TypeError("match_record must be a dictionary.")

    # Check that the two types of information needed by opponent modeling
    # are present. Their contents are checked more fully below.
    if "player_attacks" not in match_record:
        raise ValueError("Match record is missing 'player_attacks'.")

    if "player_ships" not in match_record:
        raise ValueError("Match record is missing 'player_ships'.")

    if not isinstance(match_record["player_attacks"], list):
        raise ValueError("'player_attacks' must be a list.")

    if not isinstance(match_record["player_ships"], list):
        raise ValueError("'player_ships' must be a list.")

    # Each attack is represented by a dictionary containing x and y.
    for attack in match_record["player_attacks"]:
        if not isinstance(attack, dict) or "x" not in attack or "y" not in attack:
            raise ValueError("Each player attack must contain x and y coordinates.")

    # Each ship needs its name, length, and occupied coordinates.
    for ship in match_record["player_ships"]:
        if not isinstance(ship, dict):
            raise ValueError("Each player ship must be a dictionary.")

        required_ship_fields = ("name", "length", "coordinates")
        if not all(field in ship for field in required_ship_fields):
            raise ValueError(
                "Each ship must contain name, length, and coordinates."
            )

        if not isinstance(ship["coordinates"], list):
            raise ValueError("Ship coordinates must be stored in a list.")

    # Make a separate dictionary so adding a timestamp does not unexpectedly
    # modify the dictionary owned by the game module.
    record_to_save = dict(match_record)

    if "played_at" not in record_to_save:
        record_to_save["played_at"] = datetime.now().astimezone().isoformat(
            timespec="seconds"
        )

    # Read existing records first, so a new match is appended rather than
    # replacing the player's previous history.
    history_path = Path(history_file)
    match_records = load_historical_data(history_path)
    match_records.append(record_to_save)

    # Create the parent folder if a custom history path uses a new folder.
    history_path.parent.mkdir(parents=True, exist_ok=True)

    # Write the complete updated list back to the JSON file.
    with history_path.open("w", encoding="utf-8") as file:
        json.dump(match_records, file, indent=4)

    return len(match_records)


# This small test runs only when player_history.py is executed directly.
# Importing this module from another file will not run the test.
if __name__ == "__main__":
    import tempfile

    # Use a temporary file for testing so real player history is not changed.
    with tempfile.TemporaryDirectory() as temporary_folder:
        test_history_file = Path(temporary_folder) / "test_history.json"

        sample_match = {
            "player_attacks": [
                {"x": 0, "y": 0},
                {"x": 1, "y": 0},
                {"x": 5, "y": 5}
            ],
            "player_ships": [
                {
                    "name": "Carrier",
                    "length": 5,
                    "coordinates": [
                        [2, 3], [3, 3], [4, 3], [5, 3], [6, 3]
                    ]
                }
            ]
        }

        print("History before saving:", load_historical_data(test_history_file))

        total_matches = save_match_data(sample_match, test_history_file)
        print("Total matches after saving:", total_matches)

        loaded_records = load_historical_data(test_history_file)
        print("Loaded human attacks:", loaded_records[0]["player_attacks"])
        print("Loaded human ships:", loaded_records[0]["player_ships"])
