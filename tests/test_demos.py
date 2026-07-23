"""Every file in demo/ must still build and render.

The demos are documentation, so they break silently when the library changes unless
something exercises them. Each one is imported and run for a few frames with synthetic
input, using a stand-in for the blocking `App.run`.
"""

from __future__ import annotations

import importlib.util
from collections.abc import Iterator
from pathlib import Path

import pygame
import pytest

from pygame_gui_lib import App

DEMO_DIR = Path(__file__).resolve().parents[1] / "demo"
DEMO_FILES = sorted(DEMO_DIR.glob("*.py"))


def synthetic_events(app: App) -> Iterator[pygame.event.Event]:
    """Poke the UI: hover, click, scroll, and resize."""
    width, height = app.size
    for pos in ((width // 4, height // 4), (width // 2, height // 2)):
        yield pygame.event.Event(
            pygame.MOUSEMOTION, {"pos": pos, "rel": (2, 2), "buttons": (0, 0, 0)}
        )
        yield pygame.event.Event(pygame.MOUSEBUTTONDOWN, {"pos": pos, "button": 1})
        yield pygame.event.Event(pygame.MOUSEBUTTONUP, {"pos": pos, "button": 1})
    yield pygame.event.Event(pygame.MOUSEWHEEL, {"x": 0, "y": 1})
    yield pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_a, "mod": 0, "unicode": "a"})
    yield pygame.event.Event(pygame.VIDEORESIZE, {"w": width - 40, "h": height - 30})


def run_a_few_frames(app: App) -> None:
    """Stand-in for App.run that returns instead of blocking on a window."""
    app._screen = pygame.display.set_mode(app.size)  # pyright: ignore[reportPrivateUsage]
    app.running = True
    app.root.mount(app)
    for _ in range(3):
        for event in synthetic_events(app):
            app._dispatch(event)  # pyright: ignore[reportPrivateUsage]
        app.root.update(0.016)
        screen = app.screen
        screen.fill(app.background)
        app.root.draw(screen)
        app.draw_overlays(screen)
    app.root.unmount()
    app.running = False


@pytest.mark.parametrize("demo_path", DEMO_FILES, ids=lambda p: p.stem)
def test_demo_runs(demo_path: Path) -> None:
    spec = importlib.util.spec_from_file_location(f"demo_{demo_path.stem}", demo_path)
    if spec is None or spec.loader is None:
        raise AssertionError(f"could not load {demo_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    original_run = App.run
    App.run = run_a_few_frames  # pyright: ignore[reportAttributeAccessIssue]
    try:
        module.main()
    finally:
        App.run = original_run  # pyright: ignore[reportAttributeAccessIssue]


def test_every_demo_is_listed_in_the_readme() -> None:
    readme = (DEMO_DIR / "README.md").read_text(encoding="utf-8")
    missing = [p.name for p in DEMO_FILES if p.name not in readme]
    assert missing == []
