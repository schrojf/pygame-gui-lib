"""A horizontal slider for choosing a numeric value by dragging."""

from __future__ import annotations

from collections.abc import Callable

import pygame
from pygame.typing import RectLike

from ..signal import Signal
from ..widget import Widget


class Slider(Widget):
    """A draggable horizontal track that selects a value in ``[minimum, maximum]``.

    The current value is available as :attr:`value` (also settable in code, which emits
    :attr:`changed` and repositions the knob). Pass ``step`` to snap to discrete values.
    """

    def __init__(
        self,
        minimum: float = 0.0,
        maximum: float = 1.0,
        value: float | None = None,
        rect: RectLike = (0, 0, 220, 28),
        *,
        step: float | None = None,
        on_change: Callable[[float], object] | None = None,
        tooltip: str | None = None,
    ) -> None:
        """Create a slider.

        Args:
            minimum: Lowest selectable value.
            maximum: Highest selectable value.
            value: Initial value; defaults to ``minimum``.
            rect: Position and size in screen pixels.
            step: If given, values snap to multiples of this above ``minimum``.
            on_change: Optional handler connected to :attr:`changed` for convenience.
            tooltip: Text shown in a floating box once the pointer rests on the slider.
                Suppressed while dragging, so it never covers the value being set.
        """
        super().__init__(rect, tooltip=tooltip)
        self.minimum = float(minimum)
        self.maximum = float(maximum)
        self.step = step
        self.changed: Signal[[float]] = Signal()
        """Emitted with the new value whenever it changes."""
        if on_change is not None:
            self.changed.connect(on_change)
        self._value = self._clamp(float(value) if value is not None else self.minimum)
        self._dragging = False

    @property
    def value(self) -> float:
        return self._value

    @value.setter
    def value(self, new_value: float) -> None:
        clamped = self._clamp(new_value)
        if clamped != self._value:
            self._value = clamped
            self.request_redraw()
            self.changed.emit(clamped)

    @property
    def ratio(self) -> float:
        """The value's position along the track as a fraction in ``[0.0, 1.0]``."""
        span = self.maximum - self.minimum
        return 0.0 if span == 0 else (self._value - self.minimum) / span

    def _clamp(self, value: float) -> float:
        value = max(self.minimum, min(self.maximum, value))
        if self.step:
            steps = round((value - self.minimum) / self.step)
            value = min(self.maximum, self.minimum + steps * self.step)
            # Snapping accumulates binary-float dust (0.35 would come out as
            # 0.35000000000000003), which leaks into callers' saved values.
            value = round(value, 10)
        return value

    def _value_from_x(self, x: int) -> float:
        t = (x - self.rect.left) / max(1, self.rect.width)
        t = max(0.0, min(1.0, t))
        return self.minimum + t * (self.maximum - self.minimum)

    def on_mouse_down(self, pos: tuple[int, int], button: int) -> bool:
        if button == 1:
            self._dragging = True
            self.value = self._value_from_x(pos[0])
            return True
        return False

    def on_mouse_move(self, pos: tuple[int, int], rel: tuple[int, int]) -> bool:
        if self._dragging:
            self.value = self._value_from_x(pos[0])
            return True
        return False

    def on_mouse_up(self, pos: tuple[int, int], button: int) -> bool:
        if button == 1 and self._dragging:
            self._dragging = False
            return True
        return False

    def draw(self, surface: pygame.Surface) -> None:
        theme = self.theme
        cy = self.rect.centery
        radius = self.rect.height // 2 - 2

        track = pygame.Rect(self.rect.left, cy - 3, self.rect.width, 6)
        pygame.draw.rect(surface, theme.surface, track, border_radius=3)

        fill_width = int(self.ratio * self.rect.width)
        if fill_width > 0:
            fill = pygame.Rect(self.rect.left, cy - 3, fill_width, 6)
            pygame.draw.rect(surface, theme.primary, fill, border_radius=3)

        knob_x = self.rect.left + fill_width
        knob_color = theme.accent if self._dragging else theme.on_primary
        pygame.draw.circle(surface, knob_color, (knob_x, cy), radius)
        pygame.draw.circle(surface, theme.primary_active, (knob_x, cy), radius, 2)
