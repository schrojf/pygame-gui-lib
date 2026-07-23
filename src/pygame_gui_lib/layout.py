"""Simple layout containers that position their children for you.

:class:`Column` stacks children vertically, :class:`Row` arranges them horizontally. Both
re-run their layout every frame, so they cope with children that resize themselves (a
:class:`~pygame_gui_lib.widgets.label.Label` whose text changed, say) and with being moved
around.

Because the library uses absolute screen coordinates, these containers simply *assign*
positions to their children — there is no separate coordinate space to reason about.
"""

from __future__ import annotations

from typing import Literal, TypeVar

import pygame

from .container import Container
from .widget import Widget

Align = Literal["start", "center", "end"]
"""Cross-axis alignment: left/top, centred, or right/bottom."""

W = TypeVar("W", bound=Widget)


class _Stack(Container):
    """Shared behaviour for :class:`Column` and :class:`Row`."""

    def __init__(
        self,
        pos: tuple[int, int] = (0, 0),
        *,
        spacing: int = 8,
        padding: int = 0,
        align: Align = "start",
    ) -> None:
        """Create a stack anchored at ``pos``.

        Args:
            pos: Top-left position in screen pixels.
            spacing: Gap between children along the stacking axis.
            padding: Inner padding on all sides.
            align: Cross-axis alignment of children.
        """
        super().__init__((pos[0], pos[1], 0, 0))
        self.spacing = spacing
        self.padding = padding
        self.align = align

    def add(self, widget: W) -> W:
        added = super().add(widget)
        self.layout()
        return added

    def update(self, dt: float) -> None:
        # Re-layout each frame so self-sizing children stay correctly placed.
        self.layout()
        super().update(dt)

    def draw(self, surface: pygame.Surface) -> None:
        self.layout()
        super().draw(surface)

    def layout(self) -> None:
        """Reposition children and resize this container. Implemented by subclasses."""
        raise NotImplementedError

    def _visible_children(self) -> list[Widget]:
        return [child for child in self.children if child.visible]

    def _refresh_nested(self, children: list[Widget]) -> None:
        """Re-layout nested stacks so the size they report is current.

        A stack's size depends only on its children, not on its own position, so this is
        safe to do before we have placed it.
        """
        for child in children:
            if isinstance(child, _Stack):
                child.layout()

    def _place(self, child: Widget, x: int, y: int) -> None:
        """Move ``child`` and, if it is itself a stack, cascade the move to its children."""
        child.move_to(x, y)
        if isinstance(child, _Stack):
            child.layout()


class Column(_Stack):
    """Stacks children top to bottom.

    ``align`` controls horizontal placement within the column's width::

        column = app.add(Column((24, 24), spacing=12, align="center"))
        column.add(Label("Title"))
        column.add(Button("OK", (0, 0, 120, 40)))

    Child ``x``/``y`` are assigned by the column, so you only choose each child's *size*.
    """

    def layout(self) -> None:
        children = self._visible_children()
        if not children:
            self.rect.size = (2 * self.padding, 2 * self.padding)
            return

        self._refresh_nested(children)
        widest = max(child.layout_size[0] for child in children)
        x0 = self.rect.x + self.padding
        y = self.rect.y + self.padding

        for child in children:
            width, height = child.layout_size
            if self.align == "center":
                child_x = x0 + (widest - width) // 2
            elif self.align == "end":
                child_x = x0 + widest - width
            else:
                child_x = x0
            self._place(child, child_x, y)
            y += height + self.spacing

        total_height = y - self.spacing - self.rect.y + self.padding
        self.rect.size = (widest + 2 * self.padding, total_height)


class Row(_Stack):
    """Arranges children left to right.

    ``align`` controls vertical placement within the row's height (``"start"`` = top,
    ``"center"``, ``"end"`` = bottom).
    """

    def layout(self) -> None:
        children = self._visible_children()
        if not children:
            self.rect.size = (2 * self.padding, 2 * self.padding)
            return

        self._refresh_nested(children)
        tallest = max(child.layout_size[1] for child in children)
        x = self.rect.x + self.padding
        y0 = self.rect.y + self.padding

        for child in children:
            width, height = child.layout_size
            if self.align == "center":
                child_y = y0 + (tallest - height) // 2
            elif self.align == "end":
                child_y = y0 + tallest - height
            else:
                child_y = y0
            self._place(child, x, child_y)
            x += width + self.spacing

        total_width = x - self.spacing - self.rect.x + self.padding
        self.rect.size = (total_width, tallest + 2 * self.padding)


def spacer(width: int = 0, height: int = 0) -> Widget:
    """An invisible fixed-size widget, handy for adding a gap inside a Row or Column."""
    return Widget((0, 0, width, height))
