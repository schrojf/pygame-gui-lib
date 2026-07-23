"""Tests for the ProgressBar widget."""

from __future__ import annotations

import pygame

from pygame_gui_lib import ProgressBar


def test_fraction_tracks_value_against_maximum() -> None:
    bar = ProgressBar((0, 0, 200, 20), maximum=10)
    assert bar.fraction == 0.0
    bar.value = 5
    assert bar.fraction == 0.5
    bar.value = 10
    assert bar.fraction == 1.0


def test_fraction_clamps_out_of_range_values() -> None:
    bar = ProgressBar((0, 0, 200, 20), maximum=10)
    bar.value = 999
    assert bar.fraction == 1.0
    bar.value = -5
    assert bar.fraction == 0.0


def test_non_positive_maximum_reads_as_empty() -> None:
    bar = ProgressBar((0, 0, 200, 20), value=5, maximum=0)
    assert bar.fraction == 0.0


def test_draw_renders_percent_and_custom_caption(surface: pygame.Surface) -> None:
    bar = ProgressBar((0, 0, 200, 20), value=3, maximum=12)
    bar.draw(surface)  # default caption is the percentage

    bar.text = "3 / 12"
    bar.draw(surface)

    bar.show_text = False
    bar.draw(surface)
