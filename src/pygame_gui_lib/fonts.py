"""Cached font loading.

Creating :class:`pygame.font.Font` objects is relatively expensive, and the font
subsystem must be initialised before use. :func:`get_font` handles both: it lazily calls
``pygame.font.init()`` and memoises fonts by their parameters, so widgets can call it
freely on every frame without a performance cost.
"""

from __future__ import annotations

import pygame

# Keyed by (name, size, bold, italic).
_FontKey = tuple[str | None, int, bool, bool]
_font_cache: dict[_FontKey, pygame.font.Font] = {}


def get_font(
    size: int = 20,
    name: str | None = None,
    *,
    bold: bool = False,
    italic: bool = False,
) -> pygame.font.Font:
    """Return a cached font, initialising the font subsystem if necessary.

    Args:
        size: Point size in pixels.
        name: A system font name (e.g. ``"Arial"``) resolved via
            :func:`pygame.font.SysFont`, or ``None`` for Pygame's bundled default font.
        bold: Render the font bold.
        italic: Render the font italic.

    Returns:
        A shared :class:`pygame.font.Font`. Do not mutate its bold/italic state; request
        a differently-styled font instead so the cache stays consistent.
    """
    if not pygame.font.get_init():
        pygame.font.init()

    key: _FontKey = (name, size, bold, italic)
    font = _font_cache.get(key)
    if font is None:
        if name is None:
            font = pygame.font.Font(None, size)
            font.set_bold(bold)
            font.set_italic(italic)
        else:
            font = pygame.font.SysFont(name, size, bold=bold, italic=italic)
        _font_cache[key] = font
    return font


def clear_font_cache() -> None:
    """Drop all cached fonts. Mainly useful in tests."""
    _font_cache.clear()
