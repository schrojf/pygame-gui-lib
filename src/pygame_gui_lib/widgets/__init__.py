"""Ready-to-use widgets built on :class:`~pygame_gui_lib.widget.Widget`."""

from __future__ import annotations

from .button import Button
from .checkbox import Checkbox
from .fps_counter import FpsCounter
from .label import Label
from .panel import Panel
from .slider import Slider

__all__ = [
    "Button",
    "Checkbox",
    "FpsCounter",
    "Label",
    "Panel",
    "Slider",
]
