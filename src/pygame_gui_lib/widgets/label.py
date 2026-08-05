"""A non-interactive line of text."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pygame
from pygame.typing import ColorLike

from ..fonts import get_font
from ..widget import Widget

if TYPE_CHECKING:
    from ..theme import Theme


class Label(Widget):
    """A single line of text that sizes itself to fit.

    The text surface is rendered lazily and cached, and re-rendered when :attr:`text` or
    :attr:`color` changes, so setting the same value repeatedly is cheap.
    """

    def __init__(
        self,
        text: str,
        pos: tuple[int, int] = (0, 0),
        *,
        color: ColorLike | None = None,
        font_size: int | None = None,
        font_name: str | None = None,
        bold: bool = False,
        italic: bool = False,
        tooltip: str | None = None,
    ) -> None:
        """Create a label with its top-left corner at ``pos``.

        Args:
            text: The string to display.
            pos: Top-left position in screen pixels.
            color: Text colour; defaults to the theme's ``text`` colour.
            font_size: Point size; defaults to the theme's ``font_size``.
            font_name: System font name; defaults to the theme's ``font_name``.
            bold: Render bold.
            italic: Render italic.
            tooltip: Text shown in a floating box once the pointer rests on the label.
        """
        super().__init__((pos[0], pos[1], 0, 0), tooltip=tooltip)
        self._text = text
        self._color = color
        self._font_size = font_size
        self._font_name = font_name
        self._bold = bold
        self._italic = italic
        self._surface: pygame.Surface | None = None
        self._rendered_theme: Theme | None = None

    @property
    def text(self) -> str:
        return self._text

    @text.setter
    def text(self, value: str) -> None:
        if value != self._text:
            self._text = value
            self._surface = None  # invalidate cache
            self.request_redraw()

    @property
    def color(self) -> ColorLike | None:
        return self._color

    @color.setter
    def color(self, value: ColorLike | None) -> None:
        self._color = value
        self._surface = None
        self.request_redraw()

    def _render(self, theme: Theme) -> pygame.Surface:
        size = self._font_size if self._font_size is not None else theme.font_size
        name = self._font_name if self._font_name is not None else theme.font_name
        color = self._color if self._color is not None else theme.text
        font = get_font(size, name, bold=self._bold, italic=self._italic)
        surface = font.render(self._text, True, color)
        self._surface = surface
        self._rendered_theme = theme
        topleft = self.rect.topleft
        self.rect.size = surface.get_size()
        self.rect.topleft = topleft
        return surface

    def draw(self, surface: pygame.Surface) -> None:
        # The cached surface is only good for the theme it was rendered against, so a
        # theme swapped at runtime has to invalidate it — otherwise the label keeps its
        # old colour and size while everything around it restyles.
        theme = self.theme
        text_surface = self._surface
        if text_surface is None or self._rendered_theme is not theme:
            text_surface = self._render(theme)
        surface.blit(text_surface, self.rect)
