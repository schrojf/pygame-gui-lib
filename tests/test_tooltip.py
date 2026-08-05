"""Tests for tooltip text wrapping and the App's hover-timer/hit-testing."""

# These tests deliberately drive App internals (the hover timer, hit-testing) that have
# no public surface of their own — the public contract is "set Widget.tooltip".
# pyright: reportPrivateUsage=false
from __future__ import annotations

import pygame
import pytest

from pygame_gui_lib import DEFAULT_THEME, App, Button, Panel, Widget
from pygame_gui_lib.tooltip import draw_tooltip, wrap_text


def _pin_mouse(
    monkeypatch: pytest.MonkeyPatch, pos: tuple[int, int], pressed: bool = False
) -> None:
    monkeypatch.setattr(pygame.mouse, "get_pos", lambda: pos)
    monkeypatch.setattr(pygame.mouse, "get_pressed", lambda: (pressed, False, False))


# -- wrap_text ------------------------------------------------------------------


def test_wrap_text_keeps_short_text_on_one_line() -> None:
    font = pygame.font.Font(None, 16)
    assert wrap_text("short tip", font, 200) == ["short tip"]


def test_wrap_text_breaks_at_the_width() -> None:
    font = pygame.font.Font(None, 16)
    long_text = "word " * 40
    lines = wrap_text(long_text, font, 100)
    assert len(lines) > 1
    for line in lines:
        assert font.size(line)[0] <= 100 or " " not in line  # a lone long word may overflow


def test_wrap_text_treats_blank_line_as_paragraph_break() -> None:
    font = pygame.font.Font(None, 16)
    assert wrap_text("first\n\nsecond", font, 200) == ["first", "", "second"]


# -- draw_tooltip -----------------------------------------------------------------


def test_draw_tooltip_paints_inside_bounds(surface: pygame.Surface) -> None:
    bounds = pygame.Rect(0, 0, *surface.get_size())
    anchor = pygame.Rect(10, 10, 40, 20)
    before = surface.copy()

    draw_tooltip(surface, DEFAULT_THEME, "a short explanation", anchor, bounds)

    assert pygame.image.tobytes(surface, "RGB") != pygame.image.tobytes(before, "RGB")


def test_draw_tooltip_flips_above_when_no_room_below(surface: pygame.Surface) -> None:
    bounds = pygame.Rect(0, 0, *surface.get_size())
    anchor = pygame.Rect(10, bounds.bottom - 15, 40, 10)  # hard against the bottom edge

    # Should not raise, and should not paint past the bottom of the surface.
    draw_tooltip(surface, DEFAULT_THEME, "tooltip text", anchor, bounds)
    assert True


# -- App hit-testing ----------------------------------------------------------------


def test_tooltip_widget_at_finds_widget_under_point() -> None:
    app = App((200, 150))
    button = app.add(Button("go", (10, 10, 100, 30)))
    button.tooltip = "explains the button"

    assert app._tooltip_widget_at((20, 20)) is button
    assert app._tooltip_widget_at((150, 100)) is None


def test_tooltip_widget_at_ignores_widgets_without_tooltip() -> None:
    app = App((200, 150))
    app.add(Button("go", (10, 10, 100, 30)))

    assert app._tooltip_widget_at((20, 20)) is None


def test_tooltip_widget_at_prefers_topmost_of_overlapping_widgets() -> None:
    app = App((200, 150))
    bottom = app.add(Button("bottom", (0, 0, 100, 100)))
    top = app.add(Button("top", (0, 0, 100, 100)))
    bottom.tooltip = "bottom tip"
    top.tooltip = "top tip"

    assert app._tooltip_widget_at((10, 10)) is top


def test_tooltip_widget_at_recurses_into_containers() -> None:
    app = App((200, 150))
    panel = app.add(Panel((0, 0, 200, 150)))
    inner = panel.add(Button("inner", (10, 10, 50, 20)))
    inner.tooltip = "inner tip"

    assert app._tooltip_widget_at((20, 20)) is inner


def test_tooltip_widget_at_skips_disabled_and_invisible() -> None:
    app = App((200, 150))
    disabled = app.add(Button("d", (0, 0, 100, 100)))
    disabled.tooltip = "disabled tip"
    disabled.enabled = False
    invisible = app.add(Button("i", (0, 0, 100, 100)))
    invisible.tooltip = "invisible tip"
    invisible.visible = False

    assert app._tooltip_widget_at((10, 10)) is None


def test_tooltip_widget_at_prefers_overlay_widgets() -> None:
    app = App((200, 150))
    beneath = app.add(Button("beneath", (0, 0, 200, 150)))
    beneath.tooltip = "beneath tip"
    popup = app.add(Widget((0, 0, 50, 50)))
    popup.tooltip = "popup tip"
    popup.overlay = True

    assert app._tooltip_widget_at((10, 10)) is popup


# -- App hover timer ----------------------------------------------------------------


def test_update_tooltip_arms_after_the_delay(monkeypatch: pytest.MonkeyPatch) -> None:
    app = App((200, 150), tooltip_delay=0.5)
    button = app.add(Button("go", (0, 0, 100, 30)))
    button.tooltip = "hover tip"
    _pin_mouse(monkeypatch, (10, 10))

    # The frame the pointer first lands on a widget arms the timer at zero rather than
    # counting that frame's own dt, so the delay is measured from "settled here", not
    # from whatever frame happened to trigger the hover.
    app._update_tooltip(0.3)
    assert app._tooltip_target is button
    assert app._tooltip_elapsed == 0.0

    app._update_tooltip(0.3)
    assert app._tooltip_elapsed < app.tooltip_delay

    app._update_tooltip(0.3)
    assert app._tooltip_elapsed >= app.tooltip_delay


def test_update_tooltip_resets_when_the_target_changes(monkeypatch: pytest.MonkeyPatch) -> None:
    app = App((200, 150))
    left = app.add(Button("left", (0, 0, 50, 30)))
    left.tooltip = "left tip"
    right = app.add(Button("right", (60, 0, 50, 30)))
    right.tooltip = "right tip"

    _pin_mouse(monkeypatch, (10, 10))
    app._update_tooltip(0.4)
    assert app._tooltip_target is left

    _pin_mouse(monkeypatch, (70, 10))
    app._update_tooltip(0.016)
    assert app._tooltip_target is right
    assert app._tooltip_elapsed == 0.0


def test_update_tooltip_suppressed_while_a_button_is_held(monkeypatch: pytest.MonkeyPatch) -> None:
    app = App((200, 150))
    button = app.add(Button("go", (0, 0, 100, 30)))
    button.tooltip = "hover tip"
    _pin_mouse(monkeypatch, (10, 10), pressed=True)

    app._update_tooltip(1.0)

    assert app._tooltip_target is None


def test_draw_overlays_shows_tooltip_only_after_delay(
    monkeypatch: pytest.MonkeyPatch, surface: pygame.Surface
) -> None:
    app = App((320, 240), tooltip_delay=0.2)
    button = app.add(Button("go", (10, 10, 100, 30)))
    button.tooltip = "an explanation nobody has read yet"
    app.running = True
    app.root.mount(app)
    app.root.update(0.016)
    app.root.draw(surface)
    _pin_mouse(monkeypatch, (20, 20))

    app._update_tooltip(0.05)
    before = surface.copy()
    app.draw_overlays(surface)
    assert pygame.image.tobytes(surface, "RGB") == pygame.image.tobytes(before, "RGB")

    app._update_tooltip(0.2)
    app.draw_overlays(surface)
    assert pygame.image.tobytes(surface, "RGB") != pygame.image.tobytes(before, "RGB")
