# Widget reference

Everything in the public API is importable directly from `pygame_gui_lib`:

```python
from pygame_gui_lib import (
    App, Widget, Container, Signal, Theme, DEFAULT_THEME, get_font,
    Label, Panel, Button, Checkbox, Slider, FpsCounter,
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
| `root` | The root `Container`; `root.rect` is the window rect. |
| `screen` | The display `Surface` (only valid after `run()` starts). |
| `clock` | The `pygame.time.Clock`. |
| `theme` | The active `Theme`. |

`quit_on_escape=True` closes the app on the Escape key; set it to `False` if you handle
Escape yourself. `resizable=True` lets the user resize the window (the root rect is kept in
sync).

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
| `parent` / `app` / `theme` | The owning container, app, and resolved theme. |

Helpers: `move_to(x, y)` and `center_on(rect)`.

Overridable hooks (return `True` from an input hook to consume the event): `on_mount`,
`on_unmount`, `update(dt)`, `draw(surface)`, `on_mouse_enter`, `on_mouse_leave`,
`on_mouse_move(pos, rel)`, `on_mouse_down(pos, button)`, `on_mouse_up(pos, button)`,
`on_key_down(key, mods, text)`, `on_key_up(key, mods)`.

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

`App.root` is a `Container`, and `Panel` is one too.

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

## FpsCounter

```python
FpsCounter(pos=(8, 8), *, color=None, font_size=None)
```

Draws `FPS <n>` from the app's clock. Handy while developing.

```python
app.add(FpsCounter((8, 8)))
```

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
