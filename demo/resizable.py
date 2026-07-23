"""A layout that reflows when the window is resized -- with no resize handling at all.

`Dock` carves regions off the edges of its area, and `fill_parent=True` makes the outer
dock adopt the window rect. Layout runs every frame, so resizing just works: there is no
`app.resized` handler here for the layout, and no coordinate arithmetic anywhere.

Doing it by hand means computing a rect for every region, clamping them, and recomputing
the lot from a resize callback. This file used to do exactly that.

Run with:  uv run python demo/resizable.py
"""

import pygame

from pygame_gui_lib import App, Button, Column, Dock, Label, Panel, Widget


class Checkerboard(Widget):
    """Fills whatever space it is given, so the reflow is easy to see."""

    def draw(self, surface: pygame.Surface) -> None:
        pygame.draw.rect(surface, (32, 36, 46), self.rect)
        for row in range(0, self.rect.height, 40):
            for col in range(0, self.rect.width, 40):
                if (row + col) // 40 % 2 == 0:
                    continue
                cell = pygame.Rect(self.rect.x + col, self.rect.y + row, 40, 40)
                pygame.draw.rect(surface, (42, 47, 60), cell.clip(self.rect))
        pygame.draw.rect(surface, self.theme.border, self.rect, 1)


def main() -> None:
    app = App((820, 560), title="Resize me", resizable=True)

    # One dock filling the window; every region below is carved out of it.
    root = app.add(Dock(fill_parent=True))
    footer = root.add(Panel(color=(30, 33, 41), radius=0), side="bottom", size=40)
    sidebar = root.add(Panel(color=(30, 33, 41), radius=0), side="right", size=200)
    root.add(Checkerboard(), side="fill")

    # A Column with fill_parent inside a plain Panel fills that panel.
    menu = sidebar.add(Column(fill_parent=True, padding=20, spacing=10))
    menu.add(Label("Sidebar", font_size=22, bold=True))
    menu.add(Label("Fixed width."))
    menu.add(Label("The middle grows."))
    menu.add(Button("Quit", (0, 0, 150, 38), on_click=app.quit))

    size_label = footer.add(Column(fill_parent=True, padding=12)).add(Label("", font_size=15))

    # The only thing a resize needs a callback for here is the readout, not the layout.
    def report(width: int, height: int) -> None:
        size_label.text = f"window {width} x {height}   (drag an edge)"

    app.resized.connect(report)
    report(*app.size)
    app.run()


if __name__ == "__main__":
    main()
