"""Counter: react to button clicks by updating a label.

Demonstrates signals (`Button.clicked`) and that assigning `Label.text` re-renders it.

Run with:  uv run python demo/counter.py
"""

from pygame_gui_lib import App, Button, Label, Panel


def main() -> None:
    app = App((420, 300), title="Counter")

    panel = app.add(Panel((24, 24, 372, 252), border_width=1))
    panel.add(Label("Counter", (20, 16), font_size=28, bold=True))

    count = 0
    count_label = panel.add(Label("0", (20, 60), font_size=64))

    def change(by: int) -> None:
        nonlocal count
        count += by
        count_label.text = str(count)

    panel.add(Button("− 1", (20, 160, 100, 52))).clicked.connect(lambda: change(-1))
    panel.add(Button("+ 1", (132, 160, 100, 52))).clicked.connect(lambda: change(+1))

    def reset() -> None:
        nonlocal count
        count = 0
        count_label.text = "0"

    panel.add(Button("Reset", (244, 160, 100, 52))).clicked.connect(reset)

    app.run()


if __name__ == "__main__":
    main()
