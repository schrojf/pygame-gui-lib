"""A widget that shows a surface, scaled to fit."""

from __future__ import annotations

import pygame
from pygame.typing import ColorLike, RectLike

from ..fonts import render_text
from ..widget import Widget


class ImageView(Widget):
    """Draws a :class:`pygame.Surface` scaled to fit, keeping its aspect ratio.

    The image is centred and letterboxed, so the widget's own rect stays put no matter
    what shape you hand it::

        view = app.add(ImageView((20, 20, 480, 320)))
        view.image = pygame.image.load("shoe.png").convert()

    While :attr:`image` is ``None`` the widget shows :attr:`message` instead, which makes
    it usable as a placeholder before anything has loaded. Newlines in the message are
    honoured, with the first line in the theme's text colour and the rest muted.

    Frames from OpenCV or any other numpy source go through
    :func:`pygame.image.frombuffer`::

        scaled = cv2.resize(frame, (w, h))  # far faster than scaling in pygame
        view.image = pygame.image.frombuffer(scaled.data, (w, h), "BGR").convert()

    Scaling happens once per assignment rather than once per frame, so a static image
    costs nothing to keep on screen.
    """

    def __init__(
        self,
        rect: RectLike = (0, 0, 320, 240),
        *,
        image: pygame.Surface | None = None,
        message: str = "",
        padding: int = 0,
        background: ColorLike | None = None,
        border: bool = True,
        smooth: bool = True,
    ) -> None:
        """Create an image view.

        Args:
            rect: Position and size in screen pixels.
            image: Initial surface, or ``None`` to show ``message``.
            message: Placeholder text shown while there is no image.
            padding: Inner margin kept clear around the image.
            background: Fill behind the image; defaults to the theme's ``surface``.
            border: Draw a one-pixel border in the theme's colour.
            smooth: Scale smoothly. Turn off for pixel art or a large speed win.
        """
        super().__init__(rect)
        self.message = message
        self.padding = padding
        self.background = background
        self.border = border
        self.smooth = smooth
        self._image: pygame.Surface | None = None
        self._scaled: pygame.Surface | None = None
        self._scaled_for: tuple[int, int, int, int] | None = None
        if image is not None:
            self.image = image

    @property
    def image(self) -> pygame.Surface | None:
        """The surface on show. Setting it rescales and schedules a repaint."""
        return self._image

    @image.setter
    def image(self, surface: pygame.Surface | None) -> None:
        self._image = surface
        self._scaled = None
        self._scaled_for = None
        self.request_redraw()

    @property
    def image_rect(self) -> pygame.Rect:
        """Where the scaled image lands on screen; empty while there is no image.

        Useful for mapping a click back to a pixel in the original image.
        """
        if self._image is None:
            return pygame.Rect(self.rect.centerx, self.rect.centery, 0, 0)
        size = self._fit(self._image.get_size())
        return pygame.Rect((0, 0), size).move_to(center=self.rect.center)

    def _fit(self, size: tuple[int, int]) -> tuple[int, int]:
        """Largest size fitting inside the padded rect that keeps the aspect ratio."""
        width, height = size
        if width <= 0 or height <= 0:
            return (0, 0)
        box_w = max(1, self.rect.width - 2 * self.padding)
        box_h = max(1, self.rect.height - 2 * self.padding)
        scale = min(box_w / width, box_h / height)
        return max(1, round(width * scale)), max(1, round(height * scale))

    def _rescale(self) -> pygame.Surface | None:
        """Scale on demand, reusing the last result while nothing relevant changed."""
        if self._image is None:
            return None
        key = (*self._image.get_size(), self.rect.width, self.rect.height)
        if self._scaled is not None and self._scaled_for == key:
            return self._scaled
        target = self._fit(self._image.get_size())
        if target == (0, 0):
            return None
        if target == self._image.get_size():
            self._scaled = self._image
        elif self.smooth:
            self._scaled = pygame.transform.smoothscale(self._image, target)
        else:
            self._scaled = pygame.transform.scale(self._image, target)
        self._scaled_for = key
        return self._scaled

    def draw(self, surface: pygame.Surface) -> None:
        theme = self.theme
        background = self.background if self.background is not None else theme.surface
        pygame.draw.rect(surface, background, self.rect, border_radius=theme.radius)

        scaled = self._rescale()
        if scaled is not None:
            surface.blit(scaled, scaled.get_rect(center=self.rect.center))
        elif self.message:
            self._draw_message(surface)

        if self.border:
            pygame.draw.rect(surface, theme.border, self.rect, 1, border_radius=theme.radius)

    def _draw_message(self, surface: pygame.Surface) -> None:
        theme = self.theme
        lines = self.message.split("\n")
        line_height = theme.font_size + 9
        top = self.rect.centery - (len(lines) - 1) * line_height // 2
        for index, line in enumerate(lines):
            color = theme.text if index == 0 else theme.text_muted
            text = render_text(line, theme.font_size, theme.font_name, color=color)
            surface.blit(text, text.get_rect(center=(self.rect.centerx, top + index * line_height)))
