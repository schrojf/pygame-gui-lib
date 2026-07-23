"""Tests for the Row/Column layout containers and the overlay draw pass."""

# pyright: reportPrivateUsage=false
from __future__ import annotations

import pygame

from pygame_gui_lib import App, Column, Dropdown, Row, Widget, spacer

# -- Column -------------------------------------------------------------------


def test_column_stacks_children_with_spacing() -> None:
    column = Column((10, 10), spacing=5)
    first = column.add(Widget((0, 0, 30, 20)))
    second = column.add(Widget((0, 0, 50, 10)))

    assert first.rect.topleft == (10, 10)
    assert second.rect.topleft == (10, 35)  # 10 + 20 + 5
    assert column.rect.size == (50, 35)  # widest child, total height


def test_column_align_center_and_end() -> None:
    column = Column((0, 0), spacing=0, align="center")
    narrow = column.add(Widget((0, 0, 20, 10)))
    column.add(Widget((0, 0, 100, 10)))
    assert narrow.rect.x == 40  # (100 - 20) // 2

    column.align = "end"
    column.layout()
    assert narrow.rect.x == 80


def test_column_padding_offsets_children_and_size() -> None:
    column = Column((0, 0), spacing=0, padding=6)
    child = column.add(Widget((0, 0, 20, 10)))
    assert child.rect.topleft == (6, 6)
    assert column.rect.size == (32, 22)  # 20 + 2*6, 10 + 2*6


def test_column_relayouts_when_moved() -> None:
    column = Column((0, 0), spacing=0)
    child = column.add(Widget((0, 0, 10, 10)))
    column.move_to(100, 50)
    column.layout()
    assert child.rect.topleft == (100, 50)


def test_column_skips_invisible_children() -> None:
    column = Column((0, 0), spacing=0)
    hidden = column.add(Widget((0, 0, 10, 10)))
    visible = column.add(Widget((0, 0, 10, 10)))
    hidden.visible = False
    column.layout()
    assert visible.rect.y == 0  # takes the hidden child's place


def test_empty_column_collapses() -> None:
    column = Column((0, 0), padding=4)
    column.layout()
    assert column.rect.size == (8, 8)


# -- Row ----------------------------------------------------------------------


def test_row_arranges_children_horizontally() -> None:
    row = Row((0, 0), spacing=10)
    first = row.add(Widget((0, 0, 30, 20)))
    second = row.add(Widget((0, 0, 40, 12)))

    assert first.rect.topleft == (0, 0)
    assert second.rect.topleft == (40, 0)  # 30 + 10
    assert row.rect.size == (80, 20)


def test_row_align_center_uses_tallest_child() -> None:
    row = Row((0, 0), spacing=0, align="center")
    short = row.add(Widget((0, 0, 10, 10)))
    row.add(Widget((0, 0, 10, 30)))
    assert short.rect.y == 10  # (30 - 10) // 2


def test_spacer_reserves_room() -> None:
    row = Row((0, 0), spacing=0)
    row.add(spacer(width=25))
    child = row.add(Widget((0, 0, 10, 10)))
    assert child.rect.x == 25


def test_nested_rows_inside_a_column() -> None:
    column = Column((0, 0), spacing=0)
    row = Row((0, 0), spacing=0)
    row.add(Widget((0, 0, 10, 10)))
    row.add(Widget((0, 0, 10, 10)))
    column.add(row)
    column.add(Widget((0, 0, 5, 5)))
    column.layout()

    assert row.rect.size == (20, 10)
    assert column.rect.width == 20


def test_open_dropdown_does_not_displace_siblings() -> None:
    app = App((400, 400))
    column = app.add(Column((0, 0), spacing=0))
    dropdown = column.add(Dropdown(["A", "B", "C"], (0, 0, 200, 40)))
    below = column.add(Widget((0, 0, 10, 10)))
    column.layout()
    assert below.rect.y == 40

    dropdown._set_open(True)
    column.layout()
    assert below.rect.y == 40  # still reserves only the closed height


# -- Overlay pass -------------------------------------------------------------


class DrawCounter(Widget):
    def __init__(self) -> None:
        super().__init__((0, 0, 10, 10))
        self.draws = 0

    def draw(self, surface: pygame.Surface) -> None:
        self.draws += 1


def test_containers_skip_overlay_children_and_app_draws_them(surface: pygame.Surface) -> None:
    app = App((100, 100))
    normal = app.add(DrawCounter())
    popup = app.add(DrawCounter())
    popup.overlay = True

    app.root.draw(surface)
    assert normal.draws == 1
    assert popup.draws == 0  # skipped in the normal pass

    app.draw_overlays(surface)
    assert popup.draws == 1  # drawn last, on top


def test_walk_yields_nested_descendants() -> None:
    app = App((100, 100))
    column = app.add(Column((0, 0)))
    child = column.add(Widget((0, 0, 5, 5)))
    assert list(app.root.walk()) == [column, child]
