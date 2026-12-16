"""
Staff PIN hashing and a simple guard against PIN guessing.

There are no user accounts. Each store has one kitchen PIN and one manager
PIN (table: staff_credentials). The PINs are stored as Argon2 hashes, never
as plain text.
"""

import time
from collections import defaultdict

from pwdlib import PasswordHash


password_hash = PasswordHash.recommended()  # Argon2


def hash_pin(pin: str) -> str:
    return password_hash.hash(pin)


def verify_pin(pin: str, pin_hash: str) -> bool:
    return password_hash.verify(pin, pin_hash)


# ---------- Failed-attempt limiter ----------
#
# A 4-digit PIN only has 10 000 options, so without a limit someone could
# just try them all. After MAX_FAILURES wrong PINs from the same IP address
# for the same store within WINDOW_SECONDS, that IP is blocked for the rest
# of the window.
#
# Kept in memory: simple, but it resets when the server restarts and does
# not work across several server processes. Good enough for a 2-store pilot.

MAX_FAILURES = 5
WINDOW_SECONDS = 300

_failures: dict[tuple[int, str], list[float]] = defaultdict(list)


def _recent_failures(key: tuple[int, str]) -> list[float]:
    cutoff = time.monotonic() - WINDOW_SECONDS
    _failures[key] = [t for t in _failures[key] if t > cutoff]
    return _failures[key]


def is_locked_out(store_id: int, client_ip: str) -> bool:
    return len(_recent_failures((store_id, client_ip))) >= MAX_FAILURES


def record_failure(store_id: int, client_ip: str) -> None:
    _failures[(store_id, client_ip)].append(time.monotonic())


def reset_failures() -> None:
    """Used by the tests to start each test with a clean slate."""
    _failures.clear()
