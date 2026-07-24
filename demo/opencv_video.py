"""Showing OpenCV frames in the GUI: video decode, live filters, and the source boundary.

OpenCV hands you frames as BGR numpy arrays. Getting one onto the screen efficiently is
the whole trick, and it is three lines once you know them:

    frame = cv2.resize(frame, (w, h))                            # ~10x faster than pygame
    surface = pygame.image.frombuffer(frame.data, (w, h), "BGR")  # no copy, no cvtColor
    surface = surface.convert()                                   # match display, drop alias

Everything reaches the widget through `FrameSource.read()`, which returns a BGR array or
`None`. That one method is the entire boundary. This demo implements it with
`cv2.VideoCapture` over a downloaded clip, but an RTSP camera
(`cv2.VideoCapture("rtsp://...")`), an ffmpeg subprocess writing raw frames to a pipe, or a
YOLO step that draws boxes onto the frame before returning it all satisfy the same contract
without `VideoPlayer` changing at all.

Note how little the app redraws: the clip is 30 fps inside a 60 fps app, so `VideoPlayer`
asks for a repaint only when a frame is actually decoded — about half the frames — and
nothing at all while paused. See docs/architecture.md#redrawing.

OpenCV is optional. Without it the demo still runs and explains what is missing:

    uv run --with opencv-python python demo/opencv_video.py

Run with:  uv run python demo/opencv_video.py
"""

import queue
import tempfile
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

import pygame

from pygame_gui_lib import (
    App,
    Button,
    Checkbox,
    Column,
    Label,
    Panel,
    ProgressBar,
    Widget,
    render_text,
    spacer,
)

try:
    import cv2
except ImportError:  # degrade to an explanation rather than failing to start
    cv2 = None

# Big Buck Bunny (c) 2008 Blender Foundation, CC-BY 3.0 — https://peach.blender.org
# A 10-second, ~1 MB, 640x360 clip; small enough to fetch on demand.
VIDEO_URL = (
    "https://test-videos.co.uk/vids/bigbuckbunny/mp4/h264/360/Big_Buck_Bunny_360_10s_1MB.mp4"
)
CACHE_DIR = Path(tempfile.gettempdir()) / "pygame-gui-lib-demo"
VIDEO_PATH = CACHE_DIR / "big_buck_bunny_360.mp4"
USER_AGENT = "pygame-gui-lib-demo/1.0"

FILTERS = ("Blur", "Grayscale", "Edges", "Invert")


# -- Where frames come from ---------------------------------------------------


class FrameSource:
    """The boundary between "something that produces frames" and the GUI.

    Implement `read()` and the widget can display it. Returning a BGR numpy array (what
    every OpenCV call already gives you) or `None` when no frame is ready is the whole
    contract — deliberately small, so a camera, a pipe, or a model's annotated output all
    fit behind it.
    """

    size: tuple[int, int] = (0, 0)
    fps: float = 30.0

    def read(self):
        """Return the next frame as a BGR array, or None if there isn't one."""
        raise NotImplementedError

    def close(self) -> None:
        """Release whatever the source holds. Always called on unmount."""


class VideoFile(FrameSource):
    """Decodes a video file with `cv2.VideoCapture`, looping back to the start at the end.

    Swapping the path for `"rtsp://user:pass@camera/stream"` is all it takes to read an IP
    camera instead — `VideoCapture` accepts a URL, and nothing above here changes.
    """

    def __init__(self, path: Path) -> None:
        self.capture = cv2.VideoCapture(str(path))
        if not self.capture.isOpened():
            raise OSError(f"OpenCV could not open {path}")
        self.size = (
            int(self.capture.get(cv2.CAP_PROP_FRAME_WIDTH)),
            int(self.capture.get(cv2.CAP_PROP_FRAME_HEIGHT)),
        )
        # A malformed file can report 0 fps; fall back rather than divide by zero later.
        self.fps = self.capture.get(cv2.CAP_PROP_FPS) or 30.0

    def read(self):
        ok, frame = self.capture.read()
        if not ok:
            self.capture.set(cv2.CAP_PROP_POS_FRAMES, 0)  # loop the clip
            ok, frame = self.capture.read()
        return frame if ok else None

    def close(self) -> None:
        self.capture.release()


