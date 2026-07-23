"""Tests for the Widget base class and Container dispatch."""

from __future__ import annotations

import pygame

from pygame_gui_lib import Container, Widget
from tests.support import mouse_down, mouse_move


class Recorder(Widget):
    """A widget that records which hooks fired and can consume events."""

    def __init__(self, rect: tuple[int, int, int, int], *, consume: bool = False) -> None:
        super().__init__(rect)
        self.consume = consume
        self.downs: list[tuple[int, int]] = []
        self.entered = 0
        self.left = 0

    def on_mouse_enter(self) -> None:
        self.entered += 1

    def on_mouse_leave(self) -> None:
        self.left += 1

    def on_mouse_down(self, pos: tuple[int, int], button: int) -> bool:
        self.downs.append(pos)
        return self.consume


def test_mouse_down_only_fires_inside_rect() -> None:
    widget = Recorder((10, 10, 40, 40))

    widget.handle_event(mouse_down((5, 5)))  # outside
    assert widget.downs == []

    widget.handle_event(mouse_down((20, 20)))  # inside
    assert widget.downs == [(20, 20)]


def test_hover_enter_and_leave_tracked() -> None:
    widget = Recorder((0, 0, 30, 30))

    widget.handle_event(mouse_move((10, 10)))
    assert widget.hovered is True
    assert widget.entered == 1

    widget.handle_event(mouse_move((100, 100)))
    assert widget.hovered is False
    assert widget.left == 1


def test_disabled_widget_ignores_events() -> None:
    widget = Recorder((0, 0, 50, 50))
    widget.enabled = False

    widget.handle_event(mouse_down((10, 10)))
    assert widget.downs == []


def test_container_offers_topmost_child_first_and_stops_on_consume() -> None:
    bottom = Recorder((0, 0, 100, 100))
    top = Recorder((0, 0, 100, 100), consume=True)
    container = Container((0, 0, 100, 100))
    container.add(bottom)
    container.add(top)  # added last => drawn on top => first to receive events

    consumed = container.handle_event(mouse_down((10, 10)))

    assert consumed is True
    assert top.downs == [(10, 10)]
    assert bottom.downs == []  # top consumed it


def test_container_falls_through_when_top_does_not_consume() -> None:
    bottom = Recorder((0, 0, 100, 100))
    top = Recorder((0, 0, 100, 100), consume=False)
    container = Container((0, 0, 100, 100))
    container.add_all(bottom, top)

    container.handle_event(mouse_down((10, 10)))

    assert top.downs == [(10, 10)]
    assert bottom.downs == [(10, 10)]


def test_theme_falls_back_to_default_without_app() -> None:
    from pygame_gui_lib import DEFAULT_THEME

    assert Widget().theme is DEFAULT_THEME


def test_center_on() -> None:
    widget = Widget((0, 0, 20, 20))
    widget.center_on(pygame.Rect(0, 0, 100, 100))
    assert widget.rect.center == (50, 50)


class Wheel(Widget):
    def __init__(self, rect: tuple[int, int, int, int]) -> None:
        super().__init__(rect)
        self.scrolls: list[int] = []

    def on_mouse_wheel(self, pos: tuple[int, int], dx: int, dy: int) -> bool:
        self.scrolls.append(dy)
        return True


def test_mouse_wheel_only_fires_over_the_widget() -> None:
    # The dummy video driver pins the pointer at (0, 0), so move the widgets instead.
    wheel = pygame.event.Event(pygame.MOUSEWHEEL, {"x": 0, "y": 1})

    under_pointer = Wheel((0, 0, 50, 50))
    assert under_pointer.handle_event(wheel) is True
    assert under_pointer.scrolls == [1]

    elsewhere = Wheel((100, 100, 50, 50))
    assert elsewhere.handle_event(wheel) is False
    assert elsewhere.scrolls == []
