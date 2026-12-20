
import tkinter as tk

from .components import StyledButton


class PlacementView(tk.Frame):
    """Displays controls for placing the player's fleet."""

    def __init__(self, parent, controller):
        super().__init__(parent, bg="#E8F1EC")

        self.controller = controller

        self.rotate_btn = StyledButton(
            self,
            text="Rotate: Horizontal (R)",
            command=controller.toggle_orientation,
            width=220,
            height=46,
            fill="#168C91",
            hover_fill="#0F737A",
            pressed_fill="#0B5962"
        )
        self.rotate_btn.pack(side=tk.LEFT, padx=8)

        self.random_btn = StyledButton(
            self,
            text="Randomize Fleet",
            command=controller.randomize_player_ships,
            width=175,
            height=46,
            fill="#F0B83F",
            hover_fill="#D99B1F",
            pressed_fill="#B77B13",
            text_color="#294C50"
        )
        self.random_btn.pack(side=tk.LEFT, padx=8)

    def set_orientation(self, orientation):
        self.rotate_btn.set_text(f"Rotate: {orientation} (R)")

    def set_enabled(self, enabled):
        self.rotate_btn.set_enabled(enabled)
        self.random_btn.set_enabled(enabled)
