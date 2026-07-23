"""Row and Column: letting the layout containers place everything.

Nothing in this demo hard-codes an x/y for a child widget — the stacks do it. Try resizing
the numbers (spacing, padding, align) to see how it reflows.

Run with:  uv run python demo/layout.py
"""

from pygame_gui_lib import App, Button, Checkbox, Column, Label, Panel, Row, Slider, spacer


def main() -> None:
    app = App((620, 460), title="Layout")

    app.add(Label("Row and Column", (24, 20), font_size=30, bold=True))
    panel = app.add(Panel((24, 72, 572, 360), border_width=1))

    outer = panel.add(Column((48, 100), spacing=18))

    # A row of buttons, vertically centred against each other.
    status = Label("Pick something.")
    row = Row((0, 0), spacing=10, align="center")
    for name in ("One", "Two", "Three"):
        row.add(
            Button(name, (0, 0, 110, 42), on_click=lambda n=name: setattr(status, "text", f"Clicked {n}"))
        )
    outer.add(row)
    outer.add(status)

    outer.add(spacer(height=10))

    # A slider with a live readout, laid out as a row.
    value = Label("50")
    slider_row = Row((0, 0), spacing=12, align="center")
    slider_row.add(Label("Amount:"))
    slider_row.add(
        Slider(0, 100, 50, (0, 0, 200, 28), step=1, on_change=lambda v: setattr(value, "text", f"{v:.0f}"))
    )
    slider_row.add(value)
    outer.add(slider_row)

    # A right-aligned column nested inside the outer one.
    right = Column((0, 0), spacing=8, align="end")
    right.add(Checkbox("Right-aligned", checked=True))
    right.add(Checkbox("Also right-aligned"))
    outer.add(right)

    app.run()


if __name__ == "__main__":
    main()
