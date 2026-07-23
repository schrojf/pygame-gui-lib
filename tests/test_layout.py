"""Tests for the Row/Column layout containers and the overlay draw pass."""

# pyright: reportPrivateUsage=false
from __future__ import annotations

import pygame

from pygame_gui_lib import App, Column, Dock, Dropdown, Row, Widget, spacer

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


# -- Dock ---------------------------------------------------------------------


def test_dock_carves_regions_in_order() -> None:
    dock = Dock((0, 0, 1000, 600))
    top = dock.add(Widget(), side="top", size=50)
    bottom = dock.add(Widget(), side="bottom", size=30)
    right = dock.add(Widget(), side="right", size=200)
    left = dock.add(Widget(), side="left", size=100)
    middle = dock.add(Widget(), side="fill")
    dock.layout()

    assert top.rect == pygame.Rect(0, 0, 1000, 50)
    assert bottom.rect == pygame.Rect(0, 570, 1000, 30)
    assert right.rect == pygame.Rect(800, 50, 200, 520)
    assert left.rect == pygame.Rect(0, 50, 100, 520)
    assert middle.rect == pygame.Rect(100, 50, 700, 520)


def test_dock_accepts_fractional_sizes() -> None:
    dock = Dock((0, 0, 1000, 400))
    sidebar = dock.add(Widget(), side="right", size=0.25)
    body = dock.add(Widget(), side="fill")
    dock.layout()

    assert sidebar.rect.width == 250
    assert body.rect.width == 750


def test_dock_uses_the_childs_own_size_when_none_given() -> None:
    dock = Dock((0, 0, 500, 500))
    strip = dock.add(Widget((0, 0, 999, 42)), side="top")
    dock.layout()
    assert strip.rect.height == 42  # its own height, width spans the dock
    assert strip.rect.width == 500


def test_dock_never_exceeds_the_space_left() -> None:
    dock = Dock((0, 0, 200, 100))
    big = dock.add(Widget(), side="left", size=999)
    rest = dock.add(Widget(), side="fill")
    dock.layout()
    assert big.rect.width == 200
    assert rest.rect.width == 0


def test_dock_padding_insets_every_region() -> None:
    dock = Dock((0, 0, 400, 300), padding=10)
    top = dock.add(Widget(), side="top", size=40)
    body = dock.add(Widget(), side="fill")
    dock.layout()
    assert top.rect == pygame.Rect(10, 10, 380, 40)
    assert body.rect == pygame.Rect(10, 50, 380, 240)


def test_docks_nest() -> None:
    outer = Dock((0, 0, 800, 400))
    outer.add(Widget(), side="left", size=200)
    inner = outer.add(Dock(), side="fill")
    header = inner.add(Widget(), side="top", size=30)
    body = inner.add(Widget(), side="fill")
    outer.layout()

    assert inner.rect == pygame.Rect(200, 0, 600, 400)
    assert header.rect == pygame.Rect(200, 0, 600, 30)
    assert body.rect == pygame.Rect(200, 30, 600, 370)


# -- fill_parent --------------------------------------------------------------


def test_fill_parent_tracks_the_window_and_reflows_on_resize() -> None:
    app = App((800, 600), resizable=True)
    app._screen = pygame.display.set_mode((800, 600))
    dock = app.add(Dock(fill_parent=True))
    sidebar = dock.add(Widget(), side="right", size=200)
    body = dock.add(Widget(), side="fill")

    app.root.update(0.016)
    assert dock.rect.size == (800, 600)
    assert body.rect.width == 600

    pygame.display.set_mode((1200, 700))
    app._dispatch(pygame.event.Event(pygame.VIDEORESIZE, {"w": 1200, "h": 700}))
    app.root.update(0.016)

    assert dock.rect.size == (1200, 700)
    assert sidebar.rect == pygame.Rect(1000, 0, 200, 700)
    assert body.rect == pygame.Rect(0, 0, 1000, 700)


def test_a_parent_layout_wins_over_fill_parent() -> None:
    """A docked child is sized by the dock, not by adopting the whole parent rect."""
    dock = Dock((0, 0, 600, 400))
    column = dock.add(Column(fill_parent=True), side="right", size=150)
    dock.layout()
    assert column.rect == pygame.Rect(450, 0, 150, 400)


# -- Weights and stretch ------------------------------------------------------


def weighted_column(**kwargs: object) -> tuple[Dock, Column]:
    dock = Dock((0, 0, 400, 400))
    column = dock.add(Column(spacing=0, **kwargs), side="fill")  # pyright: ignore[reportArgumentType]
    return dock, column


def test_weight_takes_the_leftover_space() -> None:
    dock, column = weighted_column()
    fixed = column.add(Widget((0, 0, 50, 20)))
    grower = column.add(Widget((0, 0, 50, 20)), weight=1)
    dock.layout()

    assert fixed.rect.height == 20
    assert grower.rect.height == 380  # 400 - 20
    assert grower.rect.top == 20


def test_weights_split_in_proportion() -> None:
    dock, column = weighted_column()
    small = column.add(Widget((0, 0, 10, 0)), weight=1)
    large = column.add(Widget((0, 0, 10, 0)), weight=3)
    dock.layout()

    assert small.rect.height == 100
    assert large.rect.height == 300


def test_weights_are_ignored_when_the_stack_sizes_itself() -> None:
    """A content-sized stack has no leftover space to share."""
    column = Column((0, 0), spacing=0)
    child = column.add(Widget((0, 0, 40, 25)), weight=1)
    column.layout()
    assert child.rect.height == 25


def test_stretch_spans_the_cross_axis() -> None:
    dock, column = weighted_column(stretch=True)
    child = column.add(Widget((0, 0, 40, 20)))
    dock.layout()
    assert child.rect.width == 400


def test_row_weight_shares_horizontal_space() -> None:
    dock = Dock((0, 0, 300, 100))
    row = dock.add(Row(spacing=0), side="fill")
    fixed = row.add(Widget((0, 0, 100, 30)))
    grower = row.add(Widget((0, 0, 0, 30)), weight=1)
    dock.layout()

    assert fixed.rect.width == 100
    assert grower.rect.width == 200
    assert grower.rect.left == 100


def test_repeated_layout_does_not_make_weighted_children_creep() -> None:
    """Layout runs every frame, so it must be idempotent."""
    dock, column = weighted_column()
    fixed = column.add(Widget((0, 0, 50, 20)))
    grower = column.add(Widget((0, 0, 50, 20)), weight=1)

    for _ in range(5):
        dock.layout()

    assert fixed.rect.height == 20
    assert grower.rect.height == 380
