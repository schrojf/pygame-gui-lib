"""A clickable text button."""

from __future__ import annotations

from collections.abc import Callable

import pygame
from pygame.typing import RectLike

from ..fonts import CachedText
from ..signal import Signal
from ..widget import Widget


class Button(Widget):
    """A rectangular button that emits :attr:`clicked` when pressed and released on it.

    Connect handlers to react::

        button = Button("Save")
        button.clicked.connect(save_document)

    The button reflects hover and pressed states using the theme's ``primary`` colours.
    A press is only counted as a click if the pointer is still over the button when the
    mouse is released.
    """

    def __init__(
        self,
        text: str,
        rect: RectLike = (0, 0, 160, 44),
        *,
        on_click: Callable[[], object] | None = None,
        font_size: int | None = None,
        tooltip: str | None = None,
    ) -> None:
        """Create a button.

        Args:
            text: The button label.
            rect: Position and size in screen pixels.
            on_click: Optional handler connected to :attr:`clicked` for convenience.
            font_size: Label point size; defaults to the theme's ``font_size``.
            tooltip: Text shown in a floating box once the pointer rests on the button.
        """
        super().__init__(rect, tooltip=tooltip)
        self.text = text
        self.font_size = font_size
        self.clicked: Signal[[]] = Signal()
        """Emitted (with no arguments) on a completed click."""
        if on_click is not None:
            self.clicked.connect(on_click)
        self._pressed = False
        self._label = CachedText()

    def on_mouse_down(self, pos: tuple[int, int], button: int) -> bool:
        if button == 1:
            self._pressed = True
            return True
        return False

    def on_mouse_up(self, pos: tuple[int, int], button: int) -> bool:
        if button == 1 and self._pressed:
            self._pressed = False
            if self.rect.collidepoint(pos):
                self.clicked.emit()
            return True
        return False

    def on_mouse_leave(self) -> None:
        self._pressed = False

    def draw(self, surface: pygame.Surface) -> None:
        theme = self.theme
        if not self.enabled:
            color = theme.text_muted
        elif self._pressed and self.hovered:
            color = theme.primary_active
        elif self.hovered:
            color = theme.primary_hover
        else:
            color = theme.primary
        pygame.draw.rect(surface, color, self.rect, border_radius=theme.radius)

        size = self.font_size if self.font_size is not None else theme.font_size
        label = self._label.render(self.text, size, theme.font_name, color=theme.on_primary)
        surface.blit(label, label.get_rect(center=self.rect.center))
