from collections.abc import AsyncIterator
from datetime import datetime
from pathlib import Path
from typing import Annotated

from alembic.config import main as alembic
from fastapi import Depends
from sqlalchemy import func, select
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from src.infra.env import env


def connect(**options):
    url = make_url(str(env.DB_URL))
    args = {"ssl": "require"} if url.query.get("sslmode", "disable") != "disable" else {}
    return create_async_engine(url.set(drivername="postgresql+asyncpg", query={}), connect_args=args, pool_pre_ping=True, **options)


engine = connect()
Session = async_sessionmaker(engine, expire_on_commit=False)


async def get_db() -> AsyncIterator[AsyncSession]:
    async with Session() as db, db.begin():
        yield db


Db = Annotated[AsyncSession, Depends(get_db)]


async def clock(db: AsyncSession) -> datetime:
    return await db.scalar(select(func.clock_timestamp()))


def migrate():
    alembic(argv=["-c", str(Path(__file__).parents[2] / "alembic.ini"), "upgrade", "head"])
