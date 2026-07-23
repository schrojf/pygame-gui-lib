"""Showing images: loading, scaling to fit, and caching the scaled result.

There is no built-in image widget, because how an image should fill its box is an
application decision. `ImageView` below is about forty lines and covers the four choices
you normally want, plus the two things that actually matter in practice:

- **Convert on load.** `surface.convert()` matches the display format; skipping it makes
  every blit slower.
- **Cache the scaled surface.** Rescaling a large photo every frame is the usual reason an
  image viewer feels sluggish, so the result is kept until the inputs change.

Run with:  uv run python demo/images.py
Or point it at your own folder:  uv run python demo/images.py ~/Pictures
"""

import sys
import tempfile
from pathlib import Path

import pygame

from pygame_gui_lib import (
    App,
    Button,
    Checkbox,
    Column,
    Dropdown,
    Label,
    Panel,
    Row,
    Widget,
    get_font,
)

SCALE_MODES = ("Fit", "Fill", "Stretch", "Actual size")
SUFFIXES = {".png", ".jpg", ".jpeg", ".bmp", ".gif"}


class ImageView(Widget):
    """Draws one image inside its rect using the selected scaling mode."""

    def __init__(self, rect: tuple[int, int, int, int]) -> None:
        super().__init__(rect)
        self.mode = "Fit"
        self.smooth = True
        self._source: pygame.Surface | None = None
        self._scaled: pygame.Surface | None = None
        self._key: tuple[int, str, bool, int, int] | None = None

    def set_image(self, surface: pygame.Surface) -> None:
        self._source = surface
        self._scaled = None

    @property
    def source_size(self) -> tuple[int, int]:
        return self._source.get_size() if self._source is not None else (0, 0)

    def _target_size(self) -> tuple[int, int]:
        """The size to scale the source to, for the current mode."""
        image_w, image_h = self.source_size
        box_w, box_h = self.rect.size
        if self.mode == "Stretch":
            return box_w, box_h
        if self.mode == "Actual size":
            return image_w, image_h
        # Fit uses the smaller ratio so the whole image is visible; Fill uses the larger
        # so the box is covered and the overflow is clipped away.
        ratios = (box_w / image_w, box_h / image_h)
        scale = min(ratios) if self.mode == "Fit" else max(ratios)
        return max(1, round(image_w * scale)), max(1, round(image_h * scale))

    def _prepare(self) -> pygame.Surface | None:
        """Return the scaled surface, rebuilding it only when something changed."""
        if self._source is None:
            return None
        target = self._target_size()
        key = (id(self._source), self.mode, self.smooth, *target)
        if key != self._key or self._scaled is None:
            if target == self.source_size:
                self._scaled = self._source  # nothing to do at 1:1
            else:
                resize = pygame.transform.smoothscale if self.smooth else pygame.transform.scale
                self._scaled = resize(self._source, target)
            self._key = key
        return self._scaled

    def draw(self, surface: pygame.Surface) -> None:
        pygame.draw.rect(surface, (24, 26, 33), self.rect, border_radius=self.theme.radius)
        image = self._prepare()

        previous_clip = surface.get_clip()
        surface.set_clip(self.rect)  # keeps Fill and Actual size from spilling out
        if image is None:
            label = get_font(18).render("No image", True, self.theme.text_muted)
            surface.blit(label, label.get_rect(center=self.rect.center))
        else:
            surface.blit(image, image.get_rect(center=self.rect.center))
        surface.set_clip(previous_clip)

        pygame.draw.rect(surface, self.theme.border, self.rect, 1, border_radius=self.theme.radius)


def make_sample_images(directory: Path) -> list[Path]:
    """Write a few images with different aspect ratios, so the modes differ visibly."""
    shapes = [("wide", (640, 260)), ("square", (420, 420)), ("tall", (280, 560))]
    paths: list[Path] = []
    for index, (name, (width, height)) in enumerate(shapes):
        surface = pygame.Surface((width, height))
        for y in range(0, height, 8):  # a vertical gradient
            shade = 40 + int(150 * y / height)
            pygame.draw.rect(surface, (shade, 60 + index * 50, 200 - index * 60), (0, y, width, 8))
        pygame.draw.circle(surface, (250, 250, 250), (width // 2, height // 2), min(width, height) // 4, 6)
        label = get_font(28, bold=True).render(f"{name} {width}x{height}", True, (255, 255, 255))
        surface.blit(label, label.get_rect(center=(width // 2, height // 2)))
        path = directory / f"{index}_{name}.png"
        pygame.image.save(surface, str(path))
        paths.append(path)
    return paths


def find_images(directory: Path) -> list[Path]:
    return sorted(p for p in directory.iterdir() if p.is_file() and p.suffix.lower() in SUFFIXES)


def main() -> None:
    app = App((900, 620), title="Showing images")

    view = app.add(ImageView((24, 70, 560, 500)))
    app.add(Label("Showing images", (24, 20), font_size=28, bold=True))
    app.add(Panel((608, 0, 292, 620), color=(30, 33, 41), radius=0))
    sidebar = app.add(Column((632, 24), spacing=12))

    name_label = Label("", font_size=15)
    size_label = Label("", font_size=15)

    paths: list[Path] = []
    index = 0
    temp_dir: tempfile.TemporaryDirectory[str] | None = None

    def show(new_index: int) -> None:
        nonlocal index
        if not paths:
            return
        index = new_index % len(paths)
        path = paths[index]
        # convert() matches the display format and makes later blits much cheaper.
        view.set_image(pygame.image.load(str(path)).convert())
        name_label.text = f"{index + 1}/{len(paths)}  {path.name}"
        size_label.text = f"source {view.source_size[0]} x {view.source_size[1]} px"

    class Loader(Widget):
        """Loads the images once the display exists, which image.load requires."""

        def on_mount(self) -> None:
            nonlocal paths, temp_dir
            argument = Path(sys.argv[1]) if len(sys.argv) > 1 else None
            if argument is not None and argument.is_dir() and find_images(argument):
                paths = find_images(argument)
            else:
                temp_dir = tempfile.TemporaryDirectory()  # kept alive for the run
                paths = make_sample_images(Path(temp_dir.name))
            show(0)

    sidebar.add(Label("Image", font_size=18, bold=True))
    sidebar.add(name_label)
    sidebar.add(size_label)

    navigation = Row((0, 0), spacing=8)
    navigation.add(Button("< Prev", (0, 0, 118, 36), on_click=lambda: show(index - 1)))
    navigation.add(Button("Next >", (0, 0, 118, 36), on_click=lambda: show(index + 1)))
    sidebar.add(navigation)

    sidebar.add(Label("Scaling", font_size=18, bold=True))
    sidebar.add(
        Dropdown(
            list(SCALE_MODES),
            (0, 0, 244, 36),
            on_change=lambda mode: setattr(view, "mode", mode),
        )
    )
    sidebar.add(
        Checkbox(
            "Smooth scaling",
            checked=True,
            on_toggle=lambda on: setattr(view, "smooth", on),
        )
    )
    sidebar.add(Label("Fit shows all of it.", font_size=14))
    sidebar.add(Label("Fill covers the box, cropping.", font_size=14))
    sidebar.add(Label("Stretch ignores aspect ratio.", font_size=14))
    sidebar.add(Label("Actual size never scales.", font_size=14))

    app.add(Loader())
    app.run()


if __name__ == "__main__":
    main()
