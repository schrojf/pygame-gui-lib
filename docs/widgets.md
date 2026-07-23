# Widget reference

Everything in the public API is importable directly from `pygame_gui_lib`:

```python
from pygame_gui_lib import (
    App, Widget, Container, Signal, Theme, DEFAULT_THEME, get_font,
    Label, Panel, Button, Checkbox, Slider, FpsCounter,
    TextInput, RadioGroup, RadioButton, Dropdown,
    Row, Column, spacer,
)
```

Two placement conventions run through the whole library:

- **Auto-sizing** widgets take a **position** `pos=(x, y)` and size to their content:
  `Label`, `Checkbox`, `FpsCounter`.
- **Fixed-box** widgets take a **rect** `rect=(x, y, width, height)`: `Panel`, `Button`,
  `Slider`.

All coordinates are absolute screen pixels. Colours accept anything Pygame accepts: an
`(r, g, b)` tuple, a `pygame.Color`, or a name like `"tomato"`.

---

## App

```python
App(size=(800, 600), *, title="pygame-gui-lib", theme=None, fps=60,
    background=None, resizable=False, quit_on_escape=True)
```

The window and main loop, and the root of the widget tree.

| Member | Description |
| --- | --- |
| `add(widget)` | Add a top-level widget; returns it. |
| `run()` | Open the window and run until stopped (blocks). |
| `quit()` | Stop the loop after the current frame. |
| `set_focus(widget)` | Move keyboard focus (or clear it with `None`). |
| `focused` | The widget holding keyboard focus, if any. |
| `resized` | `Signal[[int, int]]` emitted with the new size after a window resize. |
| `root` | The root `Container`; `root.rect` is the window rect. |
| `screen` | The display `Surface` (only valid after `run()` starts). |
| `clock` | The `pygame.time.Clock`. |
| `theme` | The active `Theme`. |

`quit_on_escape=True` closes the app on the Escape key; set it to `False` if you handle
Escape yourself. `resizable=True` lets the user resize the window. SDL resizes the display surface itself;
the app adopts that size, updates the root container, calls `on_resize(width, height)` on
every widget, and emits `resized`. Both a user drag (`VIDEORESIZE`) and a programmatic
size change (`WINDOWSIZECHANGED`) are handled, and events that do not actually change the
size are ignored, so a drag does not cause repeated re-layout. Repositioning your top-level widgets is up to you, since only your app knows
how its layout should reflow:

```python
app = App((900, 600), resizable=True)
app.resized.connect(lambda w, h: sidebar.move_to(w - 300, 0))
``` `key_repeat=(delay_ms, interval_ms)` (on by default) makes held keys repeat, which
text editing needs — pass `None` to leave Pygame's default alone.

---

## Widget

```python
Widget(rect=(0, 0, 0, 0), *, visible=True, enabled=True)
```

The base class for everything. You rarely instantiate it directly; you subclass it (see
[custom widgets](custom-widgets.md)) or use the widgets below. Key attributes:

| Attribute | Meaning |
| --- | --- |
| `rect` | Position and size (`pygame.Rect`). |
| `visible` | If `False`, not drawn and gets no events. |
| `enabled` | If `False`, still drawn but gets no input. |
| `hovered` | Whether the pointer is over `rect` (maintained for you). |
| `focusable` / `focused` | Whether the widget accepts, and currently holds, keyboard focus. |
| `overlay` | If `True`, drawn last by the app instead of in tree order (for pop-ups). |
| `layout_size` | Size layout containers reserve; defaults to `rect.size`. |
| `parent` / `app` / `theme` | The owning container, app, and resolved theme. |

Helpers: `move_to(x, y)`, `center_on(rect)`, `focus()`, `blur()`.

Overridable hooks (return `True` from an input hook to consume the event): `on_mount`,
`on_unmount`, `update(dt)`, `draw(surface)`, `on_mouse_enter`, `on_mouse_leave`,
`on_mouse_move(pos, rel)`, `on_mouse_down(pos, button)`, `on_mouse_up(pos, button)`,
`on_mouse_wheel(pos, dx, dy)`, `on_key_down(key, mods, text)`, `on_key_up(key, mods)`,
`on_focus`, `on_blur`, `on_resize(width, height)`.

---

## Container

```python
Container(rect=(0, 0, 0, 0), *, visible=True, enabled=True)
```

A widget that owns children and forwards the frame lifecycle to them. Children are **drawn
in insertion order** (later on top) and **offered events in reverse** (top-most first),
stopping at the first that consumes the event.

