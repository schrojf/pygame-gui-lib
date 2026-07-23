"""Tests for the Signal callback hub."""

# Handlers below are registered via decorators, not called by name.
# pyright: reportUnusedFunction=false
from __future__ import annotations

from pygame_gui_lib import Signal


def test_emit_calls_connected_handlers_with_args() -> None:
    received: list[int] = []
    signal: Signal[[int]] = Signal()
    signal.connect(received.append)

    signal.emit(3)
    signal.emit(9)

    assert received == [3, 9]


def test_connect_is_idempotent() -> None:
    calls: list[None] = []
    signal: Signal[[]] = Signal()
    handler = lambda: calls.append(None)  # noqa: E731

    signal.connect(handler)
    signal.connect(handler)
    signal.emit()

    assert len(calls) == 1
    assert len(signal) == 1


def test_disconnect_and_clear() -> None:
    calls: list[None] = []
    signal: Signal[[]] = Signal()
    handler = lambda: calls.append(None)  # noqa: E731
    signal.connect(handler)

    signal.disconnect(handler)
    signal.emit()
    assert calls == []

    signal.connect(handler)
    signal.clear()
    signal.emit()
    assert calls == []


def test_connect_returns_handler_for_decorator_use() -> None:
    signal: Signal[[bool]] = Signal()
    seen: list[bool] = []

    @signal.connect
    def _handler(state: bool) -> None:
        seen.append(state)

    signal.emit(True)
    assert seen == [True]


def test_handler_may_disconnect_during_emit() -> None:
    signal: Signal[[]] = Signal()
    calls: list[str] = []

    def once() -> None:
        calls.append("once")
        signal.disconnect(once)

    signal.connect(once)
    signal.emit()
    signal.emit()
    assert calls == ["once"]
