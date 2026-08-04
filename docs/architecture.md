# Architecture

The library is intentionally small. This page describes the whole mental model so you can
predict how anything behaves.

## The pieces

| Piece | Responsibility |
| --- | --- |
| `App` | Owns the window, clock, theme, focus, and the root container; runs the main loop. |
| `Widget` | A rectangle that can draw, update, and handle input. |
| `Container` | A widget that owns children and forwards the lifecycle to them. |
| `Signal` | A typed list of callbacks widgets emit to; how widgets talk to your code. |
| `Theme` | The colours, fonts, and spacing widgets use by default. |

`App.root` is a `Container`; `Panel`, `Dock`, `Row`, `Column`, and `RadioGroup` are
containers too, and every built-in widget is a `Widget`. That's the entire type hierarchy.

## The main loop

`App.run()` does the same thing every frame:

```
dt = clock.tick(fps)                 # cap the frame rate, measure elapsed time
for event in pygame.event.get():     # 1. INPUT
    app._dirty = True                #    any event can change what's on screen
    app._dispatch(event)             #    QUIT/Escape, focus updates, root.handle_event
root.update(dt)                      # 2. UPDATE  (recurses into children)
if app._dirty:                       # 3. DRAW — only when something changed
    app._dirty = False
    screen.fill(theme.background)
    root.draw(screen)                #    (recurses into children)
    app.draw_overlays(screen)        #    pop-ups, on top of everything
    pygame.display.flip()
```

