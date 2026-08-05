"""Rendering for the floating help box :class:`~pygame_gui_lib.app.App` shows on hover.

Set :attr:`Widget.tooltip <pygame_gui_lib.widget.Widget.tooltip>` on any widget; the app
does the rest (hover timer, wrapping, positioning, drawing). Nothing here needs to be
called directly — it exists as its own module so :mod:`~pygame_gui_lib.app` stays about
the run loop rather than text layout.
"""

from __future__ import annotations

import pygame

from .fonts import get_font, render_text
from .theme import Theme

PADDING = 8
LINE_SPACING = 3
GAP = 6
"""Space left between the anchor widget's rect and the tooltip box."""
MAX_WIDTH = 320
"""Longest a tooltip box is allowed to be before its text wraps."""


def wrap_text(text: str, font: pygame.font.Font, max_width: int) -> list[str]:
    """Word-wrap ``text`` to fit ``max_width`` pixels in ``font``.

    A blank line in ``text`` starts a new paragraph rather than being swallowed, so a
    tooltip author can lay out a short explanation as more than one sentence.
    """
    lines: list[str] = []
    for paragraph in text.splitlines() or [""]:
        current = ""
        for word in paragraph.split():
            candidate = f"{current} {word}".strip()
            if current and font.size(candidate)[0] > max_width:
                lines.append(current)
                current = word
            else:
                current = candidate
        lines.append(current)
    return lines


def draw_tooltip(
    surface: pygame.Surface,
    theme: Theme,
    text: str,
    anchor: pygame.Rect,
    bounds: pygame.Rect,
) -> None:
    """Draw ``text`` in a rounded box next to ``anchor``, kept fully inside ``bounds``.

    Placed below-left of ``anchor`` by default, flipping above it when there is not
    enough room underneath; always clamped horizontally so it never runs off the window.
    """
    size = max(11, theme.font_size - 6)
    font = get_font(size, theme.font_name)
    max_width = max(60, min(MAX_WIDTH, bounds.width - 2 * GAP - 2 * PADDING))
    lines = wrap_text(text, font, max_width) or [""]
    rendered = [render_text(line, size, theme.font_name, color=theme.text) for line in lines]

    width = max(label.get_width() for label in rendered) + 2 * PADDING
    height = (
        sum(label.get_height() for label in rendered)
        + (len(rendered) - 1) * LINE_SPACING
        + 2 * PADDING
    )
    box = pygame.Rect(anchor.left, anchor.bottom + GAP, width, height)
    if box.bottom > bounds.bottom:
        box.bottom = anchor.top - GAP
    if box.top < bounds.top:
        box.top = bounds.top
    box.left = max(bounds.left + GAP, min(box.left, bounds.right - width - GAP))

    pygame.draw.rect(surface, theme.surface, box, border_radius=theme.radius)
    pygame.draw.rect(surface, theme.border, box, width=1, border_radius=theme.radius)
    y = box.y + PADDING
    for label in rendered:
        surface.blit(label, (box.x + PADDING, y))
        y += label.get_height() + LINE_SPACING
