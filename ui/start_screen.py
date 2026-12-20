"""Front screen: pick an opponent before the game starts."""

import tkinter as tk

from ai.adaptive.player_history import load_historical_data
from ai.strategies import STRATEGY_DESCRIPTIONS, STRATEGY_LABELS, STRATEGY_NAMES
from . import styles
from .components import StyledButton

# (fill, hover fill, text colour) for each difficulty, easy -> expert
BUTTON_COLOURS = {
    "random": ("#35A982", "#248866", "#FFFFFF"),
    "hunt_target": ("#168C91", "#0F737A", "#FFFFFF"),
    "probability": ("#F0B83F", "#D99B1F", "#294C50"),
    "adaptive": ("#E76F61", "#C95547", "#FFFFFF"),
}


def split_label(label):
    """'Easy (Random)' -> ('Easy', 'Random')."""
    if "(" in label and label.endswith(")"):
        head, tail = label.split("(", 1)
        return head.strip(), tail[:-1].strip()
    return label, ""


def saved_match_count():
    try:
        return len(load_historical_data())
    except Exception:
        return 0


class StartScreen(tk.Frame):
    """Title plus one card per opponent. `on_select(name)` starts the game."""

    def __init__(self, parent, on_select):
        super().__init__(parent, bg=styles.BACKGROUND, padx=30, pady=24)

        self.on_select = on_select
        self.play_buttons = {}

        tk.Label(
            self, text="BATTLESHIP",
            font=("Arial", 30, "bold"),
            bg=styles.BACKGROUND, fg=styles.TEXT
        ).pack()

        tk.Label(
            self, text="Choose your opponent",
            font=("Arial", 13),
            bg=styles.BACKGROUND, fg=styles.MUTED_TEXT
        ).pack(pady=(0, 14))

        for name in STRATEGY_NAMES:
            self._add_card(name)

        matches = saved_match_count()
        tk.Label(
            self,
            text=(
                f"The Expert AI has learned from {matches} of your saved "
                f"match{'es' if matches != 1 else ''}."
                if matches else
                "The Expert AI starts learning from your very first game."
            ),
            font=("Arial", 10, "italic"),
            bg=styles.BACKGROUND, fg=styles.MUTED_TEXT
        ).pack(pady=(14, 0))

    def _add_card(self, name):
        difficulty, method = split_label(STRATEGY_LABELS[name])
        fill, hover, text_colour = BUTTON_COLOURS[name]

        card = tk.Frame(
            self, bg=styles.PANEL,
            highlightbackground=styles.PANEL_BORDER,
            highlightthickness=1, padx=14, pady=10
        )
        card.pack(fill=tk.X, pady=6)

        text_box = tk.Frame(card, bg=styles.PANEL)
        text_box.pack(side=tk.LEFT, fill=tk.X, expand=True)

        heading = difficulty + (f"  -  {method}" if method else "")
        tk.Label(
            text_box, text=heading, anchor="w", justify=tk.LEFT,
            font=("Arial", 12, "bold"),
            bg=styles.PANEL, fg=styles.TEXT
        ).pack(anchor="w")

        tk.Label(
            text_box, text=STRATEGY_DESCRIPTIONS[name],
            anchor="w", justify=tk.LEFT, wraplength=340,
            font=("Arial", 10),
            bg=styles.PANEL, fg=styles.MUTED_TEXT
        ).pack(anchor="w", pady=(2, 0))

        button = StyledButton(
            card, text="Play",
            command=lambda n=name: self._choose(n),
            width=90, height=40,
            fill=fill, hover_fill=hover, text_color=text_colour
        )
        button.pack(side=tk.RIGHT, padx=(12, 0))
        self.play_buttons[name] = button

    def _choose(self, name):
        # Let the click finish before this screen is destroyed.
        self.after(10, lambda: self.on_select(name))