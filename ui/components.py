
import tkinter as tk


class StyledButton(tk.Canvas):
    """A reusable rounded button for the Coastal Command UI."""

    def __init__(
        self,
        parent,
        text,
        command,
        width=160,
        height=42,
        fill="#168C91",
        hover_fill="#0F737A",
        pressed_fill="#0B5962",
        text_color="#FFFFFF",
        disabled_fill="#C7D5C9",
        radius=10
    ):
        super().__init__(
            parent,
            width=width,
            height=height,
            bg=parent.cget("bg"),
            highlightthickness=0,
            cursor="hand2"
        )

        self.text = text
        self.command = command
        self.width = width
        self.height = height
        self.radius = radius

        self.fill = fill
        self.hover_fill = hover_fill
        self.pressed_fill = pressed_fill
        self.text_color = text_color
        self.disabled_fill = disabled_fill

        self.enabled = True
        self.hovered = False
        self.pressed = False

        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<ButtonRelease-1>", self._on_release)

        self._draw()

    def _rounded_rectangle(self, x1, y1, x2, y2, radius, fill):
        r = radius

        self.create_polygon(
            x1 + r, y1,
            x2 - r, y1,
            x2, y1,
            x2, y1 + r,
            x2, y2 - r,
            x2, y2,
            x2 - r, y2,
            x1 + r, y2,
            x1, y2,
            x1, y2 - r,
            x1, y1 + r,
            x1, y1,
            smooth=True,
            splinesteps=24,
            fill=fill,
            outline=""
        )

    def _draw(self):
        self.delete("all")

        if not self.enabled:
            color = self.disabled_fill
            text_color = "#718C89"
        elif self.pressed:
            color = self.pressed_fill
            text_color = self.text_color
        elif self.hovered:
            color = self.hover_fill
            text_color = self.text_color
        else:
            color = self.fill
            text_color = self.text_color

        self._rounded_rectangle(
            2, 2,
            self.width - 2,
            self.height - 2,
            self.radius,
            color
        )

        self.create_text(
            self.width / 2,
            self.height / 2,
            text=self.text,
            fill=text_color,
            font=("Arial", 11, "bold")
        )

    def _on_enter(self, event):
        if self.enabled:
            self.hovered = True
            self._draw()

    def _on_leave(self, event):
        self.hovered = False
        self.pressed = False
        self._draw()

    def _on_press(self, event):
        if self.enabled:
            self.pressed = True
            self._draw()

    def _on_release(self, event):
        if not self.enabled:
            return

        was_pressed = self.pressed
        self.pressed = False

        inside = (
            0 <= event.x <= self.width
            and 0 <= event.y <= self.height
        )

        self.hovered = inside
        self._draw()

        if was_pressed and inside and self.command:
            self.command()

    def set_text(self, text):
        self.text = text
        self._draw()

    def set_enabled(self, enabled):
        self.enabled = enabled
        self.config(cursor="hand2" if enabled else "arrow")
        self._draw()
