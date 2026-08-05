"""A labelled on/off checkbox."""

from __future__ import annotations

from collections.abc import Callable

import pygame

from ..fonts import CachedText
from ..signal import Signal
from ..widget import Widget


class Checkbox(Widget):
    """A square toggle with an optional text label.

    Clicking anywhere on the box or its label flips :attr:`checked` and emits
    :attr:`toggled` with the new state. The clickable rect (and thus :attr:`rect`) is
    recomputed each frame to include the label text at the current theme's font.
    """

    def __init__(
        self,
        label: str = "",
        pos: tuple[int, int] = (0, 0),
        *,
        checked: bool = False,
        box_size: int = 22,
        on_toggle: Callable[[bool], object] | None = None,
        font_size: int | None = None,
        tooltip: str | None = None,
    ) -> None:
        """Create a checkbox.

        Args:
            label: Text shown to the right of the box (may be empty).
            pos: Top-left position in screen pixels.
            checked: Initial state.
            box_size: Side length of the square box in pixels.
            on_toggle: Optional handler connected to :attr:`toggled` for convenience.
            font_size: Label point size; defaults to the theme's ``font_size``.
            tooltip: Text shown in a floating box once the pointer rests on the checkbox.
        """
        super().__init__((pos[0], pos[1], box_size, box_size), tooltip=tooltip)
        self.label = label
        self.box_size = box_size
        self.font_size = font_size
        self.toggled: Signal[[bool]] = Signal()
        """Emitted with the new checked state whenever the box is toggled."""
        if on_toggle is not None:
            self.toggled.connect(on_toggle)
        self._checked = checked
        self._label = CachedText()

    @property
    def checked(self) -> bool:
        """Whether the box is ticked. Setting it repaints but does not emit :attr:`toggled`."""
        return self._checked

    @checked.setter
    def checked(self, value: bool) -> None:
        if value != self._checked:
            self._checked = value
            self.request_redraw()

    def on_mouse_down(self, pos: tuple[int, int], button: int) -> bool:
        if button == 1:
            self.checked = not self.checked
            self.toggled.emit(self.checked)
            return True
        return False

    def draw(self, surface: pygame.Surface) -> None:
        theme = self.theme
        box = pygame.Rect(self.rect.x, self.rect.y, self.box_size, self.box_size)

        pygame.draw.rect(surface, theme.surface, box, border_radius=4)
        pygame.draw.rect(surface, theme.border, box, width=2, border_radius=4)
        if self._checked:
            inner = box.inflate(-8, -8)
            pygame.draw.rect(surface, theme.primary, inner, border_radius=3)

        right = box.right
        if self.label:
            size = self.font_size if self.font_size is not None else theme.font_size
            text = self._label.render(self.label, size, theme.font_name, color=theme.text)
            text_x = box.right + 8
            surface.blit(text, (text_x, box.centery - text.get_height() // 2))
            right = text_x + text.get_width()

        # Keep the clickable area in sync with what is drawn.
        self.rect.width = right - self.rect.x
        self.rect.height = self.box_size
