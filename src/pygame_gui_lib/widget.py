"""The :class:`Widget` base class.

A widget is a rectangular thing that can draw itself, react to input, and update over
time. Subclass it to build your own widgets, or use the ones in
:mod:`pygame_gui_lib.widgets`. All coordinates are in **screen space** (absolute pixels),
which keeps hit-testing and drawing simple.

The lifecycle a widget sees, in order:

1. :meth:`on_mount` — once, when the owning app starts (or when added to a running app).
2. Each frame: :meth:`handle_event` for every input event, then :meth:`update`, then
   :meth:`draw`.
3. :meth:`on_unmount` — when removed or when the app stops.

To handle input, override the ``on_*`` hooks (e.g. :meth:`on_mouse_down`) rather than
:meth:`handle_event`; they receive already-decoded arguments. Return ``True`` from a hook
to *consume* the event so widgets behind this one don't also see it.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pygame
from pygame.typing import RectLike

if TYPE_CHECKING:
    from .app import App
    from .container import Container
    from .theme import Theme


class Widget:
    """Base class for everything drawable and interactive."""

    def __init__(
        self,
        rect: RectLike = (0, 0, 0, 0),
        *,
        visible: bool = True,
        enabled: bool = True,
        tooltip: str | None = None,
    ) -> None:
        """Create a widget.

        Args:
            rect: Position and size in screen pixels, as anything Pygame accepts for a
                rect (an ``(x, y, w, h)`` tuple, a :class:`pygame.Rect`, ...).
            visible: If ``False`` the widget is neither drawn nor sent events.
            enabled: If ``False`` the widget is drawn but receives no input.
            tooltip: Text shown in a floating box once the pointer rests on this widget;
                see :attr:`tooltip`.
        """
        self.rect: pygame.Rect = pygame.Rect(rect)
        self.visible: bool = visible
        self.enabled: bool = enabled
        self.hovered: bool = False
        """Whether the pointer is currently over :attr:`rect` (kept up to date for you)."""
        self.tooltip: str | None = tooltip
        """Help text shown near this widget after the pointer rests on it a while.

        ``None`` (the default) shows nothing. The owning :class:`~pygame_gui_lib.app.App`
        handles the hover timer, wrapping, positioning and drawing; a widget only needs to
        set this attribute. Showing is suppressed while any mouse button is held, so it
        never covers a drag in progress. Set it any time, including from a running app —
        there is nothing to re-register.
        """
        self.focusable: bool = False
        """Set ``True`` in a subclass that accepts keyboard focus (e.g. a text field)."""
        self.focused: bool = False
        """Whether this widget currently holds focus. Managed by :meth:`App.set_focus`."""
        self.overlay: bool = False
        """Draw above everything else (in the app's final pass) instead of in tree order.

        Used by pop-ups such as an open dropdown list, which must not be covered by widgets
        added after them. Containers skip overlay children; the app draws them last.
        """
        self.parent: Container | None = None
        self._app: App | None = None

    # -- Context --------------------------------------------------------------

    @property
    def app(self) -> App | None:
        """The owning :class:`~pygame_gui_lib.app.App`, or ``None`` before mounting."""
        if self._app is not None:
            return self._app
        if self.parent is not None:
            return self.parent.app
        return None

    @property
    def theme(self) -> Theme:
        """The theme in effect: the app's theme, or :data:`~pygame_gui_lib.theme.DEFAULT_THEME`."""
        app = self.app
        if app is not None:
            return app.theme
        from .theme import DEFAULT_THEME

        return DEFAULT_THEME

    # -- Lifecycle ------------------------------------------------------------

    def mount(self, app: App) -> None:
        """Attach this widget to ``app`` and fire :meth:`on_mount`. Called by the app."""
        self._app = app
        self.on_mount()

    def unmount(self) -> None:
        """Fire :meth:`on_unmount` and detach from the app. Called by the app."""
        self.on_unmount()
        self._app = None

    def on_mount(self) -> None:
        """Override for one-time setup once the app and display exist."""

    def on_unmount(self) -> None:
        """Override to release resources when removed."""

    def on_resize(self, width: int, height: int) -> None:
        """The window was resized to ``width`` x ``height``.

        Override to rebuild anything derived from the widget's own size (a cached scaled
        image, say). Your own rect is not moved for you: repositioning top-level widgets is
        the application's job, usually via :attr:`App.resized <pygame_gui_lib.app.App.resized>`.
        """

    # -- Focus ----------------------------------------------------------------

    def focus(self) -> None:
        """Give this widget keyboard focus, blurring whatever held it before."""
        app = self.app
        if app is not None:
            app.set_focus(self)

    def blur(self) -> None:
        """Release focus if this widget holds it."""
        app = self.app
        if app is not None and app.focused is self:
            app.set_focus(None)

    def on_focus(self) -> None:
        """Called when this widget gains focus."""

    def on_blur(self) -> None:
        """Called when this widget loses focus."""

    # -- Redrawing ------------------------------------------------------------

    def request_redraw(self) -> None:
        """Tell the app this widget's appearance changed, so the next frame is drawn.

        The app skips drawing entirely on frames where nothing changed, which is what
        keeps an idle window cheap. It already treats every input event as a change, so
        anything you do in an ``on_*`` hook — or in a handler connected to a widget's
        signal — is covered automatically.

        Call this when you change what a widget looks like *outside* of event handling:
        from :meth:`update` (an animation), a timer, or a worker thread. Built-in widgets
        already do it for you; see :doc:`/architecture` for the full rule.
        """
        app = self.app
        if app is not None:
            app.request_redraw()

    # -- Layout ---------------------------------------------------------------

    @property
    def layout_size(self) -> tuple[int, int]:
        """The size layout containers should reserve for this widget.

        Defaults to the widget's own size. Widgets that temporarily grow (an open
        dropdown, say) override this so they don't shove their neighbours around.
        """
        return self.rect.size

    # -- Per-frame ------------------------------------------------------------

    def update(self, dt: float) -> None:
        """Advance any animation or state. ``dt`` is seconds since the last frame."""

    def draw(self, surface: pygame.Surface) -> None:
        """Render the widget onto ``surface`` (usually the screen). Override this."""

    # -- Event dispatch -------------------------------------------------------

    def handle_event(self, event: pygame.event.Event) -> bool:
        """Decode a Pygame event and route it to the matching ``on_*`` hook.

        Returns ``True`` if the event was consumed. Mouse-button-down and motion are only
        offered when the pointer is inside :attr:`rect`; button-up and keys are always
        offered (so a widget can, e.g., finish a drag started inside it). You normally
        override the hooks, not this method.
        """
        if not (self.visible and self.enabled):
            return False

        etype = event.type
        if etype == pygame.MOUSEMOTION:
            inside = bool(self.rect.collidepoint(event.pos))
            if inside != self.hovered:
                self.hovered = inside
                if inside:
                    self.on_mouse_enter()
                else:
                    self.on_mouse_leave()
            return self.on_mouse_move(event.pos, event.rel)
        if etype == pygame.MOUSEBUTTONDOWN:
            if self.rect.collidepoint(event.pos):
                return self.on_mouse_down(event.pos, event.button)
            return False
        if etype == pygame.MOUSEBUTTONUP:
            return self.on_mouse_up(event.pos, event.button)
        if etype == pygame.MOUSEWHEEL:
            # Wheel events carry no position, so ask where the pointer actually is.
            pos = pygame.mouse.get_pos()
            if self.rect.collidepoint(pos):
                return self.on_mouse_wheel(pos, event.x, event.y)
            return False
        if etype == pygame.KEYDOWN:
            return self.on_key_down(event.key, event.mod, event.unicode)
        if etype == pygame.KEYUP:
            return self.on_key_up(event.key, event.mod)
        return False

    # -- Input hooks (override the ones you need) -----------------------------

    def on_mouse_enter(self) -> None:
        """The pointer entered :attr:`rect`."""

    def on_mouse_leave(self) -> None:
        """The pointer left :attr:`rect`."""

    def on_mouse_move(self, pos: tuple[int, int], rel: tuple[int, int]) -> bool:
        """Pointer moved to ``pos`` by ``rel`` since the last motion event."""
        return False

    def on_mouse_down(self, pos: tuple[int, int], button: int) -> bool:
        """A mouse button went down at ``pos`` (only fired when inside the widget)."""
        return False

    def on_mouse_up(self, pos: tuple[int, int], button: int) -> bool:
        """A mouse button was released at ``pos`` (fired even outside the widget)."""
        return False

    def on_mouse_wheel(self, pos: tuple[int, int], dx: int, dy: int) -> bool:
        """The scroll wheel moved while the pointer was over the widget.

        ``dy`` is positive scrolling up/away, ``dx`` positive scrolling right.
        """
        return False

    def on_key_down(self, key: int, mods: int, text: str) -> bool:
        """A key went down. ``key`` is a ``pygame.K_*`` code, ``text`` its character."""
        return False

    def on_key_up(self, key: int, mods: int) -> bool:
        """A key was released."""
        return False

    # -- Convenience ----------------------------------------------------------

    def move_to(self, x: int, y: int) -> None:
        """Move the widget's top-left corner to ``(x, y)``."""
        self.rect.topleft = (x, y)

    def center_on(self, target: pygame.Rect) -> None:
        """Center this widget inside ``target`` (e.g. the screen rect)."""
        self.rect.center = target.center
