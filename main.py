import tkinter as tk

from adaptive_ai import HardAI
from ui import BattleshipUI

# Once Member 2/3 pushes their AI file (e.g., ai.py), import their move function here:
# from ai import get_ai_move

def main():
    root = tk.Tk()
    hard_ai = HardAI()
    # Pass ai_move_fn=get_ai_move once the AI module is ready; None uses the built-in random fallback
    app = BattleshipUI(root, ai_move_fn=hard_ai)
    root.mainloop()

if __name__ == "__main__":
    main()
