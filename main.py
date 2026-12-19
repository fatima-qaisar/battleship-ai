import tkinter as tk
from interface.ui import BattleshipUI

# Once Member 2/3 pushes their AI file (e.g., ai.py), import their move function here:
# from ai import get_ai_move

def main():
    root = tk.Tk()
    # Pass ai_move_fn=get_ai_move once the AI module is ready; None uses the built-in random fallback
    app = BattleshipUI(root, ai_move_fn=None)
    root.mainloop()

if __name__ == "__main__":
    main()