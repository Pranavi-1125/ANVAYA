from collections import defaultdict
from threading import Lock


class Metrics:
    def __init__(self):
        self._values: dict[str, list[float]] = defaultdict(list)
        self._lock = Lock()

    def record(self, name: str, value: float) -> None:
        with self._lock:
            self._values[name].append(value)

    def snapshot(self) -> dict[str, float]:
        with self._lock:
            return {
                name: sum(values) / len(values)
                for name, values in self._values.items()
            }
