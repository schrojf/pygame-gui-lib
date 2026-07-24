# Demos

Runnable examples for pygame-gui-lib. Each opens a window; close it or press Escape to
quit. From the project root:

```shell
uv run python demo/<name>.py
```

Or run the built-in gallery (one of every widget):

```shell
uv run pygame-gui-lib
```

[![The widget gallery](../docs/images/gallery.png)](../src/pygame_gui_lib/_gallery.py)

## Start here

| Demo | Shows |
| --- | --- |
| [`hello_button.py`](hello_button.py) | The smallest useful app: a label and a quit button. |
| [`counter.py`](counter.py) | Signals and updating a label from button clicks. |
| [`layout.py`](layout.py) | `Row`/`Column` placing everything — no hard-coded child coordinates. |

| | |
| --- | --- |
| ![hello_button](../docs/images/hello_button.png) | ![counter](../docs/images/counter.png) |
| **`hello_button.py`** | **`counter.py`** |
| ![layout](../docs/images/layout.png) | ![settings_form](../docs/images/settings_form.png) |
| **`layout.py`** | **`settings_form.py`** |

## Widgets and styling

| Demo | Shows |
| --- | --- |
| [`settings_form.py`](settings_form.py) | A panel grouping a checkbox and sliders that update labels live. |
| [`form.py`](form.py) | Text fields, radio buttons, a dropdown, and keyboard focus. |
| [`progress_batch.py`](progress_batch.py) | `ProgressBar` driven by a worker thread, with a working Cancel. |
| [`theming.py`](theming.py) | Built-in themes, switching them live, and colour palettes for N categories. |

| | |
| --- | --- |
| ![form](../docs/images/form.png) | ![progress_batch](../docs/images/progress_batch.png) |
| **`form.py`** | **`progress_batch.py`** |

![theming](../docs/images/theming.png)

**`theming.py`** — the four built-in themes, and the palettes that deliberately *don't*
follow them.

## Writing your own widgets

| Demo | Shows |
| --- | --- |
| [`custom_widget.py`](custom_widget.py) | Subclassing `Widget`: drawing, input, hover, and a custom signal. |
| [`images.py`](images.py) | Loading and displaying images: fit/fill/stretch, and caching the scaling. |
| [`opencv_video.py`](opencv_video.py) | Displaying frames produced elsewhere: OpenCV video with live filters. |
| [`scrollable_list.py`](scrollable_list.py) | Scroll-wheel handling, clipping to your own rect, and a scrollbar. |
| [`animation.py`](animation.py) | Frame-rate independent motion with `update(dt)`. |
| [`paint.py`](paint.py) | Putting it together: a drawing canvas wired to stock widgets. |

| | |
| --- | --- |
| ![custom_widget](../docs/images/custom_widget.png) | ![scrollable_list](../docs/images/scrollable_list.png) |
| **`custom_widget.py`** | **`scrollable_list.py`** |
| ![animation](../docs/images/animation.png) | ![images](../docs/images/images.png) |
| **`animation.py`** | **`images.py`** |

![paint](../docs/images/paint.png)

**`paint.py`** — a custom canvas widget wired to stock radio buttons, a slider, and buttons.

![opencv_video](../docs/images/opencv_video.png)

**`opencv_video.py`** — OpenCV frames on screen, with filters you can toggle while it plays.
It needs OpenCV, which is **not** a dependency of this project; without it the demo still
runs and says so. To see the video, supply it for the one run:

```shell
uv run --with opencv-python python demo/opencv_video.py
```

It downloads a ~1 MB Big Buck Bunny clip (© Blender Foundation, CC-BY 3.0) to a temp
directory on first run and caches it after that.

## Window behaviour

| Demo | Shows |
| --- | --- |
| [`dock_layout.py`](dock_layout.py) | An app shell composed with `Dock`, fractions, weights, and stretch. |
| [`resizable.py`](resizable.py) | Reflowing on resize with no layout code at all. |

| | |
| --- | --- |
| ![dock_layout](../docs/images/dock_layout.png) | ![resizable](../docs/images/resizable.png) |
| **`dock_layout.py`** | **`resizable.py`** |

---

Every demo here is exercised by `tests/test_demos.py`, which runs each one headless for a
few frames, so they cannot rot silently as the library changes.

The screenshots above are generated, not taken by hand, so they cannot drift either:

```shell
uv run python devtools/screenshots.py              # all of them
uv run python devtools/screenshots.py paint form   # just these
```
