"""Ready-made colour sequences for when you need *N* colours that tell things apart.

A :class:`~pygame_gui_lib.theme.Theme` styles the interface. This module is for the other
colour problem: you have a list of categories — detection classes, annotation labels, plot
series, log levels — and you need each one to look distinct from the others.

Picking those by eye goes wrong quickly, so these are taken from
`ColorBrewer <https://colorbrewer2.org/>`_, which chose them to stay distinguishable.
There are three kinds, and using the wrong kind is the usual mistake:

- **Qualitative** (:data:`CATEGORY_6`, :data:`CATEGORY_12`, :data:`CATEGORY_12_LIGHT`) —
  for unordered categories. No colour reads as "more" than another.
- **Sequential** (:data:`SEQUENTIAL_9`) — for a quantity that runs low to high, like a
  confidence score or a heatmap.
- **Diverging** (:data:`DIVERGING_11`) — for values either side of a meaningful middle,
  like an error that can be positive or negative.

The usual job — one stable colour per class — is :func:`for_index`::

    from pygame_gui_lib import palette

    for box in detections:
        color = palette.for_index(box.class_id)   # same class, same colour, always
        pygame.draw.rect(surface, color, box.rect, 2)

Every entry is a :class:`pygame.Color`, so it works anywhere Pygame takes a colour. If you
are handing colours to an image library instead, see :func:`as_bgr` — OpenCV and friends
order channels the other way round, and the mistake is silent.
"""

from __future__ import annotations

from collections.abc import Sequence

import pygame
from pygame.typing import ColorLike

Palette = Sequence[pygame.Color]
"""A fixed sequence of colours."""


def _colors(*rgb: tuple[int, int, int]) -> tuple[pygame.Color, ...]:
    return tuple(pygame.Color(r, g, b) for r, g, b in rgb)


# -- Qualitative: unordered categories ----------------------------------------

CATEGORY_6: Palette = _colors(
    (255, 0, 0),  # red
    (255, 0, 255),  # magenta
    (255, 255, 0),  # yellow
    (0, 0, 255),  # blue
    (0, 255, 0),  # green
    (0, 255, 255),  # cyan
)
"""Six fully saturated colours. Loud and unmistakable, which is what you want drawn over
photographic content — they never blend into the image the way muted colours do."""

CATEGORY_12: Palette = _colors(
    (166, 206, 227),
    (31, 120, 180),
    (178, 223, 138),
    (51, 160, 44),
    (251, 154, 153),
    (227, 26, 28),
    (253, 191, 111),
    (255, 127, 0),
    (202, 178, 214),
    (106, 61, 154),
    (255, 255, 153),
    (177, 89, 40),
)
"""Twelve colours in light/dark pairs (ColorBrewer *Paired*). The default for
:func:`for_index`; the pairing means adjacent indices stay related but distinguishable."""

CATEGORY_12_LIGHT: Palette = _colors(
    (141, 211, 199),
    (255, 255, 179),
    (190, 186, 218),
    (251, 128, 114),
    (128, 177, 211),
    (253, 180, 98),
    (179, 222, 105),
    (252, 205, 229),
    (217, 217, 217),
    (188, 128, 189),
    (204, 235, 197),
    (255, 237, 111),
)
"""Twelve pastels (ColorBrewer *Set3*). Use these as fills behind dark text, where
:data:`CATEGORY_12` would be too strong."""

# -- Sequential: low to high --------------------------------------------------

SEQUENTIAL_9: Palette = _colors(
    (255, 255, 217),
    (237, 248, 177),
    (199, 233, 180),
    (127, 205, 187),
    (65, 182, 196),
    (29, 145, 192),
    (34, 94, 168),
    (37, 52, 148),
    (8, 29, 88),
)
"""Nine steps from pale yellow to deep blue (ColorBrewer *YlGnBu*), ordered low to high."""

# -- Diverging: either side of a middle ---------------------------------------

DIVERGING_11: Palette = _colors(
    (127, 59, 8),
    (179, 88, 6),
    (224, 130, 20),
    (253, 184, 99),
    (254, 224, 182),
    (247, 247, 247),
    (216, 218, 235),
    (178, 171, 210),
    (128, 115, 172),
    (84, 39, 136),
    (45, 0, 75),
)
"""Eleven steps from brown through neutral to purple (ColorBrewer *PuOr*). The middle
entry is the neutral one, so an odd length keeps "zero" at the centre."""

ALL: dict[str, Palette] = {
    "CATEGORY_6": CATEGORY_6,
    "CATEGORY_12": CATEGORY_12,
    "CATEGORY_12_LIGHT": CATEGORY_12_LIGHT,
    "SEQUENTIAL_9": SEQUENTIAL_9,
    "DIVERGING_11": DIVERGING_11,
}
"""Every palette here, by name — handy for building a picker or a swatch display."""


# -- Helpers ------------------------------------------------------------------


def for_index(index: int, palette: Palette = CATEGORY_12) -> pygame.Color:
    """Return a stable colour for ``index``, wrapping around when the palette runs out.

    The point is that the same index always gives the same colour, so class 3 keeps its
    colour from frame to frame without you tracking assignments. Negative indices wrap the
    same way, so an unmatched ``-1`` is safe to pass.

    Args:
        index: Any integer — a class id, a row number, a series index.
        palette: Which sequence to draw from; defaults to :data:`CATEGORY_12`.

    Returns:
        One of ``palette``'s colours.

    Raises:
        ValueError: If ``palette`` is empty.
    """
    if not palette:
        raise ValueError("palette is empty")
    return palette[index % len(palette)]


def sample(fraction: float, palette: Palette = SEQUENTIAL_9) -> pygame.Color:
    """Pick the colour at ``fraction`` along ``palette``, for a value you've normalised.

    Use this with a sequential or diverging palette when what you have is a number in
    ``0.0``–``1.0`` (a confidence, a temperature) rather than a category. Values outside
    the range are clamped. No blending happens — you get the nearest defined step, which
    keeps the palette's chosen contrast intact.

    Args:
        fraction: Position along the palette, ``0.0`` to ``1.0``.
        palette: Which sequence to sample; defaults to :data:`SEQUENTIAL_9`.

    Returns:
        The nearest colour in ``palette``.

    Raises:
        ValueError: If ``palette`` is empty.
    """
    if not palette:
        raise ValueError("palette is empty")
    clamped = max(0.0, min(1.0, fraction))
    return palette[round(clamped * (len(palette) - 1))]


def as_bgr(color: ColorLike) -> tuple[int, int, int]:
    """Return ``color`` as a ``(blue, green, red)`` tuple, for OpenCV and similar.

    Pygame orders channels RGB; OpenCV orders them BGR. Passing a Pygame colour straight
    to ``cv2.rectangle`` therefore swaps red and blue — which looks plausible enough to go
    unnoticed, so it is worth being explicit::

        color = palette.for_index(class_id)
        cv2.rectangle(frame, top_left, bottom_right, palette.as_bgr(color), 2)
    """
    resolved = pygame.Color(color)
    return (resolved.b, resolved.g, resolved.r)
