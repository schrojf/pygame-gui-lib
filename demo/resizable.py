"""A layout that reflows when the window is resized.

`App(resizable=True)` lets the user drag the window edges. The library resizes the display
surface and the root container, then emits `app.resized` -- repositioning your own
top-level widgets is up to you, because only your app knows how its layout should adapt.

Run with:  uv run python demo/resizable.py
"""

import pygame

from pygame_gui_lib import App, Button, Column, Label, Panel, Widget

SIDEBAR_WIDTH = 200
FOOTER_HEIGHT = 40
MIN_SIZE = (480, 320)


class Checkerboard(Widget):
    """Fills whatever space it is given, so the reflow is easy to see."""

    def draw(self, surface: pygame.Surface) -> None:
        theme = self.theme
        pygame.draw.rect(surface, (32, 36, 46), self.rect)
        for row in range(0, self.rect.height, 40):
            for col in range(0, self.rect.width, 40):
                if (row + col) // 40 % 2 == 0:
                    continue
                cell = pygame.Rect(self.rect.x + col, self.rect.y + row, 40, 40)
                pygame.draw.rect(surface, (42, 47, 60), cell.clip(self.rect))
        pygame.draw.rect(surface, theme.border, self.rect, 1)


def main() -> None:
    app = App((820, 560), title="Resize me", resizable=True)

    content = app.add(Checkerboard())
    sidebar = app.add(Panel((0, 0, SIDEBAR_WIDTH, 0), color=(30, 33, 41), radius=0))
    footer = app.add(Panel((0, 0, 0, FOOTER_HEIGHT), color=(30, 33, 41), radius=0))

    column = app.add(Column((0, 0), spacing=10))
    column.add(Label("Sidebar", font_size=22, bold=True))
    column.add(Label("Fixed width."))
    column.add(Button("Quit", (0, 0, 150, 38), on_click=app.quit))

    size_label = app.add(Label("", (0, 0), font_size=15))

    def layout(width: int, height: int) -> None:
        # Clamp so the regions can never overlap or invert at tiny sizes.
        width = max(MIN_SIZE[0], width)
        height = max(MIN_SIZE[1], height)
        content_width = width - SIDEBAR_WIDTH

        content.rect = pygame.Rect(0, 0, content_width, height - FOOTER_HEIGHT)
        sidebar.rect = pygame.Rect(content_width, 0, SIDEBAR_WIDTH, height)
        footer.rect = pygame.Rect(0, height - FOOTER_HEIGHT, content_width, FOOTER_HEIGHT)
        column.move_to(content_width + 20, 20)
        size_label.move_to(14, height - FOOTER_HEIGHT + 12)
        size_label.text = f"window {width} x {height}   (drag an edge)"

    app.resized.connect(layout)
    layout(*app.size)
    app.run()


if __name__ == "__main__":
    main()
