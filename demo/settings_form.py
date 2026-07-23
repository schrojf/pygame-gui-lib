"""A small settings form: a checkbox and sliders grouped in a panel, updating labels live.

Demonstrates `Checkbox.toggled`, `Slider.changed`, and reading widget state.

Run with:  uv run python demo/settings_form.py
"""

from pygame_gui_lib import App, Checkbox, Label, Panel, Slider


def main() -> None:
    app = App((480, 380), title="Settings")

    app.add(Label("Settings", (24, 20), font_size=32, bold=True))
    panel = app.add(Panel((24, 72, 432, 284), border_width=1))

    # Sound on/off.
    panel.add(Checkbox("Enable sound", (20, 20), checked=True)).toggled.connect(
        lambda on: print("sound:", on)
    )

    # Volume slider with a live readout.
    panel.add(Label("Volume", (20, 70)))
    volume_value = panel.add(Label("50", (360, 70)))
    panel.add(
        Slider(0, 100, 50, (110, 68, 230, 28), step=1)
    ).changed.connect(lambda v: setattr(volume_value, "text", f"{v:.0f}"))

    # Brightness slider with a live readout.
    panel.add(Label("Brightness", (20, 120)))
    brightness_value = panel.add(Label("0.80", (360, 120)))
    panel.add(
        Slider(0.0, 1.0, 0.8, (110, 118, 230, 28))
    ).changed.connect(lambda v: setattr(brightness_value, "text", f"{v:.2f}"))

    panel.add(Label("Drag the sliders and toggle the checkbox.", (20, 200)))

    app.run()


if __name__ == "__main__":
    main()
