"""Containers: widgets that hold and manage other widgets.

A :class:`Container` forwards the frame lifecycle (events, update, draw) to its children.
Children are drawn in insertion order, so later children appear on top; events are offered
in reverse order, so the top-most child gets the first chance to consume them. This is the
building block for composing interfaces and for layout helpers.
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import TYPE_CHECKING, TypeVar

import pygame
from pygame.typing import RectLike

from .widget import Widget

if TYPE_CHECKING:
    from .app import App

W = TypeVar("W", bound=Widget)


class Container(Widget):
    """A widget that owns a list of child widgets."""

    def __init__(
        self,
        rect: RectLike = (0, 0, 0, 0),
        *,
        visible: bool = True,
        enabled: bool = True,
    ) -> None:
        super().__init__(rect, visible=visible, enabled=enabled)
        self.children: list[Widget] = []

    def add(self, widget: W) -> W:
        """Add ``widget`` as a child and return it (handy for keeping a reference).

        If the container is already mounted, the child is mounted immediately.
        """
        widget.parent = self
        self.children.append(widget)
        app = self.app
        if app is not None:
            if app.running:
                widget.mount(app)
            app.request_redraw()
        return widget

    def add_all(self, *widgets: Widget) -> None:
        """Add several children at once."""
        for widget in widgets:
            self.add(widget)

    def remove(self, widget: Widget) -> None:
        """Remove ``widget`` if present, unmounting it first."""
        if widget in self.children:
            self.request_redraw()  # while the widget can still resolve the app
            widget.unmount()
            widget.parent = None
            self.children.remove(widget)

    def clear(self) -> None:
        """Remove all children."""
        for widget in list(self.children):
            self.remove(widget)

    # -- Lifecycle forwarding -------------------------------------------------

    def mount(self, app: App) -> None:
        super().mount(app)
        for child in self.children:
            child.mount(app)

    def unmount(self) -> None:
        for child in self.children:
            child.unmount()
        super().unmount()

    def update(self, dt: float) -> None:
        for child in self.children:
            if child.enabled:
                child.update(dt)

    def draw(self, surface: pygame.Surface) -> None:
        for child in self.children:
            # Overlay children are drawn later, by the app, so they end up on top.
            if child.visible and not child.overlay:
                child.draw(surface)

    def walk(self) -> Iterator[Widget]:
        """Yield every descendant widget, depth-first, in draw order."""
        for child in self.children:
            yield child
            if isinstance(child, Container):
                yield from child.walk()

    def fit_to_children(self) -> None:
        """Resize this container's rect to the bounding box of its visible children."""
        rects = [child.rect for child in self.children if child.visible]
        if not rects:
            return
        bounds = rects[0].unionall(rects[1:]) if len(rects) > 1 else rects[0].copy()
        self.rect = bounds

    def handle_event(self, event: pygame.event.Event) -> bool:
        if not (self.visible and self.enabled):
            return False
        # Top-most (last drawn) child gets first refusal on the event.
        for child in reversed(self.children):
            # Overlay children are skipped here exactly as they are in draw(): the app
            # offered them the event first, in its own pass, so that a pop-up painted
            # over a widget also takes the click away from it.
            if child.overlay:
                continue
            if child.handle_event(event):
                return True
        return False
