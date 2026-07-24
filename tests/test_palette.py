"""Tests for the categorical/sequential/diverging colour palettes."""

from __future__ import annotations

import pygame
import pytest

from pygame_gui_lib import palette


def test_every_palette_is_non_empty_and_holds_colors() -> None:
    assert palette.ALL, "ALL should list the palettes"
    for name, colors in palette.ALL.items():
        assert colors, f"{name} is empty"
        assert all(isinstance(color, pygame.Color) for color in colors), name


def test_documented_lengths() -> None:
    """The names promise a count, so the count is part of the contract."""
    assert len(palette.CATEGORY_6) == 6
    assert len(palette.CATEGORY_12) == 12
    assert len(palette.CATEGORY_12_LIGHT) == 12
    assert len(palette.SEQUENTIAL_9) == 9
    assert len(palette.DIVERGING_11) == 11


def test_qualitative_palettes_have_no_duplicates() -> None:
    """Two categories sharing a colour would defeat the whole point."""
    for name in ("CATEGORY_6", "CATEGORY_12", "CATEGORY_12_LIGHT"):
        colors = palette.ALL[name]
        assert len({tuple(color) for color in colors}) == len(colors), name


def test_diverging_palette_has_a_middle() -> None:
    """An odd length keeps the neutral colour at the centre, where zero belongs."""
    assert len(palette.DIVERGING_11) % 2 == 1


# -- for_index -----------------------------------------------------------------


def test_for_index_is_stable() -> None:
    assert palette.for_index(3) is palette.for_index(3)


def test_for_index_wraps_instead_of_raising() -> None:
    assert palette.for_index(0) is palette.for_index(len(palette.CATEGORY_12))
    assert palette.for_index(13) is palette.for_index(1)


def test_for_index_handles_negatives() -> None:
    """An unmatched detection is often -1; it must not blow up."""
    assert palette.for_index(-1) is palette.CATEGORY_12[-1]


def test_for_index_accepts_another_palette() -> None:
    assert palette.for_index(2, palette.CATEGORY_6) is palette.CATEGORY_6[2]


def test_for_index_rejects_an_empty_palette() -> None:
    with pytest.raises(ValueError):
        palette.for_index(0, [])


# -- sample --------------------------------------------------------------------


def test_sample_hits_both_ends() -> None:
    assert palette.sample(0.0) is palette.SEQUENTIAL_9[0]
    assert palette.sample(1.0) is palette.SEQUENTIAL_9[-1]


def test_sample_clamps_out_of_range_values() -> None:
    assert palette.sample(-5.0) is palette.sample(0.0)
    assert palette.sample(99.0) is palette.sample(1.0)


def test_sample_is_monotonic_along_the_ramp() -> None:
    """Successive fractions must never step backwards through the palette."""
    seen = [palette.SEQUENTIAL_9.index(palette.sample(i / 20)) for i in range(21)]
    assert seen == sorted(seen)
    assert seen[0] == 0 and seen[-1] == len(palette.SEQUENTIAL_9) - 1


def test_sample_rejects_an_empty_palette() -> None:
    with pytest.raises(ValueError):
        palette.sample(0.5, [])


# -- as_bgr --------------------------------------------------------------------


def test_as_bgr_reverses_the_channels() -> None:
    assert palette.as_bgr(pygame.Color(255, 0, 0)) == (0, 0, 255)
    assert palette.as_bgr(pygame.Color(1, 2, 3)) == (3, 2, 1)


def test_as_bgr_accepts_anything_pygame_accepts() -> None:
    assert palette.as_bgr((255, 0, 0)) == (0, 0, 255)
    assert palette.as_bgr("red") == (0, 0, 255)
