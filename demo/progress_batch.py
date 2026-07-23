"""Background work with a progress bar and a cancel button.

Shows the pattern for anything slow: run it on a worker thread, post results to a queue,
and drain that queue from a widget's `update`. The UI never blocks, so the frame rate
stays smooth and Cancel stays responsive while the job runs.

Run with:  uv run python demo/progress_batch.py
"""

import queue
import threading
import time

from pygame_gui_lib import App, Button, Column, Label, ProgressBar, Widget

TOTAL_ITEMS = 40


class Job:
    """Runs fake work on a daemon thread, reporting progress through a queue."""

    def __init__(self) -> None:
        self.messages: queue.Queue[tuple[str, int]] = queue.Queue()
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
        for done in range(1, TOTAL_ITEMS + 1):
            if self._cancel.is_set():
                self.messages.put(("cancelled", done - 1))
                return
            time.sleep(0.08)  # stand-in for real work
            self.messages.put(("progress", done))
        self.messages.put(("done", TOTAL_ITEMS))


class Pump(Widget):
    """Zero-sized widget that drains the job's queue once per frame."""

    def __init__(self, job: Job, on_message) -> None:
        super().__init__((0, 0, 0, 0))
        self.job = job
        self.on_message = on_message

    def update(self, dt: float) -> None:
        while True:
            try:
                kind, value = self.job.messages.get_nowait()
            except queue.Empty:
                return
            self.on_message(kind, value)


def main() -> None:
    app = App((520, 300), title="Background job")
    job = Job()

    column = app.add(Column((28, 28), spacing=14))
    column.add(Label("Batch job", font_size=28, bold=True))
    status = column.add(Label("Idle. Press Start."))
    bar = column.add(ProgressBar((0, 0, 440, 24), maximum=TOTAL_ITEMS))
    bar.text = f"0 / {TOTAL_ITEMS}"

    start_button = column.add(Button("Start", (0, 0, 150, 42)))
    cancel_button = column.add(Button("Cancel", (0, 0, 150, 42)))
    cancel_button.enabled = False

    def set_running(running: bool) -> None:
        start_button.enabled = not running
        cancel_button.enabled = running

    def on_start() -> None:
        bar.value = 0
        bar.text = f"0 / {TOTAL_ITEMS}"
        status.text = "Working..."
        set_running(True)
        job.start()

    def on_message(kind: str, value: int) -> None:
        bar.value = value
        bar.text = f"{value} / {TOTAL_ITEMS}"
        if kind == "progress":
            return
        status.text = "Finished." if kind == "done" else f"Cancelled after {value}."
        set_running(False)

    start_button.clicked.connect(on_start)
    cancel_button.clicked.connect(job.cancel)
    app.add(Pump(job, on_message))

    app.run()


if __name__ == "__main__":
    main()
