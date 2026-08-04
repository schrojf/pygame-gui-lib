# pygame-gui-lib

A small, universal GUI widget library for [Pygame](https://www.pygame.org/)
([pygame-ce](https://pyga.me/)). It gives you a window, a main loop, and a set of
composable, themeable widgets — buttons, labels, panels, checkboxes, sliders — so you can
add a usable interface to any Pygame program without hand-rolling event handling and
layout every time.

![The widget gallery](docs/images/gallery.png)

```python
from pygame_gui_lib import App, Button, Label

app = App((640, 480), title="Hello")
app.add(Label("Welcome!", (24, 24), font_size=32))

quit_button = app.add(Button("Quit", (24, 90, 120, 44)))
quit_button.clicked.connect(app.quit)

app.run()
```

<p align="center">
  <img src="docs/images/hello_button.png" width="420" alt="The example above, running">
</p>

## Why

- **Universal.** Nothing here is tied to a particular kind of app — use it for tools,
  games, prototypes, or teaching.
- **Small and readable.** A handful of clear concepts (`App`, `Widget`, `Container`,
  `Signal`, `Theme`) rather than a large framework.
- **Typed and tested.** Fully type-annotated against pygame-ce's stubs, checked with
  BasedPyright, and covered by a headless test suite.
- **Idle-cheap.** Frames are drawn only when something actually changes, so a window that
  is just sitting there costs a few percent of a CPU core instead of twenty.
- **Themed out of the box.** Four built-in themes you can swap at runtime, plus
  ColorBrewer palettes for when you need *N* colours that tell categories apart.
- **Easy to extend.** Subclass `Widget`, override the hooks you need, done. See
  [docs/custom-widgets.md](docs/custom-widgets.md).

## Install

This project uses [uv](https://docs.astral.sh/uv/). From a checkout:

```shell
uv sync
uv run pygame-gui-lib   # opens the built-in widget gallery
```

To use it inside another uv project, add it as a git dependency, pinned to a release tag:

```shell
uv add "pygame-gui-lib @ git+https://github.com/schrojf/pygame-gui-lib@v0.1.0"
```

Pinning to a tag matters: the version is derived from git tags, so an untagged
reference resolves to a `0.0.0.devN+<sha>` placeholder instead of a real version.
A local checkout works too, for developing the two side by side:

```shell
uv add --editable /path/to/pygame-gui-lib
```

(See [docs/installation.md](docs/installation.md) for installing uv and Python itself.)

## Documentation

- [Getting started](docs/getting-started.md) — build your first window step by step.
- [Widget reference](docs/widgets.md) — every built-in widget and its options.
- [Theming](docs/theming.md) — restyle everything, or individual widgets.
- [Writing custom widgets](docs/custom-widgets.md) — the lifecycle and hooks.
- [Architecture](docs/architecture.md) — the mental model behind the library.

## Examples

Fifteen runnable examples live in [demo/](demo/) — run any with
`uv run python demo/<name>.py`, and see [demo/README.md](demo/README.md) for the full set
with screenshots.

| | |
| --- | --- |
| [![form](docs/images/form.png)](demo/form.py) | [![paint](docs/images/paint.png)](demo/paint.py) |
| **Forms** — text fields, radio buttons, a dropdown, and focus handling. | **Paint** — a custom canvas widget wired to stock controls. |
| [![theming](docs/images/theming.png)](demo/theming.py) | [![opencv_video](docs/images/opencv_video.png)](demo/opencv_video.py) |
| **Theming** — four built-in themes, switchable live, plus category palettes. | **OpenCV video** — frames from anywhere, with filters applied live. |
| [![dock_layout](docs/images/dock_layout.png)](demo/dock_layout.py) | [![scrollable_list](docs/images/scrollable_list.png)](demo/scrollable_list.py) |
| **Dock layout** — an app shell from fractions, weights, and stretch. | **Scrolling** — wheel handling, clipping, and a scrollbar. |

For a full application built on this library, see
[pygame-gui-image-segmentor](../pygame-gui-image-segmentor) — an image annotation tool
whose entire sidebar is stock widgets and whose image canvas is a custom `Widget`.

## Widgets at a glance

| Widget | Purpose | Emits |
| --- | --- | --- |
| `Label` | A line of text that sizes itself | — |
| `Panel` | A filled/bordered rectangle that holds children | — |
| `Button` | A clickable button | `clicked` |
| `Checkbox` | A labelled on/off toggle | `toggled(bool)` |
| `Slider` | A draggable numeric value | `changed(float)` |
| `TextInput` | An editable single-line text field | `changed(str)`, `submitted(str)` |
| `RadioGroup` | Mutually exclusive options | `changed(str)` |
| `Dropdown` | A select box that opens a list | `changed(str)` |
| `ProgressBar` | Progress of a running task | — |
| `ImageView` | A surface scaled to fit, letterboxed | — |
| `FpsCounter` | A frame-rate overlay | — |

Plus a layout system so you never hand-compute coordinates: `Dock` for app regions
(`side="right", size=0.25`), `Column`/`Row` with `weight` for sharing leftover space, and
`fill_parent=True` to track the window so resizing needs no code.

## Development

See [docs/development.md](docs/development.md). In short: `make install`, then
`make lint` and `make test`.

* * *

*This project was built from
[simple-modern-uv](https://github.com/jlevy/simple-modern-uv).*
