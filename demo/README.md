# Demos

Runnable examples for pygame-gui-lib. Each opens a window; close it or press Escape to
quit. From the project root:

```shell
uv run python demo/hello_button.py
uv run python demo/counter.py
uv run python demo/settings_form.py
uv run python demo/form.py
uv run python demo/layout.py
uv run python demo/custom_widget.py
uv run python demo/theming.py
```

Or run the built-in gallery (one of every widget):

```shell
uv run pygame-gui-lib
```

| Demo | Shows |
| --- | --- |
| `hello_button.py` | The smallest useful app: a label and a quit button. |
| `counter.py` | Signals and updating a label from button clicks. |
| `settings_form.py` | A panel grouping a checkbox and sliders that update labels live. |
| `form.py` | Text fields, radio buttons, a dropdown, and keyboard focus. |
| `layout.py` | `Row`/`Column` placing everything — no hard-coded child coordinates. |
| `custom_widget.py` | Subclassing `Widget`: drawing, input, hover, and a custom signal. |
| `theming.py` | Restyling everything with a custom `Theme`. |
