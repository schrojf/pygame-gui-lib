# Theming

Widgets don't hard-code their colours, fonts, or spacing — they read them from a
[`Theme`](widgets.md). Change the theme and the whole interface restyles at once. You can
also override individual widgets where you want something specific.

![Themes and palettes](images/theming.png)

## How a widget finds its theme

Each widget resolves its theme lazily through `widget.theme`, which walks up the tree:

```
widget.theme  ->  its App's theme  ->  DEFAULT_THEME
```

So a widget created before it's added to an app still works (it sees `DEFAULT_THEME`), and
once added it picks up the app's theme automatically.

## The built-in themes

Four ship with the library, and `THEMES` maps their display names to them:

| Theme | For |
| --- | --- |
| `DARK` | The default. A calm dark palette, easy on the eyes for long sessions. |
| `LIGHT` | Bright rooms, and screenshots that will be printed. |
| `GRAPHITE` | Neutral greys with no colour cast, so image content beside it is judged honestly. |
| `HIGH_CONTRAST` | Poor eyesight, glare, or a projector. 21:1 text contrast and larger type. |

```python
from pygame_gui_lib import App, LIGHT

app = App((480, 320), theme=LIGHT)
```

`DEFAULT_THEME` is the same object as `DARK` — one name describes the role, the other the
look.

`GRAPHITE`'s greys come from the university annotation tool this library grew out of, where
a neutral surround mattered because the job was looking at photographs.

## Switching themes while the app runs

`app.theme` can be reassigned at any time; every widget re-reads its colours on the next
frame, and the window background follows along:

```python
from pygame_gui_lib import THEMES, Dropdown

app.add(Dropdown(
    list(THEMES),
    on_change=lambda name: setattr(app, "theme", THEMES[name]),
))
```

The background tracks the theme unless you asked for a specific one via
`App(background=...)`; assign `app.background = None` to hand control back.

`demo/theming.py` is the worked example.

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
can also copy and tweak an existing one — usually easier than writing all ten colours:

```python
import dataclasses
from pygame_gui_lib import DARK

hot = dataclasses.replace(DARK, primary=(220, 60, 80), accent=(255, 180, 40))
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

## Palettes: colours that are data, not styling

A theme answers "what should this interface look like". It does not answer the other colour
question: **you have N things and each needs to look different from the others** —
detection classes, annotation labels, plot series, log levels. Those colours are part of
your data. They should not change when someone switches to light mode.

`pygame_gui_lib.palette` provides sequences chosen by
[ColorBrewer](https://colorbrewer2.org/) to stay distinguishable. There are three kinds,
and picking the wrong kind is the usual mistake:

| Kind | Palettes | Use for |
| --- | --- | --- |
| Qualitative | `CATEGORY_6`, `CATEGORY_12`, `CATEGORY_12_LIGHT` | Unordered categories. No colour reads as "more" than another. |
| Sequential | `SEQUENTIAL_9` | A quantity running low to high — a confidence score, a heatmap. |
| Diverging | `DIVERGING_11` | Values either side of a meaningful middle, like a signed error. |

The common job is one stable colour per class:

```python
from pygame_gui_lib import palette

for box in detections:
    color = palette.for_index(box.class_id)   # same class, same colour, every frame
    pygame.draw.rect(surface, color, box.rect, 2)
```

`for_index` wraps when it runs out, so a class id larger than the palette is fine, and a
negative id (an unmatched `-1`) is safe to pass.

For a normalised value rather than a category, `sample` walks a ramp:

```python
color = palette.sample(box.confidence)             # 0.0-1.0, clamped
color = palette.sample(0.7, palette.DIVERGING_11)  # any palette
```

`palette.ALL` maps every palette to its name, which is enough to build a picker or a swatch
strip — `demo/theming.py` draws one.

### Handing colours to OpenCV

Pygame orders channels RGB; OpenCV orders them BGR. Passing a Pygame colour straight to
`cv2.rectangle` swaps red and blue, which looks plausible enough to go unnoticed:

```python
color = palette.for_index(class_id)
cv2.rectangle(frame, top_left, bottom_right, palette.as_bgr(color), 2)
```

## Fonts

Text widgets use [`get_font`](widgets.md#get_font) under the hood, which caches by
`(name, size, bold, italic)`. To use a system font everywhere, set `font_name` on the
theme:

```python
Theme(font_name="Arial", font_size=22)
```

If that font isn't installed, Pygame falls back to a default, so it's safe to specify.
