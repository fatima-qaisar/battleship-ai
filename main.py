
import tkinter as tk

from ui.main_window import BattleshipUI
from ai.adaptive.adaptive_ai import HardAI


def main():
    root = tk.Tk()

    hard_ai = HardAI()
    app = BattleshipUI(root, ai_move_fn=hard_ai)

    root.mainloop()


if __name__ == "__main__":
    main()
