"""A scrollable list built as a custom widget.

Shows three things the built-in widgets don't cover on their own: handling the scroll
wheel with `on_mouse_wheel`, clipping your drawing to your own rect so rows can't spill
out, and exposing a `Signal` so the rest of the app can react to a selection.

Run with:  uv run python demo/scrollable_list.py
"""

import pygame

from pygame_gui_lib import App, Label, Panel, Signal, Widget, get_font

ROW_HEIGHT = 30


class ScrollList(Widget):
    """A vertical list of strings that scrolls with the wheel and emits `selected`."""

    def __init__(self, rect: tuple[int, int, int, int], items: list[str]) -> None:
        super().__init__(rect)
        self.items = items
        self.index = 0
        self.selected: Signal[[int, str]] = Signal()
        self._scroll = 0.0
        self._hover = -1

    @property
    def _max_scroll(self) -> float:
        return max(0.0, len(self.items) * ROW_HEIGHT - self.rect.height)

    def _row_at(self, pos: tuple[int, int]) -> int:
        row = int((pos[1] - self.rect.y + self._scroll) // ROW_HEIGHT)
        return row if 0 <= row < len(self.items) else -1

    def on_mouse_wheel(self, pos: tuple[int, int], dx: int, dy: int) -> bool:
        self._scroll = max(0.0, min(self._scroll - dy * ROW_HEIGHT, self._max_scroll))
        return True

    def on_mouse_move(self, pos: tuple[int, int], rel: tuple[int, int]) -> bool:
        self._hover = self._row_at(pos) if self.rect.collidepoint(pos) else -1
        return False

    def on_mouse_leave(self) -> None:
        self._hover = -1

    def on_mouse_down(self, pos: tuple[int, int], button: int) -> bool:
        row = self._row_at(pos)
        if button == 1 and row >= 0:
            self.index = row
            self.selected.emit(row, self.items[row])
        return True

    def draw(self, surface: pygame.Surface) -> None:
        theme = self.theme
        pygame.draw.rect(surface, theme.surface, self.rect, border_radius=theme.radius)

        # Clip so rows scrolled past the edges are not drawn outside the widget.
        previous_clip = surface.get_clip()
        surface.set_clip(self.rect)

        font = get_font(16)
        first = max(0, int(self._scroll // ROW_HEIGHT))
        last = min(len(self.items), first + self.rect.height // ROW_HEIGHT + 2)
        for row in range(first, last):
            top = self.rect.y + row * ROW_HEIGHT - round(self._scroll)
            box = pygame.Rect(self.rect.x, top, self.rect.width, ROW_HEIGHT)
            if row == self.index:
                pygame.draw.rect(surface, theme.primary, box)
            elif row == self._hover:
                pygame.draw.rect(surface, theme.primary_active, box)
            color = theme.on_primary if row in (self.index, self._hover) else theme.text
            surface.blit(font.render(self.items[row], True, color), (box.x + 10, box.y + 6))

        surface.set_clip(previous_clip)
        pygame.draw.rect(surface, theme.border, self.rect, 1, border_radius=theme.radius)
        self._draw_scrollbar(surface)

    def _draw_scrollbar(self, surface: pygame.Surface) -> None:
        if self._max_scroll <= 0:
            return
        track_height = self.rect.height
        thumb_height = max(24, int(track_height * track_height / (len(self.items) * ROW_HEIGHT)))
        travel = track_height - thumb_height
        offset = int(travel * (self._scroll / self._max_scroll))
        thumb = pygame.Rect(self.rect.right - 7, self.rect.y + offset, 5, thumb_height)
        pygame.draw.rect(surface, self.theme.text_muted, thumb, border_radius=3)


def main() -> None:
    app = App((560, 420), title="Scrollable list")

    app.add(Label("Scroll with the wheel, click to select", (24, 20), font_size=20))
    app.add(Panel((22, 56, 304, 304), border_width=1))

    items = [f"Item {n:02d}" for n in range(1, 41)]
    listing = app.add(ScrollList((24, 58, 300, 300), items))

    detail = app.add(Label("Item 01", (350, 60), font_size=24, bold=True))
    hint = app.add(Label("nothing selected yet", (350, 96), font_size=15))

    def on_selected(index: int, text: str) -> None:
        detail.text = text
        hint.text = f"row {index + 1} of {len(items)}"

    listing.selected.connect(on_selected)
    app.run()


if __name__ == "__main__":
    main()
