"""Output filtering and per-client rate limiting for the public API."""

import re
import time
from collections import defaultdict, deque
from functools import lru_cache
from threading import Lock

from django.conf import settings

REFUSAL = "I will not say that. Ask me about beets, Schrute Farms, or why Jim is wrong."


@lru_cache(maxsize=1)
def _blocklist():
    try:
        lines = settings.BLOCKLIST_PATH.read_text().splitlines()
    except FileNotFoundError:
        return None
    words = [line.strip() for line in lines if line.strip() and not line.startswith("#")]
    if not words:
        return None
    return re.compile(r"\b(?:" + "|".join(re.escape(w) for w in words) + r")\b", re.IGNORECASE)


def clear_blocklist_cache():
    _blocklist.cache_clear()


def is_blocked(text):
    pattern = _blocklist()
    return bool(pattern and pattern.search(text))


def filter_answer(text):
    """Return (text, blocked): a blocked answer is swapped for a fixed in-character refusal."""
    if is_blocked(text):
        return REFUSAL, True
    return text, False


class RateLimiter:
    """Sliding window per client. In memory, so each worker process counts on its own."""

    def __init__(self):
        self.hits = defaultdict(deque)
        self.lock = Lock()

    def allow(self, client, limit, window, now=None):
        if limit <= 0:
            return True
        now = time.monotonic() if now is None else now
        with self.lock:
            recent = self.hits[client]
            while recent and now - recent[0] >= window:
                recent.popleft()
            if len(recent) >= limit:
                return False
            recent.append(now)
            return True

    def reset(self):
        with self.lock:
            self.hits.clear()


limiter = RateLimiter()


def client_id(request):
    """The caller's address. Behind a proxy, trust X-Forwarded-For only if it is yours."""
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
    if settings.PRODUCTION and forwarded:
        return forwarded.split(",")[-1].strip()
    return request.META.get("REMOTE_ADDR", "unknown")
