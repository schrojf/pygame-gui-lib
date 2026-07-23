"""Composing an app shell without writing a single coordinate.

Every region here is described by intent -- "a 48px bar on top", "a quarter of the width on
the right", "this list takes whatever height is left" -- and the layout containers work out
the pixels. Resize the window and it all follows.

The pieces:

- `Dock` takes a side (`top`, `bottom`, `left`, `right`) and a size, and gives the rest to
  its `fill` child. Docks nest.
- Sizes are pixels (`48`) or a fraction of the space available (`0.25`).
- `Column`/`Row` share leftover space between children given a `weight`.
- `stretch=True` makes children span the cross axis, so buttons line up.

Run with:  uv run python demo/dock_layout.py
"""

import pygame

from pygame_gui_lib import (
    App,
    Button,
    Column,
    Dock,
    Label,
    Panel,
    Row,
    Widget,
    get_font,
)


class Region(Widget):
    """A labelled block that reports the size the layout gave it."""

    def __init__(self, name: str, color: tuple[int, int, int]) -> None:
        super().__init__()
        self.name = name
        self.color = color

    def draw(self, surface: pygame.Surface) -> None:
        pygame.draw.rect(surface, self.color, self.rect, border_radius=6)
        pygame.draw.rect(surface, (16, 18, 24), self.rect, 1, border_radius=6)
        caption = f"{self.name}  {self.rect.width}x{self.rect.height}"
        label = get_font(15, bold=True).render(caption, True, (16, 18, 24))
        surface.blit(label, label.get_rect(center=self.rect.center))


def main() -> None:
    app = App((980, 660), title="Dock layout", resizable=True)

    root = app.add(Dock(fill_parent=True, padding=8))

    # A toolbar on top and a status bar at the bottom, both a fixed height.
    toolbar = root.add(Panel(), side="top", size=52)
    status = root.add(Panel(), side="bottom", size=32)

    # A sidebar taking a quarter of the width, then the rest split by a nested dock.
    sidebar = root.add(Panel(), side="right", size=0.25)
    body = root.add(Dock(), side="fill")
    body.add(Region("preview", (120, 170, 220)), side="top", size=0.6)
    body.add(Region("timeline", (150, 200, 160)), side="fill")

    # Toolbar: a row of buttons, then a label pushed along by a weighted spacer.
    bar = toolbar.add(Row(fill_parent=True, padding=8, spacing=8, align="center"))
    for name in ("Open", "Save", "Export"):
        bar.add(Button(name, (0, 0, 92, 34)))
    bar.add(Widget(), weight=1)  # an empty, weighted widget eats the slack
    bar.add(Label("no document", font_size=15))

    # Sidebar: a heading, a list that takes all the leftover height, then footer buttons.
    panel = sidebar.add(Column(fill_parent=True, padding=12, spacing=8, stretch=True))
    panel.add(Label("Layers", font_size=20, bold=True))
    panel.add(Region("list", (200, 170, 130)), weight=1)
    panel.add(Button("Add layer", (0, 0, 0, 34)))
    panel.add(Button("Remove", (0, 0, 0, 34)))

    status.add(Column(fill_parent=True, padding=7)).add(
        Label("Resize the window: nothing here is positioned by hand.", font_size=14)
    )

    app.run()


if __name__ == "__main__":
    main()
