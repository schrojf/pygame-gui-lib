"""Tests for the built-in widgets' behaviour."""

from __future__ import annotations

import pygame

from pygame_gui_lib import Button, Checkbox, Label, Slider
from tests.support import mouse_down, mouse_move, mouse_up


def test_button_click_emits_on_press_and_release_inside() -> None:
    button = Button("Ok", (0, 0, 100, 40))
    clicks: list[None] = []
    button.clicked.connect(lambda: clicks.append(None))

    button.handle_event(mouse_down((10, 10)))
    button.handle_event(mouse_up((10, 10)))

    assert clicks == [None]


def test_button_no_click_when_released_outside() -> None:
    button = Button("Ok", (0, 0, 100, 40))
    clicks: list[None] = []
    button.clicked.connect(lambda: clicks.append(None))

    button.handle_event(mouse_down((10, 10)))
    button.handle_event(mouse_up((500, 500)))  # released off the button

    assert clicks == []


def test_button_on_click_shortcut() -> None:
    calls: list[None] = []
    button = Button("Ok", (0, 0, 100, 40), on_click=lambda: calls.append(None))
    button.handle_event(mouse_down((10, 10)))
    button.handle_event(mouse_up((10, 10)))
    assert calls == [None]


def test_checkbox_toggles_and_emits() -> None:
    states: list[bool] = []
    checkbox = Checkbox("on", (0, 0), checked=False, on_toggle=states.append)

    checkbox.handle_event(mouse_down((5, 5)))
    assert checkbox.checked is True
    checkbox.handle_event(mouse_down((5, 5)))
    assert checkbox.checked is False

    assert states == [True, False]


def test_slider_sets_value_from_click_position() -> None:
    values: list[float] = []
    slider = Slider(0, 100, 0, (0, 0, 200, 20), on_change=values.append)

    slider.handle_event(mouse_down((100, 10)))  # middle of the track

    assert slider.value == 50
    assert values == [50]


def test_slider_drag_updates_value() -> None:
    slider = Slider(0.0, 1.0, 0.0, (0, 0, 200, 20))
    slider.handle_event(mouse_down((0, 10)))
    slider.handle_event(mouse_move((200, 10)))
    assert slider.value == 1.0
    slider.handle_event(mouse_up((200, 10)))
    slider.handle_event(mouse_move((0, 10)))  # no longer dragging
    assert slider.value == 1.0


def test_slider_step_snaps_value() -> None:
    slider = Slider(0, 10, 0, (0, 0, 200, 20), step=2)
    slider.value = 4.7
    assert slider.value == 4.0


def test_slider_step_snapping_has_no_float_dust() -> None:
    slider = Slider(0.0, 0.5, 0.0, (0, 0, 200, 20), step=0.01)
    slider.value = 0.35
    assert slider.value == 0.35


def test_slider_clamps_out_of_range() -> None:
    slider = Slider(0, 10, 0, (0, 0, 200, 20))
    slider.value = 999
    assert slider.value == 10
    slider.value = -5
    assert slider.value == 0


def test_label_resizes_to_text(surface: pygame.Surface) -> None:
    label = Label("hello", (5, 5))
    label.draw(surface)
    width_hello = label.rect.width
    assert width_hello > 0
    assert label.rect.topleft == (5, 5)

    label.text = "a much longer piece of text"
    label.draw(surface)
    assert label.rect.width > width_hello
