"""A horizontal progress bar."""

from __future__ import annotations

import pygame
from pygame.typing import ColorLike, RectLike

from ..fonts import render_text
from ..widget import Widget


class ProgressBar(Widget):
    """Shows how far along a task is, as a filled track with an optional caption.

    Set :attr:`value` (and :attr:`maximum`) as work proceeds::

        bar = app.add(ProgressBar((20, 20, 260, 22), maximum=len(jobs)))
        bar.value = done

    By default the caption is the percentage; set :attr:`text` to show something else
    (``"3 / 12"``, say), or pass ``show_text=False`` for a bare bar.
    """

    def __init__(
        self,
        rect: RectLike = (0, 0, 240, 22),
        *,
        value: float = 0.0,
        maximum: float = 1.0,
        show_text: bool = True,
        color: ColorLike | None = None,
        font_size: int | None = None,
    ) -> None:
        """Create a progress bar.

        Args:
            rect: Position and size in screen pixels.
            value: Initial progress, between ``0`` and ``maximum``.
            maximum: The value that counts as complete. Values ``<= 0`` render as empty.
            show_text: Draw a caption on top of the bar.
            color: Fill colour; defaults to the theme's ``primary``.
            font_size: Caption size; defaults to the theme's ``font_size``.
        """
        super().__init__(rect)
        self.maximum = maximum
        self.show_text = show_text
        self.color = color
        self.font_size = font_size
        self._value = value
        self._text: str | None = None

    @property
    def value(self) -> float:
        """Progress so far. Setting it schedules a repaint."""
        return self._value

    @value.setter
    def value(self, new_value: float) -> None:
        if new_value != self._value:
            self._value = new_value
            self.request_redraw()

    @property
    def text(self) -> str | None:
        """Caption override. ``None`` shows the percentage."""
        return self._text

    @text.setter
    def text(self, caption: str | None) -> None:
        if caption != self._text:
            self._text = caption
            self.request_redraw()

    @property
    def fraction(self) -> float:
        """Progress as a fraction in ``[0.0, 1.0]``."""
        if self.maximum <= 0:
            return 0.0
        return max(0.0, min(1.0, self.value / self.maximum))

    def draw(self, surface: pygame.Surface) -> None:
        theme = self.theme
        radius = min(self.rect.height // 2, theme.radius)
        pygame.draw.rect(surface, theme.surface, self.rect, border_radius=radius)

        filled = int(self.rect.width * self.fraction)
        if filled > 0:
            fill_rect = pygame.Rect(self.rect.x, self.rect.y, filled, self.rect.height)
            color = self.color if self.color is not None else theme.primary
            pygame.draw.rect(surface, color, fill_rect, border_radius=radius)

        pygame.draw.rect(surface, theme.border, self.rect, width=1, border_radius=radius)

        if self.show_text:
            caption = self._text if self._text is not None else f"{self.fraction * 100:.0f}%"
            size = self.font_size if self.font_size is not None else theme.font_size
            label = render_text(caption, size, theme.font_name, color=theme.text)
            surface.blit(label, label.get_rect(center=self.rect.center))
