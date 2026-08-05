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
from .signal import Signal
from .theme import DEFAULT_THEME, Theme
from .tooltip import draw_tooltip
from .widget import Widget

TOOLTIP_DELAY = 0.5
"""Seconds the pointer must rest on a widget before its tooltip appears."""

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
        key_repeat: tuple[int, int] | None = (400, 40),
        always_redraw: bool = False,
        tooltip_delay: float = TOOLTIP_DELAY,
    ) -> None:
        """Configure the app. The window is not created until :meth:`run`.

        Args:
            size: Initial window size in pixels.
            title: Window caption.
            theme: Colours/fonts for all widgets; defaults to
                :data:`~pygame_gui_lib.theme.DEFAULT_THEME`.
            fps: Frame-rate cap.
            background: Colour cleared each frame a redraw happens; defaults to the
                theme's background.
            resizable: Allow the window to be resized by the user.
            quit_on_escape: Close the app when Escape is pressed.
            key_repeat: ``(delay_ms, interval_ms)`` for held keys, which text editing needs.
                Pass ``None`` to leave Pygame's default (no repeat) alone.
            always_redraw: Draw and present every single frame, even when nothing changed.
                By default the app skips idle frames, which cuts CPU use several-fold;
                turn this on if you draw from somewhere that can't call
                :meth:`Widget.request_redraw <pygame_gui_lib.widget.Widget.request_redraw>`.
            tooltip_delay: Seconds the pointer must rest on a widget with
                :attr:`Widget.tooltip <pygame_gui_lib.widget.Widget.tooltip>` set before
                it appears.
        """
        self.size: tuple[int, int] = size
        self.title: str = title
        self._theme: Theme = theme if theme is not None else DEFAULT_THEME
        self.fps: int = fps
        # Kept as the *override*, not the resolved colour, so that swapping the theme at
        # runtime moves the background with it unless the app asked for a specific one.
        self._background: ColorLike | None = background
        self.resizable: bool = resizable
        self.quit_on_escape: bool = quit_on_escape
        self.key_repeat: tuple[int, int] | None = key_repeat
        self.always_redraw: bool = always_redraw
        self.tooltip_delay: float = tooltip_delay

        self._tooltip_target: Widget | None = None
        self._tooltip_elapsed: float = 0.0

        self.focused: Widget | None = None
        """The widget holding keyboard focus, if any. Set it via :meth:`set_focus`."""
        self.resized: Signal[[int, int]] = Signal()
        """Emitted with the new width and height after the window is resized.

        Connect this to reposition top-level widgets; the library only resizes the root
        container, since only your app knows how its layout should reflow.
        """
        self.running: bool = False
        self.clock: pygame.time.Clock = pygame.time.Clock()
        self.root: Container = Container((0, 0, *size))
        # Link the root directly so widgets can resolve the app (and theme) before run().
        self.root._app = self  # pyright: ignore[reportPrivateUsage]
        self._screen: pygame.Surface | None = None
        # Start dirty so the very first frame is painted.
        self._dirty: bool = True

    # -- Appearance -----------------------------------------------------------

    @property
    def theme(self) -> Theme:
        """The colours, fonts, and spacing every widget resolves against.

        Assigning a new one restyles the whole interface on the next frame, so a theme
        picker needs nothing beyond::

            app.theme = LIGHT
        """
        return self._theme

    @theme.setter
    def theme(self, theme: Theme) -> None:
        if theme is not self._theme:
            self._theme = theme
            self.request_redraw()

    @property
    def background(self) -> ColorLike:
        """Colour the window is cleared to on frames that are drawn.

        Follows :attr:`theme` unless you set it to something specific; assign ``None`` to
        hand control back to the theme.
        """
        return self._background if self._background is not None else self._theme.background

    # Reading back always yields a concrete colour, but assigning None is how you hand
    # control to the theme, so the setter deliberately accepts the wider type.
    @background.setter
    def background(self, color: ColorLike | None) -> None:  # pyright: ignore[reportPropertyTypeMismatch]
        self._background = color
        self.request_redraw()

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

    # -- Focus ----------------------------------------------------------------

    def set_focus(self, widget: Widget | None) -> None:
        """Move keyboard focus to ``widget`` (or clear it with ``None``).

        The previously focused widget is blurred first. Widgets normally call
        :meth:`Widget.focus` rather than this directly.
        """
        if widget is self.focused:
            return
        if self.focused is not None:
            self.focused.focused = False
            self.focused.on_blur()
        self.focused = widget
        if widget is not None:
            widget.focused = True
            widget.on_focus()
        self._dirty = True  # focus rings and carets are visible state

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
        if self.key_repeat is not None:
            pygame.key.set_repeat(*self.key_repeat)

        self.running = True
        self.root.mount(self)

        while self.running:
            dt = self.clock.tick(self.fps) / 1000.0
            self._pump_events()
            self.root.update(dt)
            self._update_tooltip(dt)

            if self._dirty or self.always_redraw:
                # Clear before drawing, not after: a widget that invalidates itself from
                # its own draw() should get another frame rather than be swallowed.
                self._dirty = False
                self._screen.fill(self.background)
                self.root.draw(self._screen)
                self.draw_overlays(self._screen)
                pygame.display.flip()

        self.root.unmount()
        pygame.quit()

    def request_redraw(self) -> None:
        """Mark the next frame as needing to be drawn and presented.

        Widgets normally call
        :meth:`Widget.request_redraw <pygame_gui_lib.widget.Widget.request_redraw>`,
        which forwards here.
        """
        self._dirty = True

    def _pump_events(self) -> None:
        """Drain the event queue and hand each event to the widget tree.

        Receiving *any* event marks the frame dirty. A hover, a keystroke, a resize, the
        window being uncovered — all of them can change what belongs on screen, and
        deciding that centrally means no widget has to remember to report input-driven
        state changes. That bookkeeping is exactly what rots in hand-written dirty
        tracking, and getting it wrong shows up as a window that won't repaint.
        """
        for event in pygame.event.get():
            self._dirty = True
            self._dispatch(event)

    def quit(self) -> None:
        """Ask the main loop to stop after the current frame."""
        self.running = False

    def _on_resize(self, width: int, height: int) -> None:
        """Adopt a new window size and let the application re-lay out."""
        # SDL2 resizes the display surface in place, so it is the ground truth: it already
        # reflects whatever size the window manager actually granted. Calling set_mode()
        # here instead would hide, move, and refocus the window on every event of a drag.
        surface = pygame.display.get_surface()
        if surface is not None:
            self._screen = surface
            width, height = surface.get_size()
        width = max(1, width)
        height = max(1, height)
        if (width, height) == self.size:
            return  # a resize storm during a drag should not re-lay out repeatedly
        self.size = (width, height)
        self.root.rect.size = self.size
        for widget in self.root.walk():
            widget.on_resize(width, height)
        self.resized.emit(width, height)

    def draw_overlays(self, surface: pygame.Surface) -> None:
        """Draw every widget marked :attr:`Widget.overlay`, on top of everything else.

        Containers skip these children during the normal pass, so pop-ups (an open
        dropdown list) are never covered by widgets added after them.
        """
        for widget in self._overlays():
            widget.draw(surface)
        self._draw_tooltip(surface)

    # -- Tooltips ---------------------------------------------------------------

    def _update_tooltip(self, dt: float) -> None:
        """Track how long the pointer has rested on one tooltip-bearing widget.

        Held mouse buttons suppress tooltips entirely, so one never pops up over — and
        fights for attention with — a drag already in progress (a slider knob, a curve
        being dragged to pick a point, ...).
        """
        pos = None if any(pygame.mouse.get_pressed()) else pygame.mouse.get_pos()
        target = self._tooltip_widget_at(pos) if pos is not None else None
        if target is self._tooltip_target:
            if target is not None and self._tooltip_elapsed < self.tooltip_delay:
                self._tooltip_elapsed += dt
                if self._tooltip_elapsed >= self.tooltip_delay:
                    self.request_redraw()  # nothing else would trigger the paint
        else:
            self._tooltip_target = target
            self._tooltip_elapsed = 0.0
            self.request_redraw()  # hides a showing tooltip, or arms a new one

    def _tooltip_widget_at(self, pos: tuple[int, int]) -> Widget | None:
        """The widget a tooltip should be shown for at ``pos``, topmost first.

        Mirrors the precedence :meth:`_dispatch_overlays` and :meth:`Container.handle_event
        <pygame_gui_lib.container.Container.handle_event>` use for input, so "what you can
        see on top" and "what gets a tooltip" never disagree.
        """
        for widget in reversed(self._overlays()):
            if widget.tooltip is not None and widget.rect.collidepoint(pos):
                return widget
        return self._tooltip_in(self.root, pos)

    def _tooltip_in(self, container: Container, pos: tuple[int, int]) -> Widget | None:
        for child in reversed(container.children):
            if not (child.visible and child.enabled) or child.overlay:
                continue
            if not child.rect.collidepoint(pos):
                continue
            if isinstance(child, Container):
                found = self._tooltip_in(child, pos)
                if found is not None:
                    return found
            if child.tooltip is not None:
                return child
        return None

    def _draw_tooltip(self, surface: pygame.Surface) -> None:
        target = self._tooltip_target
        if target is None or target.tooltip is None or self._tooltip_elapsed < self.tooltip_delay:
            return
        draw_tooltip(surface, self.theme, target.tooltip, target.rect, self.root.rect)

    def _overlays(self) -> list[Widget]:
        """Visible overlay widgets, in draw order (the last one ends up on top)."""
        return [widget for widget in self.root.walk() if widget.overlay and widget.visible]

    def _dispatch_overlays(self, event: pygame.event.Event) -> bool:
        """Offer an event to overlay widgets, top-most first.

        This is the exact mirror of :meth:`draw_overlays`. A widget drawn above another
        must also take input from it, or a pop-up ends up painted over a button that
        still receives the click — containers alone cannot arrange that, because they
        dispatch in insertion order and the pop-up may have been added first.
        """
        return any(widget.handle_event(event) for widget in reversed(self._overlays()))

    def _dispatch(self, event: pygame.event.Event) -> None:
        if event.type == pygame.QUIT:
            self.running = False
            return
        if event.type == pygame.KEYDOWN and self.quit_on_escape and event.key == pygame.K_ESCAPE:
            self.running = False
            return
        # A user drag posts VIDEORESIZE; a programmatic size change posts only
        # WINDOWSIZECHANGED. Handle both so every path reflows.
        if event.type == pygame.VIDEORESIZE:
            self._on_resize(event.w, event.h)
        elif event.type == pygame.WINDOWSIZECHANGED:
            self._on_resize(event.x, event.y)
        # A click anywhere outside the focused widget drops focus, before the click is
        # delivered, so the widget that was clicked can then claim focus for itself.
        if (
            event.type == pygame.MOUSEBUTTONDOWN
            and self.focused is not None
            and not self.focused.rect.collidepoint(event.pos)
        ):
            self.set_focus(None)
        # Overlays first, matching the draw order; the tree skips them in its own pass.
        if self._dispatch_overlays(event):
            return
        self.root.handle_event(event)
