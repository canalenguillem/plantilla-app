import threading
import time
from collections import defaultdict, deque

from app.core.config import settings


class LoginRateLimiter:
    """Limitador en memoria por IP para el login.

    Cuenta solo los intentos FALLIDOS: un login correcto limpia el contador,
    asi que un usuario legitimo nunca se bloquea a si mismo. Vive en memoria
    (un solo worker de uvicorn en produccion): suficiente contra fuerza bruta.
    """

    def __init__(self, max_attempts: int, window_seconds: int) -> None:
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds
        self._attempts: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def _prune(self, key: str, now: float) -> deque[float]:
        attempts = self._attempts[key]
        while attempts and now - attempts[0] > self.window_seconds:
            attempts.popleft()
        return attempts

    def retry_after(self, key: str) -> int | None:
        """Segundos que faltan para poder reintentar, o None si puede pasar."""
        now = time.monotonic()
        with self._lock:
            attempts = self._prune(key, now)
            if len(attempts) < self.max_attempts:
                return None
            return max(1, int(self.window_seconds - (now - attempts[0])))

    def register_failure(self, key: str) -> None:
        now = time.monotonic()
        with self._lock:
            self._prune(key, now).append(now)

    def reset(self, key: str) -> None:
        with self._lock:
            self._attempts.pop(key, None)

    def clear(self) -> None:
        with self._lock:
            self._attempts.clear()


login_rate_limiter = LoginRateLimiter(
    max_attempts=settings.login_rate_limit_attempts,
    window_seconds=settings.login_rate_limit_window_seconds,
)
