# Getting started

This guide builds a small but complete window: a title, a counter, and buttons that change
it. By the end you'll understand the three things every pygame-gui-lib program uses — the
**app**, **widgets**, and **signals**.

![The finished counter](images/counter.png)

## 1. An empty window

Every program starts with an [`App`](widgets.md#app). It owns the window and the main loop.

```python
from pygame_gui_lib import App

app = App((480, 320), title="Counter")
app.run()
```

`App.run()` opens the window and blocks, drawing 60 frames per second, until you close the
window or press Escape. That's it — you now have a running Pygame application.

## 2. Adding widgets

Widgets are added to the app with `app.add(...)`, which returns the widget so you can keep
a reference to it. Positions are in screen pixels.

```python
from pygame_gui_lib import App, Label

app = App((480, 320), title="Counter")
app.add(Label("Counter", (24, 20), font_size=32, bold=True))
count_label = app.add(Label("0", (24, 80), font_size=48))
app.run()
```

Notice the two ways widgets are placed:

- Auto-sizing widgets (`Label`, `Checkbox`, `FpsCounter`) take a **position** `(x, y)` and
  size themselves to their content.
- Fixed-box widgets (`Button`, `Panel`, `Slider`) take a **rect** `(x, y, width, height)`.

## 3. Buttons and signals

A [`Button`](widgets.md#button) doesn't call your code directly — it *emits* a
[`Signal`](widgets.md#signal) called `clicked`. You *connect* a handler to react. This is
what keeps widgets reusable: the button never needs to know what your app does.

```python
from pygame_gui_lib import App, Button, Label

app = App((480, 320), title="Counter")
app.add(Label("Counter", (24, 20), font_size=32, bold=True))
count_label = app.add(Label("0", (24, 80), font_size=48))

count = 0

def change(by: int) -> None:
    global count
    count += by
    count_label.text = str(count)   # setting .text re-renders the label

app.add(Button("-", (24, 160, 60, 50))).clicked.connect(lambda: change(-1))
app.add(Button("+", (96, 160, 60, 50))).clicked.connect(lambda: change(+1))

app.run()
```

Run it, click the buttons, and the number changes. A few things worth noting:

- `count_label.text = str(count)` updates the label; assigning `.text` (or `.color`)
  re-renders it automatically on the next frame.
- `on_click=` is a shortcut: `Button("+", rect, on_click=handler)` is the same as
  connecting to `clicked` afterwards.
- Multiple handlers can connect to the same signal; they all run.

## 4. Grouping with a panel

A [`Panel`](widgets.md#panel) is a rectangle you can add widgets *into*. Children are drawn
on top of the panel and move with it conceptually (coordinates are still absolute).

```python
from pygame_gui_lib import App, Button, Label, Panel

app = App((480, 320), title="Counter")
panel = app.add(Panel((24, 24, 432, 272), border_width=1))

panel.add(Label("Counter", (20, 16), font_size=28, bold=True))
# ... add the label and buttons to `panel` instead of `app`
app.run()
```

Because `App` and `Panel` are both containers, the same `add` call works on either.

## 5. Letting a layout place things

Typing coordinates for every widget gets tedious. [`Column`](widgets.md#row-and-column) and
`Row` position their children for you — you only choose each child's size.

```python
from pygame_gui_lib import App, Button, Column, Label, Row, Slider

app = App((480, 320), title="Layout")
column = app.add(Column((24, 24), spacing=12))

column.add(Label("Volume", font_size=24))

row = Row((0, 0), spacing=8, align="center")   # a Row nested in the Column
value = Label("50")
row.add(Slider(0, 100, 50, (0, 0, 160, 28), step=1,
               on_change=lambda v: setattr(value, "text", f"{v:.0f}")))
row.add(value)
column.add(row)

column.add(Button("Done", (0, 0, 120, 44)))
app.run()
```

Layouts re-run every frame, so they cope with labels that change size, and they resize
themselves to their contents, so they nest freely.

![Row and Column placing everything](images/layout.png)

`demo/layout.py`, shown above, is a fuller version of this.

## 6. Text, choices, and focus

Three more widgets cover most forms:

```python
from pygame_gui_lib import Dropdown, RadioGroup, TextInput

name = column.add(TextInput((0, 0, 260, 40), placeholder="Your name"))
name.submitted.connect(lambda text: print("hello", text))          # Enter

quality = column.add(RadioGroup(["Low", "Medium", "High"], selected="Medium"))
quality.changed.connect(print)

theme = column.add(Dropdown(["Midnight", "Ocean", "Forest"], (0, 0, 220, 40)))
theme.changed.connect(print)
```

`TextInput` and `Dropdown` take **keyboard focus** when clicked; clicking anywhere else
releases it (which is also what closes an open dropdown). You never manage this yourself —
the app does, and `app.focused` tells you who has it.

![A form using all three](images/form.png)

That is `demo/form.py`, which wires all three together with a Submit button.

## 7. Where to go next

- The [widget reference](widgets.md) lists every widget and option.
- [Theming](theming.md) shows how to change colours and fonts.
- [Writing custom widgets](custom-widgets.md) covers building your own.
- The [demo/](../demo/) folder has complete, runnable versions of these ideas.
