"""A small built-in showcase, opened by the ``pygame-gui-lib`` command or :func:`main`.

This doubles as a smoke test that the whole stack works, and as a quick visual reference.
Standalone, more focused examples live in the ``demo/`` folder of the repository.
"""

from __future__ import annotations

from . import (
    App,
    Button,
    Checkbox,
    Column,
    Dropdown,
    FpsCounter,
    Label,
    Panel,
    RadioGroup,
    Row,
    Slider,
    TextInput,
)


def run_gallery() -> None:
    """Open a window showing one of each built-in widget wired together."""
    app = App((720, 560), title="pygame-gui-lib gallery")

    app.add(Label("pygame-gui-lib", (24, 18), font_size=32, bold=True))
    status = app.add(Label("Interact with the widgets below.", (24, 58)))
    app.add(FpsCounter((650, 24)))

    panel = app.add(Panel((24, 92, 672, 440), border_width=1))

    # Left column: button, checkbox, text field.
    left = panel.add(Column((44, 116), spacing=16))

    clicks = 0
    click_label = Label("Clicks: 0")

    def on_click() -> None:
        nonlocal clicks
        clicks += 1
        click_label.text = f"Clicks: {clicks}"

    left.add(Button("Click me", (0, 0, 150, 42), on_click=on_click))
    left.add(click_label)
    left.add(
        Checkbox(
            "Feature enabled",
            checked=True,
            on_toggle=lambda on: setattr(status, "text", f"Feature {'on' if on else 'off'}"),
        )
    )
    left.add(Label("Your name:"))
    left.add(
        TextInput(
            (0, 0, 260, 40),
            placeholder="type here…",
            on_submit=lambda text: setattr(status, "text", f"Hello, {text or 'stranger'}!"),
        )
    )

    # Right column: radios, slider, dropdown.
    right = panel.add(Column((380, 116), spacing=16))

    right.add(Label("Quality:"))
    right.add(
        RadioGroup(
            ["Low", "Medium", "High"],
            selected="Medium",
            on_change=lambda choice: setattr(status, "text", f"Quality: {choice}"),
        )
    )

    volume_row = Row((0, 0), spacing=12, align="center")
    volume_value = Label("50")
    volume_row.add(Label("Volume:"))
    volume_row.add(
        Slider(
            0,
            100,
            50,
            (0, 0, 160, 28),
            step=1,
            on_change=lambda v: setattr(volume_value, "text", f"{v:.0f}"),
        )
    )
    volume_row.add(volume_value)
    right.add(volume_row)

    right.add(Label("Theme:"))
    right.add(
        Dropdown(
            ["Midnight", "Ocean", "Forest", "Sunset"],
            (0, 0, 220, 40),
            on_change=lambda choice: setattr(status, "text", f"Theme: {choice}"),
        )
    )

    app.run()


if __name__ == "__main__":
    run_gallery()