def apply_filters(frame, enabled: set[str]):
    """Run the enabled filters, in a fixed order. Pure OpenCV — no pygame in sight.

    This is the seam where a YOLO pass would slot in: run the model, draw boxes onto the
    frame with `cv2.rectangle`, return it. The display path neither knows nor cares.
    """
    out = frame
    if "Blur" in enabled:
        out = cv2.GaussianBlur(out, (9, 9), 0)
    if "Edges" in enabled:
        # Canny takes one channel and returns one, so convert on the way in and out.
        gray = cv2.cvtColor(out, cv2.COLOR_BGR2GRAY)
        out = cv2.cvtColor(cv2.Canny(gray, 80, 160), cv2.COLOR_GRAY2BGR)
    elif "Grayscale" in enabled:
        out = cv2.cvtColor(cv2.cvtColor(out, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR)
    if "Invert" in enabled:
        out = cv2.bitwise_not(out)
    return out


# -- Fetching the sample clip -------------------------------------------------


class Download:
    """Fetches the sample video on a daemon thread, reporting progress through a queue.

    Same shape as `demo/progress_batch.py`: the worker only ever puts messages on a queue,
    and the GUI thread drains it. No widget is touched from the thread.
    """

    def __init__(self, url: str, target: Path) -> None:
        self.url = url
        self.target = target
        self.messages: queue.Queue[tuple[str, object]] = queue.Queue()
        self._cancel = threading.Event()
        self._thread: threading.Thread | None = None

    @property
    def running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def start(self) -> None:
        if self.running:
            return
        self._cancel.clear()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def cancel(self) -> None:
        self._cancel.set()

    def _run(self) -> None:
        part = self.target.with_name(self.target.name + ".part")
        try:
            self.target.parent.mkdir(parents=True, exist_ok=True)
            # Many hosts reject urllib's default "Python-urllib/x.y" agent outright (this
            # one answers 403), so identify the demo honestly instead of going unnamed.
            request = urllib.request.Request(  # noqa: S310
                self.url, headers={"User-Agent": USER_AGENT}
            )
            with urllib.request.urlopen(request, timeout=20) as response:  # noqa: S310
                total = int(response.headers.get("content-length") or 0)
                received = 0
                with part.open("wb") as out:
                    while not self._cancel.is_set():
                        chunk = response.read(64 * 1024)
                        if not chunk:
                            break
                        out.write(chunk)
                        received += len(chunk)
                        self.messages.put(("progress", (received, total)))
            if self._cancel.is_set():
                part.unlink(missing_ok=True)
                self.messages.put(("cancelled", None))
                return
            # Rename only once the bytes are all there, so an interrupted run can never
            # leave a truncated file that looks complete on the next start.
            part.replace(self.target)
            self.messages.put(("ready", self.target))
        except (urllib.error.URLError, OSError, TimeoutError) as error:
            part.unlink(missing_ok=True)
            self.messages.put(("failed", str(error)))


# -- The widget ---------------------------------------------------------------


class VideoPlayer(Widget):
    """Draws the current frame, scaled to fit, and paces decoding to the source's rate."""

    padding = 10

    def __init__(self, rect: tuple[int, int, int, int]) -> None:
        super().__init__(rect)
        self.source: FrameSource | None = None
        self.filters: set[str] = set()
        self.paused = False
        self.message = "No video loaded."
        self.decode_ms = 0.0
        self.filter_ms = 0.0
        self.frames = 0
        self._surface: pygame.Surface | None = None
        self._due = 0.0

    # -- Source management ----------------------------------------------------

    def set_source(self, source: FrameSource) -> None:
        self.close()
        self.source = source
        self._due = 0.0
        self.frames = 0
        self.request_redraw()

    def close(self) -> None:
        if self.source is not None:
            self.source.close()
            self.source = None

    def on_unmount(self) -> None:
        # Releasing the capture matters more for a camera than a file: leaving an RTSP
        # connection open outlives the window.
        self.close()

    # -- Input ----------------------------------------------------------------

    def on_mouse_down(self, pos: tuple[int, int], button: int) -> bool:
        if button == 1 and self.source is not None:
            self.paused = not self.paused
            self.request_redraw()
            return True
        return False

    # -- Frame pump -----------------------------------------------------------

    def update(self, dt: float) -> None:
        if self.source is None or self.paused:
            return  # paused costs nothing: no decode, no redraw request

        # Decode at the clip's own rate rather than the app's, so a 30 fps video in a
        # 60 fps window decodes 30 times a second and asks for 30 repaints, not 60.
        self._due -= dt
        if self._due > 0:
            return
        interval = 1.0 / self.source.fps
        self._due += interval
        if self._due < 0:  # fell behind (a stall, or the very first frame): resync
            self._due = interval

        started = time.perf_counter()
        frame = self.source.read()
        if frame is None:
            self.message = "The source returned no frame."
            self.source = None
            self.request_redraw()
            return
        decoded = time.perf_counter()
        if self.filters:
            frame = apply_filters(frame, self.filters)
        filtered = time.perf_counter()

        self._surface = self._to_surface(frame)
        self.decode_ms = (decoded - started) * 1000
        self.filter_ms = (filtered - decoded) * 1000
        self.frames += 1
        # The one reason this app repaints while a video plays.
        self.request_redraw()

    def _to_surface(self, frame) -> pygame.Surface:
        """BGR array -> display-ready Surface, scaled to fit."""
        target = self._fit((frame.shape[1], frame.shape[0]))
        # Let OpenCV do the scaling: cv2.resize is about ten times faster than
        # pygame.transform.smoothscale for the same result.
        scaled = cv2.resize(frame, target, interpolation=cv2.INTER_AREA)
        # "BGR" is accepted directly, so no cvtColor is needed, and passing the array's
        # buffer avoids a copy. The catch: the surface then *aliases* the array's memory,
        # so convert() earns its keep twice over — it matches the display format (blits
        # get ~3x faster) and hands back a surface that owns its own pixels.
        return pygame.image.frombuffer(scaled.data, target, "BGR").convert()

    def _fit(self, size: tuple[int, int]) -> tuple[int, int]:
        """Largest size fitting inside the rect that keeps the aspect ratio."""
        width, height = size
        box_w = max(1, self.rect.width - 2 * self.padding)
        box_h = max(1, self.rect.height - 2 * self.padding)
        scale = min(box_w / width, box_h / height)
        return max(1, round(width * scale)), max(1, round(height * scale))

    # -- Drawing --------------------------------------------------------------

    def draw(self, surface: pygame.Surface) -> None:
        theme = self.theme
        pygame.draw.rect(surface, (16, 18, 24), self.rect, border_radius=theme.radius)

        if self._surface is not None:
            surface.blit(self._surface, self._surface.get_rect(center=self.rect.center))
            if self.paused:
                self._draw_paused(surface)
        else:
            self._draw_message(surface)

        pygame.draw.rect(surface, theme.border, self.rect, 1, border_radius=theme.radius)

    def _draw_message(self, surface: pygame.Surface) -> None:
        lines = self.message.split("\n")
        line_height = 26
        top = self.rect.centery - (len(lines) - 1) * line_height // 2
        for index, line in enumerate(lines):
            color = self.theme.text if index == 0 else self.theme.text_muted
            text = render_text(line, 17, self.theme.font_name, color=color)
            surface.blit(text, text.get_rect(center=(self.rect.centerx, top + index * line_height)))

    def _draw_paused(self, surface: pygame.Surface) -> None:
        badge = pygame.Rect(0, 0, 92, 30)
        badge.topright = (self.rect.right - 12, self.rect.top + 12)
        pygame.draw.rect(surface, (0, 0, 0), badge, border_radius=6)
        text = render_text("PAUSED", 15, self.theme.font_name, color=(255, 255, 255))
        surface.blit(text, text.get_rect(center=badge.center))


# -- Wiring -------------------------------------------------------------------


def main() -> None:
    app = App((980, 640), title="OpenCV video")

    app.add(Label("OpenCV frames", (24, 20), font_size=28, bold=True))
    status = app.add(Label("", (24, 56), font_size=15))
    # Sized close to the clip's 16:9 so there is little letterboxing to look at.
    player = app.add(VideoPlayer((24, 86, 664, 394)))
    progress = app.add(ProgressBar((24, 500, 664, 20), show_text=False))
    progress.visible = False
    stats = app.add(Label("", (24, 532), font_size=14, color=(150, 156, 172)))

    app.add(Panel((712, 0, 268, 640), color=(30, 33, 41), radius=0))
    sidebar = app.add(Column((736, 24), spacing=11))
    sidebar.add(Label("Filters", font_size=19, bold=True))

    def set_filter(name: str, on: bool) -> None:
        if on:
            player.filters.add(name)
        else:
            player.filters.discard(name)
        # Filters change what the *current* frame should look like, so repaint even if
        # the video is paused. (Clicking a checkbox is an event, so this is already
        # covered — it is here to make the intent obvious.)
        player.request_redraw()

    filter_boxes = [
        sidebar.add(Checkbox(name, on_toggle=lambda on, n=name: set_filter(n, on)))
        for name in FILTERS
    ]
    sidebar.add(Label("Edges implies grayscale.", font_size=13))

    sidebar.add(spacer(height=10))
    sidebar.add(Label("Playback", font_size=19, bold=True))
    play_button = sidebar.add(Button("Pause", (0, 0, 220, 38)))
    sidebar.add(Label("Or click the video.", font_size=13))

    sidebar.add(spacer(height=10))
    sidebar.add(Label("Source", font_size=19, bold=True))
    source_label = sidebar.add(Label("", font_size=13))
    sidebar.add(Label("Any FrameSource works:", font_size=13))
    sidebar.add(Label("file, RTSP, ffmpeg pipe,", font_size=13))
    sidebar.add(Label("or YOLO output.", font_size=13))

    download = Download(VIDEO_URL, VIDEO_PATH)

    def refresh_controls() -> None:
        playable = player.source is not None
        play_button.enabled = playable
        play_button.text = "Play" if player.paused else "Pause"
        for box in filter_boxes:
            box.enabled = playable

    def toggle_pause() -> None:
        player.paused = not player.paused
        refresh_controls()

    play_button.clicked.connect(toggle_pause)

    def open_video(path: Path) -> None:
        try:
            source = VideoFile(path)
        except OSError as error:
            status.text = "Could not open the video."
            player.message = f"OpenCV could not open the file.\n{error}"
            return
        player.set_source(source)
        width, height = source.size
        status.text = f"Playing Big Buck Bunny — {width}x{height} at {source.fps:.0f} fps."
        source_label.text = f"{path.name}"
        refresh_controls()

    class Driver(Widget):
        """Starts the download once the app is running and drains its queue each frame."""

        def on_mount(self) -> None:
            if cv2 is None:
                player.message = (
                    "OpenCV is not installed.\n"
                    "Everything else in this demo still works;\n"
                    "only the frames are missing. Install it with:\n"
                    "uv run --with opencv-python python demo/opencv_video.py"
                )
                status.text = "OpenCV not found — showing the fallback."
                source_label.text = "none"
                refresh_controls()
                return
            if VIDEO_PATH.exists():
                status.text = "Using the cached clip."
                open_video(VIDEO_PATH)
                return
            player.message = "Downloading Big Buck Bunny..."
            status.text = "Downloading the sample clip (about 1 MB)."
            progress.visible = True
            download.start()

        def on_unmount(self) -> None:
            download.cancel()

        def update(self, dt: float) -> None:
            while True:
                try:
                    kind, value = download.messages.get_nowait()
                except queue.Empty:
                    break
                self._handle(kind, value)
            self._update_stats()

        def _handle(self, kind: str, value: object) -> None:
            if kind == "progress":
                received, total = value
                progress.maximum = total or 1
                progress.value = received
                return
            progress.visible = False
            if kind == "ready":
                open_video(VIDEO_PATH)
            elif kind == "failed":
                status.text = "Download failed."
                player.message = f"Could not download the sample clip.\n{value}"
            else:
                status.text = "Download cancelled."

        def _update_stats(self) -> None:
            if player.source is None:
                stats.text = ""
                return
            app_fps = self.app.clock.get_fps() if self.app is not None else 0.0
            stats.text = (
                f"decode {player.decode_ms:4.1f} ms   "
                f"filters {player.filter_ms:4.1f} ms   "
                f"{player.frames} frames decoded   "
                f"loop {app_fps:.0f} fps"
            )

    refresh_controls()
    app.add(Driver())
    app.run()


if __name__ == "__main__":
    main()
