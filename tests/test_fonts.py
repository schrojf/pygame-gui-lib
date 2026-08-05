"""Tests for the cached font loader and text rasteriser."""

from __future__ import annotations

import pygame

from pygame_gui_lib import clear_font_cache, clear_text_cache, get_font, render_text
from pygame_gui_lib.fonts import TEXT_CACHE_LIMIT, CachedText


def test_same_parameters_return_the_same_cached_font() -> None:
    clear_font_cache()
    a = get_font(24)
    b = get_font(24)
    assert a is b


def test_different_parameters_return_different_fonts() -> None:
    clear_font_cache()
    assert get_font(24) is not get_font(18)
    assert get_font(24, bold=True) is not get_font(24, bold=False)


def test_clear_font_cache_forces_reload() -> None:
    first = get_font(30)
    clear_font_cache()
    assert get_font(30) is not first


def test_same_text_returns_the_same_cached_surface() -> None:
    clear_text_cache()
    assert render_text("hello", 20) is render_text("hello", 20)


def test_text_cache_keys_on_every_input() -> None:
    clear_text_cache()
    base = render_text("hello", 20, color=(255, 0, 0))
    assert render_text("goodbye", 20, color=(255, 0, 0)) is not base
    assert render_text("hello", 24, color=(255, 0, 0)) is not base
    assert render_text("hello", 20, color=(0, 255, 0)) is not base
    assert render_text("hello", 20, color=(255, 0, 0), bold=True) is not base


def test_equivalent_colour_spellings_share_one_entry() -> None:
    clear_text_cache()
    by_tuple = render_text("hi", 20, color=(255, 0, 0))
    assert render_text("hi", 20, color=pygame.Color(255, 0, 0)) is by_tuple
    assert render_text("hi", 20, color=(255, 0, 0, 255)) is by_tuple


def test_cache_is_dropped_once_it_reaches_the_limit() -> None:
    """Text that changes every frame must not grow the cache without bound."""
    clear_text_cache()
    for i in range(TEXT_CACHE_LIMIT + 1):
        render_text(f"frame {i}", 20)
    from pygame_gui_lib.fonts import _text_cache  # pyright: ignore[reportPrivateUsage]

    assert len(_text_cache) <= TEXT_CACHE_LIMIT


def test_clearing_fonts_also_clears_rendered_text() -> None:
    """Surfaces outlive their font, so a stale one would render with a dead font."""
    first = render_text("shared", 20)
    clear_font_cache()
    assert render_text("shared", 20) is not first


def test_cached_text_reuses_the_surface_when_arguments_are_unchanged() -> None:
    cached = CachedText()
    first = cached.render("hello", 20, None, color=(255, 0, 0))
    second = cached.render("hello", 20, None, color=(255, 0, 0))
    assert first is second


def test_cached_text_re_renders_when_any_argument_changes() -> None:
    cached = CachedText()
    base = cached.render("hello", 20, None, color=(255, 0, 0))
    assert cached.render("goodbye", 20, None, color=(255, 0, 0)) is not base
    assert cached.render("hello", 24, None, color=(255, 0, 0)) is not base
    assert cached.render("hello", 20, None, color=(0, 255, 0)) is not base
    assert cached.render("hello", 20, None, color=(255, 0, 0), bold=True) is not base


def test_cached_text_still_shares_the_underlying_surface_across_instances() -> None:
    """A miss still goes through ``render_text``, so identical widgets share one surface."""
    clear_text_cache()
    directly = render_text("shared label", 20, color=(1, 2, 3))
    assert CachedText().render("shared label", 20, None, color=(1, 2, 3)) is directly