Three phases — **input, update, draw** — in that order. Input and update run every frame;
draw runs only on frames where something changed (see [Redrawing](#redrawing)). Widgets
never draw during event handling; they change state, and the draw phase reflects it.

## Coordinates

All rects are in **absolute screen pixels**. There is no per-container coordinate
translation. This keeps hit-testing trivial (a point is inside a widget iff
`widget.rect.collidepoint(point)`), at the cost of positioning children with absolute
coordinates. It's a deliberate trade for simplicity: the layout containers compute those
absolute positions for you (see [Layout](#layout)) without changing the model, so nothing
has to reason about nested coordinate spaces.

## Event flow and consumption

`Container.handle_event` offers an event to its children in **reverse insertion order** —
the last-added child is drawn on top, so it gets first refusal on the event. A hook that
returns `True` **consumes** the event and dispatching stops; `False` lets it fall through
to the widget behind. Children marked `overlay` are the exception: the app has already
offered them the event before this pass, so containers skip them (see [Overlays](#overlays)).

```
root
├── panel (added first,  drawn under)
└── button (added last,  drawn on top)   ← sees events first
```

At the widget level, `handle_event` decodes raw Pygame events into semantic hooks:

- `MOUSEBUTTONDOWN` and `MOUSEMOTION` are only offered when the pointer is inside the
  widget's rect.
- `MOUSEBUTTONUP` and key events are always offered, so a widget can finish an interaction
  (like a drag) that started inside it even after the pointer leaves.
- Hover is tracked automatically: `on_mouse_enter` / `on_mouse_leave` fire as the pointer
  crosses the rect, and `widget.hovered` stays current.

## Focus

Exactly one widget at a time may hold keyboard focus, tracked by `App.focused`. A widget
opts in with `focusable = True` and claims focus by calling `self.focus()`; `on_focus` and
`on_blur` fire on the way in and out.

The rule that makes this work is in the app's dispatch: **a mouse-press outside the focused
widget's rect drops focus before the event is delivered.** The widget that was clicked can
then claim focus for itself. That single rule gives correct behaviour for several text
fields on screen, and lets a `Dropdown` close itself simply by implementing `on_blur`.

Key events are still offered to every widget in the usual order; focusable widgets check
`self.focused` and ignore keys when they don't hold it.

## Drawing

Widgets draw directly onto the surface they're given (usually the screen). There are no
per-widget surfaces and no dirty *rectangles*: when the app decides to draw, it clears the
whole window and every visible widget repaints. That keeps `draw` trivially correct —
overlapping widgets, transparency, and z-order all just work, because the painter's
algorithm runs from scratch every time.

What the app *does* track is whether a frame needs drawing at all — see
[Redrawing](#redrawing) below.

### Overlays

Tree order decides what covers what, which is wrong for pop-ups: an open dropdown must
paint over widgets added after it. So a widget can set `overlay = True`, and then, for
**drawing**:

- its container **skips** it during the normal draw pass, and
- `App.draw_overlays` draws it after everything else, walking the tree via
  `Container.walk()`.

**Input is the exact mirror**, and it has to be. A widget drawn above another must also
take the click from it, or the pop-up is painted over a button that still reacts:

- `App._dispatch_overlays` offers the event to overlay widgets **first**, top-most first,
  and
- containers **skip** overlay children in their own pass, just as they do when drawing.

Containers cannot arrange this by themselves, because they dispatch in insertion order and
the pop-up may well have been added *before* whatever it now covers.

`Dropdown` sets this only while its list is open. It also grows its `rect` while open so
clicks land on the list, and reports the unchanged closed size via `layout_size` so layout
containers don't reflow their other children.

## Redrawing

Presenting a frame is the single most expensive thing the loop does — around 1.9 ms for a
1280×800 window, more than the entire widget draw pass at typical widget counts. So the
app skips the draw phase entirely on frames where nothing changed. An idle window drops
from roughly 20% of a CPU core to 3%.

The rule has two halves:

**Every input event marks the frame dirty**, decided centrally in `App._pump_events`. A
hover, a keystroke, a resize, the window being uncovered — all of them can change what
belongs on screen. Because this is decided for all events at once, no widget has to
remember to report input-driven state changes, which is precisely the bookkeeping that
rots in hand-maintained dirty tracking. Anything you do in an `on_*` hook, or in a handler
connected to a widget's signal, is already covered.

**Everything else calls `request_redraw()`.** Every `Widget` has it, and it forwards to the
app:

```python
class Pulse(Widget):
    def update(self, dt: float) -> None:
        self.phase += dt
        self.request_redraw()   # animating on our own clock, not in response to input
```

Call it when appearance changes outside of event handling: from `update(dt)`, a timer, or
a worker thread draining into the UI. Built-in widgets already do this for you — setting
`Label.text`, `Slider.value`, `ProgressBar.value`, `Checkbox.checked`, `Dropdown.value`, or
`TextInput.text` schedules a repaint, as does adding or removing a child, moving focus, and
`TextInput`'s blinking caret.

Layout counts too: a `LayoutContainer` that actually moves a child during `relayout` asks
for a frame. This matters on the very first one, because widgets that size themselves to
their content (`Label`, `Checkbox`) only learn their width once they have been drawn — so
the layout pass *after* the first draw is the one that puts them in their final places.
Layout is idempotent, so it goes quiet as soon as positions settle.

The failure mode if you forget is specific and easy to recognise: the widget's state
advances correctly but the window doesn't update until you move the mouse. If you'd rather
not think about it at all, `App(always_redraw=True)` restores unconditional drawing.

### Why not dirty rectangles?

The obvious next step — repaint only the widget that changed and call
`pygame.display.update([rect])` — turns out not to pay. `display.update()` costs about
0.87 ms regardless of how small the rectangle is, so partial presentation saves at most
half the cost of a full one, while *not presenting at all* is free. Meanwhile it would
require every widget to know its old position, to erase its own background, and to
cooperate on overlap and z-order. That's a large correctness burden for a fraction of the
win that the dirty flag already delivers. The original project this library grew from did
exactly that, and its own source comments record the resulting problems.

Per-widget surfaces don't pay either, for a related reason: drawing to an intermediate
surface and blitting it costs *more* than drawing straight to the screen (about 24 µs vs
17 µs for a typical widget), so it only wins when a widget redraws far less often than it
is composited. That's a per-widget property, not an architectural one — which is why
caching lives inside the widgets that benefit rather than in the framework.

### Text caching

Rasterising a string costs roughly 4 µs, which was about half the cost of drawing a small
widget — the rest being rounded-rect fills. `render_text()` memoises the resulting
surfaces, keyed by text, font, and colour, so a button whose label never changes rasterises
it exactly once. That roughly halves the draw cost of text-bearing widgets (`Button`
10.8 → 5.2 µs, `Checkbox` 13.4 → 6.5 µs), which matters on the frames that *do* redraw —
dragging a slider, say.

The cache is dropped wholesale once it reaches `TEXT_CACHE_LIMIT` entries, so text that
changes every frame can't grow it without bound. Surfaces it returns are **shared**: blit
them, never draw onto them.

## Layout

Layout containers compute absolute rects; they do not introduce a second coordinate space.
`Dock` carves regions off its edges, `Column`/`Row` stack along one axis and can share
leftover space by weight, and `fill_parent` lets a container adopt its parent's rect.

Layout re-runs every frame, which is what makes self-sizing children (a `Label` whose text
changed) and window resizes work without bookkeeping: a `Dock(fill_parent=True)` on
`app.root` picks up the new window rect on the next frame and cascades down. Because layout
runs repeatedly it must be **idempotent** — that is why a weighted child's size is its share
of the leftover rather than its own size plus a share, which would compound every frame.

Containers ask children for `layout_size` rather than `rect.size`, so a widget that grows
temporarily (an open dropdown) does not shove its neighbours around.

![An app shell built with Dock](images/dock_layout.png)

`demo/dock_layout.py` above composes a whole app shell this way; `demo/resizable.py` shows
the same layout reflowing on a window resize with no resize-handling code at all.

## Signals vs. overriding

There are two ways to react to a widget:

- **Connect a signal** (`button.clicked.connect(...)`) — for using an existing widget.
  This is the common case and keeps your logic out of the widget.
- **Subclass and override a hook** — for building a *new kind* of widget. See
  [custom-widgets.md](custom-widgets.md).

## Lineage

This library is a from-scratch rewrite of a university project's Pygame GUI engine (an
image-annotation tool). The old engine already had the good bones — an `App` with a module
list, a `BaseModule` with lifecycle and event callbacks, and shared state — and its TODOs
asked for exactly what's here now: event consumption, composition, and a cleaner widget
API. The rewrite keeps the spirit (small, module/widget-based) while adding types, tests,
theming, signals, and documentation.

It also learned from what the old engine got wrong. That engine gave every module its own
surface and tracked dirty rectangles per module, and its own source comments record the
consequences: modules had to erase their own backgrounds (an FPS readout that skipped it
smudged its text), overlapping modules corrupted each other because only the dirty one
repainted, and a module that moved left trails behind it. The escape hatch — a flag asking
for a full-screen redraw — existed precisely because the fine-grained path kept being
wrong. [Redrawing](#redrawing) keeps the useful half of that idea (don't repaint when
nothing changed) and drops the half that caused the bugs (don't try to repaint only
*part* of the screen).
