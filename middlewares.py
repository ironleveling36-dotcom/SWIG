from __future__ import annotations
import time
from collections import defaultdict
from typing import Any, Awaitable, Callable
from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject
import config, database, messages


class RateLimitMiddleware(BaseMiddleware):
    def __init__(self, seconds: int = config.RATE_LIMIT_SECONDS):
        self._seconds = seconds
        self._last: dict[int, float] = defaultdict(float)

    async def __call__(self, handler, event, data):
        user = data.get("event_from_user")
        if user:
            now = time.monotonic()
            if now - self._last[user.id] < self._seconds:
                if isinstance(event, Message):
                    await event.answer(messages.RATE_LIMITED)
                elif isinstance(event, CallbackQuery):
                    await event.answer(messages.RATE_LIMITED, show_alert=True)
                return
            self._last[user.id] = now
        return await handler(event, data)


class RegisterMiddleware(BaseMiddleware):
    async def __call__(self, handler, event, data):
        user = data.get("event_from_user")
        if user:
            await database.get_or_create_user(user.id, user.username, user.full_name)
        return await handler(event, data)
