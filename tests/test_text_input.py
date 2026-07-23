"""Tests for the TextInput widget."""

# Tests drive App._dispatch so focus handling matches real usage.
# pyright: reportPrivateUsage=false
from __future__ import annotations

import pygame

from pygame_gui_lib import App, TextInput
from tests.support import key_down, mouse_down


def make_field(**kwargs: object) -> tuple[App, TextInput]:
    app = App((400, 300))
    field = app.add(TextInput((0, 0, 200, 40), **kwargs))  # pyright: ignore[reportArgumentType]
    return app, field


def type_string(app: App, text: str) -> None:
    for char in text:
        app._dispatch(key_down(ord(char), char))


def test_click_focuses_and_typing_inserts() -> None:
    app, field = make_field()
    app._dispatch(mouse_down((10, 10)))
    assert field.focused is True

    type_string(app, "hi")
    assert field.text == "hi"
    assert field.caret == 2


def test_typing_is_ignored_when_not_focused() -> None:
    app, field = make_field()
    type_string(app, "hi")
    assert field.text == ""


def test_backspace_and_delete() -> None:
    app, field = make_field(text="abc")
    app._dispatch(mouse_down((10, 10)))
    field.caret = 2

    app._dispatch(key_down(pygame.K_BACKSPACE))
    assert field.text == "ac"

    field.caret = 0
    app._dispatch(key_down(pygame.K_DELETE))
    assert field.text == "c"


def test_caret_movement_keys() -> None:
    app, field = make_field(text="abcd")
    app._dispatch(mouse_down((10, 10)))

    app._dispatch(key_down(pygame.K_HOME))
    assert field.caret == 0
    app._dispatch(key_down(pygame.K_RIGHT))
    assert field.caret == 1
    app._dispatch(key_down(pygame.K_LEFT))
    assert field.caret == 0
    app._dispatch(key_down(pygame.K_END))
    assert field.caret == 4
    # Caret does not run past the ends.
    app._dispatch(key_down(pygame.K_RIGHT))
    assert field.caret == 4


def test_enter_emits_submitted() -> None:
    app, field = make_field(text="query")
    submitted: list[str] = []
    field.submitted.connect(submitted.append)
    app._dispatch(mouse_down((10, 10)))

    app._dispatch(key_down(pygame.K_RETURN))
    assert submitted == ["query"]


def test_changed_emits_on_edit_and_on_assignment() -> None:
    app, field = make_field()
    seen: list[str] = []
    field.changed.connect(seen.append)
    app._dispatch(mouse_down((10, 10)))

    type_string(app, "ab")
    field.text = "zz"
    assert seen == ["a", "ab", "zz"]


def test_max_length_stops_insertion() -> None:
    app, field = make_field(text="", max_length=3)
    app._dispatch(mouse_down((10, 10)))
    type_string(app, "abcdef")
    assert field.text == "abc"


def test_clicking_elsewhere_blurs() -> None:
    app, field = make_field()
    app._dispatch(mouse_down((10, 10)))
    assert field.focused is True

    app._dispatch(mouse_down((350, 250)))  # outside the field
    assert field.focused is False
    assert app.focused is None


def test_focus_moves_between_two_fields() -> None:
    app = App((400, 300))
    first = app.add(TextInput((0, 0, 100, 40)))
    second = app.add(TextInput((0, 60, 100, 40)))

    app._dispatch(mouse_down((10, 10)))
    assert first.focused is True

    app._dispatch(mouse_down((10, 70)))
    assert first.focused is False
    assert second.focused is True
    assert app.focused is second


def test_clear_empties_field() -> None:
    _, field = make_field(text="abc")
    field.clear()
    assert field.text == ""
    assert field.caret == 0


def test_draws_without_error(surface: pygame.Surface) -> None:
    app, field = make_field(text="hello", placeholder="type here")
    app._dispatch(mouse_down((10, 10)))
    field.update(0.6)  # advance the caret blink
    field.draw(surface)
