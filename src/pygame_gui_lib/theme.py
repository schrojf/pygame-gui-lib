"""Theme: the colours, fonts, and spacing widgets use when you don't override them.

Every widget resolves its theme through :attr:`Widget.theme <pygame_gui_lib.widget.Widget.theme>`,
which walks up to the owning :class:`~pygame_gui_lib.app.App` and finally falls back to
:data:`DEFAULT_THEME`. Pass a custom :class:`Theme` to ``App(theme=...)`` to restyle a
whole application at once, or set per-widget colours to override individual widgets.
"""

from __future__ import annotations

from dataclasses import dataclass

from pygame.typing import ColorLike


@dataclass
class Theme:
    """A named bundle of default colours, font settings, and spacing.

    Colours accept anything Pygame accepts (an ``(r, g, b)`` tuple, a
    :class:`pygame.Color`, or a name like ``"tomato"``). The defaults form a calm dark
    palette; construct a :class:`Theme` with your own values for a different look.
    """

    # Surfaces.
    background: ColorLike = (28, 30, 38)
    """Window background, filled every frame by the app."""
    surface: ColorLike = (44, 48, 60)
    """Panels and raised containers."""
    border: ColorLike = (72, 78, 96)

    # Interactive (buttons, sliders, checkboxes).
    primary: ColorLike = (70, 130, 220)
    primary_hover: ColorLike = (92, 152, 240)
    primary_active: ColorLike = (52, 108, 196)
    accent: ColorLike = (240, 180, 60)

    # Text.
    text: ColorLike = (236, 238, 245)
    text_muted: ColorLike = (150, 156, 172)
    on_primary: ColorLike = (245, 248, 255)
    """Text/foreground drawn on top of :attr:`primary`-coloured surfaces."""

    # Typography and spacing.
    font_name: str | None = None
    """System font name, or ``None`` for Pygame's bundled default."""
    font_size: int = 20
    radius: int = 6
    """Default corner radius for rounded rectangles."""
    padding: int = 8


DARK = Theme()
"""The default: a calm dark palette, easy to look at for long sessions."""

DEFAULT_THEME = DARK
"""The theme used when no :class:`~pygame_gui_lib.app.App` theme is in scope.

The same object as :data:`DARK`; the two names exist because one describes the *role* and
the other the *look*.
"""

LIGHT = Theme(
    background=(245, 246, 250),
    surface=(255, 255, 255),
    border=(210, 214, 224),
    primary=(38, 132, 255),
    primary_hover=(64, 152, 255),
    primary_active=(20, 110, 230),
    accent=(255, 170, 40),
    text=(28, 32, 40),
    text_muted=(120, 128, 140),
    on_primary=(255, 255, 255),
    radius=10,
)
"""A bright, low-contrast light theme for well-lit rooms and for printing screenshots."""

GRAPHITE = Theme(
    background=(70, 70, 70),
    surface=(83, 83, 83),
    border=(110, 110, 110),
    primary=(120, 144, 176),
    primary_hover=(142, 166, 198),
    primary_active=(98, 122, 154),
    accent=(214, 178, 96),
    text=(238, 238, 238),
    text_muted=(176, 176, 176),
    on_primary=(20, 22, 26),
    radius=4,
)
"""Neutral greys with no colour cast, so image content next to it is judged honestly.

The greys are the ones from the university annotation tool this library grew out of, where
a neutral surround mattered because the whole point was looking at photographs.
"""

HIGH_CONTRAST = Theme(
    background=(0, 0, 0),
    surface=(20, 20, 20),
    border=(255, 255, 255),
    primary=(255, 214, 0),
    primary_hover=(255, 235, 90),
    primary_active=(224, 184, 0),
    accent=(0, 255, 255),
    text=(255, 255, 255),
    text_muted=(200, 200, 200),
    on_primary=(0, 0, 0),
    font_size=22,
    radius=2,
)
"""Maximum contrast and larger text, for poor eyesight, glare, or a projector.

Text on background here is a 21:1 contrast ratio, comfortably past the WCAG AAA threshold
of 7:1; the yellow on black used for controls is about 16:1.
"""

THEMES: dict[str, Theme] = {
    "Dark": DARK,
    "Light": LIGHT,
    "Graphite": GRAPHITE,
    "High contrast": HIGH_CONTRAST,
}
"""Every built-in theme, by display name — enough to populate a picker.

``App.theme`` can be reassigned while the app runs, so a settings dropdown is a couple of
lines::

    Dropdown(list(THEMES), on_change=lambda name: setattr(app, "theme", THEMES[name]))
"""
