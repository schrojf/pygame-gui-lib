# Writing custom widgets

The built-in widgets are ordinary subclasses of `Widget` — yours can be too. This page
shows the pattern.

## The lifecycle you plug into

A widget sees this sequence:

1. **`on_mount()`** — once, when the owning app starts (or when the widget is added to an
   already-running app). The app and display exist by now, so it's the place for setup that
   needs them.
2. **Each frame**, in order:
   - `handle_event(event)` for every input event (which calls your `on_*` hooks),
   - `update(dt)` — advance animation/state; `dt` is seconds since the last frame,
   - `draw(surface)` — render onto the target surface.
3. **`on_unmount()`** — when removed or when the app stops.

You override only what you need; every hook has a no-op default.

## A minimal custom widget

Here's a coloured box that changes colour while hovered and toggles between two colours
when clicked. It shows the three things most widgets do: **draw**, **respond to input**,
and **emit a signal**.

```python
import pygame
from pygame_gui_lib import App, Widget, Signal
from pygame.typing import ColorLike


class Swatch(Widget):
    def __init__(self, rect, color_a: ColorLike, color_b: ColorLike):
        super().__init__(rect)
        self.color_a = color_a
        self.color_b = color_b
        self.on = False
        self.toggled: Signal[[bool]] = Signal()

    def on_mouse_down(self, pos: tuple[int, int], button: int) -> bool:
        if button == 1:
            self.on = not self.on
            self.toggled.emit(self.on)
            return True          # consume the click
        return False

    def draw(self, surface: pygame.Surface) -> None:
        color = self.color_b if self.on else self.color_a
        rect = self.rect if self.hovered else self.rect.inflate(-6, -6)
        pygame.draw.rect(surface, color, rect, border_radius=8)


app = App((360, 240))
swatch = app.add(Swatch((40, 40, 120, 120), (90, 120, 200), (230, 170, 60)))
swatch.toggled.connect(lambda on: print("swatch:", on))
app.run()
```

![Custom swatch widgets](images/custom_widget.png)

Run `demo/custom_widget.py` for a fuller version of this.

## Guidelines that make widgets behave

- **Draw within `self.rect`.** Hit-testing (hover, mouse-down) uses `self.rect`, so keep
  what you draw and what you claim as your rect consistent. If your content size depends on
  the theme or text, update `self.rect.size` in `draw` (as `Label` and `Checkbox` do).
- **Consume events you handle.** Return `True` from an `on_*` hook when you've acted on the
  event, so widgets behind you don't also react. Return `False` to let it fall through.
- **`on_mouse_down` fires only inside** your rect; **`on_mouse_up` fires everywhere.** That
  lets you start an interaction inside the widget (like a drag) and still get the release
  even if the pointer has moved off — see how `Slider` tracks dragging.
- **Read colours and fonts from `self.theme`** instead of hard-coding them, so your widget
  respects the app's theme. Use [`render_text`](widgets.md#render_text) to draw text — it
  caches the rasterised surface for you.
- **Call `request_redraw()` when you change appearance outside of event handling.** The app
  skips drawing on frames where nothing changed, and it already treats every input event as
  a change — so `on_*` hooks and signal handlers need nothing. Animating in `update(dt)`,
  or updating from a timer or worker thread, does. See below.
- **Keep `draw` cheap.** Cache expensive results (a scaled image, say) and invalidate the
  cache when inputs change, the way `Label` does.

## Animating

`update(dt)` runs every frame with the seconds elapsed since the last one. Because the app
only draws frames that something asked for, a widget that moves under its own steam has to
say so:

```python
class Spinner(Widget):
    def __init__(self, rect):
        super().__init__(rect)
        self.angle = 0.0
        self.spinning = True

    def update(self, dt: float) -> None:
        if not self.spinning:
            return            # idle: don't ask for redraws, don't burn CPU
        self.angle = (self.angle + 180 * dt) % 360
        self.request_redraw()
```

If you forget, the symptom is distinctive: the state advances correctly but the window
doesn't visibly change until you move the mouse over it. `demo/animation.py` shows the
pattern, including going quiet while paused. As a blunt fallback, `App(always_redraw=True)`
draws every frame unconditionally.

![Balls animated with update(dt)](images/animation.png)

## Accepting keyboard focus

If your widget needs keys, set `focusable = True` and claim focus when clicked:

```python
class Field(Widget):
    def __init__(self, rect):
        super().__init__(rect)
        self.focusable = True

    def on_mouse_down(self, pos, button):
        self.focus()          # the app blurs whoever had focus before
        return True

    def on_key_down(self, key, mods, text):
        if not self.focused:  # keys are offered to everyone; ignore unless focused
            return False
        ...
        return True

    def on_focus(self): ...   # optional
    def on_blur(self): ...    # optional
```

A click outside your widget drops focus automatically, so `on_blur` is a good place to
close or commit something.

## Pop-ups that must draw on top

Tree order normally decides what covers what. If your widget opens something that must
paint above everything else, set `overlay = True` while it's open: containers skip overlay
children, and the app draws them last *and* offers them input first, so the pop-up takes
clicks from whatever it covers. Grow `rect` too so clicks land on the pop-up, and
override `layout_size` to keep reporting the collapsed size so layout containers don't
reflow around it. `Dropdown` is the worked example.

## Containers and composite widgets

To build a widget out of other widgets, subclass `Container` (or `Panel`) and `add` your
children in `__init__` or `on_mount`. The container already forwards events, updates, and
drawing to children and handles top-most-first event order for you — you just position the
pieces.

```python
from pygame_gui_lib import Panel, Label, Button

class Dialog(Panel):
    def __init__(self, rect, message: str):
        super().__init__(rect, border_width=1)
        self.add(Label(message, (16, 16)))
        self.ok = self.add(Button("OK", (16, 60, 100, 40)))
```

## Displaying data from elsewhere

To show pixels produced outside the library — a decoded video frame, a camera, a plot, a
model's annotated output — the only thing you need is a `pygame.Surface`, and the cheapest
route to one from raw bytes is `pygame.image.frombuffer(buffer, (width, height), format)`.
It accepts `"BGR"` directly, which is what OpenCV already hands you, so no colour
conversion is required.

Two things to get right:

- **Call `.convert()` on the result.** `frombuffer` builds a surface that *aliases* the
  buffer you passed, so it changes underneath you if that memory is reused, and it isn't in
  the display's pixel format. `convert()` fixes both.
- **Scale before converting, with whatever produced the data.** `cv2.resize` is roughly ten
  times faster than `pygame.transform.smoothscale` for the same result.

Keep the producer behind a small interface — one `read()` returning a frame or `None` — and
the widget stops caring whether frames come from a file, an RTSP camera, an ffmpeg pipe, or
a model. `demo/opencv_video.py` is the worked example, including pacing decode to the
source's own frame rate so a 30 fps video in a 60 fps window only repaints 30 times a
second.

![OpenCV frames displayed in the GUI](images/opencv_video.png)

See [architecture.md](architecture.md) for the bigger picture of how these fit together.
