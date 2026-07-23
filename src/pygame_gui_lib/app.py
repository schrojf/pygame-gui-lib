"""The :class:`App`: window creation and the main loop.

An app owns the Pygame display, a clock, a root :class:`~pygame_gui_lib.container.Container`,
and the theme. Add widgets to it, then call :meth:`App.run`, which pumps events, updates,
and draws every frame until the window is closed.

Minimal example::

    from pygame_gui_lib import App, Button

    app = App((640, 480), title="Hello")
    button = app.add(Button("Click me"))
    button.rect.center = app.root.rect.center
    button.clicked.connect(lambda: print("clicked!"))
    app.run()
"""

from __future__ import annotations

from typing import TypeVar

import pygame
from pygame.typing import ColorLike

from .container import Container
from .fonts import clear_font_cache
from .theme import DEFAULT_THEME, Theme
from .widget import Widget

W = TypeVar("W", bound=Widget)


class App:
    """A window, a main loop, and the root of the widget tree."""

    def __init__(
        self,
        size: tuple[int, int] = (800, 600),
        *,
        title: str = "pygame-gui-lib",
        theme: Theme | None = None,
        fps: int = 60,
        background: ColorLike | None = None,
        resizable: bool = False,
        quit_on_escape: bool = True,
    ) -> None:
        """Configure the app. The window is not created until :meth:`run`.

        Args:
            size: Initial window size in pixels.
            title: Window caption.
            theme: Colours/fonts for all widgets; defaults to
                :data:`~pygame_gui_lib.theme.DEFAULT_THEME`.
            fps: Frame-rate cap.
            background: Colour cleared each frame; defaults to the theme's background.
            resizable: Allow the window to be resized by the user.
            quit_on_escape: Close the app when Escape is pressed.
        """
        self.size: tuple[int, int] = size
        self.title: str = title
        self.theme: Theme = theme if theme is not None else DEFAULT_THEME
        self.fps: int = fps
        self.background: ColorLike = background if background is not None else self.theme.background
        self.resizable: bool = resizable
        self.quit_on_escape: bool = quit_on_escape

        self.running: bool = False
        self.clock: pygame.time.Clock = pygame.time.Clock()
        self.root: Container = Container((0, 0, *size))
        # Link the root directly so widgets can resolve the app (and theme) before run().
        self.root._app = self  # pyright: ignore[reportPrivateUsage]
        self._screen: pygame.Surface | None = None

    @property
    def screen(self) -> pygame.Surface:
        """The display surface. Raises if accessed before :meth:`run`."""
        if self._screen is None:
            raise RuntimeError("The display does not exist yet; call App.run() first.")
        return self._screen

    # -- Building the UI ------------------------------------------------------

    def add(self, widget: W) -> W:
        """Add a top-level widget to the root container and return it."""
        return self.root.add(widget)

    # -- Running --------------------------------------------------------------

    def run(self) -> None:
        """Create the window and run the main loop until the app stops."""
        pygame.init()
        # Fonts cached during an earlier pygame session are invalid once it has quit, so
        # start each run with a clean cache. This makes calling run() more than once safe.
        clear_font_cache()
        flags = pygame.RESIZABLE if self.resizable else 0
        self._screen = pygame.display.set_mode(self.size, flags)
        pygame.display.set_caption(self.title)

        self.running = True
        self.root.mount(self)

        while self.running:
            dt = self.clock.tick(self.fps) / 1000.0
            for event in pygame.event.get():
                self._dispatch(event)
            self.root.update(dt)
            self._screen.fill(self.background)
            self.root.draw(self._screen)
            pygame.display.flip()

        self.root.unmount()
        pygame.quit()

    def quit(self) -> None:
        """Ask the main loop to stop after the current frame."""
        self.running = False

    def _dispatch(self, event: pygame.event.Event) -> None:
        if event.type == pygame.QUIT:
            self.running = False
            return
        if event.type == pygame.KEYDOWN and self.quit_on_escape and event.key == pygame.K_ESCAPE:
            self.running = False
            return
        if event.type == pygame.VIDEORESIZE:
            self.size = (event.w, event.h)
            self.root.rect.size = (event.w, event.h)
        self.root.handle_event(event)
