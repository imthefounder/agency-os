"""Token buckets, so a wide run is fast without being rude.

Thirty agents on one brief means thirty simultaneous HTTP calls. Most providers
answer that with a 429 and a long face. This module keeps a bucket per provider
and a global ceiling, hands out tokens under a lock, and cools a provider down
when it pushes back - all without a busy loop, so an idle workplace costs no CPU.
"""
from __future__ import annotations

import threading
import time

# Friendly defaults: comfortably inside the free tiers of the usual suspects.
DEFAULT_RATE = 6.0          # calls per second, per provider
DEFAULT_BURST = 12          # how much slack a quiet second may bank
DEFAULT_GLOBAL = 24.0       # calls per second across every provider


class RateLimiter(object):
    """A token bucket per lane, plus one global bucket in front of them."""

    def __init__(self, rate=DEFAULT_RATE, burst=DEFAULT_BURST,
                 global_rate=DEFAULT_GLOBAL, max_wait=45.0, enabled=True):
        self.rate = float(rate)
        self.burst = float(burst)
        self.global_rate = float(global_rate)
        self.max_wait = float(max_wait)
        self.enabled = bool(enabled)
        self._lock = threading.Lock()
        self._wake = threading.Condition(self._lock)
        self._buckets = {}
        self._global = [float(burst), time.monotonic()]
        self._cooldown = {}
        self.waits = 0
        self.waited_seconds = 0.0
        self.penalties = 0

    # --- internals ---------------------------------------------------

    def _bucket(self, name):
        row = self._buckets.get(name)
        if row is None:
            row = [self.burst, time.monotonic()]
            self._buckets[name] = row
        return row

    @staticmethod
    def _refill(row, rate, burst, now):
        elapsed = now - row[1]
        if elapsed > 0:
            row[0] = min(burst, row[0] + elapsed * rate)
            row[1] = now

    def _ready_at(self, row, rate, cost, now):
        self._refill(row, rate, self.burst, now)
        if row[0] >= cost:
            return now
        need = cost - row[0]
        return now + (need / rate)

    # --- public ------------------------------------------------------

    def acquire(self, name="default", cost=1.0, timeout=None):
        """Block until one call may go out. Returns the seconds waited."""
        if not self.enabled:
            return 0.0
        budget = self.max_wait if timeout is None else float(timeout)
        started = time.monotonic()
        deadline = started + budget
        with self._wake:
            while True:
                now = time.monotonic()
                until = self._cooldown.get(name, 0.0)
                if until > now:
                    # the provider asked us to back off - wait it out, once
                    if until > deadline:
                        break
                    self._wake.wait(min(until - now, 0.25))
                    continue
                lane = self._bucket(name)
                wait_lane = self._ready_at(lane, self.rate, cost, now)
                wait_glob = self._ready_at(self._global, self.global_rate, cost, now)
                ready = max(wait_lane, wait_glob)
                if ready <= now:
                    self._refill(lane, self.rate, self.burst, now)
                    self._refill(self._global, self.global_rate, self.burst, now)
                    lane[0] -= cost
                    self._global[0] -= cost
                    waited = now - started
                    if waited > 0.01:
                        self.waits += 1
                        self.waited_seconds += waited
                    return waited
                if ready > deadline:
                    break
                # sleep exactly as long as needed, never less than a millisecond
                self._wake.wait(max(0.001, ready - now))
            waited = time.monotonic() - started
            self.waits += 1
            self.waited_seconds += waited
            return waited          # gave up waiting: let the caller try anyway

    def penalize(self, name, seconds=5.0, why=""):
        """A 429 or a 5xx from `name`: hold that lane back, leave the others alone."""
        if not self.enabled:
            return
        with self._wake:
            until = max(self._cooldown.get(name, 0.0), time.monotonic() + float(seconds))
            self._cooldown[name] = until
            self.penalties += 1
            self._wake.notify_all()
        return {"lane": name, "cool_for": float(seconds), "why": str(why)[:200]}

    def cooling(self):
        now = time.monotonic()
        return {k: round(v - now, 2) for k, v in self._cooldown.items() if v > now}

    def snapshot(self):
        with self._lock:
            return {
                "enabled": self.enabled,
                "rate_per_sec": self.rate,
                "burst": self.burst,
                "global_rate_per_sec": self.global_rate,
                "waits": self.waits,
                "waited_seconds": round(self.waited_seconds, 2),
                "penalties": self.penalties,
                "cooling": self.cooling(),
                "lanes": {k: round(v[0], 2) for k, v in self._buckets.items()},
            }

    def retune(self, rate=None, burst=None, global_rate=None):
        with self._wake:
            if rate:
                self.rate = float(rate)
            if burst:
                self.burst = float(burst)
            if global_rate:
                self.global_rate = float(global_rate)
            self._wake.notify_all()
        return self.snapshot()


# One limiter for the whole process: threads in a run share the same buckets.
LIMITER = RateLimiter()


def limiter_for(config):
    """The limiter described by agency.json, reused if it is already ours."""
    if config is None:
        return LIMITER
    settings = {}
    try:
        settings = dict(config.get("throttle") or {})
    except Exception:                                       # noqa: BLE001
        settings = {}
    LIMITER.retune(rate=settings.get("rate_per_sec"),
                   burst=settings.get("burst"),
                   global_rate=settings.get("global_rate_per_sec"))
    return LIMITER
