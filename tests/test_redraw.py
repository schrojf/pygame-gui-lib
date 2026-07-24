"""Tests for dirty-frame tracking: the app skips drawing when nothing changed."""

# These tests inspect App._dirty, which is the whole point of the feature.
# pyright: reportPrivateUsage=false
from __future__ import annotations

import pygame

from pygame_gui_lib import (
    App,
    Button,
    Checkbox,
    Column,
    Dropdown,
    Label,
    ProgressBar,
    Slider,
    TextInput,
    Widget,
)

from .support import key_down, mouse_down, mouse_move


def mounted_app(*widgets: Widget) -> App:
    """An app that has already painted its first frame, so ``_dirty`` starts clean."""
    app = App((320, 240))
    for widget in widgets:
        app.add(widget)
    app.running = True
    app.root.mount(app)
    app._dirty = False
    return app


# -- The baseline rule ---------------------------------------------------------


def test_first_frame_is_always_dirty() -> None:
    assert App((100, 100))._dirty is True


def test_idle_app_stays_clean() -> None:
    app = mounted_app(Label("static", (10, 10)), Button("go", (10, 40, 80, 30)))
    for _ in range(10):
        app.root.update(0.016)
    assert app._dirty is False


def test_any_event_marks_the_frame_dirty() -> None:
    """The loop marks dirty per event, so no widget has to report hover changes itself."""
    app = mounted_app(Button("go", (10, 40, 80, 30)))
    pygame.event.post(mouse_move((50, 50)))
    app._pump_events()
    assert app._dirty is True


def test_an_empty_event_queue_leaves_the_frame_clean() -> None:
    app = mounted_app(Button("go", (10, 40, 80, 30)))
    pygame.event.clear()
    app._pump_events()
    assert app._dirty is False


def test_an_ignored_event_still_marks_dirty() -> None:
    """Events no widget consumes can still change appearance (window expose, focus)."""
    app = mounted_app()
    pygame.event.post(pygame.event.Event(pygame.WINDOWEXPOSED))
    app._pump_events()
    assert app._dirty is True


# -- Widget state changes outside of events ------------------------------------


def test_label_text_change_requests_a_redraw() -> None:
    label = Label("before", (10, 10))
    app = mounted_app(label)
    label.text = "after"
    assert app._dirty is True


def test_setting_the_same_text_does_not() -> None:
    label = Label("same", (10, 10))
    app = mounted_app(label)
    label.text = "same"
    assert app._dirty is False


def test_progress_bar_value_requests_a_redraw() -> None:
    bar = ProgressBar((0, 0, 100, 20), maximum=10)
    app = mounted_app(bar)
    bar.value = 5
    assert app._dirty is True

    app._dirty = False
    bar.value = 5  # unchanged
    assert app._dirty is False

    bar.text = "5 / 10"
    assert app._dirty is True


def test_slider_value_requests_a_redraw() -> None:
    slider = Slider(0.0, 1.0, 0.0, (0, 0, 100, 20))
    app = mounted_app(slider)
    slider.value = 0.5
    assert app._dirty is True


def test_checkbox_checked_requests_a_redraw() -> None:
    box = Checkbox("on", (0, 0))
    app = mounted_app(box)
    box.checked = True
    assert app._dirty is True
    assert box.checked is True


def test_dropdown_value_requests_a_redraw() -> None:
    dropdown = Dropdown(["a", "b"], (0, 0, 100, 30))
    app = mounted_app(dropdown)
    dropdown.value = "b"
    assert app._dirty is True


def test_text_input_text_requests_a_redraw() -> None:
    field = TextInput((0, 0, 100, 30))
    app = mounted_app(field)
    field.text = "typed"
    assert app._dirty is True


