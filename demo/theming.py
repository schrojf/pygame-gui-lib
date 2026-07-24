"""Restyling everything at once: built-in themes, live switching, and colour palettes.

Two different colour jobs live here, and mixing them up is the usual mistake:

- A **`Theme`** styles the *interface* — one background, one text colour, one primary.
  Every widget reads its colours from the app's theme, so assigning `app.theme` restyles
  the whole window on the next frame.
- A **palette** gives you *N distinct colours* for N things — detection classes, annotation
  labels, plot series. Those are not theme colours; their job is to stay apart from each
  other, which is what `pygame_gui_lib.palette` is for.

Click the theme buttons and watch the widgets change. The swatches deliberately do not:
category colours are data, not styling.

Run with:  uv run python demo/theming.py
"""

import pygame

from pygame_gui_lib import (
    THEMES,
    App,
    Button,
    Checkbox,
    Column,
    Label,
    Panel,
    Row,
    Slider,
    Widget,
    palette,
    render_text,
)


class Swatches(Widget):
    """A labelled strip of colours from one palette."""

    def __init__(self, name: str, colors: palette.Palette, pos: tuple[int, int]) -> None:
        super().__init__((pos[0], pos[1], 330, 46))
        self.name = name
        self.colors = colors

    def draw(self, surface: pygame.Surface) -> None:
        theme = self.theme
        # Only the caption follows the theme; the swatches are the palette's own colours.
        caption = render_text(self.name, 14, theme.font_name, color=theme.text_muted)
        surface.blit(caption, (self.rect.x, self.rect.y))

        strip = pygame.Rect(self.rect.x, self.rect.y + 20, self.rect.width, 24)
        cell = strip.width / len(self.colors)
        for index, color in enumerate(self.colors):
            box = pygame.Rect(round(strip.x + index * cell), strip.y, round(cell) + 1, strip.height)
            pygame.draw.rect(surface, color, box)
        pygame.draw.rect(surface, theme.border, strip, width=1)


def main() -> None:
    app = App((780, 700), title="Theming and palettes")

    app.add(Label("Theming", (24, 20), font_size=30, bold=True))
    current = app.add(Label("", (24, 58), font_size=15))

    # -- Theme picker ---------------------------------------------------------
    # App.theme can be reassigned while the app runs; every widget re-reads its colours
    # on the next frame, and the window background follows the theme too.
    row = app.add(Row((24, 88), spacing=8))

    def use(name: str) -> None:
        app.theme = THEMES[name]
        current.text = f"{name} — every widget below re-read its colours."

    for name in THEMES:
        row.add(Button(name, (0, 0, 176, 38), on_click=lambda n=name: use(n)))

    # -- Themed widgets -------------------------------------------------------
    panel = app.add(Panel((24, 142, 732, 190), border_width=1))
    left = panel.add(Column((44, 164), spacing=14))
    left.add(Button("Primary button", (0, 0, 220, 44)))
    left.add(Checkbox("A themed checkbox", checked=True))
    left.add(Slider(0, 100, 40, (0, 0, 300, 28), step=1))

    right = panel.add(Column((410, 166), spacing=10))
    right.add(Label("Heading", font_size=22, bold=True))
    right.add(Label("Body text is theme.text."))
    # A per-widget colour wins over the theme — which is why this one stays put while
    # everything around it restyles.
    right.add(Label("This one overrides its colour.", font_size=15, color=(226, 122, 92)))
    right.add(Label("Nothing else hard-codes a colour.", font_size=15))

    # -- Palettes -------------------------------------------------------------
    app.add(Label("Palettes", (24, 352), font_size=22, bold=True))
    app.add(
        Label(
            "N colours for N things. These stay put when the theme changes.",
            (24, 384),
            font_size=15,
        )
    )

    for index, (name, colors) in enumerate(palette.ALL.items()):
        app.add(Swatches(name, colors, (24, 416 + index * 54)))

    notes = app.add(Column((396, 416), spacing=9))
    notes.add(Label("palette.for_index(class_id)", font_size=15, bold=True))
    notes.add(Label("a stable colour per class, wraps safely", font_size=14))
    notes.add(Label("palette.sample(0.0 - 1.0)", font_size=15, bold=True))
    notes.add(Label("walks a sequential ramp for a score", font_size=14))
    notes.add(Label("palette.as_bgr(color)", font_size=15, bold=True))
    notes.add(Label("hands it to OpenCV the right way round", font_size=14))

    use("Dark")
    app.run()


if __name__ == "__main__":
    main()
