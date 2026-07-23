"""Building your own widget by subclassing `Widget`.

`Swatch` draws itself, reacts to hover and clicks, and emits its own signal — the three
things most widgets do. See docs/custom-widgets.md for the walkthrough.

Run with:  uv run python demo/custom_widget.py
"""

import pygame
from pygame.typing import ColorLike

from pygame_gui_lib import App, Label, Signal, Widget


class Swatch(Widget):
    """A rounded box that grows on hover and toggles colour when clicked."""

    def __init__(self, rect: tuple[int, int, int, int], off: ColorLike, on: ColorLike) -> None:
        super().__init__(rect)
        self.off = off
        self.on = on
        self.active = False
        self.toggled: Signal[[bool]] = Signal()

    def on_mouse_down(self, pos: tuple[int, int], button: int) -> bool:
        if button == 1:
            self.active = not self.active
            self.toggled.emit(self.active)
            return True
        return False

    def draw(self, surface: pygame.Surface) -> None:
        color = self.on if self.active else self.off
        # Grow slightly while hovered for a bit of feedback.
        rect = self.rect if self.hovered else self.rect.inflate(-8, -8)
        pygame.draw.rect(surface, color, rect, border_radius=10)


def main() -> None:
    app = App((420, 260), title="Custom widget")
    app.add(Label("Click the swatches:", (24, 20), font_size=24))

    status = app.add(Label("", (24, 210)))

    colors: list[tuple[ColorLike, ColorLike]] = [
        ((70, 80, 110), (90, 160, 240)),
        ((90, 80, 70), (240, 170, 70)),
        ((70, 100, 80), (90, 220, 130)),
    ]
    for i, (off, on) in enumerate(colors):
        swatch = app.add(Swatch((24 + i * 130, 70, 110, 110), off, on))
        swatch.toggled.connect(
            lambda active, n=i + 1: setattr(status, "text", f"Swatch {n}: {'on' if active else 'off'}")
        )

    app.run()


if __name__ == "__main__":
    main()
