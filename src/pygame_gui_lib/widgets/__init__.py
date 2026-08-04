"""Ready-to-use widgets built on :class:`~pygame_gui_lib.widget.Widget`."""

from __future__ import annotations

from .button import Button
from .checkbox import Checkbox
from .dropdown import Dropdown
from .fps_counter import FpsCounter
from .image_view import ImageView
from .label import Label
from .panel import Panel
from .progress_bar import ProgressBar
from .radio import RadioButton, RadioGroup
from .slider import Slider
from .text_input import TextInput

__all__ = [
    "Button",
    "Checkbox",
    "Dropdown",
    "FpsCounter",
    "ImageView",
    "Label",
    "Panel",
    "ProgressBar",
    "RadioButton",
    "RadioGroup",
    "Slider",
    "TextInput",
]
