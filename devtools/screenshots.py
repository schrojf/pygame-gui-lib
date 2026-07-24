"""Render every demo to a PNG for the documentation.

Screenshots go stale the moment a widget changes, so they are generated rather than taken
by hand::

    uv run python devtools/screenshots.py                 # all of them
    uv run python devtools/screenshots.py counter paint   # just these

Each demo runs headless (``SDL_VIDEODRIVER=dummy``) and the display surface is saved
directly, so the images are exactly the window contents — no decorations, no cursor, and
identical on every machine.

A demo that looks empty when it first opens gets a short script: a few clicks, some typing,
a drag. Those live in ``SCRIPTS`` below, keyed by demo name.

``opencv_video`` needs OpenCV, which this project does not depend on. It is skipped unless
cv2 is importable::

    uv run --with opencv-python-headless python devtools/screenshots.py opencv_video
"""

from __future__ import annotations

import importlib.util
import math
import os
import shutil
import subprocess
import sys
from collections.abc import Callable, Iterator
from pathlib import Path
from types import ModuleType

# Must be set before pygame opens any device.
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from pygame_gui_lib import App, Button, Checkbox, Slider, TextInput, Widget

ROOT = Path(__file__).resolve().parents[1]
DEMO_DIR = ROOT / "demo"
OUTPUT_DIR = ROOT / "docs" / "images"

FRAME = 1.0 / 60.0


# -- Driving a demo ------------------------------------------------------------


class Scene:
    """A mounted demo, with helpers for the scripted interactions below."""

    def __init__(self, app: App, module: ModuleType) -> None:
        self.app = app
        self.module = module

    def widgets(self, kind: type[Widget]) -> list[Widget]:
        """Every mounted widget of ``kind``, in draw order."""
        return [w for w in self.app.root.walk() if isinstance(w, kind)]

    def first(self, kind: type[Widget]) -> Widget:
        found = self.widgets(kind)
        if not found:
            raise LookupError(f"no {kind.__name__} in this demo")
        return found[0]

    def button(self, text: str) -> Button:
        for widget in self.widgets(Button):
            if isinstance(widget, Button) and widget.text == text:
                return widget
        raise LookupError(f"no button labelled {text!r}")

    def named(self, class_name: str) -> Widget:
        """The first widget whose class is called ``class_name``.

        Demos define their own widget classes, so this finds them by name rather than by
        position in ``root.children`` — an index silently points at the wrong widget the
        moment a demo gains a label.
        """
        for widget in self.app.root.walk():
            if type(widget).__name__ == class_name:
                return widget
        raise LookupError(f"no widget of class {class_name!r}")

    def all_named(self, class_name: str) -> list[Widget]:
        return [w for w in self.app.root.walk() if type(w).__name__ == class_name]

    def frames(self, count: int = 1) -> None:
        """Advance and redraw ``count`` frames."""
        for _ in range(count):
            self.app.root.update(FRAME)
            self.render()

    def render(self) -> None:
        screen = self.app.screen
        screen.fill(self.app.background)
        self.app.root.draw(screen)
        self.app.draw_overlays(screen)

    def send(self, event: pygame.event.Event) -> None:
        self.app.root.handle_event(event)

    def click(self, widget: Widget) -> None:
        """Press and release over the middle of ``widget``."""
        self.click_at(widget.rect.center)

    def click_at(self, pos: tuple[int, int]) -> None:
        self.send(pygame.event.Event(pygame.MOUSEBUTTONDOWN, {"pos": pos, "button": 1}))
        self.frames()
        self.send(pygame.event.Event(pygame.MOUSEBUTTONUP, {"pos": pos, "button": 1}))
        self.frames()

    def hover(self, pos: tuple[int, int]) -> None:
        self.send(
            pygame.event.Event(
                pygame.MOUSEMOTION, {"pos": pos, "rel": (1, 1), "buttons": (0, 0, 0)}
            )
        )
        self.frames()

    def type_text(self, field: TextInput, text: str) -> None:
        field.focus()
        for char in text:
            self.send(pygame.event.Event(pygame.KEYDOWN, {"key": 0, "mod": 0, "unicode": char}))
        self.frames()

    def drag(self, points: list[tuple[int, int]]) -> None:
        """Press at the first point, move through the rest, release."""
        start = points[0]
        self.send(pygame.event.Event(pygame.MOUSEBUTTONDOWN, {"pos": start, "button": 1}))
        previous = start
        for point in points[1:]:
            rel = (point[0] - previous[0], point[1] - previous[1])
            self.send(
                pygame.event.Event(
                    pygame.MOUSEMOTION, {"pos": point, "rel": rel, "buttons": (1, 0, 0)}
                )
            )
            previous = point
        self.send(pygame.event.Event(pygame.MOUSEBUTTONUP, {"pos": previous, "button": 1}))
        self.frames()


