"""Layout containers that position and size their children for you.

Three tools, which compose:

- :class:`Dock` carves regions off the edges of its area (sidebar right, status bar
  bottom, the rest in the middle). This is how you lay out a window.
- :class:`Column` and :class:`Row` stack children along one axis, optionally sharing the
  leftover space by *weight*.
- ``fill_parent=True`` makes a container adopt its parent's rect, so a layout added to
  ``app.root`` tracks the window and reflows on resize with no wiring.

Sizes may be given in pixels (``340``) or as a fraction of the available extent
(``0.25``). A ``float`` below ``1.0`` is a fraction; anything else is pixels.

Layout runs every frame, so containers cope with children that resize themselves and with
the window changing size. Everything still ends up in absolute screen coordinates -- these
containers only compute them for you.
"""

from __future__ import annotations

from typing import Literal, TypeVar

import pygame
from pygame.typing import RectLike

from .container import Container
from .widget import Widget

Align = Literal["start", "center", "end"]
"""Cross-axis alignment: left/top, centred, or right/bottom."""

Side = Literal["top", "bottom", "left", "right", "fill"]
"""Which edge a docked child takes, or ``"fill"`` for whatever is left."""

Size = int | float | None
"""Pixels, a fraction below ``1.0``, or ``None`` to use the child's own size."""

W = TypeVar("W", bound=Widget)


def resolve_size(size: Size, available: int, natural: int) -> int:
    """Turn a pixel count, a fraction of ``available``, or ``None`` into pixels."""
    if size is None:
        return natural
    if isinstance(size, float) and 0.0 < size < 1.0:
        return max(0, round(available * size))
    return max(0, round(size))


class LayoutContainer(Container):
    """Base for containers that assign their children's positions (and sometimes sizes)."""

    def __init__(
        self,
        rect: RectLike = (0, 0, 0, 0),
        *,
        fill_parent: bool = False,
        padding: int = 0,
    ) -> None:
        super().__init__(rect)
        self.fill_parent = fill_parent
        """Adopt the parent's rect each frame. Only applies when the parent is a plain
        container such as ``app.root``; a parent layout assigns this rect instead."""
        self.padding = padding
        self._managed = False

    @property
    def has_definite_size(self) -> bool:
        """Whether something else decides this container's size, so it has room to share."""
        return self.fill_parent or self._managed

    def content_rect(self) -> pygame.Rect:
        """The area inside :attr:`padding` that children are laid out in."""
        inset = self.padding
        return pygame.Rect(
            self.rect.x + inset,
            self.rect.y + inset,
            max(0, self.rect.width - 2 * inset),
            max(0, self.rect.height - 2 * inset),
        )

    def layout(self) -> None:
        """Position (and where applicable size) the children. Implemented by subclasses."""
        raise NotImplementedError

    def relayout(self) -> None:
        """Adopt the parent rect if asked to, then lay out, repainting if anything moved.

        Laying out can move children without any event having happened. The usual case is
        the first frame: widgets that size themselves to their content (``Label``,
        ``Checkbox``) only know their width once they have been drawn once, so the layout
        that follows that first draw is the one that puts them in their final places. If
        that pass stayed silent, a static screen would keep showing the initial positions.

        Layout is idempotent, so once positions settle this stops requesting frames.
        """
        if self.fill_parent and self.parent is not None:
            # A parent layout assigns our rect; only a plain container leaves it to us.
            if not isinstance(self.parent, LayoutContainer):
                self.rect = self.parent.rect.copy()
        before = [tuple(child.rect) for child in self.children]
        self.layout()
        if before != [tuple(child.rect) for child in self.children]:
            self.request_redraw()

    def update(self, dt: float) -> None:
        self.relayout()
        super().update(dt)

    def draw(self, surface: pygame.Surface) -> None:
        self.relayout()
        super().draw(surface)

    def _visible_children(self) -> list[Widget]:
        return [child for child in self.children if child.visible]

    def _refresh_nested(self, children: list[Widget]) -> None:
        """Re-run nested layouts so the sizes they report are current."""
        for child in children:
            if isinstance(child, LayoutContainer):
                child.layout()

    def _assign(self, child: Widget, rect: pygame.Rect) -> None:
        """Give a child an exact rect and cascade to it if it lays out its own children."""
        child.rect = rect
        if isinstance(child, LayoutContainer):
            child._managed = True
            child.layout()

    def _place(self, child: Widget, x: int, y: int) -> None:
        """Move a child, cascading the new position to its descendants."""
        child.move_to(x, y)
        if isinstance(child, LayoutContainer):
            child.layout()


