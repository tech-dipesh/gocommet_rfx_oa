import asyncio

from alembic import context
from sqlalchemy.pool import NullPool

from src.infra.db import connect
from src.rfqs.models import Base


def run(conn):
    context.configure(connection=conn, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()


async def online():
    engine = connect(poolclass=NullPool)
    async with engine.connect() as conn:
        await conn.run_sync(run)
    await engine.dispose()


asyncio.run(online())
