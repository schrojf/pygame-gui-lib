# Widget reference

Everything in the public API is importable directly from `pygame_gui_lib`:

```python
from pygame_gui_lib import (
    App, Widget, Container, Signal, get_font, render_text,
    Theme, DEFAULT_THEME, DARK, LIGHT, GRAPHITE, HIGH_CONTRAST, THEMES, palette,
    Label, Panel, Button, Checkbox, Slider, FpsCounter, ImageView,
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

One of everything, from `uv run pygame-gui-lib`:

![The widget gallery](images/gallery.png)

---

## App

```python
App(size=(800, 600), *, title="pygame-gui-lib", theme=None, fps=60,
    background=None, resizable=False, quit_on_escape=True,
    key_repeat=(400, 40), always_redraw=False, tooltip_delay=0.5)
```

The window and main loop, and the root of the widget tree.

| Member | Description |
| --- | --- |
| `add(widget)` | Add a top-level widget; returns it. |
| `run()` | Open the window and run until stopped (blocks). |
| `quit()` | Stop the loop after the current frame. |
| `request_redraw()` | Mark the next frame as needing to be drawn. |
| `set_focus(widget)` | Move keyboard focus (or clear it with `None`). |
| `focused` | The widget holding keyboard focus, if any. |
| `resized` | `Signal[[int, int]]` emitted with the new size after a window resize. |
| `root` | The root `Container`; `root.rect` is the window rect. |
| `screen` | The display `Surface` (only valid after `run()` starts). |
| `clock` | The `pygame.time.Clock`. |
| `theme` | The active `Theme`. Assign a new one to restyle everything on the next frame. |
| `background` | Colour cleared each drawn frame. Follows `theme` unless set; assign `None` to hand it back. |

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

The app draws only on frames where something changed, which keeps an idle window cheap.
Input events count as changes automatically; state you change from `update(dt)`, a timer,
or a worker thread needs `request_redraw()` — see
[Redrawing](architecture.md#redrawing). `always_redraw=True` turns the optimisation off and
draws unconditionally.

### Tooltips

Set `widget.tooltip = "..."` (or pass `tooltip=...` to the widgets that accept it —
`Label`, `Button`, `Checkbox`, `Dropdown`, `Slider`, `TextInput`) and the app shows it in a
floating box once the pointer rests on that widget for `tooltip_delay` seconds (0.5 by
default):

```python
slider = column.add(Slider(0, 100, tooltip="How much of the effect to apply."))
```

The box wraps long text, sits below the widget (flipping above it if that would run off
the window), and is hidden while any mouse button is held — so it never covers a drag
already in progress. There is nothing to opt into beyond setting the attribute; the app
tracks the hover timer and draws the box for you.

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
| `overlay` | If `True`, drawn last by the app *and* offered input first, instead of in tree order (for pop-ups). |
| `tooltip` | Text shown in a floating box after the pointer rests on this widget; see [Tooltips](#tooltips). `None` (default) shows nothing. |
| `layout_size` | Size layout containers reserve; defaults to `rect.size`. |
| `parent` / `app` / `theme` | The owning container, app, and resolved theme. |

Helpers: `move_to(x, y)`, `center_on(rect)`, `focus()`, `blur()`, `request_redraw()`.

`request_redraw()` tells the app this widget's appearance changed, so the next frame gets
drawn. Input events already mark the frame dirty, so `on_*` hooks and signal handlers need
nothing; call it when you change appearance from `update(dt)`, a timer, or a worker thread.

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
stopping at the first that consumes the event. Children marked `overlay` are skipped in
both passes: the app draws them last and offers them input first, so a pop-up both covers
and takes clicks from whatever is beneath it.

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
| `checked` | Current state. Setting it repaints but does not emit `toggled`. |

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

A `maximum` of `0` or less renders as empty rather than dividing by zero. Setting `value`
or `text` schedules a repaint, so driving a bar from a worker thread's messages works
without calling `request_redraw()` yourself — see `demo/progress_batch.py`.

---

## ImageView

```python
ImageView(rect=(0, 0, 320, 240), *, image=None, message="", padding=0,
          background=None, border=True, smooth=True)
