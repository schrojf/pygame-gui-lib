"""Tests for the built-in themes and for switching them while the app runs."""

# Switching themes is checked against App._dirty, which is otherwise private.
# pyright: reportPrivateUsage=false
from __future__ import annotations

import dataclasses

import pygame

from pygame_gui_lib import (
    DARK,
    DEFAULT_THEME,
    GRAPHITE,
    HIGH_CONTRAST,
    LIGHT,
    THEMES,
    App,
    Label,
    Theme,
)


def test_default_theme_is_dark() -> None:
    """Same object under two names, so `is DEFAULT_THEME` checks keep working."""
    assert DEFAULT_THEME is DARK


def test_themes_maps_names_to_every_built_in() -> None:
    # Theme is an unfrozen dataclass and so unhashable; compare by identity.
    listed = [id(theme) for theme in THEMES.values()]
    assert sorted(listed) == sorted(id(t) for t in (DARK, LIGHT, GRAPHITE, HIGH_CONTRAST))
    assert all(isinstance(theme, Theme) for theme in THEMES.values())


COLOR_FIELDS = (
    "background",
    "surface",
    "border",
    "primary",
    "primary_hover",
    "primary_active",
    "accent",
    "text",
    "text_muted",
    "on_primary",
)


def test_every_theme_defines_every_colour() -> None:
    """A theme missing a colour would fall back silently and look wrong in one place."""
    assert set(COLOR_FIELDS) <= {field.name for field in dataclasses.fields(Theme)}
    for name, theme in THEMES.items():
        for field in COLOR_FIELDS:
            value = getattr(theme, field)
            assert value is not None, f"{name}.{field} is None"
            pygame.Color(value)  # must be a colour Pygame can actually use


def test_every_theme_has_sane_metrics() -> None:
    for name, theme in THEMES.items():
        assert theme.font_size > 0, name
        assert theme.radius >= 0, name
        assert theme.padding >= 0, name
        # font_name is legitimately None: that selects Pygame's bundled font.
        assert theme.font_name is None or isinstance(theme.font_name, str), name


def test_themes_differ_from_each_other() -> None:
    backgrounds = {tuple(pygame.Color(theme.background)) for theme in THEMES.values()}
    assert len(backgrounds) == len(THEMES)


def test_high_contrast_earns_its_name() -> None:
    """Its whole purpose is legibility, so hold it to the WCAG AAA ratio of 7:1."""

    def luminance(color: object) -> float:
        srgb = [channel / 255 for channel in tuple(pygame.Color(color))[:3]]  # pyright: ignore[reportArgumentType]
        linear = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in srgb]
        return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]

    def ratio(a: object, b: object) -> float:
        first, second = luminance(a), luminance(b)
        lighter, darker = max(first, second), min(first, second)
        return (lighter + 0.05) / (darker + 0.05)

    assert ratio(HIGH_CONTRAST.text, HIGH_CONTRAST.background) >= 7.0
    assert ratio(HIGH_CONTRAST.on_primary, HIGH_CONTRAST.primary) >= 7.0


# -- Switching at runtime ------------------------------------------------------


def mounted_app(theme: Theme | None = None) -> App:
    app = App((200, 120), theme=theme)
    app.running = True
    app.root.mount(app)
    app._dirty = False
    return app


def test_assigning_a_theme_requests_a_redraw() -> None:
    app = mounted_app(DARK)
    app.theme = LIGHT
    assert app.theme is LIGHT
    assert app._dirty is True


def test_assigning_the_same_theme_is_a_no_op() -> None:
    app = mounted_app(DARK)
    app.theme = DARK
    assert app._dirty is False


def test_background_follows_the_theme() -> None:
    app = mounted_app(DARK)
    assert app.background == DARK.background
    app.theme = LIGHT
    assert app.background == LIGHT.background


def test_an_explicit_background_survives_a_theme_change() -> None:
    app = App((200, 120), theme=DARK, background=(7, 7, 7))
    assert app.background == (7, 7, 7)
    app.theme = LIGHT
    assert app.background == (7, 7, 7)


def test_clearing_the_background_hands_it_back_to_the_theme() -> None:
    app = App((200, 120), theme=LIGHT, background=(7, 7, 7))
    app.background = None
    assert app.background == LIGHT.background


def test_label_rerenders_when_the_theme_changes(surface: pygame.Surface) -> None:
    """Label caches its rasterised text, so it has to notice the theme moving under it."""
    app = App((200, 120), theme=DARK)
    label = app.add(Label("hello", (10, 10)))
    app.running = True
    app.root.mount(app)

    surface.fill(app.background)
    app.root.draw(surface)
    dark_pixels = pygame.image.tobytes(surface, "RGB")

    app.theme = LIGHT
    surface.fill(app.background)
    app.root.draw(surface)
    light_pixels = pygame.image.tobytes(surface, "RGB")

    assert dark_pixels != light_pixels
    # The glyphs themselves must be the new theme's colour, not merely a new background.
    # pygame.Color is unhashable, so collect the pixels as plain RGB tuples.
    glyph_colors = {
        tuple(surface.get_at((x, y)))[:3]
        for x in range(label.rect.left, label.rect.right)
        for y in range(label.rect.top, label.rect.bottom)
    }
    assert tuple(pygame.Color(LIGHT.text))[:3] in glyph_colors
    assert tuple(pygame.Color(DARK.text))[:3] not in glyph_colors


def test_a_per_widget_colour_still_beats_the_theme(surface: pygame.Surface) -> None:
    app = App((200, 120), theme=DARK)
    label = app.add(Label("hello", (10, 10), color=(200, 30, 40)))
    app.running = True
    app.root.mount(app)

    app.theme = LIGHT
    surface.fill(app.background)
    app.root.draw(surface)
    # pygame.Color is unhashable, so collect the pixels as plain RGB tuples.
    glyph_colors = {
        tuple(surface.get_at((x, y)))[:3]
        for x in range(label.rect.left, label.rect.right)
        for y in range(label.rect.top, label.rect.bottom)
    }
    assert (200, 30, 40) in glyph_colors
