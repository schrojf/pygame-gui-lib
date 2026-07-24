"""Animation driven by `update(dt)`.

Every widget gets `update(dt)` once per frame with the seconds elapsed since the last one.
Multiplying motion by `dt` keeps speed independent of the frame rate, so the animation
looks the same whether the app runs at 30 or 144 fps.

Run with:  uv run python demo/animation.py
"""

import random

import pygame

from pygame_gui_lib import App, Button, Checkbox, Column, FpsCounter, Label, Row, Slider, Widget


class Bouncer(Widget):
    """A box of balls that bounce off the walls, moving in pixels per second."""

    def __init__(self, rect: tuple[int, int, int, int], count: int = 14) -> None:
        super().__init__(rect)
        self.speed = 1.0
        self.paused = False
        self._balls: list[list[float]] = []
        self.reset(count)

    def reset(self, count: int | None = None) -> None:
        self.request_redraw()
        rng = random.Random()
        total = count if count is not None else len(self._balls)
        self._balls = [
            [
                rng.uniform(self.rect.left + 30, self.rect.right - 30),
                rng.uniform(self.rect.top + 30, self.rect.bottom - 30),
                rng.uniform(-180, 180),
                rng.uniform(-180, 180),
                rng.uniform(8, 22),
            ]
            for _ in range(total)
        ]

    def update(self, dt: float) -> None:
        if self.paused:
            return
        # The app only draws frames that something asked for. This widget moves under its
        # own steam rather than in response to an event, so it has to ask — and while
        # paused it deliberately doesn't, which drops the app to idle CPU use.
        self.request_redraw()
        for ball in self._balls:
            x, y, vx, vy, radius = ball
            x += vx * self.speed * dt
            y += vy * self.speed * dt
            if x - radius < self.rect.left or x + radius > self.rect.right:
                vx = -vx
                x = max(self.rect.left + radius, min(x, self.rect.right - radius))
            if y - radius < self.rect.top or y + radius > self.rect.bottom:
                vy = -vy
                y = max(self.rect.top + radius, min(y, self.rect.bottom - radius))
            ball[0], ball[1], ball[2], ball[3] = x, y, vx, vy

    def draw(self, surface: pygame.Surface) -> None:
        theme = self.theme
        pygame.draw.rect(surface, (28, 31, 40), self.rect, border_radius=theme.radius)
        for index, (x, y, _, _, radius) in enumerate(self._balls):
            color = theme.primary if index % 2 else theme.accent
            pygame.draw.circle(surface, color, (int(x), int(y)), int(radius))
        pygame.draw.rect(surface, theme.border, self.rect, 1, border_radius=theme.radius)


def main() -> None:
    app = App((640, 520), title="Animation")

    app.add(Label("update(dt) animation", (24, 18), font_size=26, bold=True))
    bouncer = app.add(Bouncer((24, 60, 592, 340)))
    app.add(FpsCounter((560, 22)))

    controls = app.add(Column((24, 416), spacing=10))

    speed_row = Row((0, 0), spacing=12, align="center")
    speed_value = Label("1.0x")
    speed_row.add(Label("Speed:"))
    speed_row.add(
        Slider(
            0.0,
            3.0,
            1.0,
            (0, 0, 260, 26),
            step=0.1,
            on_change=lambda v: (setattr(bouncer, "speed", v), setattr(speed_value, "text", f"{v:.1f}x")),
        )
    )
    speed_row.add(speed_value)
    controls.add(speed_row)

    buttons = Row((0, 0), spacing=10, align="center")
    buttons.add(Checkbox("Paused", on_toggle=lambda on: setattr(bouncer, "paused", on)))
    buttons.add(Button("Shuffle", (0, 0, 120, 34), on_click=bouncer.reset))
    controls.add(buttons)

    app.run()


if __name__ == "__main__":
    main()
