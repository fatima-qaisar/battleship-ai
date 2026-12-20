"""Entry point.  python main.py [--ai random|hunt_target|probability|adaptive]"""

import argparse
import tkinter as tk

from ai.strategies import STRATEGY_NAMES, make_strategy
from ui.main_window import BattleshipUI


def main():
    parser = argparse.ArgumentParser(description="Battleship vs an AI opponent")
    parser.add_argument(
        "--ai",
        choices=STRATEGY_NAMES,
        default="adaptive",
        help="which AI strategy to play against (default: adaptive)",
    )
    args = parser.parse_args()

    root = tk.Tk()
    BattleshipUI(root, ai_move_fn=make_strategy(args.ai))
    root.mainloop()


if __name__ == "__main__":
    main()