
import json
from datetime import datetime
from pathlib import Path


HISTORY_FILE = (
    Path(__file__).resolve().parents[2]
    / "data"
    / "history"
    / "player_history.json"
)


def load_historical_data(history_file=HISTORY_FILE):
    history_path = Path(history_file)

    if not history_path.exists():
        return []

    try:
        with history_path.open("r", encoding="utf-8") as file:
            match_records = json.load(file)

    except json.JSONDecodeError as error:
        raise ValueError(
            f"History file contains invalid JSON: {history_path}"
        ) from error

    if not isinstance(match_records, list):
        raise ValueError(
            "The history file must contain a JSON list."
        )

    return match_records


def save_match_data(match_record, history_file=HISTORY_FILE):
    if not isinstance(match_record, dict):
        raise TypeError("match_record must be a dictionary.")

    if "player_attacks" not in match_record:
        raise ValueError(
            "Match record is missing 'player_attacks'."
        )

    if "player_ships" not in match_record:
        raise ValueError(
            "Match record is missing 'player_ships'."
        )

    if not isinstance(match_record["player_attacks"], list):
        raise ValueError("'player_attacks' must be a list.")

    if not isinstance(match_record["player_ships"], list):
        raise ValueError("'player_ships' must be a list.")

    # Validate attacks.
    for attack in match_record["player_attacks"]:
        if (
            not isinstance(attack, dict)
            or "x" not in attack
            or "y" not in attack
        ):
            raise ValueError(
                "Each player attack must contain x and y coordinates."
            )

    # Validate ship records.
    for ship in match_record["player_ships"]:
        if not isinstance(ship, dict):
            raise ValueError(
                "Each player ship must be a dictionary."
            )

        required_fields = ("name", "length", "coordinates")

        if not all(field in ship for field in required_fields):
            raise ValueError(
                "Each ship must contain name, length, and coordinates."
            )

        if not isinstance(ship["coordinates"], list):
            raise ValueError(
                "Ship coordinates must be stored in a list."
            )

    # Copy the record so the original dictionary is not modified.
    record_to_save = dict(match_record)

    if "played_at" not in record_to_save:
        record_to_save["played_at"] = (
            datetime.now().astimezone().isoformat(
                timespec="seconds"
            )
        )

    history_path = Path(history_file)

    # Load previous records instead of overwriting them.
    match_records = load_historical_data(history_path)
    match_records.append(record_to_save)

    history_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with history_path.open("w", encoding="utf-8") as file:
        json.dump(match_records, file, indent=4)

    return len(match_records)


if __name__ == "__main__":
    import tempfile

    with tempfile.TemporaryDirectory() as temporary_folder:
        test_file = Path(temporary_folder) / "test_history.json"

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
                        [2, 3],
                        [3, 3],
                        [4, 3],
                        [5, 3],
                        [6, 3]
                    ]
                }
            ]
        }

        print(
            "History before saving:",
            load_historical_data(test_file)
        )

        total_matches = save_match_data(
            sample_match,
            test_file
        )

        print("Total matches:", total_matches)

        loaded_records = load_historical_data(test_file)

        print(
            "Loaded attacks:",
            loaded_records[0]["player_attacks"]
        )

        print(
            "Loaded ships:",
            loaded_records[0]["player_ships"]
        )
