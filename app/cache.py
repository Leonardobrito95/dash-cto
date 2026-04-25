"""
Cache
=====
Abstração de cache com interface plugável.
Atualmente usa InMemoryCache.
Para trocar para Redis no futuro, implemente RedisCache com a mesma
interface CacheBackend e substitua a linha `cache = InMemoryCache()`.

Exemplo de troca para Redis:
    from app.cache import RedisCache
    cache = RedisCache(url="redis://localhost:6379/0")
"""

from abc import ABC, abstractmethod
from typing import Any, Optional
import time
import threading


class CacheBackend(ABC):
    """Interface de cache — toda implementação deve respeitar este contrato."""

    @abstractmethod
    def get(self, key: str) -> Optional[Any]:
        """Retorna o valor ou None se expirado/inexistente."""

    @abstractmethod
    def set(self, key: str, value: Any, ttl: int = 300) -> None:
        """Armazena value com TTL em segundos."""

    @abstractmethod
    def delete(self, key: str) -> None:
        """Remove uma entrada do cache."""

    @abstractmethod
    def clear(self) -> None:
        """Remove todas as entradas."""


class InMemoryCache(CacheBackend):
    """
    Cache em memória thread-safe com TTL por entrada.
    Adequado para processo único (uvicorn com 1 worker).
    Para múltiplos workers, use RedisCache.
    """

    def __init__(self) -> None:
        self._store: dict[str, dict] = {}
        self._lock = threading.Lock()

    def get(self, key: str) -> Optional[Any]:
        with self._lock:
            entry = self._store.get(key)
            if entry is None:
                return None
            if (time.monotonic() - entry["ts"]) >= entry["ttl"]:
                del self._store[key]
                return None
            return entry["data"]

    def set(self, key: str, value: Any, ttl: int = 300) -> None:
        with self._lock:
            self._store[key] = {
                "data": value,
                "ts": time.monotonic(),
                "ttl": ttl,
            }

    def delete(self, key: str) -> None:
        with self._lock:
            self._store.pop(key, None)

    def clear(self) -> None:
        with self._lock:
            self._store.clear()


# ── Implementação futura ───────────────────────────────────────────────────────
# class RedisCache(CacheBackend):
#     def __init__(self, url: str):
#         import redis
#         import pickle
#         self._r = redis.from_url(url)
#         self._pickle = pickle
#
#     def get(self, key: str) -> Optional[Any]:
#         raw = self._r.get(key)
#         return self._pickle.loads(raw) if raw else None
#
#     def set(self, key: str, value: Any, ttl: int = 300) -> None:
#         self._r.setex(key, ttl, self._pickle.dumps(value))
#
#     def delete(self, key: str) -> None:
#         self._r.delete(key)
#
#     def clear(self) -> None:
#         self._r.flushdb()


# Singleton — troque a implementação aqui sem alterar nenhum outro módulo
cache: CacheBackend = InMemoryCache()
