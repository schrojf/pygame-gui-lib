"""The smallest useful pygame-gui-lib app: a label and a button that quits.

Run with:  uv run python demo/hello_button.py
"""

from pygame_gui_lib import App, Button, Label


def main() -> None:
    app = App((480, 260), title="Hello, pygame-gui-lib")

    app.add(Label("Hello!", (24, 24), font_size=40, bold=True))
    app.add(Label("Click the button or press Escape to quit.", (24, 84)))

    quit_button = app.add(Button("Quit", (24, 150, 120, 48)))
    quit_button.clicked.connect(app.quit)

    app.run()


if __name__ == "__main__":
    main()
