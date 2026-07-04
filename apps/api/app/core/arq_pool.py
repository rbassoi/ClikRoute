from arq import ArqRedis, create_pool
from arq.connections import RedisSettings

from app.core.config import settings

_pool: ArqRedis | None = None


async def start_pool() -> None:
    global _pool
    _pool = await create_pool(RedisSettings.from_dsn(settings.redis_url))


async def stop_pool() -> None:
    global _pool
    if _pool is not None:
        await _pool.close()
        _pool = None


def get_pool() -> ArqRedis:
    if _pool is None:
        raise RuntimeError("Arq pool not initialized; ensure app lifespan has started")
    return _pool
