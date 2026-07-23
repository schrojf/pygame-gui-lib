# Theming

Widgets don't hard-code their colours, fonts, or spacing — they read them from a
[`Theme`](widgets.md). Change the theme and the whole interface restyles at once. You can
also override individual widgets where you want something specific.

## How a widget finds its theme

Each widget resolves its theme lazily through `widget.theme`, which walks up the tree:

```
widget.theme  ->  its App's theme  ->  DEFAULT_THEME
```

So a widget created before it's added to an app still works (it sees `DEFAULT_THEME`), and
once added it picks up the app's theme automatically.

## Restyling a whole app

Construct a `Theme` with the fields you want to change and pass it to the app:

```python
from pygame_gui_lib import App, Button, Theme

light = Theme(
    background=(245, 246, 250),
    surface=(255, 255, 255),
    border=(210, 214, 224),
    primary=(38, 132, 255),
    primary_hover=(64, 152, 255),
    primary_active=(20, 110, 230),
    text=(28, 32, 40),
    text_muted=(120, 128, 140),
    on_primary=(255, 255, 255),
)

app = App((480, 320), theme=light)
app.add(Button("Themed", (24, 24, 140, 44)))
app.run()
```

Every widget added to `app` now uses these colours. `Theme` is a plain dataclass, so you
can also copy and tweak an existing one:

```python
import dataclasses
from pygame_gui_lib import DEFAULT_THEME

hot = dataclasses.replace(DEFAULT_THEME, primary=(220, 60, 80), accent=(255, 180, 40))
```

## Theme fields

| Field | Used for |
| --- | --- |
| `background` | Window fill each frame. |
| `surface` | Panels and slider tracks. |
| `border` | Panel/checkbox borders. |
| `primary`, `primary_hover`, `primary_active` | Button and slider fills, per state. |
| `accent` | Highlights (e.g. a slider knob while dragging). |
| `text`, `text_muted` | Normal and secondary text. |
| `on_primary` | Text/knobs drawn on top of `primary` surfaces. |
| `font_name` | System font name, or `None` for the bundled default. |
| `font_size` | Default text size. |
| `radius` | Default corner radius. |
| `padding` | Suggested spacing (used by your own layout code). |

## Overriding a single widget

Most widgets accept per-instance overrides that win over the theme:

```python
Label("Danger", (20, 20), color=(220, 60, 80), font_size=28)
Panel((0, 0, 100, 60), color=(30, 30, 30), border_color=(200, 200, 200), border_width=2)
Button("Go", (0, 0, 120, 44), font_size=18)
```

Leave an override as `None` (the default) to inherit from the theme.

## Fonts

Text widgets use [`get_font`](widgets.md#get_font) under the hood, which caches by
`(name, size, bold, italic)`. To use a system font everywhere, set `font_name` on the
theme:

```python
Theme(font_name="Arial", font_size=22)
```

If that font isn't installed, Pygame falls back to a default, so it's safe to specify.
