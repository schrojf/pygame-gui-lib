"""Restyle the whole interface by passing a custom `Theme`.

Run with:  uv run python demo/theming.py
"""

from pygame_gui_lib import App, Button, Checkbox, Label, Panel, Slider, Theme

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


def main() -> None:
    app = App((480, 340), title="Theming", theme=LIGHT)

    app.add(Label("Light theme", (24, 20), font_size=32, bold=True))
    panel = app.add(Panel((24, 76, 432, 240), border_width=1))

    panel.add(Button("Primary button", (20, 20, 200, 48)))
    panel.add(Checkbox("A themed checkbox", (20, 84), checked=True))
    panel.add(Slider(0, 100, 40, (20, 140, 300, 28), step=1))
    panel.add(Label("Everything reads its colours from the Theme.", (20, 190)))

    app.run()


if __name__ == "__main__":
    main()
