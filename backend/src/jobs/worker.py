import asyncio
import ssl

from celery import Celery
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.pool import NullPool

from src.infra.db import connect
from src.infra.env import env
from src.rfqs.service import sweep

broker = str(env.REDIS_URL)
app = Celery("jobs", broker=broker)
app.conf.update(
    broker_use_ssl={"ssl_cert_reqs": ssl.CERT_REQUIRED} if broker.startswith("rediss") else None,
    broker_connection_retry_on_startup=True,
    task_ignore_result=True,
    worker_send_task_events=False,
    timezone="UTC",
    beat_schedule={"close": {"task": "close", "schedule": 30.0, "options": {"expires": 25}}},
)


async def run() -> int:
    engine = connect(poolclass=NullPool)
    async with AsyncSession(engine) as db, db.begin():
        closed = await sweep(db)
    await engine.dispose()
    return closed


@app.task(name="close")
def close():
    closed = asyncio.run(run())
    if closed: print(f"closed {closed} auction(s)")


def worker():
    app.worker_main(["worker", "--pool=solo", "--without-gossip", "--without-mingle", "--without-heartbeat", "--loglevel=info"])


def beat():
    app.start(["beat", "--loglevel=info"])
