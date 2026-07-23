"""Tests for RadioGroup and Dropdown."""

# Tests drive App._dispatch so focus/blur handling matches real usage.
# pyright: reportPrivateUsage=false
from __future__ import annotations

import pygame

from pygame_gui_lib import App, Dropdown, RadioButton, RadioGroup
from tests.support import mouse_down, mouse_move

# -- RadioGroup ---------------------------------------------------------------


def test_radio_group_defaults_to_first_option() -> None:
    group = RadioGroup(["a", "b", "c"], (0, 0))
    assert group.value == "a"
    assert len(group.children) == 3


def test_radio_group_honours_initial_selection() -> None:
    group = RadioGroup(["a", "b", "c"], (0, 0), selected="b")
    assert group.value == "b"
    dials = [c for c in group.children if isinstance(c, RadioButton)]
    assert [d.selected for d in dials] == [False, True, False]


def test_clicking_a_dial_selects_it_exclusively() -> None:
    chosen: list[str] = []
    # Dials are 20px tall with 8px spacing: "a" at y=0, "b" at y=28, "c" at y=56.
    group = RadioGroup(["a", "b", "c"], (0, 0), on_change=chosen.append)

    group.handle_event(mouse_down((5, 33)))

    assert group.value == "b"
    assert chosen == ["b"]
    dials = [c for c in group.children if isinstance(c, RadioButton)]
    assert [d.selected for d in dials] == [False, True, False]


def test_reselecting_same_option_does_not_emit() -> None:
    chosen: list[str] = []
    group = RadioGroup(["a", "b"], (0, 0), on_change=chosen.append)
    group.value = "a"  # already selected
    assert chosen == []


def test_setting_value_updates_dials_and_emits() -> None:
    chosen: list[str] = []
    group = RadioGroup(["a", "b"], (0, 0), on_change=chosen.append)
    group.value = "b"
    assert chosen == ["b"]
    assert group.value == "b"


def test_unknown_value_is_ignored() -> None:
    group = RadioGroup(["a", "b"], (0, 0))
    group.value = "nope"
    assert group.value == "a"


def test_group_nested_in_a_column_moves_its_dials() -> None:
    """A group placed in a layout container must bring its dials along when moved."""
    from pygame_gui_lib import Column

    column = Column((100, 50), spacing=0)
    group = column.add(RadioGroup(["a", "b"], spacing=4))
    column.layout()

    assert group.rect.topleft == (100, 50)
    assert group.children[0].rect.topleft == (100, 50)
    assert group.children[1].rect.topleft == (100, 74)  # 50 + 20 + 4


# -- Dropdown -----------------------------------------------------------------


def make_dropdown() -> tuple[App, Dropdown]:
    app = App((400, 400))
    return app, app.add(Dropdown(["A", "B", "C"], (0, 0, 200, 40)))


def test_dropdown_opens_on_click_and_grows_hit_area() -> None:
    app, dd = make_dropdown()
    assert dd.is_open is False
    assert dd.rect.height == 40

    app._dispatch(mouse_down((10, 10)))

    assert dd.is_open is True
    assert dd.overlay is True
    assert dd.rect.height == 40 + 3 * 40  # box + one row per option


def test_dropdown_layout_size_stays_closed_size_while_open() -> None:
    app, dd = make_dropdown()
    app._dispatch(mouse_down((10, 10)))
    assert dd.layout_size == (200, 40)  # neighbours are not shoved around


def test_selecting_an_option_sets_value_and_closes() -> None:
    app, dd = make_dropdown()
    chosen: list[str] = []
    dd.changed.connect(chosen.append)

    app._dispatch(mouse_down((10, 10)))  # open
    app._dispatch(mouse_down((10, 100)))  # second row: y in [80, 120)

    assert dd.value == "B"
    assert chosen == ["B"]
    assert dd.is_open is False
    assert dd.overlay is False
    assert dd.rect.height == 40


def test_clicking_outside_closes_without_changing_value() -> None:
    app, dd = make_dropdown()
    app._dispatch(mouse_down((10, 10)))
    assert dd.is_open is True

    app._dispatch(mouse_down((350, 350)))

    assert dd.is_open is False
    assert dd.value == "A"


def test_hover_tracks_row_under_pointer() -> None:
    app, dd = make_dropdown()
    app._dispatch(mouse_down((10, 10)))
    app._dispatch(mouse_move((10, 140)))  # third row: y in [120, 160)
    assert dd._hover_index == 2


def test_dropdown_draws_open_and_closed(surface: pygame.Surface) -> None:
    app, dd = make_dropdown()
    dd.draw(surface)
    app._dispatch(mouse_down((10, 10)))
    dd.draw(surface)
