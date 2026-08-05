"""A dropdown (select) that opens a list of options."""

from __future__ import annotations

from collections.abc import Callable, Sequence

import pygame

from ..fonts import CachedText, render_text
from ..signal import Signal
from ..widget import Widget


class Dropdown(Widget):
    """A closed box showing the current choice; clicking it opens the list.

    Clicking an option selects it and closes the list; clicking anywhere else closes it
    without changing the selection (the app drops focus, which closes the popup).

    While open the widget marks itself as an :attr:`~pygame_gui_lib.widget.Widget.overlay`
    so the list is drawn above every other widget, and it grows its ``rect`` to cover the
    list so clicks land on it. Layout containers still reserve only the closed size, via
    :attr:`~pygame_gui_lib.widget.Widget.layout_size`.
    """

    def __init__(
        self,
        options: Sequence[str],
        rect: tuple[int, int, int, int] = (0, 0, 220, 40),
        *,
        selected: str | None = None,
        on_change: Callable[[str], object] | None = None,
        font_size: int | None = None,
        padding: int = 10,
        tooltip: str | None = None,
    ) -> None:
        """Create a dropdown.

        Args:
            options: The choices, in display order.
            rect: Position and size of the *closed* box in screen pixels.
            selected: Initially selected option; defaults to the first.
            on_change: Optional handler connected to :attr:`changed`.
            font_size: Text size; defaults to the theme's ``font_size``.
            padding: Inner horizontal padding in pixels.
            tooltip: Text shown in a floating box once the pointer rests on the closed box.
        """
        super().__init__(rect, tooltip=tooltip)
        self.focusable = True
        self.options = list(options)
        self.font_size = font_size
        self.padding = padding
        self.changed: Signal[[str]] = Signal()
        """Emitted with the newly selected option."""
        if on_change is not None:
            self.changed.connect(on_change)

        self._value = (
            selected if selected in self.options else (self.options[0] if self.options else "")
        )
        self._box_height = self.rect.height
        self._open = False
        self._hover_index = -1
        self._label = CachedText()

    # -- State ----------------------------------------------------------------

    @property
    def value(self) -> str:
        """The selected option. Setting it emits :attr:`changed`."""
        return self._value

    @value.setter
    def value(self, option: str) -> None:
        if option in self.options and option != self._value:
            self._value = option
            self.request_redraw()
            self.changed.emit(option)

    @property
    def is_open(self) -> bool:
        return self._open

    @property
    def layout_size(self) -> tuple[int, int]:
        # Report the closed size so opening the list doesn't shove neighbours around.
        return (self.rect.width, self._box_height)

    def _set_open(self, opened: bool) -> None:
        self._open = opened
        self.overlay = opened
        # Grow the hit area to cover the popup while open.
        self.rect.height = (
            self._box_height + len(self.options) * self._box_height if opened else self._box_height
        )
        if not opened:
            self._hover_index = -1
        self.request_redraw()

    def on_blur(self) -> None:
        self._set_open(False)

    # -- Geometry -------------------------------------------------------------

    def _box_rect(self) -> pygame.Rect:
        return pygame.Rect(self.rect.x, self.rect.y, self.rect.width, self._box_height)

    def _option_rect(self, index: int) -> pygame.Rect:
        top = self.rect.y + self._box_height + index * self._box_height
        return pygame.Rect(self.rect.x, top, self.rect.width, self._box_height)

    def _index_at(self, pos: tuple[int, int]) -> int:
        """Index of the option under ``pos``, or ``-1``."""
        if not self._open:
            return -1
        for index in range(len(self.options)):
            if self._option_rect(index).collidepoint(pos):
                return index
        return -1

    # -- Input ----------------------------------------------------------------

    def on_mouse_down(self, pos: tuple[int, int], button: int) -> bool:
        if button != 1:
            return False
        if not self._open:
            self.focus()
            self._set_open(True)
            return True

        index = self._index_at(pos)
        if index >= 0:
            self.value = self.options[index]
        self._set_open(False)
        return True

    def on_mouse_move(self, pos: tuple[int, int], rel: tuple[int, int]) -> bool:
        if self._open:
            self._hover_index = self._index_at(pos)
            return True
        return False

    # -- Drawing --------------------------------------------------------------

    def draw(self, surface: pygame.Surface) -> None:
        theme = self.theme
        size = self.font_size if self.font_size is not None else theme.font_size
        box = self._box_rect()

        pygame.draw.rect(surface, theme.surface, box, border_radius=theme.radius)
        border = theme.primary if (self.hovered or self._open) else theme.border
        pygame.draw.rect(surface, border, box, width=2, border_radius=theme.radius)

        label = self._label.render(self._value, size, theme.font_name, color=theme.text)
        surface.blit(label, (box.x + self.padding, box.centery - label.get_height() // 2))
        self._draw_arrow(surface, box, theme.text_muted)

        if self._open:
            self._draw_options(surface, size)

    def _draw_arrow(self, surface: pygame.Surface, box: pygame.Rect, color: object) -> None:
        cx = box.right - self.padding - 5
        cy = box.centery
        points = [(cx - 5, cy - 3), (cx + 5, cy - 3), (cx, cy + 4)]
        if self._open:  # point up when open
            points = [(cx - 5, cy + 3), (cx + 5, cy + 3), (cx, cy - 4)]
        pygame.draw.polygon(surface, color, points)  # pyright: ignore[reportArgumentType]

    def _draw_options(self, surface: pygame.Surface, size: int) -> None:
        theme = self.theme
        popup = pygame.Rect(
            self.rect.x,
            self.rect.y + self._box_height,
            self.rect.width,
            len(self.options) * self._box_height,
        )
        pygame.draw.rect(surface, theme.surface, popup, border_radius=theme.radius)

        for index, option in enumerate(self.options):
            row = self._option_rect(index)
            if index == self._hover_index:
                pygame.draw.rect(surface, theme.primary_hover, row)
            elif option == self._value:
                pygame.draw.rect(surface, theme.primary_active, row)
            color = theme.on_primary if index == self._hover_index else theme.text
            text = render_text(option, size, theme.font_name, color=color)
            surface.blit(text, (row.x + self.padding, row.centery - text.get_height() // 2))

        pygame.draw.rect(surface, theme.border, popup, width=2, border_radius=theme.radius)
