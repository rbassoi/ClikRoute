from arq.connections import RedisSettings

from app.core.config import settings
from app.workers.tasks import process_cdr_batch, process_single_cdr


def _redis_settings_from_url(url: str) -> RedisSettings:
    return RedisSettings.from_dsn(url)


class WorkerSettings:
    functions = [process_cdr_batch, process_single_cdr]
    redis_settings = _redis_settings_from_url(settings.redis_url)
