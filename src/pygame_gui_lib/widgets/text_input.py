"""An editable single-line text field."""

from __future__ import annotations

from collections.abc import Callable

import pygame

from ..fonts import get_font, render_text
from ..signal import Signal
from ..widget import Widget

# Characters we refuse to insert even if the OS reports them as text.
_CONTROL_CHARS = frozenset("\r\n\t\b\x1b\x7f")

CARET_BLINK_SECONDS = 0.5


class TextInput(Widget):
    """A focusable, editable one-line text box.

    Click it to focus and place the caret; click elsewhere to unfocus. Supports typing,
    Backspace/Delete, Left/Right, Home/End, and Enter (which emits :attr:`submitted`).
    Text longer than the box scrolls horizontally to keep the caret visible.

    Held-key repeat comes from ``App(key_repeat=...)``, which is enabled by default.
    """

    def __init__(
        self,
        rect: tuple[int, int, int, int] = (0, 0, 240, 40),
        *,
        text: str = "",
        placeholder: str = "",
        max_length: int | None = None,
        on_change: Callable[[str], object] | None = None,
        on_submit: Callable[[str], object] | None = None,
        font_size: int | None = None,
        padding: int = 8,
        tooltip: str | None = None,
    ) -> None:
        """Create a text field.

        Args:
            rect: Position and size in screen pixels.
            text: Initial contents.
            placeholder: Greyed-out hint shown while empty and unfocused.
            max_length: Maximum number of characters, or ``None`` for unlimited.
            on_change: Optional handler connected to :attr:`changed`.
            on_submit: Optional handler connected to :attr:`submitted`.
            font_size: Text size; defaults to the theme's ``font_size``.
            padding: Inner horizontal padding in pixels.
            tooltip: Text shown in a floating box once the pointer rests on the field.
        """
        super().__init__(rect, tooltip=tooltip)
        self.focusable = True
        self.placeholder = placeholder
        self.max_length = max_length
        self.font_size = font_size
        self.padding = padding

        self.changed: Signal[[str]] = Signal()
        """Emitted with the full text whenever it changes."""
        self.submitted: Signal[[str]] = Signal()
        """Emitted with the full text when Enter is pressed."""
        if on_change is not None:
            self.changed.connect(on_change)
        if on_submit is not None:
            self.submitted.connect(on_submit)

        self._text = text
        self.caret = len(text)
        self._scroll = 0
        self._blink = 0.0
        self._caret_on = True

    # -- Text -----------------------------------------------------------------

    @property
    def text(self) -> str:
        return self._text

    @text.setter
    def text(self, value: str) -> None:
        if value != self._text:
            self._text = value
            self.caret = min(self.caret, len(value))
            self.request_redraw()
            self.changed.emit(value)

    def clear(self) -> None:
        """Empty the field."""
        self.text = ""
        self.caret = 0

    # -- Focus ----------------------------------------------------------------

    def on_focus(self) -> None:
        self._blink = 0.0
        self._caret_on = True

    # -- Input ----------------------------------------------------------------

    def on_mouse_down(self, pos: tuple[int, int], button: int) -> bool:
        if button != 1:
            return False
        self.focus()
        self.caret = self._caret_from_x(pos[0])
        self._blink = 0.0
        self._caret_on = True
        return True

    def on_key_down(self, key: int, mods: int, text: str) -> bool:
        if not self.focused:
            return False

        if key == pygame.K_BACKSPACE:
            if self.caret > 0:
                self._replace(self.caret - 1, self.caret, "")
                self.caret -= 1
        elif key == pygame.K_DELETE:
            if self.caret < len(self._text):
                self._replace(self.caret, self.caret + 1, "")
        elif key == pygame.K_LEFT:
            self.caret = max(0, self.caret - 1)
        elif key == pygame.K_RIGHT:
            self.caret = min(len(self._text), self.caret + 1)
        elif key == pygame.K_HOME:
            self.caret = 0
        elif key == pygame.K_END:
            self.caret = len(self._text)
        elif key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            self.submitted.emit(self._text)
        elif text and text not in _CONTROL_CHARS and text.isprintable():
            if self.max_length is None or len(self._text) < self.max_length:
                self._replace(self.caret, self.caret, text)
                self.caret += len(text)
        else:
            # Not a key we handle; let it fall through to other widgets.
            return False

        self._blink = 0.0
        self._caret_on = True
        return True

    def _replace(self, start: int, end: int, insert: str) -> None:
        self.text = self._text[:start] + insert + self._text[end:]

    # -- Geometry -------------------------------------------------------------

    def _font(self) -> pygame.font.Font:
        theme = self.theme
        size = self.font_size if self.font_size is not None else theme.font_size
        return get_font(size, theme.font_name)

    def _inner_width(self) -> int:
        return max(1, self.rect.width - 2 * self.padding)

    def _caret_from_x(self, x: int) -> int:
        """Return the caret index nearest to screen position ``x``."""
        font = self._font()
        target = x - (self.rect.x + self.padding) + self._scroll
        best_index, best_distance = 0, abs(target)
        for i in range(1, len(self._text) + 1):
            distance = abs(font.size(self._text[:i])[0] - target)
            if distance < best_distance:
                best_index, best_distance = i, distance
        return best_index

    def _update_scroll(self) -> None:
        """Keep the caret inside the visible area."""
        font = self._font()
        caret_x = font.size(self._text[: self.caret])[0]
        inner = self._inner_width()
        if caret_x - self._scroll > inner:
            self._scroll = caret_x - inner
        if caret_x - self._scroll < 0:
            self._scroll = caret_x
        # Don't leave blank space on the right when the text fits.
        overflow = max(0, font.size(self._text)[0] - inner)
        self._scroll = max(0, min(self._scroll, overflow))

    # -- Frame ----------------------------------------------------------------

    def update(self, dt: float) -> None:
        if self.focused:
            self._blink += dt
            if self._blink >= CARET_BLINK_SECONDS:
                self._blink -= CARET_BLINK_SECONDS
                self._caret_on = not self._caret_on
                # The caret changes on its own clock, not in response to an event, so
                # the app has to be told. A focused field costs two redraws a second.
                self.request_redraw()

    def draw(self, surface: pygame.Surface) -> None:
        theme = self.theme
        font = self._font()
        self._update_scroll()

        pygame.draw.rect(surface, theme.surface, self.rect, border_radius=theme.radius)
        border = theme.primary if self.focused else theme.border
        pygame.draw.rect(surface, border, self.rect, width=2, border_radius=theme.radius)

        inner = pygame.Rect(
            self.rect.x + self.padding, self.rect.y, self._inner_width(), self.rect.height
        )
        previous_clip = surface.get_clip()
        surface.set_clip(inner.clip(self.rect))

        size = self.font_size if self.font_size is not None else theme.font_size
        if self._text:
            text_surface = render_text(self._text, size, theme.font_name, color=theme.text)
            surface.blit(
                text_surface,
                (inner.x - self._scroll, self.rect.centery - text_surface.get_height() // 2),
            )
        elif self.placeholder and not self.focused:
            hint = render_text(self.placeholder, size, theme.font_name, color=theme.text_muted)
            surface.blit(hint, (inner.x, self.rect.centery - hint.get_height() // 2))

        if self.focused and self._caret_on:
            caret_x = inner.x + font.size(self._text[: self.caret])[0] - self._scroll
            half = font.get_height() // 2
            pygame.draw.line(
                surface,
                theme.text,
                (caret_x, self.rect.centery - half),
                (caret_x, self.rect.centery + half),
                2,
            )

        surface.set_clip(previous_clip)
