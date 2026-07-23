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


DEFAULT_THEME = Theme()
"""The theme used when no :class:`~pygame_gui_lib.app.App` theme is in scope."""
