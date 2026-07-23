# Architecture

The library is intentionally small. This page describes the whole mental model so you can
predict how anything behaves.

## The pieces

| Piece | Responsibility |
| --- | --- |
| `App` | Owns the window, clock, theme, and the root container; runs the main loop. |
| `Widget` | A rectangle that can draw, update, and handle input. |
| `Container` | A widget that owns children and forwards the lifecycle to them. |
| `Signal` | A typed list of callbacks widgets emit to; how widgets talk to your code. |
| `Theme` | The colours, fonts, and spacing widgets use by default. |

`App.root` is a `Container`, `Panel` is a `Container`, and every built-in widget is a
`Widget`. That's the entire type hierarchy.

## The main loop

`App.run()` does the same thing every frame:

```
dt = clock.tick(fps)                 # cap the frame rate, measure elapsed time
for event in pygame.event.get():     # 1. INPUT
    app._dispatch(event)             #    QUIT/Escape, then root.handle_event(event)
root.update(dt)                      # 2. UPDATE  (recurses into children)
screen.fill(theme.background)        # 3. DRAW
root.draw(screen)                    #    (recurses into children)
pygame.display.flip()
```

Three phases — **input, update, draw** — in that order, every frame. Widgets never draw
during event handling; they change state, and the draw phase reflects it.

## Coordinates

All rects are in **absolute screen pixels**. There is no per-container coordinate
translation. This keeps hit-testing trivial (a point is inside a widget iff
`widget.rect.collidepoint(point)`), at the cost of positioning children with absolute
coordinates. It's a deliberate trade for simplicity; layout helpers can compute absolute
positions on top of this without changing the model.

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

## Drawing

Widgets draw directly onto the surface they're given (usually the screen). The whole frame
is redrawn every tick — there's no dirty-rectangle bookkeeping. This is the simplest model
that's always correct; for the widget counts typical of tool and game UIs it's plenty fast.
(The original project this grew from used dirty-rect updates; that optimisation could be
reintroduced behind the same `draw` interface if a use case ever needs it.)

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
