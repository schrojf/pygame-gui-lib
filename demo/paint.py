"""A small paint app: a custom drawing canvas wired to stock widgets.

This is the "putting it together" example. The canvas is a `Widget` subclass that tracks
drag strokes; everything around it -- colour picker, brush size, undo, clear -- is built
from `RadioGroup`, `Slider`, `Button`, and the `Row`/`Column` layout containers.

Run with:  uv run python demo/paint.py
"""

import pygame

from pygame_gui_lib import (
    App,
    Button,
    Column,
    Label,
    Panel,
    RadioGroup,
    Row,
    Signal,
    Slider,
    Widget,
)

COLORS: dict[str, tuple[int, int, int]] = {
    "Ink": (232, 235, 242),
    "Coral": (232, 76, 76),
    "Mint": (52, 211, 153),
    "Sky": (96, 165, 250),
    "Amber": (251, 191, 36),
}

Stroke = tuple[tuple[int, int, int], int, list[tuple[int, int]]]


class PaintCanvas(Widget):
    """Collects freehand strokes; emits `changed` whenever the drawing is modified."""

    def __init__(self, rect: tuple[int, int, int, int]) -> None:
        super().__init__(rect)
        self.color: tuple[int, int, int] = COLORS["Ink"]
        self.brush = 6
        self.changed: Signal[[]] = Signal()
        self._strokes: list[Stroke] = []
        self._current: Stroke | None = None

    @property
    def stroke_count(self) -> int:
        return len(self._strokes)

    def clear(self) -> None:
        self._strokes.clear()
        self._current = None
        self.changed.emit()

    def undo(self) -> None:
        if self._strokes:
            self._strokes.pop()
            self.changed.emit()

    def on_mouse_down(self, pos: tuple[int, int], button: int) -> bool:
        if button != 1:
            return False
        self._current = (self.color, self.brush, [pos])
        self._strokes.append(self._current)
        return True

    def on_mouse_move(self, pos: tuple[int, int], rel: tuple[int, int]) -> bool:
        if self._current is None:
            return False
        # Only record points inside the canvas so strokes cannot leak into the sidebar.
        if self.rect.collidepoint(pos):
            self._current[2].append(pos)
        return True

    def on_mouse_up(self, pos: tuple[int, int], button: int) -> bool:
        if button != 1 or self._current is None:
            return False
        if len(self._current[2]) < 2:
            self._strokes.pop()  # a click with no drag leaves nothing behind
        self._current = None
        self.changed.emit()
        return True

    def draw(self, surface: pygame.Surface) -> None:
        pygame.draw.rect(surface, (24, 26, 33), self.rect, border_radius=self.theme.radius)
        previous_clip = surface.get_clip()
        surface.set_clip(self.rect)

        for color, width, points in self._strokes:
            if len(points) > 1:
                pygame.draw.lines(surface, color, False, points, width)
            elif points:
                pygame.draw.circle(surface, color, points[0], width // 2)

        surface.set_clip(previous_clip)
        pygame.draw.rect(surface, self.theme.border, self.rect, 1, border_radius=self.theme.radius)


def main() -> None:
    app = App((900, 600), title="Paint")

    app.add(Label("Paint", (24, 18), font_size=28, bold=True))
    canvas = app.add(PaintCanvas((24, 62, 600, 500)))

    app.add(Panel((648, 0, 252, 600), color=(30, 33, 41), radius=0))
    sidebar = app.add(Column((672, 24), spacing=12))

    sidebar.add(Label("Colour", font_size=18, bold=True))
    sidebar.add(
        RadioGroup(
            list(COLORS),
            spacing=6,
            on_change=lambda name: setattr(canvas, "color", COLORS[name]),
        )
    )

    sidebar.add(Label("Brush", font_size=18, bold=True))
    brush_row = Row((0, 0), spacing=10, align="center")
    brush_value = Label("6")
    brush_row.add(
        Slider(
            1,
            30,
            6,
            (0, 0, 150, 26),
            step=1,
            on_change=lambda v: (
                setattr(canvas, "brush", int(v)),
                setattr(brush_value, "text", f"{v:.0f}"),
            ),
        )
    )
    brush_row.add(brush_value)
    sidebar.add(brush_row)

    counter = sidebar.add(Label("0 strokes", font_size=15))
    canvas.changed.connect(lambda: setattr(counter, "text", f"{canvas.stroke_count} strokes"))

    actions = Row((0, 0), spacing=8)
    actions.add(Button("Undo", (0, 0, 96, 36), on_click=canvas.undo))
    actions.add(Button("Clear", (0, 0, 96, 36), on_click=canvas.clear))
    sidebar.add(actions)

    sidebar.add(Label("Drag on the canvas to draw.", font_size=14))

    app.run()


if __name__ == "__main__":
    main()