class Dock(LayoutContainer):
    """Carves regions off the edges of its area, leaving the rest to the ``"fill"`` child.

    Children are docked in the order added, each taking a strip of what remains::

        root = app.add(Dock(fill_parent=True))
        root.add(toolbar, side="top", size=48)
        root.add(status, side="bottom", size=28)
        root.add(sidebar, side="right", size=320)     # or size=0.25 for a quarter
        root.add(canvas, side="fill")                 # everything left over

    With ``fill_parent=True`` on the outermost dock, the whole tree reflows when the window
    resizes without connecting anything. Docks nest, so a filled region can be another dock.
    """

    def __init__(
        self,
        rect: RectLike = (0, 0, 0, 0),
        *,
        fill_parent: bool = False,
        padding: int = 0,
    ) -> None:
        super().__init__(rect, fill_parent=fill_parent, padding=padding)
        self._specs: dict[Widget, tuple[Side, Size]] = {}

    def add(self, widget: W, *, side: Side = "fill", size: Size = None) -> W:
        """Dock ``widget`` to ``side``, taking ``size`` (pixels, fraction, or its own size)."""
        self._specs[widget] = (side, size)
        added = super().add(widget)
        self.layout()
        return added

    def remove(self, widget: Widget) -> None:
        self._specs.pop(widget, None)
        super().remove(widget)

    def layout(self) -> None:
        children = self._visible_children()
        self._refresh_nested(children)
        area = self.content_rect()
        filling: list[Widget] = []

        for child in children:
            side, size = self._specs.get(child, ("fill", None))
            if side == "fill":
                filling.append(child)
            elif side in ("left", "right"):
                extent = min(resolve_size(size, area.width, child.layout_size[0]), area.width)
                x = area.x if side == "left" else area.right - extent
                self._assign(child, pygame.Rect(x, area.y, extent, area.height))
                if side == "left":
                    area.x += extent
                area.width -= extent
            else:
                extent = min(resolve_size(size, area.height, child.layout_size[1]), area.height)
                y = area.y if side == "top" else area.bottom - extent
                self._assign(child, pygame.Rect(area.x, y, area.width, extent))
                if side == "top":
                    area.y += extent
                area.height -= extent

        # Several fill children simply share the leftover area, stacked.
        for child in filling:
            self._assign(child, area.copy())


class _Stack(LayoutContainer):
    """Shared behaviour for :class:`Column` and :class:`Row`."""

    def __init__(
        self,
        pos: tuple[int, int] = (0, 0),
        *,
        spacing: int = 8,
        padding: int = 0,
        align: Align = "start",
        fill_parent: bool = False,
        stretch: bool = False,
    ) -> None:
        """Create a stack anchored at ``pos``.

        Args:
            pos: Top-left position, ignored when the stack is sized by a parent layout.
            spacing: Gap between children along the stacking axis.
            padding: Inner padding on all sides.
            align: Cross-axis alignment of children.
            fill_parent: Adopt the parent's rect instead of sizing to content.
            stretch: Make children span the full cross axis. Needs a definite size.
        """
        super().__init__((pos[0], pos[1], 0, 0), fill_parent=fill_parent, padding=padding)
        self.spacing = spacing
        self.align = align
        self.stretch = stretch
        self._weights: dict[Widget, float] = {}

    def add(self, widget: W, *, weight: float = 0.0) -> W:
        """Add a child. A ``weight`` above zero shares the leftover main-axis space.

        Weights need a stack with a definite size (``fill_parent=True``, or sized by a
        parent layout); a stack that sizes itself to its content has nothing to share.
        """
        if weight > 0:
            self._weights[widget] = weight
        added = super().add(widget)
        self.layout()
        return added

    def remove(self, widget: Widget) -> None:
        self._weights.pop(widget, None)
        super().remove(widget)

    def _distribute(
        self, children: list[Widget], sizes: list[list[int]], axis: int, available: int
    ) -> list[bool]:
        """Give each weighted child its share of the space the others do not use.

        A weighted child's size *is* its share, rather than its own size plus a share, so
        running the layout repeatedly cannot make it creep. Returns which children were
        resized, so only those get written back.
        """
        weights = [self._weights.get(child, 0.0) for child in children]
        total = sum(weights)
        if total <= 0 or not self.has_definite_size:
            return [False] * len(children)

        gaps = self.spacing * (len(children) - 1)
        fixed = sum(size[axis] for size, weight in zip(sizes, weights, strict=True) if weight <= 0)
        leftover = max(0, available - fixed - gaps)
        for size, weight in zip(sizes, weights, strict=True):
            if weight > 0:
                size[axis] = round(leftover * weight / total)
        return [weight > 0 for weight in weights]


