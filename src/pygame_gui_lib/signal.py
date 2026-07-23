"""A tiny observer/callback hub used to decouple widgets from application logic.

A :class:`Signal` holds a list of handler callables. Widgets *emit* signals when
something happens (a button is clicked, a slider moves); application code *connects*
handlers to react. This keeps widgets reusable: they never need to know what your app
does with the event.

Example:
    >>> from pygame_gui_lib import Signal
    >>> clicked: Signal[[]] = Signal()
    >>> clicked.connect(lambda: print("hi"))       # doctest: +SKIP
    >>> clicked.emit()                             # doctest: +SKIP
    hi

The type parameter describes the *arguments* passed to :meth:`emit`, using
:class:`typing.ParamSpec` syntax:

* ``Signal[[]]`` — emits with no arguments (e.g. a button click).
* ``Signal[[bool]]`` — emits a single ``bool`` (e.g. a checkbox toggle).
* ``Signal[[float]]`` — emits a single ``float`` (e.g. a slider value).
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Generic, ParamSpec

P = ParamSpec("P")

# The return value of a handler is ignored, so accept anything.
Handler = Callable[P, object]


class Signal(Generic[P]):
    """A list of handlers that are called together when the signal is emitted."""

    def __init__(self) -> None:
        self._handlers: list[Handler[P]] = []

    def connect(self, handler: Handler[P]) -> Handler[P]:
        """Register ``handler`` to be called on :meth:`emit`.

        Returns the handler unchanged so it can be used as a decorator::

            @button.clicked.connect
            def _on_click() -> None:
                ...

        Connecting the same handler twice is a no-op.
        """
        if handler not in self._handlers:
            self._handlers.append(handler)
        return handler

    def disconnect(self, handler: Handler[P]) -> None:
        """Remove ``handler`` if present. Unknown handlers are ignored."""
        if handler in self._handlers:
            self._handlers.remove(handler)

    def emit(self, *args: P.args, **kwargs: P.kwargs) -> None:
        """Call every connected handler with the given arguments.

        Handlers are copied before iterating, so a handler may safely connect or
        disconnect handlers (including itself) during emission.
        """
        for handler in list(self._handlers):
            handler(*args, **kwargs)

    def clear(self) -> None:
        """Disconnect all handlers."""
        self._handlers.clear()

    def __len__(self) -> int:
        return len(self._handlers)
