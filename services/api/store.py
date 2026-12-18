"""Workspace state with row locking in Postgres and an ephemeral local mode."""

import asyncio
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta

from qm.workspace import Workspace
from sqlalchemy import DateTime, String, delete, select
from sqlalchemy.dialects.postgresql import JSONB, insert
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

RETENTION = timedelta(hours=24)
# The one workspace a self-hosting founder opts into the Monday digest is kept, so it survives to Monday.
DIGEST_RETENTION = timedelta(days=366)


def retention(token: str) -> timedelta:
    keep = os.getenv("DIGEST_WORKSPACE_KEY", "")
    return DIGEST_RETENTION if keep and token == keep else RETENTION


class Base(DeclarativeBase):
    pass


class Row(Base):
    __tablename__ = "workspaces"
    token: Mapped[str] = mapped_column(String(64), primary_key=True)
    state: Mapped[dict] = mapped_column(JSONB)
    expires: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)


class Store:
    def __init__(self) -> None:
        dsn = os.getenv("DATABASE_URL")
        self.engine = create_async_engine(dsn, pool_pre_ping=True) if dsn else None
        self.sessions = async_sessionmaker(self.engine) if self.engine is not None else None
        self.transient: dict[str, tuple[datetime, Workspace]] = {}
        self.lock = asyncio.Lock()

    @asynccontextmanager
    async def edit(self, token: str) -> AsyncIterator[Workspace]:
        now = datetime.now(UTC)
        expires = now + retention(token)
        if self.sessions is None:
            async with self.lock:
                self.transient = {k: v for k, v in self.transient.items() if v[0] > now}
                if len(self.transient) >= 500 and token not in self.transient:
                    self.transient.pop(next(iter(self.transient)))
                workspace = self.transient.get(token, (expires, Workspace()))[1].model_copy(deep=True)
                yield workspace
                self.transient[token] = expires, workspace
            return
        async with self.sessions.begin() as session:
            await session.execute(insert(Row).values(token=token, state={}, expires=expires).on_conflict_do_nothing())
            state = await session.scalar(select(Row).where(Row.token == token).with_for_update())
            assert state is not None
            workspace = Workspace.model_validate(state.state) if state.expires > now else Workspace()
            yield workspace
            state.state = workspace.model_dump(mode="json")
            state.expires = expires

    async def read(self, token: str) -> Workspace | None:
        now = datetime.now(UTC)
        if self.sessions is None:
            async with self.lock:
                entry = self.transient.get(token)
                return entry[1].model_copy(deep=True) if entry is not None and entry[0] > now else None
        async with self.sessions() as session:
            state = await session.scalar(select(Row).where(Row.token == token, Row.expires > now))
            return Workspace.model_validate(state.state) if state is not None else None

    async def delete(self, token: str) -> None:
        if self.sessions is None:
            async with self.lock:
                self.transient.pop(token, None)
            return
        async with self.sessions.begin() as session:
            await session.execute(delete(Row).where(Row.token == token))

    async def expire(self) -> None:
        if self.sessions is not None:
            async with self.sessions.begin() as session:
                await session.execute(delete(Row).where(Row.expires <= datetime.now(UTC)))