class Column(_Stack):
    """Stacks children top to bottom.

    ``align`` places them across the column's width; ``stretch=True`` makes them span it.
    A child added with ``weight`` grows to share whatever vertical space is left::

        column = app.add(Column(fill_parent=True, padding=12, stretch=True))
        column.add(Label("Title"))
        column.add(results_list, weight=1)      # takes all remaining height
        column.add(Button("Close", (0, 0, 0, 40)))
    """

    def layout(self) -> None:
        children = self._visible_children()
        area = self.content_rect()
        if not children:
            if not self.has_definite_size:
                self.rect.size = (2 * self.padding, 2 * self.padding)
            return

        self._refresh_nested(children)
        sizes = [list(child.layout_size) for child in children]
        weighted = self._distribute(children, sizes, 1, area.height)

        widest = max(size[0] for size in sizes)
        stretching = self.stretch and self.has_definite_size
        y = area.y

        for child, (width, height), is_weighted in zip(children, sizes, weighted, strict=True):
            if stretching:
                width = area.width
            if is_weighted or stretching:
                child.rect.size = (width, height)

            span = area.width if stretching else widest
            if self.align == "center":
                x = area.x + (span - width) // 2
            elif self.align == "end":
                x = area.x + span - width
            else:
                x = area.x
            self._place(child, x, y)
            y += height + self.spacing

        if not self.has_definite_size:
            total = y - self.spacing - area.y
            self.rect.size = (widest + 2 * self.padding, total + 2 * self.padding)


class Row(_Stack):
    """Arranges children left to right.

    ``align`` places them across the row's height (``"start"`` = top, ``"center"``,
    ``"end"`` = bottom); ``stretch=True`` makes them span it. A child added with ``weight``
    grows to share whatever horizontal space is left.
    """

    def layout(self) -> None:
        children = self._visible_children()
        area = self.content_rect()
        if not children:
            if not self.has_definite_size:
                self.rect.size = (2 * self.padding, 2 * self.padding)
            return

        self._refresh_nested(children)
        sizes = [list(child.layout_size) for child in children]
        weighted = self._distribute(children, sizes, 0, area.width)

        tallest = max(size[1] for size in sizes)
        stretching = self.stretch and self.has_definite_size
        x = area.x

        for child, (width, height), is_weighted in zip(children, sizes, weighted, strict=True):
            if stretching:
                height = area.height
            if is_weighted or stretching:
                child.rect.size = (width, height)

            span = area.height if stretching else tallest
            if self.align == "center":
                y = area.y + (span - height) // 2
            elif self.align == "end":
                y = area.y + span - height
            else:
                y = area.y
            self._place(child, x, y)
            x += width + self.spacing

        if not self.has_definite_size:
            total = x - self.spacing - area.x
            self.rect.size = (total + 2 * self.padding, tallest + 2 * self.padding)


def spacer(width: int = 0, height: int = 0) -> Widget:
    """An invisible fixed-size widget, handy for adding a gap inside a Row or Column."""
    return Widget((0, 0, width, height))
