"""Unit tests for thread-safe TTL cache."""

import sys
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from agentguard.infrastructure.cache import TTLCache


class TestTTLCache(unittest.TestCase):
    def test_set_get_and_expiry(self):
        cache = TTLCache(default_ttl=1, max_size=2)
        cache.set("k1", {"ok": True}, ttl=0.05)
        self.assertEqual(cache.get("k1"), {"ok": True})
        time.sleep(0.08)
        self.assertIsNone(cache.get("k1"))

    def test_eviction_at_max_size(self):
        cache = TTLCache(default_ttl=60, max_size=2)
        cache.set("a", 1)
        cache.set("b", 2)
        cache.set("c", 3)
        self.assertIsNone(cache.get("a"))
        self.assertEqual(cache.get("b"), 2)
        self.assertEqual(cache.get("c"), 3)


if __name__ == "__main__":
    unittest.main()
