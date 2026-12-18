"""A Postgres-backed scheduler with idempotent keys and reclaimable leases."""

import asyncio
from datetime import UTC, datetime, timedelta

import structlog
from sqlalchemy import text

from services.api.store import Store

from .digest import DigestSettings, deliver

log = structlog.get_logger()


async def run() -> None:
    store = Store()
    if store.engine is None:
        raise RuntimeError("Set DATABASE_URL to run the durable worker.")
    settings = DigestSettings.configured()
    try:
        while True:
            now = datetime.now(UTC)
            key = f"retention:{now:%Y-%m-%dT%H}"
            async with store.engine.begin() as connection:
                await connection.execute(text(
                    "INSERT INTO jobs (key,kind,status,available_at) "
                    "VALUES (:key,'retention','ready',:now) ON CONFLICT DO NOTHING"
                ), {"key": key, "now": now})
                if settings and now.weekday() == 0 and now.hour >= 8:
                    await connection.execute(text(
                        "INSERT INTO jobs (key,kind,status,available_at) "
                        "VALUES (:key,'digest','ready',:now) ON CONFLICT DO NOTHING"
                    ), {"key": f"digest:{now:%Y-%m-%d}:{settings.workspace[:12]}", "now": now})
                item = (await connection.execute(text(
                    "UPDATE jobs SET status='leased', lease_until=:lease, attempts=attempts+1 WHERE key=("
                    "SELECT key FROM jobs WHERE "
                    "((status='ready' AND available_at<=:now) OR (status='leased' AND lease_until<=:now)) "
                    "AND attempts<5 ORDER BY available_at LIMIT 1 FOR UPDATE SKIP LOCKED) "
                    "RETURNING key,kind,attempts"
                ), {"now": now, "lease": now + timedelta(minutes=2)})).mappings().first()
            if item:
                status = "done"
                try:
                    if item["kind"] == "retention":
                        await store.expire()
                    elif item["kind"] == "digest":
                        if settings is not None:
                            await deliver(store, settings, item["key"], now.date())
                    else:
                        raise ValueError("Unknown job type")
                except Exception:
                    status = "failed" if item["attempts"] >= 5 else "ready"
                    log.exception("job_failed", key=item["key"], attempts=item["attempts"])
                async with store.engine.begin() as connection:
                    await connection.execute(text(
                        "UPDATE jobs SET status=:status, available_at=:retry, lease_until=NULL "
                        "WHERE key=:key AND attempts=:attempt"
                    ), {"status": status, "retry": now + timedelta(minutes=1),
                        "key": item["key"], "attempt": item["attempts"]})
            else:
                await asyncio.sleep(10)
    finally:
        await store.engine.dispose()


if __name__ == "__main__":
    asyncio.run(run())
