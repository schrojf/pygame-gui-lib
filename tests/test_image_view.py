"""Tests for :class:`~pygame_gui_lib.widgets.image_view.ImageView`."""

from __future__ import annotations

import pygame

from pygame_gui_lib import App, ImageView


def make_image(width: int, height: int, color: tuple[int, int, int] = (200, 40, 40)):
    surface = pygame.Surface((width, height))
    surface.fill(color)
    return surface


class TestFitting:
    def test_wide_image_is_letterboxed_vertically(self):
        view = ImageView((0, 0, 200, 200))
        view.image = make_image(400, 100)
        assert view.image_rect.size == (200, 50)

    def test_tall_image_is_letterboxed_horizontally(self):
        view = ImageView((0, 0, 200, 200))
        view.image = make_image(100, 400)
        assert view.image_rect.size == (50, 200)

    def test_aspect_ratio_is_preserved(self):
        view = ImageView((0, 0, 300, 300))
        view.image = make_image(640, 360)
        width, height = view.image_rect.size
        assert abs(width / height - 640 / 360) < 0.05

    def test_image_is_centred_in_the_rect(self):
        view = ImageView((40, 60, 200, 200))
        view.image = make_image(400, 100)
        assert view.image_rect.center == view.rect.center

    def test_padding_shrinks_the_image(self):
        plain = ImageView((0, 0, 200, 200))
        padded = ImageView((0, 0, 200, 200), padding=20)
        plain.image = make_image(100, 100)
        padded.image = make_image(100, 100)
        assert padded.image_rect.width < plain.image_rect.width

    def test_no_image_gives_an_empty_rect(self):
        view = ImageView((0, 0, 200, 200))
        assert view.image_rect.size == (0, 0)

    def test_degenerate_image_does_not_divide_by_zero(self):
        view = ImageView((0, 0, 200, 200))
        view.image = pygame.Surface((0, 0))
        assert view.image_rect.size == (0, 0)


class TestRescaling:
    def test_scaled_surface_is_reused_between_draws(self):
        view = ImageView((0, 0, 200, 200))
        view.image = make_image(400, 400)
        screen = pygame.Surface((200, 200))
        view.draw(screen)
        first = view._rescale()  # pyright: ignore[reportPrivateUsage]
        view.draw(screen)
        assert view._rescale() is first  # pyright: ignore[reportPrivateUsage]

    def test_resizing_the_widget_rescales(self):
        view = ImageView((0, 0, 200, 200))
        view.image = make_image(400, 400)
        screen = pygame.Surface((400, 400))
        view.draw(screen)
        before = view._rescale()  # pyright: ignore[reportPrivateUsage]
        view.rect.width = 100
        view.rect.height = 100
        after = view._rescale()  # pyright: ignore[reportPrivateUsage]
        assert after is not before
        assert after is not None and after.get_size() == (100, 100)

    def test_matching_size_avoids_a_copy(self):
        view = ImageView((0, 0, 200, 200))
        image = make_image(200, 200)
        view.image = image
        assert view._rescale() is image  # pyright: ignore[reportPrivateUsage]

    def test_setting_a_new_image_replaces_the_scaled_one(self):
        view = ImageView((0, 0, 200, 200))
        view.image = make_image(400, 400, (10, 20, 30))
        first = view._rescale()  # pyright: ignore[reportPrivateUsage]
        view.image = make_image(400, 400, (200, 100, 50))
        assert view._rescale() is not first  # pyright: ignore[reportPrivateUsage]


class TestDrawing:
    def test_draws_the_image_pixels(self):
        app = App((240, 240))
        view = app.add(ImageView((0, 0, 200, 200), border=False))
        view.image = make_image(100, 100, (255, 0, 0))
        screen = pygame.Surface((240, 240))
        view.draw(screen)
        assert screen.get_at(view.rect.center)[:3] == (255, 0, 0)

    def test_message_is_drawn_when_empty(self):
        app = App((240, 240))
        view = app.add(ImageView((0, 0, 200, 200), message="Nothing yet", border=False))
        blank = pygame.Surface((240, 240))
        blank.fill(view.theme.surface)
        screen = pygame.Surface((240, 240))
        view.draw(screen)
        assert screen.get_buffer().raw != blank.get_buffer().raw

    def test_setting_an_image_requests_a_redraw(self):
        app = App((240, 240))
        view = app.add(ImageView((0, 0, 200, 200)))
        app._dirty = False  # pyright: ignore[reportPrivateUsage]
        view.image = make_image(50, 50)
        assert app._dirty  # pyright: ignore[reportPrivateUsage]

    def test_clearing_the_image_falls_back_to_the_message(self):
        app = App((240, 240))
        view = app.add(ImageView((0, 0, 200, 200), message="Gone"))
        view.image = make_image(50, 50)
        view.image = None
        assert view.image_rect.size == (0, 0)
        view.draw(pygame.Surface((240, 240)))  # must not raise