Script = Callable[[Scene], None]


# -- Per-demo scripts ----------------------------------------------------------
# Only demos that would otherwise photograph as an empty or idle window need one.


def _counter(scene: Scene) -> None:
    for _ in range(3):
        scene.click(scene.button("+ 1"))


def _form(scene: Scene) -> None:
    fields = [w for w in scene.widgets(TextInput) if isinstance(w, TextInput)]
    scene.type_text(fields[0], "Ada Lovelace")
    scene.type_text(fields[1], "ada@example.com")
    scene.app.set_focus(None)  # drop the caret so the shot is not caught mid-blink
    scene.click(scene.button("Submit"))


def _progress_batch(scene: Scene) -> None:
    scene.click(scene.button("Start"))
    # The worker posts progress from a thread; give it time to reach the middle.
    for _ in range(120):
        scene.frames()
        pygame.time.wait(4)


def _custom_widget(scene: Scene) -> None:
    swatches = scene.all_named("Swatch")
    scene.click(swatches[0])
    scene.click(swatches[2])
    scene.hover(swatches[1].rect.center)


def _scrollable_list(scene: Scene) -> None:
    listing = scene.named("ScrollList")
    # MOUSEWHEEL carries no position, so the widget asks where the pointer is.
    pygame.mouse.set_pos(listing.rect.center)
    for _ in range(4):
        scene.send(pygame.event.Event(pygame.MOUSEWHEEL, {"x": 0, "y": -1}))
        scene.frames()
    scene.click_at((listing.rect.centerx, listing.rect.y + 116))
    scene.hover((listing.rect.centerx, listing.rect.y + 200))


def _animation(scene: Scene) -> None:
    scene.frames(90)  # let the balls spread out


def _paint(scene: Scene) -> None:
    canvas = scene.named("PaintCanvas")
    left, top = canvas.rect.x, canvas.rect.y

    def wave(y: int, amplitude: float, cycles: float, steps: int = 90) -> list[tuple[int, int]]:
        """A smooth sine sweep across the canvas — reads as a freehand stroke."""
        width = canvas.rect.width - 120
        return [
            (
                left + 60 + round(width * t / steps),
                y + round(amplitude * math.sin(2 * math.pi * cycles * t / steps)),
            )
            for t in range(steps + 1)
        ]

    radios = [w for w in scene.widgets(Widget) if type(w).__name__ == "RadioButton"]
    slider = scene.first(Slider)

    # Default ink, thin: a gentle wave across the middle.
    scene.drag(wave(top + 250, 60, 1.5))

    # Mint, same width: a tighter wave lower down.
    if len(radios) > 2:
        scene.click(radios[2])
    scene.drag(wave(top + 390, 34, 3.0))

    # Coral, fat brush: a broad sweep across the top.
    if isinstance(slider, Slider):
        slider.value = 20
    if len(radios) > 1:
        scene.click(radios[1])
    scene.drag(wave(top + 110, 42, 0.75))


def _settings_form(scene: Scene) -> None:
    boxes = scene.widgets(Checkbox)
    if boxes and isinstance(boxes[0], Checkbox) and not boxes[0].checked:
        scene.click(boxes[0])


def _theming(scene: Scene) -> None:
    scene.frames(3)  # let the swatch layout settle


def _gallery(scene: Scene) -> None:
    scene.hover(scene.button("Click me").rect.center)


def _opencv_video(scene: Scene) -> None:
    # Wait for the clip to download and start playing, then let a few frames through.
    player = scene.named("VideoPlayer")
    for _ in range(1500):
        scene.frames()
        pygame.time.wait(3)
        if getattr(player, "frames", 0) > 20:
            break


