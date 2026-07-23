"""A rectangular surface with an optional border that can hold child widgets."""

from __future__ import annotations

import pygame
from pygame.typing import ColorLike, RectLike

from ..container import Container


class Panel(Container):
    """A filled, optionally bordered rounded rectangle that is also a container.

    Draw order is: fill, border, then children on top. Because a panel is a
    :class:`~pygame_gui_lib.container.Container`, you add widgets to it with
    :meth:`~pygame_gui_lib.container.Container.add` just like the app root.
    """

    def __init__(
        self,
        rect: RectLike = (0, 0, 0, 0),
        *,
        color: ColorLike | None = None,
        border_color: ColorLike | None = None,
        border_width: int = 0,
        radius: int | None = None,
        visible: bool = True,
        enabled: bool = True,
    ) -> None:
        """Create a panel.

        Args:
            rect: Position and size in screen pixels.
            color: Fill colour; defaults to the theme's ``surface`` colour.
            border_color: Border colour; defaults to the theme's ``border`` colour.
            border_width: Border thickness in pixels; ``0`` draws no border.
            radius: Corner radius; defaults to the theme's ``radius``.
            visible: Whether the panel and its children are drawn and get events.
            enabled: Whether the panel and its children receive input.
        """
        super().__init__(rect, visible=visible, enabled=enabled)
        self.color = color
        self.border_color = border_color
        self.border_width = border_width
        self.radius = radius

    def draw(self, surface: pygame.Surface) -> None:
        theme = self.theme
        color = self.color if self.color is not None else theme.surface
        radius = self.radius if self.radius is not None else theme.radius
        pygame.draw.rect(surface, color, self.rect, border_radius=radius)
        if self.border_width > 0:
            border = self.border_color if self.border_color is not None else theme.border
            pygame.draw.rect(
                surface, border, self.rect, width=self.border_width, border_radius=radius
            )
        super().draw(surface)  # children on top
