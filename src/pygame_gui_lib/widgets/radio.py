"""Mutually exclusive radio buttons."""

from __future__ import annotations

from collections.abc import Callable, Sequence

import pygame

from ..fonts import CachedText
from ..layout import Column
from ..signal import Signal
from ..widget import Widget


class RadioButton(Widget):
    """A single radio dial with a label.

    Usually you don't create these directly — :class:`RadioGroup` builds and arranges them
    and enforces that only one is selected. It emits :attr:`clicked` rather than selecting
    itself, so the group stays in charge.
    """

    def __init__(
        self,
        label: str,
        pos: tuple[int, int] = (0, 0),
        *,
        selected: bool = False,
        dial_size: int = 20,
        font_size: int | None = None,
    ) -> None:
        super().__init__((pos[0], pos[1], dial_size, dial_size))
        self.label = label
        self.selected = selected
        self.dial_size = dial_size
        self.font_size = font_size
        self.clicked: Signal[[]] = Signal()
        """Emitted when this dial is clicked (the group decides what that means)."""
        self._label = CachedText()

    def on_mouse_down(self, pos: tuple[int, int], button: int) -> bool:
        if button == 1:
            self.clicked.emit()
            return True
        return False

    def draw(self, surface: pygame.Surface) -> None:
        theme = self.theme
        radius = self.dial_size // 2
        center = (self.rect.x + radius, self.rect.y + radius)

        pygame.draw.circle(surface, theme.surface, center, radius)
        ring = theme.primary if (self.selected or self.hovered) else theme.border
        pygame.draw.circle(surface, ring, center, radius, 2)
        if self.selected:
            pygame.draw.circle(surface, theme.primary, center, max(2, radius - 5))

        right = self.rect.x + self.dial_size
        if self.label:
            size = self.font_size if self.font_size is not None else theme.font_size
            text = self._label.render(self.label, size, theme.font_name, color=theme.text)
            text_x = right + 8
            surface.blit(text, (text_x, center[1] - text.get_height() // 2))
            right = text_x + text.get_width()

        # Keep the clickable area matching what was drawn.
        self.rect.width = right - self.rect.x
        self.rect.height = self.dial_size


class RadioGroup(Column):
    """A vertical list of options where exactly one is selected.

    ``options`` are plain strings, and the selected one is available as :attr:`value`::

        quality = app.add(RadioGroup(["Low", "Medium", "High"], (20, 20), selected="Medium"))
        quality.changed.connect(lambda choice: print(choice))

    It is a :class:`~pygame_gui_lib.layout.Column`, so it arranges its dials itself and
    follows along correctly when placed inside another layout container.
    """

    def __init__(
        self,
        options: Sequence[str],
        pos: tuple[int, int] = (0, 0),
        *,
        selected: str | None = None,
        spacing: int = 8,
        dial_size: int = 20,
        on_change: Callable[[str], object] | None = None,
        font_size: int | None = None,
    ) -> None:
        """Create a radio group.

        Args:
            options: The choices, in display order.
            pos: Top-left position in screen pixels.
            selected: Initially selected option; defaults to the first.
            spacing: Vertical gap between options in pixels.
            dial_size: Diameter of each dial in pixels.
            on_change: Optional handler connected to :attr:`changed`.
            font_size: Label size; defaults to the theme's ``font_size``.
        """
        super().__init__(pos, spacing=spacing)
        self.options = list(options)
        self.changed: Signal[[str]] = Signal()
        """Emitted with the newly selected option."""
        if on_change is not None:
            self.changed.connect(on_change)

        self._value = (
            selected if selected in self.options else (self.options[0] if self.options else "")
        )

        for option in self.options:
            button = RadioButton(
                option,
                selected=(option == self._value),
                dial_size=dial_size,
                font_size=font_size,
            )
            # Bind the option per iteration, not by closing over the loop variable.
            button.clicked.connect(lambda opt=option: self._select(opt))
            self.add(button)

    @property
    def value(self) -> str:
        """The selected option. Setting it updates the dials and emits :attr:`changed`."""
        return self._value

    @value.setter
    def value(self, option: str) -> None:
        self._select(option)

    def _select(self, option: str) -> None:
        if option not in self.options or option == self._value:
            return
        self._value = option
        for child in self.children:
            if isinstance(child, RadioButton):
                child.selected = child.label == option
        self.request_redraw()
        self.changed.emit(option)
