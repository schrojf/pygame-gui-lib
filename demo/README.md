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

## Start here

| Demo | Shows |
| --- | --- |
| `hello_button.py` | The smallest useful app: a label and a quit button. |
| `counter.py` | Signals and updating a label from button clicks. |
| `layout.py` | `Row`/`Column` placing everything — no hard-coded child coordinates. |

## Widgets and styling

| Demo | Shows |
| --- | --- |
| `settings_form.py` | A panel grouping a checkbox and sliders that update labels live. |
| `form.py` | Text fields, radio buttons, a dropdown, and keyboard focus. |
| `progress_batch.py` | `ProgressBar` driven by a worker thread, with a working Cancel. |
| `theming.py` | Built-in themes, switching them live, and colour palettes for N categories. |

## Writing your own widgets

| Demo | Shows |
| --- | --- |
| `custom_widget.py` | Subclassing `Widget`: drawing, input, hover, and a custom signal. |
| `images.py` | Loading and displaying images: fit/fill/stretch, and caching the scaling. |
| `opencv_video.py` | Displaying frames produced elsewhere: OpenCV video with live filters. |
| `scrollable_list.py` | Scroll-wheel handling, clipping to your own rect, and a scrollbar. |
| `animation.py` | Frame-rate independent motion with `update(dt)`. |
| `paint.py` | Putting it together: a drawing canvas wired to stock widgets. |

`opencv_video.py` needs OpenCV, which is **not** a dependency of this project — without it
the demo still runs and says so. To see the video, supply it for the one run:

```shell
uv run --with opencv-python python demo/opencv_video.py
```

It downloads a ~1 MB Big Buck Bunny clip (© Blender Foundation, CC-BY 3.0) to a temp
directory on first run and caches it after that.

## Window behaviour

| Demo | Shows |
| --- | --- |
| `dock_layout.py` | An app shell composed with `Dock`, fractions, weights, and stretch. |
| `resizable.py` | Reflowing on resize with no layout code at all. |

Every demo here is exercised by `tests/test_demos.py`, which runs each one headless for a
few frames, so they cannot rot silently as the library changes.