| Method | Description |
| --- | --- |
| `add(widget)` | Add a child; returns it. |
| `add_all(*widgets)` | Add several children. |
| `remove(widget)` | Remove (and unmount) a child. |
| `clear()` | Remove all children. |
| `children` | The list of children. |
| `walk()` | Yield every descendant, depth-first, in draw order. |
| `fit_to_children()` | Resize this container to the bounding box of its children. |

`App.root` is a `Container`, and `Panel`, `Row`, `Column`, and `RadioGroup` are too.

---

## Label

```python
Label(text, pos=(0, 0), *, color=None, font_size=None, font_name=None,
      bold=False, italic=False)
```

A single line of text that sizes itself to fit. Set `label.text = "..."` or
`label.color = ...` to change it; the surface re-renders automatically. Defaults for
colour, size, and font come from the theme.

---

## Panel

```python
Panel(rect, *, color=None, border_color=None, border_width=0, radius=None,
      visible=True, enabled=True)
```

A filled, optionally bordered rounded rectangle that is **also a container**. Draw order is
fill → border → children. Colours default to the theme's `surface`/`border`; `radius`
defaults to the theme's `radius`.

```python
panel = app.add(Panel((20, 20, 300, 200), border_width=1))
panel.add(Label("Inside the panel", (16, 16)))
```

---

## Button

```python
Button(text, rect=(0, 0, 160, 44), *, on_click=None, font_size=None)
```

A clickable button. Emits `clicked` (no arguments) when pressed and released over itself.

| Member | Description |
| --- | --- |
| `clicked` | `Signal[[]]` emitted on a completed click. |
| `on_click=` | Convenience handler connected to `clicked`. |
| `text` | The label (plain attribute). |

```python
button = app.add(Button("Save", (20, 20, 120, 44)))
button.clicked.connect(save_document)
```

The button reflects hover and pressed states using the theme's `primary` colours, and only
fires if the pointer is still over it on release.

---

## Checkbox

```python
Checkbox(label="", pos=(0, 0), *, checked=False, box_size=22,
         on_toggle=None, font_size=None)
```

A square on/off toggle with an optional text label. Clicking the box or label flips
`checked` and emits `toggled(bool)` with the new state.

| Member | Description |
| --- | --- |
| `toggled` | `Signal[[bool]]` emitted with the new state. |
| `checked` | Current state (plain attribute). |

```python
box = app.add(Checkbox("Enable sound", (20, 20), checked=True))
box.toggled.connect(lambda on: print("sound:", on))
```

---

## Slider

```python
Slider(minimum=0.0, maximum=1.0, value=None, rect=(0, 0, 220, 28), *,
       step=None, on_change=None)
```

A draggable horizontal track selecting a value in `[minimum, maximum]`. Emits
`changed(float)` whenever the value changes (by dragging or by setting `slider.value`).

| Member | Description |
| --- | --- |
| `changed` | `Signal[[float]]` emitted with the new value. |
| `value` | Current value; settable (clamped, snapped, and emits). |
| `ratio` | Position along the track as `0.0`–`1.0`. |
| `step=` | Snap to multiples of this above `minimum`. |

```python
volume = app.add(Slider(0, 100, 50, (20, 20, 200, 28), step=1))
volume.changed.connect(lambda v: print(f"volume {v:.0f}"))
```

---

## TextInput

```python
TextInput(rect=(0, 0, 240, 40), *, text="", placeholder="", max_length=None,
          on_change=None, on_submit=None, font_size=None, padding=8)
```

An editable single-line text field. Click to focus and place the caret; click elsewhere to
unfocus. Text longer than the box scrolls horizontally to keep the caret visible.

| Member | Description |
| --- | --- |
| `changed` | `Signal[[str]]` emitted with the full text on every change. |
| `submitted` | `Signal[[str]]` emitted with the full text when Enter is pressed. |
| `text` | Current contents; settable (emits `changed`). |
| `caret` | Caret index within the text. |
| `clear()` | Empty the field. |

Supported keys: printable characters, Backspace, Delete, Left/Right, Home/End, and Enter.
Held-key repeat comes from `App(key_repeat=...)`, which is on by default.

```python
name = app.add(TextInput((20, 20, 260, 40), placeholder="Your name"))
name.submitted.connect(lambda text: print("hello", text))
```

---

## RadioGroup

```python
RadioGroup(options, pos=(0, 0), *, selected=None, spacing=8, dial_size=20,
           on_change=None, font_size=None)
```

