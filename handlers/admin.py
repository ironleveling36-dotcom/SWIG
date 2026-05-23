"""Admin handlers."""
from __future__ import annotations
import functools
import logging

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

import config
import database
import keyboards
import messages
from utils import is_admin

logger = logging.getLogger(__name__)
router = Router(name="admin")


class AdminState(StatesGroup):
    waiting_block_id = State()


def _admin_msg(handler):
    @functools.wraps(handler)
    async def wrapper(message: Message, *args, **kwargs):
        if not is_admin(message.from_user.id):
            await message.answer(messages.NOT_ADMIN)
            return
        await handler(message, *args, **kwargs)
    return wrapper


def _admin_cb(handler):
    @functools.wraps(handler)
    async def wrapper(call: CallbackQuery, *args, **kwargs):
        if not is_admin(call.from_user.id):
            await call.answer(messages.NOT_ADMIN, show_alert=True)
            return
        await handler(call, *args, **kwargs)
    return wrapper


@router.message(Command("admin"))
@_admin_msg
async def cmd_admin(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer(
        messages.ADMIN_WELCOME.format(name=message.from_user.first_name),
        reply_markup=keyboards.admin_panel_kb(),
        parse_mode="HTML",
    )


@router.callback_query(F.data == "adm_stats")
@_admin_cb
async def cb_stats(call: CallbackQuery) -> None:
    await call.answer()
    user_count = await database.get_user_count()
    await call.message.edit_text(
        messages.ADMIN_STATS.format(users=user_count, tasks="N/A"),
        reply_markup=keyboards.admin_panel_kb(),
        parse_mode="HTML",
    )


@router.callback_query(F.data == "adm_block")
@_admin_cb
async def cb_block(call: CallbackQuery, state: FSMContext) -> None:
    await call.answer()
    await state.set_state(AdminState.waiting_block_id)
    await call.message.edit_text(
        "🚫 <b>Block User</b>\n\nSend the user ID to block:",
        parse_mode="HTML",
    )


@router.message(AdminState.waiting_block_id)
async def process_block(message: Message, state: FSMContext) -> None:
    if not is_admin(message.from_user.id):
        return
    if not message.text or not message.text.strip().lstrip("-").isdigit():
        await message.answer("⚠️ Invalid user ID.")
        return
    uid = int(message.text.strip())
    async with database.async_session_factory() as session:
        user = await session.get(database.User, uid)
        if user:
            user.blocked = True
            await session.commit()
            await message.answer(f"🚫 User <code>{uid}</code> blocked.", parse_mode="HTML")
        else:
            await message.answer(f"⚠️ User <code>{uid}</code> not found.", parse_mode="HTML")
    await state.clear()


@router.callback_query(F.data == "adm_close")
@_admin_cb
async def cb_close(call: CallbackQuery, state: FSMContext) -> None:
    await call.answer()
    await state.clear()
    try:
        await call.message.delete()
    except Exception:
        pass
