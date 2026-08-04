"""pygame-gui-lib: a small, universal GUI widget library for Pygame.

Quick start::

    from pygame_gui_lib import App, Button, Label

    app = App((640, 480), title="Hello")
    app.add(Label("Welcome!", (24, 24), font_size=32))
    button = app.add(Button("Quit", (24, 80)))
    button.clicked.connect(app.quit)
    app.run()

See the ``docs/`` folder for guides and ``demo/`` for runnable examples.
"""

from __future__ import annotations

from . import palette
from .app import App
from .container import Container
from .fonts import clear_font_cache, clear_text_cache, get_font, render_text
from .layout import Align, Column, Dock, LayoutContainer, Row, Side, Size, spacer
from .signal import Signal
from .theme import DARK, DEFAULT_THEME, GRAPHITE, HIGH_CONTRAST, LIGHT, THEMES, Theme
from .widget import Widget
from .widgets import (
    Button,
    Checkbox,
    Dropdown,
    FpsCounter,
    ImageView,
    Label,
    Panel,
    ProgressBar,
    RadioButton,
    RadioGroup,
    Slider,
    TextInput,
)

__all__ = [
    "DARK",
    "DEFAULT_THEME",
    "GRAPHITE",
    "HIGH_CONTRAST",
    "LIGHT",
    "THEMES",
    "Align",
    "App",
    "Button",
    "Checkbox",
    "Column",
    "Container",
    "Dock",
    "Dropdown",
    "FpsCounter",
    "ImageView",
    "Label",
    "LayoutContainer",
    "Panel",
    "ProgressBar",
    "RadioButton",
    "RadioGroup",
    "Row",
    "Side",
    "Signal",
    "Size",
    "Slider",
    "TextInput",
    "Theme",
    "Widget",
    "clear_font_cache",
    "clear_text_cache",
    "get_font",
    "main",
    "palette",
    "render_text",
    "spacer",
]


def main() -> None:
    """Console entry point: open the built-in widget gallery."""
    from ._gallery import run_gallery

    run_gallery()
