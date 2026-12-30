import threading


class CancelToken:
    """
    Cooperative cancellation. The first `set()` wins; subsequent calls
    do not overwrite the reason. Engines check `is_set()` at safe points
    (between partitions, at chunk boundaries) and raise if set.
    """
    def __init__(self):
        self._event = threading.Event()
        self._reason: str | None = None

    def set(self, reason: str = "cancelled") -> None:
        if not self._event.is_set():
            self._reason = reason
            self._event.set()

    def is_set(self) -> bool:
        return self._event.is_set()

    @property
    def reason(self) -> str | None:
        return self._reason