"""Show that a long operation is still running."""

import threading
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager

from publisher_library.constants import PROGRESS_SECONDS

# The info method of the publisher's own logger: takes a message and its context as keywords.
Log = Callable[..., None]


@contextmanager
def report_progress(log: Log, message: str, *, file: str) -> Iterator[None]:
    """Log the start of a blocking operation and, while it runs, the elapsed time."""
    started = time.monotonic()
    stop = threading.Event()

    def report() -> None:
        while not stop.wait(PROGRESS_SECONDS):
            log(f"{message}, still running", file=file, seconds=int(time.monotonic() - started))

    log(message, file=file)
    thread = threading.Thread(target=report, daemon=True)
    thread.start()
    try:
        yield
    finally:
        stop.set()
        thread.join()