```

Draws a `pygame.Surface` scaled to fit, keeping its aspect ratio. The image is centred
and letterboxed, so the widget's rect stays put whatever shape you hand it.

| Member | Description |
| --- | --- |
| `image` | The surface on show, or `None`. Setting it rescales and repaints. |
| `image_rect` | Where the scaled image lands on screen; empty while there is no image. |
| `message` | Placeholder text shown while `image` is `None`. Newlines are honoured. |
| `padding` | Inner margin kept clear around the image. |
| `smooth` | Scale smoothly. Turn off for pixel art or a speed win. |

```python
view = app.add(ImageView((20, 20, 480, 320), message="Nothing loaded yet."))
view.image = pygame.image.load("shoe.png").convert()
```

Scaling happens once per assignment rather than once per frame, so a static image costs
nothing to keep on screen, and a resized window rescales once.

Frames from OpenCV or any other numpy source arrive through `pygame.image.frombuffer`:

```python
scaled = cv2.resize(frame, (w, h))   # far faster than scaling in pygame
view.image = pygame.image.frombuffer(scaled.data, (w, h), "BGR").convert()
```

Use `image_rect` to map a click back to a pixel in the original image, since the widget
rect includes the letterbox bars and the image rect does not.

---

## FpsCounter

```python
FpsCounter(pos=(8, 8), *, color=None, font_size=None)
```

Draws `FPS <n>` from the app's clock. Handy while developing.

```python
app.add(FpsCounter((8, 8)))
```

The reading is the rate of the app's *loop*, which keeps ticking at the configured cap
even on frames the app decides not to draw. The counter asks for a redraw only when the
rounded number actually changes, so leaving one in a window doesn't by itself force a
redraw every frame.

---

## Layout: Dock, Column, Row

```python
Dock(rect=(0, 0, 0, 0), *, fill_parent=False, padding=0)
Column(pos=(0, 0), *, spacing=8, padding=0, align="start", fill_parent=False, stretch=False)
Row(pos=(0, 0), *, spacing=8, padding=0, align="start", fill_parent=False, stretch=False)
spacer(width=0, height=0)
```

Containers that work out coordinates for you. They still produce absolute screen rects —
they just compute them, so you describe intent instead of arithmetic.

### Dock

`Dock` carves regions off the edges of its area; whatever is left goes to the `"fill"`
child. This is how you lay out a window.

```python
root = app.add(Dock(fill_parent=True))
root.add(toolbar, side="top", size=48)
root.add(status, side="bottom", size=28)
root.add(sidebar, side="right", size=0.25)   # a quarter of the width
root.add(canvas, side="fill")                # everything left over
```

| `add(...)` option | Meaning |
| --- | --- |
| `side` | `"top"`, `"bottom"`, `"left"`, `"right"`, or `"fill"`. |
| `size` | Pixels (`320`), a fraction below 1.0 (`0.25`), or `None` to use the child's own size. |

Children are docked in the order added, each taking a strip of what remains, so order
decides whether a top bar spans the full width or stops at a sidebar. Docks nest: give a
`"fill"` region another `Dock`.

### fill_parent

`fill_parent=True` makes a layout adopt its parent's rect every frame. On a container added
to `app.root` that means it tracks the window, so **resizing needs no code at all**:

```python
app = App((900, 600), resizable=True)
root = app.add(Dock(fill_parent=True))   # reflows on resize by itself
```

It applies only when the parent is a plain container (`app.root`, a `Panel`); when a parent
*layout* assigns the rect, that wins. So `Column(fill_parent=True)` inside a `Panel` fills
that panel — the usual way to put content in a docked region.

### Weights

A child added with `weight` takes a share of the space its siblings do not use. Its size
*is* its share, so repeated layout never makes it creep.

```python
column = app.add(Column(fill_parent=True, spacing=8))
column.add(header)                 # natural height
column.add(results, weight=1)      # all remaining height
column.add(footer)                 # natural height
```

With several weights, leftover space splits in proportion (`weight=1` and `weight=3` give
25% / 75%). A weighted empty `Widget()` is a handy way to push what follows to the far end
of a `Row`.

Weights need a container with a definite size — `fill_parent=True`, or one sized by a
parent layout. A container that sizes itself to its content has nothing left to share, and
weights are ignored.

### Alignment and stretch

`align` places children across the cross axis (`"start"`, `"center"`, `"end"`).
`stretch=True` makes them span it instead, which is how you get buttons of equal width in a
sidebar. Like weights, `stretch` needs a definite size.

Invisible children are skipped, and `spacer(width, height)` inserts a fixed gap.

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

Use it for font *metrics* (`font.size(text)`, `font.get_height()`). To draw text, prefer
`render_text` below, which also caches the rasterised result.

---

## render_text

```python
render_text(text, size=20, name=None, *, color=(255, 255, 255),
            bold=False, italic=False) -> pygame.Surface
```

Returns a cached surface with `text` rasterised, antialiased, on a transparent background.
This is what the built-in widgets use instead of `get_font(...).render(...)`: repeated
calls with the same arguments hand back the same surface rather than rasterising again,
which roughly halves the draw cost of a text-bearing widget.

The returned surface is **shared** — blit it, but never draw onto it or change its alpha.
The cache is dropped wholesale once it reaches `TEXT_CACHE_LIMIT` (512) entries, so text
that changes every frame can't grow it without bound.

`clear_text_cache()` empties it; `clear_font_cache()` clears both fonts and rendered text,
which is what you want after `pygame.quit()`.

---

## Themes

```python
DARK  LIGHT  GRAPHITE  HIGH_CONTRAST        # Theme instances
DEFAULT_THEME                               # the same object as DARK
THEMES                                      # {display name: Theme}
```

Four ready-made themes. Pass one as `App(theme=...)`, or assign `app.theme` at any time to
restyle the running app. See [theming.md](theming.md) for the full picture and for writing
your own.

---

## palette

```python
from pygame_gui_lib import palette
```

Colour sequences for when you need *N* colours that tell things apart — detection classes,
annotation labels, plot series. These are data, not styling: they don't follow the theme.

| Member | Description |
| --- | --- |
| `CATEGORY_6`, `CATEGORY_12`, `CATEGORY_12_LIGHT` | Qualitative — unordered categories. |
| `SEQUENTIAL_9` | Low to high, for a normalised quantity. |
| `DIVERGING_11` | Either side of a neutral middle. |
| `ALL` | `{name: palette}` for every one of them. |
| `for_index(i, palette=CATEGORY_12)` | A stable colour per index; wraps, and accepts negatives. |
| `sample(fraction, palette=SEQUENTIAL_9)` | The colour at `0.0`–`1.0` along a ramp; clamps. |
| `as_bgr(color)` | `(b, g, r)` tuple, for OpenCV and other image libraries. |

Entries are `pygame.Color`, so they work anywhere Pygame takes a colour. Palettes are from
[ColorBrewer](https://colorbrewer2.org/).
