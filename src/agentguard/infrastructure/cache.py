"""Thread-safe in-memory TTL cache to respect GitHub API rate limits."""

from __future__ import annotations
import threading
import time
from typing import Any, Dict, Optional, Tuple


class TTLCache:
    """Simple thread-safe key-value cache with per-entry expiration."""

    def __init__(self, default_ttl: int = 120, max_size: int = 256) -> None:
        self._default_ttl = default_ttl
        self._max_size = max_size
        self._store: Dict[str, Tuple[float, Any]] = {}
        self._lock = threading.Lock()

    def get(self, key: str) -> Optional[Any]:
        now = time.monotonic()
        with self._lock:
            entry = self._store.get(key)
            if entry is None:
                return None
            expires_at, value = entry
            if now >= expires_at:
                del self._store[key]
                return None
            return value

    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        ttl_sec = self._default_ttl if ttl is None else ttl
        expires_at = time.monotonic() + ttl_sec
        with self._lock:
            if len(self._store) >= self._max_size and key not in self._store:
                # Evict oldest inserted key
                oldest_key = next(iter(self._store))
                del self._store[oldest_key]
            self._store[key] = (expires_at, value)

    def clear(self) -> None:
        with self._lock:
            self._store.clear()

    def stats(self) -> Dict[str, int]:
        now = time.monotonic()
        with self._lock:
            active = sum(1 for exp, _ in self._store.values() if exp > now)
            return {"active_entries": active, "max_size": self._max_size}
