"""A registration-style form: text fields, radio buttons, and a dropdown.

Demonstrates keyboard focus (click between the two fields), `TextInput.submitted`,
`RadioGroup.changed`, and `Dropdown.changed`.

Run with:  uv run python demo/form.py
"""

from pygame_gui_lib import App, Button, Column, Dropdown, Label, Panel, RadioGroup, Row, TextInput


def main() -> None:
    app = App((560, 560), title="Form")

    app.add(Label("Create account", (24, 20), font_size=30, bold=True))
    summary = app.add(Label("Fill in the form, then press Submit.", (24, 60)))

    panel = app.add(Panel((24, 96, 512, 432), border_width=1))
    form = panel.add(Column((48, 120), spacing=14))

    form.add(Label("Name"))
    name = form.add(TextInput((0, 0, 320, 40), placeholder="Ada Lovelace"))

    form.add(Label("Email"))
    email = form.add(TextInput((0, 0, 320, 40), placeholder="ada@example.com"))

    form.add(Label("Plan"))
    plan = form.add(RadioGroup(["Free", "Pro", "Team"], selected="Pro"))

    form.add(Label("Region"))
    region = form.add(Dropdown(["Europe", "North America", "Asia"], (0, 0, 240, 40)))

    def submit() -> None:
        who = name.text or "anonymous"
        where = region.value
        summary.text = f"{who} ({email.text or 'no email'}) — {plan.value} in {where}"

    buttons = Row((0, 0), spacing=10)
    buttons.add(Button("Submit", (0, 0, 130, 44), on_click=submit))
    buttons.add(Button("Clear", (0, 0, 110, 44), on_click=lambda: (name.clear(), email.clear())))
    form.add(buttons)

    # Pressing Enter in either field submits too.
    name.submitted.connect(lambda _: submit())
    email.submitted.connect(lambda _: submit())

    app.run()


if __name__ == "__main__":
    main()
