"""
cache.py — простой in-memory кэш для API-запросов.
Хранит результаты в памяти, чтобы не тратить лимиты Travelpayouts.
"""
import time


class Cache:
    def __init__(self, ttl: int = 3600):
        """ttl — время жизни кэша в секундах (по умолчанию 1 час)."""
        self.ttl = ttl
        self._store = {}  # {ключ: (время, данные)}

    def get(self, key: str):
        """Получает значение из кэша, если оно не устарело."""
        if key in self._store:
            timestamp, data = self._store[key]
            if time.time() - timestamp < self.ttl:
                return data
            else:
                del self._store[key]  # Устарело — удаляем
        return None

    def set(self, key: str, data):
        """Сохраняет значение в кэш."""
        self._store[key] = (time.time(), data)

    def clear(self):
        """Очищает весь кэш."""
        self._store.clear()


# Глобальный экземпляр кэша
api_cache = Cache()