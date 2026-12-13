"""A thread-safe, replayable log of run console events."""

from __future__ import annotations

import json
import threading
import time
from pathlib import Path


class EventLog:
    """Numbered events ``{"id", "t", "kind", "data"}``; ids start at 1.

    ``t`` is seconds since the log was created. Readers ask for what came
    after an id, so a browser that reconnects can replay from where it stopped.
    """

    def __init__(self, clock=time.monotonic):
        self._clock = clock
        self._started = clock()
        self._events: list[dict] = []
        self._closed = False
        self._cond = threading.Condition()

    def now(self) -> float:
        """Seconds since the log started."""
        return self._clock() - self._started

    def append(self, kind: str, data: dict) -> int | None:
        """Add an event; once the log is closed, late events are dropped (returns None)."""
        with self._cond:
            if self._closed:
                return None
            event = {"id": len(self._events) + 1, "t": round(self.now(), 3),
                     "kind": kind, "data": data}
            self._events.append(event)
            self._cond.notify_all()
            return event["id"]

    def since(self, after_id: int) -> list[dict]:
        with self._cond:
            return list(self._events[max(after_id, 0):])

    def wait(self, after_id: int, timeout: float) -> list[dict]:
        """Events after ``after_id``, waiting up to ``timeout`` seconds for one.

        Returns early, possibly empty, once the log is closed.
        """
        deadline = time.monotonic() + timeout
        with self._cond:
            while len(self._events) <= max(after_id, 0) and not self._closed:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    break
                self._cond.wait(remaining)
            return list(self._events[max(after_id, 0):])

    def close(self) -> None:
        with self._cond:
            self._closed = True
            self._cond.notify_all()

    @property
    def closed(self) -> bool:
        return self._closed

    def write_jsonl(self, path: Path) -> None:
        with self._cond:
            lines = [json.dumps(event, ensure_ascii=False, default=str) for event in self._events]
        Path(path).write_text("".join(line + "\n" for line in lines), encoding="utf-8")

    @classmethod
    def read_jsonl(cls, path: Path) -> EventLog:
        log = cls()
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            if line.strip():
                log._events.append(json.loads(line))
        log._closed = True
        return log
