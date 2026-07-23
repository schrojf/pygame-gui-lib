"""Shared pytest fixtures. Runs Pygame headless so tests need no real display/audio."""

# Fixtures are referenced by pytest, not by name in this file.
# pyright: reportUnusedFunction=false
from __future__ import annotations

import os

# Must be set before pygame opens any device.
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from collections.abc import Iterator

import pygame
import pytest


@pytest.fixture(scope="session", autouse=True)
def _pygame_session() -> Iterator[None]:
    """Initialise Pygame once for the whole test session.

    Initialising per-test and calling ``pygame.quit()`` between tests would invalidate the
    fonts cached by :func:`pygame_gui_lib.get_font`, so we mirror real usage (one init) and
    tear down at the very end.
    """
    pygame.init()
    yield
    pygame.quit()


@pytest.fixture
def surface() -> pygame.Surface:
    """A fresh offscreen surface to draw onto."""
    return pygame.Surface((320, 240))