A vertical list of string options where exactly one is selected. It is a
[`Column`](#column), so it arranges its dials itself and behaves correctly inside other
layout containers.

| Member | Description |
| --- | --- |
| `changed` | `Signal[[str]]` emitted with the newly selected option. |
| `value` | The selected option; settable (emits `changed`). |
| `options` | The list of options. |

```python
quality = app.add(RadioGroup(["Low", "Medium", "High"], (20, 20), selected="Medium"))
quality.changed.connect(print)
```

`RadioButton` is the individual dial. You rarely create one directly — the group builds
them and enforces exclusivity — but it's exported if you want to wire your own.

---

## Dropdown

```python
Dropdown(options, rect=(0, 0, 220, 40), *, selected=None, on_change=None,
         font_size=None, padding=10)
```

A closed box showing the current choice; clicking opens the list below it. Clicking an
option selects it and closes; clicking anywhere else closes without changing the selection.

| Member | Description |
| --- | --- |
| `changed` | `Signal[[str]]` emitted with the newly selected option. |
| `value` | The selected option; settable (emits `changed`). |
| `is_open` | Whether the list is currently open. |

While open, the dropdown sets `overlay = True` so its list draws above every other widget,
and it grows its `rect` so clicks on the list land on it. Its `layout_size` still reports
the *closed* size, so an open list never shoves its neighbours around.

```python
theme_choice = app.add(Dropdown(["Midnight", "Ocean", "Forest"], (20, 20, 220, 40)))
theme_choice.changed.connect(print)
```

---

## ProgressBar

```python
ProgressBar(rect=(0, 0, 240, 22), *, value=0.0, maximum=1.0, show_text=True,
            color=None, font_size=None)
```

Shows how far along a task is. Set `value` as work proceeds.

| Member | Description |
| --- | --- |
| `value` / `maximum` | Current progress and the value that counts as complete. |
| `fraction` | Progress as a fraction in `0.0`–`1.0` (clamped). |
| `text` | Caption override; `None` shows the percentage. |
| `show_text` | Set `False` for a bare bar. |

```python
bar = app.add(ProgressBar((20, 20, 260, 22), maximum=len(jobs)))
bar.value = done
bar.text = f"{done} / {len(jobs)}"
```

A `maximum` of `0` or less renders as empty rather than dividing by zero.

---

## FpsCounter

```python
FpsCounter(pos=(8, 8), *, color=None, font_size=None)
```

Draws `FPS <n>` from the app's clock. Handy while developing.

```python
app.add(FpsCounter((8, 8)))
```

---

## Row and Column

```python
Column(pos=(0, 0), *, spacing=8, padding=0, align="start")
Row(pos=(0, 0), *, spacing=8, padding=0, align="start")
spacer(width=0, height=0)
```

Containers that position their children for you: `Column` stacks top to bottom, `Row` goes
left to right. You choose each child's *size*; the container assigns `x`/`y`.

| Option | Meaning |
| --- | --- |
| `spacing` | Gap between children along the stacking axis. |
| `padding` | Inner padding on all sides. |
| `align` | Cross-axis alignment: `"start"`, `"center"`, or `"end"`. |

They re-run their layout every frame, so children that resize themselves (a `Label` whose
text changed) stay correctly placed, and they resize themselves to fit their content — so
they nest cleanly.

```python
column = app.add(Column((24, 24), spacing=12))
column.add(Label("Volume"))

row = Row((0, 0), spacing=8, align="center")
row.add(Slider(0, 100, 50, (0, 0, 160, 28)))
row.add(Label("50"))
column.add(row)           # a Row inside a Column

column.add(spacer(height=16))   # an invisible gap
column.add(Button("Save", (0, 0, 120, 44)))
```

Use `spacer()` to insert a fixed gap. Invisible children are skipped by layout.

---

## Signal

```python
Signal[Params]()
```

A tiny observer/callback hub. The type parameter describes `emit`'s arguments:
`Signal[[]]`, `Signal[[bool]]`, `Signal[[float]]`, etc.

| Method | Description |
| --- | --- |
| `connect(handler)` | Register a handler; returns it (usable as a decorator). |
| `disconnect(handler)` | Remove a handler. |
| `emit(*args)` | Call every handler. |
| `clear()` | Remove all handlers. |

```python
@button.clicked.connect
def _on_click() -> None:
    ...
```

---

## get_font

```python
get_font(size=20, name=None, *, bold=False, italic=False) -> pygame.font.Font
```

Returns a cached font, initialising the font subsystem if needed. `name=None` uses
Pygame's bundled default font; otherwise it's resolved as a system font. Don't mutate the
returned font's style — request a differently-styled one instead.