def test_caret_blink_requests_a_redraw() -> None:
    """The caret changes on a timer, not in response to an event."""
    field = TextInput((0, 0, 100, 30))
    app = mounted_app(field)
    field.focus()
    app._dirty = False

    app.root.update(0.1)
    assert app._dirty is False  # not yet time to flip

    app.root.update(0.5)
    assert app._dirty is True


def test_layout_that_moves_children_requests_a_redraw(surface: pygame.Surface) -> None:
    """Widgets that size themselves to their content only measure up during draw.

    So the layout pass *after* the first draw is the one that puts them in their final
    places. If it stayed silent, a screen with nothing else going on would keep showing
    the initial, wrong positions forever.
    """
    app = App((320, 240))
    column = app.add(Column((10, 10), spacing=10))
    column.add(Label("header"))
    column.add(Checkbox("a checkbox with a wide label"))
    app.running = True
    app.root.mount(app)

    app.root.update(0.016)
    before = [tuple(child.rect) for child in column.children]
    app.root.draw(surface)  # auto-sizing widgets learn their real size here
    app._dirty = False

    app.root.update(0.016)  # this pass moves them
    assert [tuple(child.rect) for child in column.children] != before
    assert app._dirty is True


def test_settled_layout_stops_requesting_redraws(surface: pygame.Surface) -> None:
    """Layout is idempotent, so it must go quiet rather than repaint every frame."""
    app = App((320, 240))
    column = app.add(Column((10, 10), spacing=10))
    column.add(Label("header"))
    column.add(Checkbox("a checkbox"))
    app.running = True
    app.root.mount(app)

    drawn = 0
    for _ in range(60):
        app.root.update(0.016)
        if app._dirty:
            app._dirty = False
            drawn += 1
            app.root.draw(surface)
    assert drawn <= 3, f"layout kept asking for redraws ({drawn} in 60 idle frames)"


def test_adding_and_removing_children_requests_a_redraw() -> None:
    app = mounted_app()
    label = app.add(Label("new", (0, 0)))
    assert app._dirty is True

    app._dirty = False
    app.root.remove(label)
    assert app._dirty is True


def test_focus_change_requests_a_redraw() -> None:
    field = TextInput((0, 0, 100, 30))
    app = mounted_app(field)
    field.focus()
    assert app._dirty is True


# -- Interaction drives redraws through the normal event path ------------------


def test_clicking_a_checkbox_repaints() -> None:
    box = Checkbox("on", (0, 0))
    app = mounted_app(box)
    app.root.handle_event(mouse_down((5, 5)))
    assert app._dirty is True


def test_typing_repaints() -> None:
    field = TextInput((0, 0, 100, 30))
    app = mounted_app(field)
    field.focus()
    app._dirty = False
    app.root.handle_event(key_down(pygame.K_a, "a"))
    assert app._dirty is True
    assert field.text == "a"


# -- Escape hatches ------------------------------------------------------------


def test_request_redraw_from_a_widget_reaches_the_app() -> None:
    widget = Widget((0, 0, 10, 10))
    app = mounted_app(widget)
    widget.request_redraw()
    assert app._dirty is True


def test_request_redraw_on_an_unmounted_widget_is_a_no_op() -> None:
    Widget((0, 0, 10, 10)).request_redraw()  # must not raise


def test_always_redraw_is_off_by_default() -> None:
    assert App((100, 100)).always_redraw is False
    assert App((100, 100), always_redraw=True).always_redraw is True


class Ticker(Widget):
    """A widget that animates without asking for redraws — the always_redraw case."""

    def __init__(self) -> None:
        super().__init__((0, 0, 10, 10))
        self.frames = 0

    def update(self, dt: float) -> None:
        self.frames += 1


def test_silent_animation_leaves_the_app_clean() -> None:
    """Documents why always_redraw exists: this widget would otherwise freeze."""
    ticker = Ticker()
    app = mounted_app(ticker)
    for _ in range(5):
        app.root.update(0.016)
    assert ticker.frames == 5
    assert app._dirty is False
