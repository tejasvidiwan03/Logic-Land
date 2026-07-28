"""Simple monotonic stopwatch used to measure generation response times."""
import time
from contextlib import contextmanager


class Stopwatch:
    def __init__(self):
        self._start = time.monotonic()

    def elapsed_ms(self) -> int:
        return int((time.monotonic() - self._start) * 1000)


@contextmanager
def stopwatch():
    sw = Stopwatch()
    yield sw
