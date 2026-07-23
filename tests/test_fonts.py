"""Tests for the cached font loader."""

from __future__ import annotations

from pygame_gui_lib import clear_font_cache, get_font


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
