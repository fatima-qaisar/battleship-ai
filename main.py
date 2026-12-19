import tkinter as tk
from interface.ui import BattleshipUI

def main():
    root = tk.Tk()
    app = BattleshipUI(root)
    root.mainloop()

if __name__ == "__main__":
    main()