"""A small built-in showcase, run via ``pygame-gui-lib`` or ``App``-less ``main()``.

This doubles as a smoke test that the whole stack works, and as a quick visual reference.
Standalone, more focused examples live in the ``demo/`` folder of the repository.
"""

from __future__ import annotations

from . import App, Panel
from .widgets import Button, Checkbox, FpsCounter, Label, Slider


def run_gallery() -> None:
    """Open a window showing one of each built-in widget wired together."""
    app = App((520, 420), title="pygame-gui-lib gallery")

    app.add(Label("pygame-gui-lib", (24, 20), font_size=32, bold=True))
    status = app.add(Label("Interact with the widgets below.", (24, 62)))

    panel = app.add(Panel((24, 100, 472, 280), border_width=1))

    clicks = 0
    click_label = Label("Clicks: 0", (20, 24))

    def on_click() -> None:
        nonlocal clicks
        clicks += 1
        click_label.text = f"Clicks: {clicks}"

    panel.add(Button("Click me", (20, 60, 130, 40), on_click=on_click))
    panel.add(click_label)

    panel.add(Label("Enabled:", (220, 24)))
    panel.add(
        Checkbox(
            "feature on",
            (300, 20),
            checked=True,
            on_toggle=lambda on: setattr(status, "text", f"Feature {'on' if on else 'off'}"),
        )
    )

    panel.add(Label("Volume:", (20, 130)))
    volume = panel.add(Label("50", (300, 130)))
    panel.add(
        Slider(
            0,
            100,
            50,
            (100, 128, 180, 28),
            step=1,
            on_change=lambda v: setattr(volume, "text", f"{v:.0f}"),
        )
    )

    panel.add(Label("Drag the slider, toggle the box, click the button.", (20, 200)))

    app.add(FpsCounter((460, 12)))
    app.run()


if __name__ == "__main__":
    run_gallery()