SCRIPTS: dict[str, Script] = {
    "counter": _counter,
    "form": _form,
    "progress_batch": _progress_batch,
    "custom_widget": _custom_widget,
    "scrollable_list": _scrollable_list,
    "animation": _animation,
    "paint": _paint,
    "settings_form": _settings_form,
    "theming": _theming,
    "opencv_video": _opencv_video,
    "gallery": _gallery,
}


# -- Capture -------------------------------------------------------------------


def load(path: Path | None, name: str) -> ModuleType:
    """Import a demo. ``path is None`` means the built-in gallery inside the package."""
    if path is None:
        # _gallery uses relative imports, so it has to come in as part of its package
        # rather than being loaded from a file path.
        module = importlib.import_module("pygame_gui_lib._gallery")
        module.main = module.run_gallery  # pyright: ignore[reportAttributeAccessIssue]
        return module
    spec = importlib.util.spec_from_file_location(f"shot_{name}", path)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def capture(name: str, module: ModuleType, destination: Path) -> tuple[int, int]:
    """Run ``module.main()`` with a stand-in for App.run that saves a PNG instead."""
    size: list[tuple[int, int]] = []

    def fake_run(app: App) -> None:
        app._screen = pygame.display.set_mode(app.size)  # pyright: ignore[reportPrivateUsage]
        app.running = True
        app.root.mount(app)
        scene = Scene(app, module)
        # Auto-sizing widgets only measure up once drawn, so settle the layout first.
        scene.frames(3)
        script = SCRIPTS.get(name)
        if script is not None:
            script(scene)
        scene.frames(2)
        pygame.image.save(app.screen, str(destination))
        size.append(app.screen.get_size())
        app.root.unmount()
        app.running = False

    original = App.run
    App.run = fake_run  # pyright: ignore[reportAttributeAccessIssue]
    try:
        module.main()  # pyright: ignore[reportUnknownMemberType]
    finally:
        App.run = original  # pyright: ignore[reportAttributeAccessIssue]
    return size[0] if size else (0, 0)


def shrink(path: Path, over_kib: int = 120) -> bool:
    """Quantise a large screenshot to 256 colours, if ImageMagick is around.

    Only photographic demos get big — a video frame is ~440 KiB where a flat interface is
    under 20. Quantising cuts that by about two thirds with no visible difference at this
    size: the interface colours are flat enough to survive exactly, and the photo dithers.
    Skipped, harmlessly, when ``convert`` is not installed.
    """
    if path.stat().st_size <= over_kib * 1024:
        return False
    if shutil.which("convert") is None:
        return False
    before = path.stat().st_size
    result = subprocess.run(
        ["convert", str(path), "-strip", "-colors", "256", "-dither", "FloydSteinberg", str(path)],
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        return False
    print(f"        shrunk {before / 1024:.0f} -> {path.stat().st_size / 1024:.0f} KiB")
    return True


def targets(selected: list[str]) -> Iterator[tuple[str, Path | None]]:
    """Yield ``(name, path)`` for each demo to shoot, plus the built-in gallery."""
    for path in sorted(DEMO_DIR.glob("*.py")):
        if not selected or path.stem in selected:
            yield path.stem, path
    if not selected or "gallery" in selected:
        yield "gallery", None


def main() -> int:
    selected = sys.argv[1:]
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    failures = 0
    for name, path in targets(selected):
        destination = OUTPUT_DIR / f"{name}.png"
        module = load(path, name)
        if name == "opencv_video" and getattr(module, "cv2", None) is None:
            print(f"  skip  {name:16s} (OpenCV not installed)")
            continue
        try:
            width, height = capture(name, module, destination)
        except Exception as error:  # noqa: BLE001 - one bad demo shouldn't stop the rest
            failures += 1
            print(f"  FAIL  {name:16s} {type(error).__name__}: {error}")
            continue
        kib = destination.stat().st_size / 1024
        print(f"  ok    {name:16s} {width}x{height}  {kib:6.0f} KiB  -> {destination.name}")
        shrink(destination)

    pygame.quit()
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
