"""
Entry point.

    python main.py                   # start screen: pick your opponent
    python main.py --ai probability  # skip the menu (random | hunt_target |
                                     #               probability | adaptive)
"""

import argparse
import tkinter as tk

from ai.strategies import STRATEGY_NAMES, make_strategy
from ui.main_window import BattleshipUI
from ui.start_screen import StartScreen


class App:
    """Switches the window between the start screen and a game."""

    def __init__(self, root, first_opponent=None):
        self.root = root
        self.ui = None

        if first_opponent:
            self.start_game(first_opponent)
        else:
            self.show_menu()

    def _clear(self):
        if self.ui is not None:
            self.ui.close()
            self.ui = None
        for widget in self.root.winfo_children():
            widget.destroy()

    def show_menu(self):
        self._clear()
        self.root.title("Battleship AI")
        StartScreen(self.root, on_select=self.start_game).pack(
            fill=tk.BOTH, expand=True
        )

    def start_game(self, name):
        self._clear()
        self.ui = BattleshipUI(
            self.root, ai_move_fn=make_strategy(name), on_menu=self.show_menu
        )


def main():
    parser = argparse.ArgumentParser(description="Battleship vs an AI opponent")
    parser.add_argument(
        "--ai",
        choices=STRATEGY_NAMES,
        default=None,
        help="start straight away against this AI (default: show the menu)",
    )
    args = parser.parse_args()

    root = tk.Tk()
    App(root, first_opponent=args.ai)
    root.mainloop()


if __name__ == "__main__":
    main()