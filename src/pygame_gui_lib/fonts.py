"""Cached font loading and text rasterisation.

Creating :class:`pygame.font.Font` objects is relatively expensive, and the font
subsystem must be initialised before use. :func:`get_font` handles both: it lazily calls
``pygame.font.init()`` and memoises fonts by their parameters, so widgets can call it
freely on every frame without a performance cost.

Rasterising a string is the more expensive half — roughly 4 µs per call, which dominates
the cost of drawing a small widget. :func:`render_text` memoises the resulting surfaces
too, so a button whose label never changes rasterises its text exactly once.
"""

from __future__ import annotations

import pygame
from pygame.typing import ColorLike

# Keyed by (name, size, bold, italic).
_FontKey = tuple[str | None, int, bool, bool]
_font_cache: dict[_FontKey, pygame.font.Font] = {}

# Keyed by (text, font key, RGBA colour).
_TextKey = tuple[str, _FontKey, tuple[int, int, int, int]]
_text_cache: dict[_TextKey, pygame.Surface] = {}

TEXT_CACHE_LIMIT = 512
"""How many rendered strings to keep before dropping the cache and starting over.

Text that changes every frame (a clock, a value readout) would otherwise grow the cache
without bound. Clearing wholesale is cheap and keeps the common case — a handful of
static labels — free of bookkeeping.
"""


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


def render_text(
    text: str,
    size: int = 20,
    name: str | None = None,
    *,
    color: ColorLike = (255, 255, 255),
    bold: bool = False,
    italic: bool = False,
) -> pygame.Surface:
    """Return a cached surface with ``text`` rasterised in the given font and colour.

    This is what widgets should call instead of ``get_font(...).render(...)``: repeated
    calls with the same arguments hand back the same surface instead of rasterising the
    string again. Text is always antialiased and the surface has a transparent background.

    Args:
        text: The string to rasterise.
        size: Point size in pixels.
        name: A system font name, or ``None`` for Pygame's bundled default font.
        color: Text colour, as anything Pygame accepts.
        bold: Render the font bold.
        italic: Render the font italic.

    Returns:
        A **shared** surface. Blit it, but never draw onto it or change its alpha —
        every caller with the same arguments holds the same object.
    """
    font_key: _FontKey = (name, size, bold, italic)
    # Normalise the colour so ``"red"``, ``(255, 0, 0)`` and ``Color(255, 0, 0)`` all
    # land on the same cache entry.
    rgba = pygame.Color(color)
    key: _TextKey = (text, font_key, (rgba.r, rgba.g, rgba.b, rgba.a))
    surface = _text_cache.get(key)
    if surface is None:
        surface = get_font(size, name, bold=bold, italic=italic).render(text, True, color)
        if len(_text_cache) >= TEXT_CACHE_LIMIT:
            _text_cache.clear()
        _text_cache[key] = surface
    return surface


class CachedText:
    """Per-widget memo of one rendered string, keyed on the last call's arguments.

    Widgets whose text rarely changes (buttons, checkboxes, dropdowns, ...) can hold one of
    these instead of calling :func:`render_text` on every draw: as long as the arguments
    match the previous call, ``render`` hands back the same surface without touching the
    shared cache at all. This keeps a widget's own redraws cheap and, just as importantly,
    keeps text that *does* change every frame (a counter, a clock) from evicting everyone
    else's entries out of the shared cache when it fills up.
    """

    def __init__(self) -> None:
        self._key: tuple[str, int, str | None, ColorLike, bool, bool] | None = None
        self._surface: pygame.Surface | None = None

    def render(
        self,
        text: str,
        size: int,
        name: str | None,
        *,
        color: ColorLike,
        bold: bool = False,
        italic: bool = False,
    ) -> pygame.Surface:
        """Return the rendered surface, re-rendering only if the arguments changed."""
        key = (text, size, name, color, bold, italic)
        if key != self._key or self._surface is None:
            self._surface = render_text(text, size, name, color=color, bold=bold, italic=italic)
            self._key = key
        return self._surface


def clear_text_cache() -> None:
    """Drop all cached text surfaces.

    Needed after ``pygame.quit()``, since surfaces from a finished session are invalid.
    """
    _text_cache.clear()


def clear_font_cache() -> None:
    """Drop all cached fonts *and* rendered text. Mainly useful in tests."""
    _font_cache.clear()
    clear_text_cache()
