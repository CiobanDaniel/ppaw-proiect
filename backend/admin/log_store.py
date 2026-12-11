"""Ultimele evenimente aplicative, păstrate numai în memoria procesului."""

from collections import deque
from datetime import UTC, datetime
import logging
from threading import RLock


class RecentLogHandler(logging.Handler):
    def __init__(self, capacity=300):
        super().__init__(level=logging.INFO)
        self._records = deque(maxlen=capacity)
        self._records_lock = RLock()

    def emit(self, record):
        try:
            item = {
                'time': datetime.fromtimestamp(record.created, UTC).isoformat(),
                'level': record.levelname,
                'source': record.name.removeprefix('uvicorn.error.ppaw.'),
                'message': record.getMessage()[:1000],
            }
            with self._records_lock:
                self._records.append(item)
        except Exception:
            self.handleError(record)

    def snapshot(self):
        with self._records_lock:
            return list(reversed(self._records))


def get_recent_log_handler():
    logger = logging.getLogger('uvicorn.error.ppaw')
    for handler in logger.handlers:
        if isinstance(handler, RecentLogHandler):
            return handler
    handler = RecentLogHandler()
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    return handler


recent_logs = get_recent_log_handler()
