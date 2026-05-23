"""
Async SQLAlchemy database layer.
Tables: users, task_logs
"""
from __future__ import annotations
import time
from sqlalchemy import BigInteger, Boolean, Column, Integer, String, Text, select, func
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
import config

engine = create_async_engine(config.DATABASE_URL, echo=False, future=True)
async_session_factory = async_sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    user_id   = Column(BigInteger, primary_key=True, index=True)
    username  = Column(String(64),  nullable=True)
    full_name = Column(String(128), nullable=True)
    joined_at = Column(Integer, default=lambda: int(time.time()))
    last_seen = Column(Integer, default=lambda: int(time.time()))
    blocked   = Column(Boolean, default=False)


class TaskLog(Base):
    __tablename__ = "task_logs"
    id         = Column(Integer, primary_key=True, autoincrement=True)
    user_id    = Column(BigInteger, nullable=False, index=True)
    status     = Column(String(32), default="pending")   # pending|running|success|failed|timeout
    result     = Column(Text, nullable=True)
    created_at = Column(Integer, default=lambda: int(time.time()))
    updated_at = Column(Integer, default=lambda: int(time.time()))


async def init_db() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def get_or_create_user(user_id: int, username: str | None, full_name: str) -> User:
    async with async_session_factory() as session:
        user = await session.get(User, user_id)
        if not user:
            user = User(user_id=user_id, username=username, full_name=full_name)
            session.add(user)
        else:
            user.username  = username
            user.full_name = full_name
            user.last_seen = int(time.time())
        await session.commit()
        return user


async def get_user_count() -> int:
    async with async_session_factory() as session:
        result = await session.execute(select(func.count()).select_from(User))
        return result.scalar() or 0


async def log_task(user_id: int) -> int:
    """Create a new task record and return its ID."""
    async with async_session_factory() as session:
        task = TaskLog(user_id=user_id, status="pending")
        session.add(task)
        await session.commit()
        return task.id


async def update_task(task_id: int, status: str, result: str = "") -> None:
    async with async_session_factory() as session:
        task = await session.get(TaskLog, task_id)
        if task:
            task.status     = status
            task.result     = result
            task.updated_at = int(time.time())
            await session.commit()


async def get_task(task_id: int) -> TaskLog | None:
    async with async_session_factory() as session:
        return await session.get(TaskLog, task_id)


async def get_user_tasks(user_id: int, limit: int = 5) -> list[TaskLog]:
    async with async_session_factory() as session:
        result = await session.execute(
            select(TaskLog)
            .where(TaskLog.user_id == user_id)
            .order_by(TaskLog.created_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())
