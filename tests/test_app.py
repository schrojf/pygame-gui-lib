"""Integration tests for App wiring, exercised without the blocking main loop."""

# These tests deliberately drive App._dispatch to check QUIT/Escape handling.
# pyright: reportPrivateUsage=false
from __future__ import annotations

import pygame

from pygame_gui_lib import App, Button, Label, Panel, Theme, Widget


def test_app_resolves_theme_and_app_for_children() -> None:
    theme = Theme(primary=(1, 2, 3))
    app = App((200, 150), theme=theme)
    label = app.add(Label("hi"))

    assert label.app is app
    assert label.theme is theme
    assert app.root.rect.size == (200, 150)


def test_add_returns_widget_and_nests_in_panels() -> None:
    app = App((200, 150))
    panel = app.add(Panel((0, 0, 100, 100)))
    button = panel.add(Button("go"))

    assert button.parent is panel
    assert button.app is app  # resolved up through the panel to the app


def test_escape_quits_when_enabled() -> None:
    app = App((100, 100), quit_on_escape=True)
    app.running = True
    app._dispatch(
        pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_ESCAPE, "mod": 0, "unicode": ""})
    )
    assert app.running is False


def test_escape_does_not_quit_when_disabled() -> None:
    app = App((100, 100), quit_on_escape=False)
    app.running = True
    app._dispatch(
        pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_ESCAPE, "mod": 0, "unicode": ""})
    )
    assert app.running is True


def test_quit_event_stops_app() -> None:
    app = App((100, 100))
    app.running = True
    app._dispatch(pygame.event.Event(pygame.QUIT))
    assert app.running is False


def test_screen_access_before_run_raises() -> None:
    app = App((100, 100))
    try:
        _ = app.screen
    except RuntimeError:
        pass
    else:  # pragma: no cover
        raise AssertionError("expected RuntimeError before run()")


def test_one_frame_draws_without_error(surface: pygame.Surface) -> None:
    """Mount a small UI and render a frame onto an offscreen surface."""
    app = App((320, 240))
    app.add(Label("title", (10, 10)))
    panel = app.add(Panel((10, 40, 200, 120), border_width=1))
    panel.add(Button("press", (10, 10, 120, 36)))

    app.running = True
    app.root.mount(app)
    app.root.update(0.016)
    app.root.draw(surface)  # should not raise

    # A pixel inside the panel should differ from the default background.
    assert surface.get_at((120, 100)) != (0, 0, 0, 255)


class Resizable(Widget):
    def __init__(self) -> None:
        super().__init__((0, 0, 10, 10))
        self.sizes: list[tuple[int, int]] = []

    def on_resize(self, width: int, height: int) -> None:
        self.sizes.append((width, height))


def resizable_app(size: tuple[int, int] = (320, 240)) -> App:
    app = App(size, resizable=True)
    app._screen = pygame.display.set_mode(size)
    app.running = True
    app.root.mount(app)
    return app


def test_resize_adopts_the_new_surface_and_notifies() -> None:
    app = resizable_app()
    widget = app.add(Resizable())
    seen: list[tuple[int, int]] = []
    app.resized.connect(lambda w, h: seen.append((w, h)))

    # A real resize changes the display surface first, then posts the event.
    pygame.display.set_mode((800, 600))
    app._dispatch(pygame.event.Event(pygame.VIDEORESIZE, {"w": 800, "h": 600}))

    assert app.size == (800, 600)
    assert app.root.rect.size == (800, 600)
    assert widget.sizes == [(800, 600)]
    assert seen == [(800, 600)]
    assert app.size == app.screen.get_size()


def test_window_size_changed_also_reflows() -> None:
    """A programmatic resize posts only WINDOWSIZECHANGED, never VIDEORESIZE."""
    app = resizable_app()
    seen: list[tuple[int, int]] = []
    app.resized.connect(lambda w, h: seen.append((w, h)))

    pygame.display.set_mode((640, 480))
    app._dispatch(pygame.event.Event(pygame.WINDOWSIZECHANGED, {"x": 640, "y": 480}))

    assert seen == [(640, 480)]


def test_resize_to_the_same_size_does_not_reflow() -> None:
    """Drags produce a storm of events; only real size changes should cost work."""
    app = resizable_app()
    seen: list[tuple[int, int]] = []
    app.resized.connect(lambda w, h: seen.append((w, h)))

    app._dispatch(pygame.event.Event(pygame.VIDEORESIZE, {"w": 320, "h": 240}))
    app._dispatch(pygame.event.Event(pygame.WINDOWSIZECHANGED, {"x": 320, "y": 240}))

    assert seen == []


def test_resize_does_not_call_set_mode() -> None:
    """set_mode() during a resize hides, moves, and refocuses the window mid-drag."""
    app = resizable_app()
    calls: list[tuple[int, int]] = []
    original = pygame.display.set_mode

    def spy(size: tuple[int, int], flags: int = 0) -> pygame.Surface:
        calls.append(size)
        return original(size, flags)

    original((500, 400))
    pygame.display.set_mode = spy  # pyright: ignore[reportAttributeAccessIssue]
    try:
        app._dispatch(pygame.event.Event(pygame.VIDEORESIZE, {"w": 500, "h": 400}))
    finally:
        pygame.display.set_mode = original  # pyright: ignore[reportAttributeAccessIssue]

    assert calls == []
    assert app.size == (500, 400)
