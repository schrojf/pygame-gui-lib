"""A small overlay showing the current frame rate.

A nod to the original university project, whose first widget was an FPS readout.
"""

from __future__ import annotations

import pygame
from pygame.typing import ColorLike

from ..fonts import get_font
from ..widget import Widget


class FpsCounter(Widget):
    """Draws ``FPS <n>`` using the owning app's clock. Handy while developing."""

    def __init__(
        self,
        pos: tuple[int, int] = (8, 8),
        *,
        color: ColorLike | None = None,
        font_size: int | None = None,
    ) -> None:
        """Create an FPS overlay with its top-left corner at ``pos``."""
        super().__init__((pos[0], pos[1], 0, 0))
        self._color = color
        self.font_size = font_size

    def draw(self, surface: pygame.Surface) -> None:
        theme = self.theme
        app = self.app
        fps = app.clock.get_fps() if app is not None else 0.0
        size = self.font_size if self.font_size is not None else theme.font_size
        color = self._color if self._color is not None else theme.text_muted
        text = get_font(size, theme.font_name).render(f"FPS {fps:4.0f}", True, color)
        self.rect.size = text.get_size()
        surface.blit(text, self.rect)
