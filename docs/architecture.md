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
    app._dispatch(event)             #    QUIT/Escape, focus updates, root.handle_event
root.update(dt)                      # 2. UPDATE  (recurses into children)
screen.fill(theme.background)        # 3. DRAW
root.draw(screen)                    #    (recurses into children)
app.draw_overlays(screen)            #    pop-ups, on top of everything
pygame.display.flip()
```

Three phases — **input, update, draw** — in that order, every frame. Widgets never draw
during event handling; they change state, and the draw phase reflects it.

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
to the widget behind.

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

Widgets draw directly onto the surface they're given (usually the screen). The whole frame
is redrawn every tick — there's no dirty-rectangle bookkeeping. This is the simplest model
that's always correct; for the widget counts typical of tool and game UIs it's plenty fast.
(The original project this grew from used dirty-rect updates; that optimisation could be
reintroduced behind the same `draw` interface if a use case ever needs it.)

### Overlays

Tree order decides what covers what, which is wrong for pop-ups: an open dropdown must
paint over widgets added after it. So a widget can set `overlay = True`, and then:

- its container **skips** it during the normal draw pass, and
- `App.draw_overlays` draws it after everything else, walking the tree via
  `Container.walk()`.

`Dropdown` sets this only while its list is open. It also grows its `rect` while open so
clicks land on the list, and reports the unchanged closed size via `layout_size` so layout
containers don't reflow their other children.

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
